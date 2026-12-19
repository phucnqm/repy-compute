"""One cold public synthetic host contract sample per isolated worker."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from inference.host import ROUTES, digest, unique

CASES = [('sort', [8, 2, 5, 2, 1]), ('unique_desc', [4, 1, 8, 4, 3, 1])]


def request_for(index, run_id, revision):
    if type(index) is not int or index not in (0, 1):
        raise ValueError('invalid worker')
    kind, values = CASES[index]
    model, pin = ROUTES[kind]
    nonce = hashlib.sha256(f'{run_id}:{revision}:{index}'.encode()).hexdigest()[:32]
    return dict(schema='repy.compute.request.v1', kind=kind, values=list(values),
                nonce=nonce, model=model, pin=pin, max_output_tokens=64)


def verify(req, response):
    expected = sorted(req['values']) if req['kind'] == 'sort' else sorted(set(req['values']), reverse=True)
    if (type(response) is not dict or set(response) != {'schema','request_sha256','model','pin','values','output_tokens','source'}
            or (response['schema'], response['request_sha256'], response['model'], response['pin'], response['source'])
            != ('repy.compute.response.v1', digest(req), req['model'], req['pin'], 'LOCAL_MODEL_REPORTED')
            or type(response['values']) is not list or any(type(v) is not int for v in response['values'])
            or response['values'] != expected or type(response['output_tokens']) is not int
            or not 1 <= response['output_tokens'] <= 64):
        raise ValueError('invalid or incorrect live response')


def run(index, store, out):
    run_id, revision = os.environ['GITHUB_RUN_ID'], os.environ['GITHUB_SHA']
    req = request_for(index, run_id, revision)
    if len(sys.argv) == 5:
        requests = json.loads(Path(sys.argv[4]).read_text(), object_pairs_hook=unique)
        if type(requests) is not list or len(requests) != 2:
            raise ValueError('expected two public test vectors')
        supplied = requests[index]
        nonce = supplied.get('nonce')
        if type(nonce) is not str or len(nonce)!=32 or any(c not in '0123456789abcdef' for c in nonce):
            raise ValueError('invalid public test nonce')
        req['nonce'] = nonce
        if json.dumps(req,sort_keys=True)!=json.dumps(supplied,sort_keys=True):
            raise ValueError('frozen public test vector mismatch')
    record = dict(schema='repy.compute.host.qualification.v1', run_id=run_id,
                  revision=revision, worker=index, request=req,
                  request_sha256=digest(req), status='DISPATCH_RESERVED',
                  max_calls=1, production_authorized=False)
    # Exclusive creation: never replay a dispatch in this worker.
    with out.open('x') as f:
        json.dump(record, f, allow_nan=False)
    start = time.monotonic_ns()
    try:
        result = subprocess.run([sys.executable, '-m', 'inference.host', '--mode', 'local', '--store', str(store)],
                                input=json.dumps(req), text=True, capture_output=True, check=True, timeout=120)
        response = json.loads(result.stdout, object_pairs_hook=unique)
        record['response'] = response
        verify(req, response)
        record['status'] = 'PASS'
    except Exception as exc:
        record.update(status='FAIL_OR_UNKNOWN', failure=type(exc).__name__)
        raise
    finally:
        record['wall_ns'] = time.monotonic_ns() - start
        out.write_text(json.dumps(record, indent=2, allow_nan=False)+'\n')
        print(json.dumps(record, allow_nan=False), flush=True)


if __name__ == '__main__':
    if len(sys.argv) not in (4, 5):
        raise SystemExit('expected index, store and output path')
    run(int(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
