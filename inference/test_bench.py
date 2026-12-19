import unittest
from unittest.mock import patch
from inference import bench as b


class Tests(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for i, tasks in enumerate(b.layout().bins):
            data = {}
            for task, phase in zip(tasks, ['cold','warm']):
                data[task.name] = dict(phase=phase, vram_bytes=0, stop='stop', start_ms=1, wall_ns=10**9,
                    load_duration=1, prompt_eval_count=10, prompt_eval_duration=1,
                    eval_count=10, eval_duration=500000000, answer=dict(values=sorted(b.CASES[task.name])))
            self.rows.append(dict(index=i, context=['demo'],machine=str(i),rows=data))

    def verify(self):
        return b.summarize(self.rows,['demo'])

    def test_distribution(self):
        self.assertEqual(b.layout().loads,(7,7,7))
        result = self.verify()
        self.assertEqual(len(result),6)
        self.assertTrue(all(r['correct'] and r['decode_tps']==20 for r in result))

    def test_coverage(self):
        self.rows.pop()
        with self.assertRaises(ValueError): self.verify()

    def test_identity(self):
        with self.assertRaises(ValueError): b.summarize(self.rows,['other'])
        self.rows[1]['machine']='0'
        with self.assertRaises(ValueError): self.verify()

    def test_output(self):
        self.assertFalse(b.check_answer('f',dict(values=[True])))
        self.assertFalse(b.check_answer('a',dict(values=b.CASES['a'])))
        self.rows[0]['rows']['a']['stop']='length'
        self.assertFalse(self.verify()[0]['correct'])

    def test_invalid_metrics(self):
        for field,value in [('phase','warm'),('eval_duration',0),('eval_count',65),
                            ('wall_ns',60000000001),('eval_count',False)]:
            row = dict(self.rows[0]['rows']['a'])
            row[field]=value
            with self.assertRaises(ValueError): b.validate(row,'cold')

    def test_failed_call_is_not_retried(self):
        with patch.object(b,'api',side_effect=TimeoutError) as fake:
            with self.assertRaises(TimeoutError): b.measure('a','cold')
            self.assertEqual(fake.call_count,1)

    def test_residency(self):
        row = dict(name=b.MODEL,digest='sha256:' + b.MANIFEST,size_vram=0)
        verified = {b.MANIFEST, 'a'*64}
        self.assertEqual(b.resident_identity(row, verified), b.MANIFEST)
        self.assertEqual(b.resident_identity(dict(row,digest='a'*64), verified), 'a'*64)
        for bad in [dict(row,digest='b'*64),dict(row,name='wrong'),dict(row,size_vram=-1)]:
            with self.assertRaises(ValueError):
                b.resident_identity(bad, verified)

    def test_mixed_residency_is_preserved(self):
        self.rows[0]['rows']['a']['vram_bytes']=1959840972
        result=self.verify()
        self.assertEqual(result[0]['vram_bytes'],1959840972)
        self.assertEqual(result[1]['vram_bytes'],0)
