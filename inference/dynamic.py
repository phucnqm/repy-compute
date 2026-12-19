"""Same-run calibration, scheduling, execution and verification; 16-call ceiling."""
import hashlib
import json
import os
from pathlib import Path
import sys
from inference import bench, pool, routing
from repy_compute import require

MODELS = pool.MODELS
CASES = {
    's1': ('sort', [9, 3, 7, 2]),
    's2': ('sort', [6, 2, 8, 5]),
    's3': ('sort', [4, 9, 1, 7]),
    'u1': ('unique_desc', [7, 3, 7, 8, 1, 3, 6, 4]),
    'u2': ('unique_desc', [2, 9, 5, 2, 8, 4, 9, 1]),
    'u3': ('unique_desc', [6, 4, 8, 6, 2, 9, 4, 3]),
}
CAL = [('sort', [3,1,2], 'load')] + [
    (kind, data, 'calibration') for kind, cases in routing.CALIBRATION.items() for data in cases]
MAX_CALLS = 16


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),
                                     allow_nan=False).encode()).hexdigest()


def machine(ctx):
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    return hashlib.sha256((ctx[0]+boot).encode()).hexdigest()


def validate_reports(reports, ctx):
    require(type(reports) is list and len(reports)==2, 'worker count')
    require({r['model'] for r in reports}==set(MODELS), 'model coverage')
    require(all(r['context']==ctx for r in reports), 'run/revision mismatch')
    require(all(type(r['machine']) is str and len(r['machine'])==64 for r in reports), 'machine identity')
    require(len({r['machine'] for r in reports})==2, 'machine reused')
    return sorted(reports,key=lambda r:r['model'])


def check_sample(row, model, kind, data, stage, phase):
    require((row['model'],row['pin'],row['kind'],row['inputs'],row['stage']) ==
            (model,routing.PINS[model],kind,data,stage), 'sample binding')
    bench.validate(row,phase)
    require(type(row['vram_bytes']) is int and row['vram_bytes']>=0, 'vram')
    require(row['correct'] is routing.accurate(kind,data,row), 'incorrect evidence flag')


def make_plan(reports,ctx):
    reports=validate_reports(reports,ctx)
    rows=[]
    for r in reports:
        require(len(r['samples'])==len(CAL), 'calibration coverage')
        for row,(kind,data,stage) in zip(r['samples'],CAL):
            check_sample(row,r['model'],kind,data,stage,'cold' if stage=='load' else 'warm')
        rows.extend(r['samples'])
    # Task IDs/classes match pool.CASES; input data is a new, fixed holdout set.
    require({k:v[0] for k,v in CASES.items()}=={k:v[0] for k,v in pool.CASES.items()}, 'fixture classes')
    assignment=pool.plan(pool.costs(rows))
    payload=dict(context=ctx, calibration_sha256=digest(reports),
                 fixture_sha256=digest(CASES), assignment=assignment, max_calls=MAX_CALLS)
    return dict(payload=payload,sha256=digest(payload))


def validate_plan(envelope,ctx):
    p=envelope['payload']
    require(envelope['sha256']==digest(p) and p['context']==ctx, 'plan binding')
    require(p['fixture_sha256']==digest(CASES) and p['max_calls']==MAX_CALLS, 'fixture or budget')
    bins=p['assignment']['bins']
    deferred=p['assignment']['deferred']
    require(set(bins)==set(MODELS), 'plan model set')
    require(all(type(v) is list for v in bins.values()) and type(deferred) is list, 'plan shape')
    keys=[k for v in bins.values() for k in v]+deferred
    require(len(keys)==len(CASES) and set(keys)==set(CASES), 'plan coverage')
    return p


def run_worker(index,root,stage,envelope=None):
    require(index in (0,1), 'worker index')
    ctx=pool.context()
    model=MODELS[index]
    pin=routing.PINS[model]
    require(stage in ('calibrate','execute'), 'stage')
    if stage=='calibrate':
        sequence=CAL
    else:
        p=validate_plan(envelope,ctx)
        sequence=[(*CASES[k],'holdout') for k in p['assignment']['bins'][model]]
    require({m['name'] for m in bench.api('tags')['models']}=={model}, 'inventory')
    verified=bench.verify_store(root,name=model,pin=pin)
    require(not bench.api('ps')['models'], 'expected unloaded')
    samples=[]
    for i,(kind,data,label) in enumerate(sequence):
        resident=bench.api('ps')['models']
        if i:
            only,=resident
            bench.resident_identity(only,verified,model)
        else:
            require(not resident, 'expected cold')
        body=bench.request('a')
        body.update(model=model,prompt=routing.PROMPTS[kind]+
                    ' Return exactly one JSON object with key "values". Input: '+json.dumps(data))
        row=bench.measure_request(body,'warm' if i else 'cold')
        only,=bench.api('ps')['models']
        bench.resident_identity(only,verified,model)
        row.update(model=model,pin=pin,inputs=data,kind=kind,stage=label,
                   vram_bytes=only['size_vram'],correct=routing.accurate(kind,data,row))
        samples.append(row)
        print('DYNAMIC_SAMPLE',json.dumps(row),flush=True)
    result=dict(context=ctx,model=model,machine=machine(ctx),samples=samples)
    if envelope is not None:
        result['plan_sha256']=envelope['sha256']
    return result


def verify(calibration,envelope,execution,ctx):
    require(envelope==make_plan(calibration,ctx), 'plan does not match live calibration')
    p=validate_plan(envelope,ctx)
    execution=validate_reports(execution,ctx)
    results={k:'DEFERRED' for k in p['assignment']['deferred']}
    calls=2*len(CAL)
    for r in execution:
        model=r['model']
        require(r['plan_sha256']==envelope['sha256'], 'execution plan mismatch')
        keys=p['assignment']['bins'][model]
        require(len(keys)==len(r['samples']), 'execution coverage')
        for i,(key,row) in enumerate(zip(keys,r['samples'])):
            kind,data=CASES[key]
            check_sample(row,model,kind,data,'holdout','warm' if i else 'cold')
            results[key]='PASS' if row['correct'] else 'FAIL'
        calls+=len(r['samples'])
    require(calls<=MAX_CALLS and set(results)==set(CASES), 'call cap or result coverage')
    rows=[row for r in calibration+execution for row in r['samples']]
    return dict(context=ctx,plan=envelope,calibration=calibration,execution=execution,
                results=results,calls=calls,zero_vram=all(r['vram_bytes']==0 for r in rows))


def reports(name,prefix):
    raw=json.loads(os.environ[name])
    return [json.loads(raw[prefix+str(i)]) for i in range(2)]


if __name__=='__main__':
    action=sys.argv[1]
    if action in ('calibrate','execute'):
        index=int(sys.argv[2])
        envelope=json.loads(os.environ['PLAN_JSON']) if action=='execute' else None
        bench.emit(('c' if action=='calibrate' else 'e')+str(index),
                   run_worker(index,Path(sys.argv[3]),action,envelope))
    elif action=='plan':
        env=make_plan(reports('CALIBRATION','c'),pool.context())
        bench.emit('plan',env)
        print('DYNAMIC_PLAN',json.dumps(env),flush=True)
    elif action=='join':
        report=verify(reports('CALIBRATION','c'),json.loads(os.environ['PLAN_JSON']),
                      reports('EXECUTION','e'),pool.context())
        Path('dynamic-evidence.json').write_text(json.dumps(report,indent=2))
        print('DYNAMIC_RESULT',json.dumps({k:report[k] for k in ('calls','results','zero_vram')}))
        require(set(report['results'].values())=={'PASS'},'holdout incomplete')
    else:
        raise SystemExit('unknown action')
