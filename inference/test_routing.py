from pathlib import Path
import tempfile
import unittest
from inference.routing import *


def record(model, kind, inputs, stage, wall):
    return dict(model=model,kind=kind,inputs=inputs,pin=PINS[model],stage=stage,phase='warm',
                start_ms=1,wall_ns=wall,load_duration=1,prompt_eval_duration=1,prompt_eval_count=1,
                eval_count=2,eval_duration=3,answer={'values':expected(kind,inputs)},stop='stop')


class Routing(unittest.TestCase):
    def setUp(self):
        self.data = {m:{k:[record(m,k,v,'calibration',t) for v in vs]
                       for k,vs in CALIBRATION.items()} for m,t in zip(PINS,[1000,2000])}

    def test_fast_correct(self):
        self.assertEqual(choose('sort',self.data)['model'],SMALL)

    def test_quality_before_speed(self):
        self.data[SMALL]['sort'][0]['answer']['values']=[1]
        self.assertEqual(choose('sort',self.data)['model'],bench.MODEL)
        self.assertEqual(choose('unique_desc',self.data)['model'],SMALL)

    def test_no_guess(self):
        for model in PINS:
            self.data[model]['sort'][1]['stop']='length'
        self.assertEqual(choose('sort',self.data)['status'],'DEFERRED')
        self.assertIsNone(choose('sort',{})['model'])

    def test_provenance(self):
        for k,v in [('pin','wrong'),('phase','cold'),('model','other'),('stage','holdout'),
                    ('inputs',HOLDOUT['sort'])]:
            with self.subTest(k=k):
                pair = self.data[SMALL]['sort']
                self.assertIsNone(choose('sort',{SMALL:{'sort':[dict(pair[0],**{k:v}),pair[1]]}})['model'])

    def test_blind_validation(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            class Fake:
                calls = 0
                samples = []
                def run_case(self,m,k,x,stage):
                    if stage=='holdout':
                        assert (path/'choices.json').is_file()
                        assert x not in CALIBRATION[k]
                    self.calls += 1
                    r = record(m,k,x,stage,1000)
                    r['correct'] = True
                    self.samples.append(r)
                    return r
            self.assertEqual(run(Fake(),path)['calls'],12)
