"""Bounded two-model pool pilot using frozen routing calibration."""
import json
import os
import hashlib
import sys
from pathlib import Path
from inference import bench, routing
from repy_compute import require

MODELS = tuple(routing.PINS)
CASES = {
    's1': ('sort', [8, 3, 1, 6]),
    's2': ('sort', [7, 2, 4, 1]),
    's3': ('sort', [5, 9, 2, 6]),
    'u1': ('unique_desc', [3, 8, 3, 5, 2, 8, 7, 1]),
    'u2': ('unique_desc', [9, 4, 2, 4, 7, 9, 1, 6]),
    'u3': ('unique_desc', [8, 2, 5, 8, 3, 2, 9, 4]),
}
FROZEN = Path(__file__).resolve().parents[1] / 'results/routing-01/measurements.json'


def costs(rows):
    grouped = {m: {k: [r for r in rows if r.get('model') == m
                        and r.get('kind') == k and r.get('stage') == 'calibration']
                   for k in routing.CALIBRATION} for m in MODELS}
    return {k: routing.choose(k, grouped)['eligible_median_ms']
            for k in routing.CALIBRATION}


def plan(table):
    loads = {m: 0.0 for m in MODELS}
    bins = {m: [] for m in MODELS}
    deferred = []
    for key in sorted(CASES, key=lambda k: (len(table[CASES[k][0]]), k)):
        eligible = table[CASES[key][0]]
        if not eligible:
            deferred.append(key)
            continue
        require(set(eligible) <= set(MODELS), 'unknown worker')
        require(all(type(t) in (int,float) and 0 < t <= 60000
                    for t in eligible.values()), 'invalid latency')
        m = min(eligible, key=lambda x: (loads[x] + eligible[x], x))
        bins[m].append(key)
        loads[m] += eligible[m]
    return dict(bins=bins, deferred=deferred, predicted_ms=loads)


def frozen_plan():
    rows = json.loads(FROZEN.read_text())['samples']
    return plan(costs(rows))


def context():
    return [os.environ['GITHUB_RUN_ID'], os.environ['GITHUB_SHA']]


def worker(index, root):
    model = MODELS[index]
    pin = routing.PINS[model]
    require({m['name'] for m in bench.api('tags')['models']} == {model}, 'inventory')
    identity = bench.verify_store(root, name=model, pin=pin)
    require(not bench.api('ps')['models'], 'expected unloaded')
    tasks = frozen_plan()['bins'][model]
    samples = []
    holdouts = {}

    def call(kind, data, stage):
        require(len(samples) < 5 + len(tasks), 'call cap')
        resident = bench.api('ps')['models']
        warm = bool(resident)
        if warm:
            only, = resident
            bench.resident_identity(only, identity, model)
        require(warm == (stage != 'load'), 'residency')
        body = bench.request('a')
        body.update(model=model, prompt=routing.PROMPTS[kind] +
                    ' Return exactly one JSON object with key "values". Input: ' + json.dumps(data))
        row = bench.measure_request(body, 'warm' if warm else 'cold')
        only, = bench.api('ps')['models']
        bench.resident_identity(only, identity, model)
        row.update(model=model, pin=pin, inputs=data, kind=kind, stage=stage,
                   vram_bytes=only['size_vram'], correct=routing.accurate(kind,data,row))
        samples.append(row)
        print('POOL_SAMPLE', json.dumps(row), flush=True)
        return row

    call('sort', [3,1,2], 'load')
    for kind, cases in routing.CALIBRATION.items():
        for data in cases:
            call(kind, data, 'calibration')
    table = costs(samples)
    for key in tasks:
        kind, data = CASES[key]
        if model not in table[kind]:
            holdouts[key] = None
        else:
            holdouts[key] = call(kind, data, 'holdout')
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    machine = hashlib.sha256((context()[0] + boot).encode()).hexdigest()
    return dict(context=context(), model=model, machine=machine,
                samples=samples, holdouts=holdouts)


def verify(reports, ctx):
    expected = frozen_plan()
    require(len(reports) == 2 and {r['model'] for r in reports} == set(MODELS), 'worker coverage')
    require(all(r['context'] == ctx for r in reports), 'context')
    require(len({r['machine'] for r in reports}) == 2, 'machine reuse')
    rows = []
    results = {}
    for report in reports:
        model = report['model']
        samples = report['samples']
        keys = expected['bins'][model]
        require(set(report['holdouts']) == set(keys), 'task coverage')
        require(5 <= len(samples) <= 5 + len(keys), 'call cap')
        sequence = [('sort',[3,1,2],'load')] + [
            (kind,data,'calibration') for kind,cases in routing.CALIBRATION.items() for data in cases]
        for row,(kind,data,stage) in zip(samples[:5],sequence):
            check_row(row,model,kind,data,stage)
        eligible = costs(samples[:5])
        actual = []
        for key in keys:
            kind,data = CASES[key]
            row = report['holdouts'][key]
            if model not in eligible[kind]:
                require(row is None, 'ineligible dispatch')
                results[key] = 'DEFERRED'
            else:
                require(row is not None, 'missing eligible task')
                check_row(row,model,kind,data,'holdout')
                actual.append(row)
                results[key] = 'PASS' if routing.accurate(kind,data,row) else 'FAIL'
        require(samples[5:] == actual, 'sample accounting')
        rows.extend(samples)
    require(len(rows) <= 16, 'global call cap')
    live = plan(costs(rows))
    return dict(frozen_plan=expected, recalibrated_plan=live, results=results,
                calls=len(rows), cpu_only=all(r['vram_bytes']==0 for r in rows),
                samples=rows)


def check_row(row, model, kind, data, stage):
    require((row['model'],row['pin'],row['kind'],row['inputs'],row['stage']) ==
            (model,routing.PINS[model],kind,data,stage), 'sample provenance')
    bench.validate(row,'cold' if stage=='load' else 'warm')
    require(type(row['vram_bytes']) is int and row['vram_bytes'] >= 0, 'vram')
    require(row['correct'] is routing.accurate(kind,data,row), 'correctness mismatch')


if __name__ == '__main__':
    if sys.argv[1] == 'worker':
        index = int(sys.argv[2])
        require(index in (0,1), 'worker index')
        bench.emit('w'+str(index),worker(index,Path(sys.argv[3])))
    elif sys.argv[1] == 'join':
        payload = json.loads(os.environ['REPORTS'])
        report = verify([json.loads(payload['w0']),json.loads(payload['w1'])],context())
        Path('pool-evidence.json').write_text(json.dumps(report,indent=2))
        print('POOL_RESULT',json.dumps({k:v for k,v in report.items() if k!='samples'}))
        require(not report['frozen_plan']['deferred'] and len(report['results']) == 6
                and set(report['results'].values()) == {'PASS'}, 'pool holdout incomplete')
    else:
        raise SystemExit('worker or join')
