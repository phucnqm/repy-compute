"""Host contract tests: all local-model interactions here are synthetic doubles."""
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from inference import host


def request(kind='sort', values=None):
    model,pin=host.ROUTES[kind]
    return dict(schema='repy.compute.request.v1',kind=kind,values=[3,-1,3] if values is None else values,
                nonce='a'*32,model=model,pin=pin,max_output_tokens=64)


class HostContractTests(unittest.TestCase):
    def test_fixture_is_labeled_and_does_not_load_backend(self):
        req=request()
        with patch.dict(sys.modules,{'inference.bench':None,'inference.routing':None}):
            r=host.run(req,mode='fixture')
        self.assertEqual(r['values'],[-1,3,3])
        self.assertEqual(r['source'],'SYNTHETIC_FIXTURE')
        self.assertEqual(r['output_tokens'],0)
        self.assertEqual(r['request_sha256'],host.digest(req))
        self.assertEqual(host.run(request('unique_desc'),mode='fixture')['values'],[3,-1])

    def fake_backend(self, req, *, loaded=False, drift=False, stop='stop', verify_error=False):
        model,pin=req['model'],req['pin']
        resident={'name':model,'digest':'0'*64 if drift else pin}
        bench=SimpleNamespace(
            verify_store=Mock(return_value={pin},side_effect=ValueError('bad store') if verify_error else None),
            api=Mock(side_effect=[{'models':[resident] if loaded else []},{'models':[resident]}]),
            request=Mock(return_value={'model':'placeholder','options':{'num_predict':64}}),
            measure_request=Mock(return_value={'stop':stop,'answer':{'values':sorted(req['values']) if req['kind']=='sort' else sorted(set(req['values']),reverse=True)},'eval_count':8}))
        package=ModuleType('inference'); package.bench=bench
        package.routing=SimpleNamespace(PROMPTS={'sort':'Sort ascending.','unique_desc':'Deduplicate descending.'})
        return package,bench

    def test_local_dispatch_once_and_binds_route(self):
        req=request(); package,bench=self.fake_backend(req); store=Path('/synthetic-store')
        with patch.dict(sys.modules,{'inference':package}), patch.object(sys,'path',list(sys.path)):
            r=host.run(req,mode='local',store=store)
        bench.verify_store.assert_called_once_with(store,name=req['model'],pin=req['pin'],multiple=True)
        bench.measure_request.assert_called_once()
        body,phase=bench.measure_request.call_args.args
        self.assertEqual((body['model'],phase,body['options']['num_predict']),(req['model'],'cold',64))
        self.assertIn(json.dumps(req['values']),body['prompt'])
        self.assertEqual((r['source'],r['output_tokens'],r['request_sha256']),('LOCAL_MODEL_REPORTED',8,host.digest(req)))

    def test_local_unique_route(self):
        req=request('unique_desc'); package,bench=self.fake_backend(req); store=Path('/synthetic-store')
        with patch.dict(sys.modules,{'inference':package}), patch.object(sys,'path',list(sys.path)):
            r=host.run(req,mode='local',store=store)
        bench.verify_store.assert_called_once_with(store,name=req['model'],pin=req['pin'],multiple=True)
        bench.measure_request.assert_called_once()
        self.assertEqual((r['values'],r['model'],r['pin']),([3,-1],req['model'],req['pin']))

    def test_preflight_fails_without_generation(self):
        req=request()
        for opts in ({'loaded':True},{'verify_error':True}):
            with self.subTest(opts=opts):
                package,bench=self.fake_backend(req,**opts)
                with patch.dict(sys.modules,{'inference':package}), patch.object(sys,'path',list(sys.path)), self.assertRaises(ValueError):
                    host.run(req,mode='local',store=Path('/synthetic-store'))
                bench.measure_request.assert_not_called()

    def test_result_failures_never_retry(self):
        req=request()
        for opts in ({'drift':True},{'stop':'length'}):
            with self.subTest(opts=opts):
                package,bench=self.fake_backend(req,**opts)
                with patch.dict(sys.modules,{'inference':package}), patch.object(sys,'path',list(sys.path)), self.assertRaises(ValueError):
                    host.run(req,mode='local',store=Path('/synthetic-store'))
                bench.measure_request.assert_called_once()

    def test_invalid_request_rejected_before_backend(self):
        for change in ({'pin':'0'*64},{'max_output_tokens':65},{'values':[True]}, {'nonce':'x'}, {'extra':1}):
            with self.subTest(change=change),patch.dict(sys.modules,{'inference.bench':None,'inference.routing':None}),self.assertRaises(ValueError):
                host.run(dict(request(),**change),mode='local',store=Path('/synthetic-store'))
        with self.assertRaises(ValueError):host.run(request(),mode='local')


if __name__=='__main__':unittest.main()
