import copy
import unittest
from inference import dynamic as d, routing
from inference.test_routing import record

CTX=['1','sha']


def row(model,kind,data,stage,phase,wall=1000000):
    r=record(model,kind,data,stage,wall)
    r.update(phase=phase,vram_bytes=0,correct=True)
    return r


def calibration():
    reports=[]
    for i,model in enumerate(d.MODELS):
        samples=[row(model,k,v,s,'cold' if j==0 else 'warm',1000000*(i+1))
                 for j,(k,v,s) in enumerate(d.CAL)]
        if i==0:
            samples[-1]['answer']={'values':[]}
            samples[-1]['correct']=False
        reports.append(dict(context=CTX,model=model,machine=str(i)*64,samples=samples))
    return reports


def execute(plan):
    reports=[]
    for i,m in enumerate(d.MODELS):
        tasks=plan['payload']['assignment']['bins'][m]
        samples=[row(m,*d.CASES[k],'holdout','cold' if j==0 else 'warm') for j,k in enumerate(tasks)]
        reports.append(dict(context=CTX,model=m,machine=str(i+2)*64,samples=samples,
                            plan_sha256=plan['sha256']))
    return reports


class Dynamic(unittest.TestCase):
    def test_live_plan_and_join(self):
        c=calibration()
        p=d.make_plan(c,CTX)
        self.assertEqual(p['payload']['assignment']['bins'][d.MODELS[0]],['s1','s2','s3'])
        self.assertEqual(d.verify(c,p,execute(p),CTX)['calls'],16)
        self.assertEqual(set(d.verify(c,p,execute(p),CTX)['results'].values()),{'PASS'})

    def test_current_calibration_changes_route(self):
        c=calibration()
        c[0]['samples'][1]['answer']={'values':[]}
        c[0]['samples'][1]['correct']=False
        p=d.make_plan(c,CTX)
        self.assertEqual(p['payload']['assignment']['bins'][d.MODELS[0]],[])
        self.assertEqual(len(p['payload']['assignment']['bins'][d.MODELS[1]]),6)

    def test_defer_without_eligible_model(self):
        c=calibration()
        c[1]['samples'][-1]['answer']={'values':[]}
        c[1]['samples'][-1]['correct']=False
        p=d.make_plan(c,CTX)
        self.assertEqual(p['payload']['assignment']['deferred'],['u1','u2','u3'])
        result=d.verify(c,p,execute(p),CTX)
        self.assertEqual(result['calls'],13)
        self.assertEqual(result['results']['u1'],'DEFERRED')

    def test_evidence_rejection(self):
        c=calibration()
        p=d.make_plan(c,CTX)
        for mutation in ('context','machine','plan','sample','coverage','phase'):
            with self.subTest(mutation=mutation):
                e=execute(p)
                if mutation=='context': e[0]['context']=['2','sha']
                if mutation=='machine': e[0]['machine']=e[1]['machine']
                if mutation=='plan': e[0]['plan_sha256']='wrong'
                if mutation=='sample': e[0]['samples'][0]['pin']='wrong'
                if mutation=='coverage': e[0]['samples'].pop()
                if mutation=='phase': e[0]['samples'][0]['phase']='warm'
                with self.assertRaises(ValueError):
                    d.verify(c,p,e,CTX)

    def test_plan_recomputed(self):
        c=calibration()
        p=d.make_plan(c,CTX)
        q=copy.deepcopy(p)
        q['payload']['calibration_sha256']='wrong'
        q['sha256']=d.digest(q['payload'])
        with self.assertRaises(ValueError):
            d.verify(c,q,execute(q),CTX)

    def test_incorrect_holdout_not_pass(self):
        c=calibration()
        p=d.make_plan(c,CTX)
        e=execute(p)
        e[0]['samples'][0]['answer']={'values':[]}
        e[0]['samples'][0]['correct']=False
        self.assertEqual(d.verify(c,p,e,CTX)['results']['s1'],'FAIL')
