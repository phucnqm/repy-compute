"""Trusted local single-call entrypoint; fixture mode never invokes a model."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROUTES = {
    'sort': ('qwen2.5-coder:1.5b-instruct-q4_K_M', 'd7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668'),
    'unique_desc': ('qwen2.5-coder:3b-instruct-q4_K_M', 'f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225'),
}


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def check(ok):
    if not ok:
        raise ValueError('invalid Compute host request or result')


def unique(pairs):
    result={}
    for k,v in pairs:
        check(k not in result)
        result[k]=v
    return result


def run(request, *, mode, store=None):
    check(type(request) is dict and set(request)=={'schema','kind','values','nonce','model','pin','max_output_tokens'})
    check(request['schema']=='repy.compute.request.v1' and type(request['max_output_tokens']) is int and request['max_output_tokens']==64)
    kind,values=request['kind'],request['values']
    check(type(kind) is str and kind in ROUTES)
    check(type(values) is list and 1<=len(values)<=16 and all(type(v) is int and -999<=v<=999 for v in values))
    nonce=request['nonce']
    check(type(nonce) is str and len(nonce)==32 and all(c in '0123456789abcdef' for c in nonce))
    model,pin=ROUTES[kind]
    check((request['model'],request['pin'])==(model,pin))
    if mode=='fixture':
        answer=sorted(values) if kind=='sort' else sorted(set(values),reverse=True)
        tokens=0
        source='SYNTHETIC_FIXTURE'
    elif mode=='local':
        check(store is not None)
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from inference import bench, routing
        verified=bench.verify_store(store,name=model,pin=pin,multiple=True)
        check(not bench.api('ps')['models'])
        body=bench.request('a')
        body.update(model=model,prompt=routing.PROMPTS[kind]+' Return exactly one JSON object with key "values". Input: '+json.dumps(values))
        row=bench.measure_request(body,'cold')
        resident,=bench.api('ps')['models']
        check(resident.get('name')==model and resident.get('digest','').removeprefix('sha256:') in verified)
        check(row['stop']=='stop' and type(row['answer']) is dict and set(row['answer'])=={'values'})
        answer=row['answer']['values']
        tokens=row['eval_count']
        source='LOCAL_MODEL_REPORTED'
    else:
        raise ValueError('invalid mode')
    check(type(answer) is list and len(answer)<=16 and all(type(v) is int for v in answer))
    return dict(schema='repy.compute.response.v1',request_sha256=digest(request),model=model,pin=pin,
                values=answer,output_tokens=tokens,source=source)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('fixture','local'),required=True)
    p.add_argument('--store',type=Path)
    a=p.parse_args()
    raw=sys.stdin.buffer.read(4097)
    check(0<len(raw)<=4096)
    request=json.loads(raw.decode('utf-8'),object_pairs_hook=unique)
    print(json.dumps(run(request,mode=a.mode,store=a.store),allow_nan=False))


if __name__=='__main__':
    main()
