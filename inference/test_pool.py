import copy
import json
import unittest
from inference import pool, routing
from inference.test_routing import record


def fixture():
    rows = json.loads(pool.FROZEN.read_text())['samples']
    reports = []
    for i, model in enumerate(pool.MODELS):
        samples = [copy.deepcopy(r) for r in rows if r['model']==model and r['stage'] in ('load','calibration')]
        tasks = {}
        for key in pool.frozen_plan()['bins'][model]:
            k,d = pool.CASES[key]
            r = record(model,k,d,'holdout',1000)
            r.update(vram_bytes=0,correct=True)
            samples.append(r)
            tasks[key] = r
        reports.append(dict(context=['1','sha'],model=model,machine=str(i),samples=samples,holdouts=tasks))
    return reports


class Pool(unittest.TestCase):
    def test_frozen(self):
        p = pool.frozen_plan()
        self.assertEqual(p['bins'][routing.SMALL], ['s1','s2','s3'])
        self.assertEqual(p['bins'][routing.bench.MODEL], ['u1','u2','u3'])
        self.assertFalse(p['deferred'])

    def test_balance_and_defer(self):
        a,b = pool.MODELS
        p = pool.plan({'sort':{a:3,b:2},'unique_desc':{b:5}})
        self.assertEqual(p['bins'][a],['s1','s2','s3'])
        self.assertEqual(p['bins'][b],['u1','u2','u3'])
        self.assertEqual(pool.plan({'sort':{},'unique_desc':{}})['deferred'], sorted(pool.CASES))

    def test_verify(self):
        result = pool.verify(fixture(),['1','sha'])
        self.assertEqual(result['calls'],16)
        self.assertEqual(set(result['results'].values()),{'PASS'})
        self.assertTrue(result['cpu_only'])

    def test_reject_bad_evidence(self):
        for change in ('machine','context','pin','sample','answer','missing'):
            with self.subTest(change=change):
                r = fixture()
                if change=='machine': r[0]['machine']=r[1]['machine']
                if change=='context': r[0]['context']=['2','sha']
                if change=='pin': r[0]['samples'][0]['pin']='wrong'
                if change=='sample': r[0]['samples'].append(r[0]['samples'][-1])
                if change=='answer': r[0]['samples'][-1]['answer']={'values':[]}
                if change=='missing': r[0]['holdouts'].pop('s1')
                with self.assertRaises(ValueError):
                    pool.verify(r,['1','sha'])

    def test_defer_on_calibration_regression(self):
        r=fixture()
        r[0]['samples'][1]['answer']={'values':[]}
        r[0]['samples'][1]['correct']=False
        r[0]['samples']=r[0]['samples'][:5]
        r[0]['holdouts']={k:None for k in r[0]['holdouts']}
        result=pool.verify(r,['1','sha'])
        self.assertEqual(result['calls'],13)
        self.assertEqual(result['results']['s1'],'DEFERRED')
        self.assertEqual(result['recalibrated_plan']['bins'][routing.bench.MODEL],['s1','s2','s3','u1','u2','u3'])
