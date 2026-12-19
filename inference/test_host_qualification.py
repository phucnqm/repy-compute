import unittest
from inference.host import digest
from inference.host_qualification import request_for, verify


class QualificationTests(unittest.TestCase):
    def test_two_routes_and_binding(self):
        a, b = [request_for(i, '1', 'a'*40) for i in range(2)]
        self.assertNotEqual(a['nonce'], b['nonce'])
        self.assertNotEqual(a['model'], b['model'])
        self.assertNotEqual(a['nonce'], request_for(0, '2', 'a'*40)['nonce'])
        for req in (a, b):
            expected = sorted(req['values']) if req['kind']=='sort' else sorted(set(req['values']), reverse=True)
            r = dict(schema='repy.compute.response.v1', request_sha256=digest(req),
                     model=req['model'], pin=req['pin'], values=expected,
                     output_tokens=8, source='LOCAL_MODEL_REPORTED')
            verify(req, r)
            for invalid in ({'source':'SYNTHETIC_FIXTURE'}, {'output_tokens':True}, {'output_tokens':65},
                            {'values':[True]}, {'values':[]}, {'pin':'0'*64}, {'request_sha256':'0'*64}):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    verify(req, dict(r, **invalid))
        with self.assertRaises(ValueError): request_for(2, '1', 'a'*40)
