"""Select a verified local model per operation, then evaluate unseen examples once."""
import json
import sys
from pathlib import Path
from statistics import median

from inference import bench
from repy_compute import require

SMALL = 'qwen2.5-coder:1.5b-instruct-q4_K_M'
PINS = {SMALL: 'd7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668',
        bench.MODEL: bench.MANIFEST}
CALIBRATION = {
    'sort': [[6, 1, 4, 8], [7, 5, 9, 2]],
    'unique_desc': [[4, 7, 1, 4, 6, 7, 3, 9], [5, 2, 8, 1, 8, 5, 6, 3]],
}
HOLDOUT = {'sort': [9, 1, 5, 3], 'unique_desc': [6, 2, 4, 1, 4, 9, 6, 8]}
PROMPTS = {
    'sort': 'Sort these integers from smallest to largest.',
    'unique_desc': 'Remove duplicates, then sort the remaining integers from largest to smallest.',
}
MAX_CALLS = 12


def expected(kind, data):
    require(kind in PROMPTS, 'unsupported operation')
    return sorted(data) if kind == 'sort' else sorted(set(data), reverse=True)


def accurate(kind, data, row):
    obj = row['answer']
    return (row['stop'] == 'stop' and type(obj) is dict and set(obj) == {'values'}
            and type(obj['values']) is list and all(type(x) is int for x in obj['values'])
            and obj['values'] == expected(kind, data))


def choose(kind, samples):
    """Only frozen warm calibration cases may participate in selection."""
    require(kind in CALIBRATION, 'unknown class')
    scores = {}
    for model, pin in PINS.items():
        pair = samples.get(model, {}).get(kind, [])
        if len(pair) != len(CALIBRATION[kind]):
            continue
        times = []
        for case, row in zip(CALIBRATION[kind], pair):
            if (row.get('model') != model or row.get('pin') != pin
                    or row.get('inputs') != case or row.get('kind') != kind
                    or row.get('stage') != 'calibration' or row.get('phase') != 'warm'):
                break
            bench.validate(row, 'warm')
            if not accurate(kind, case, row):
                break
            times.append(row['wall_ns'])
        else:
            scores[model] = median(times)
    winner = min(scores, key=lambda m: (scores[m],m)) if scores else None
    return dict(model=winner, status='SELECTED' if winner else 'DEFERRED',
                eligible_median_ms={m:round(t/1e6,3) for m,t in scores.items()})


class Trial:
    def __init__(self, root):
        require({m['name'] for m in bench.api('tags')['models']} == set(PINS), 'inventory')
        self.ids = {m:bench.verify_store(root,name=m,pin=pin,manifest_file=('manifest.json' if m == bench.MODEL else pin+'.json'),
                                        multiple=True) for m,pin in PINS.items()}
        self.samples = []
        self.calls = 0

    def run_case(self, model, kind, data, stage):
        require(self.calls < MAX_CALLS and model in PINS, 'call cap or model')
        loaded = bench.api('ps')['models']
        require(len(loaded) <= 1, 'unexpected model count')
        warm = bool(loaded and loaded[0]['name'] == model)
        if warm:
            bench.resident_identity(loaded[0], self.ids[model], model)
        if stage == 'calibration':
            require(warm, 'calibration requires residency')
        body = bench.request('a')
        body.update(model=model, prompt=PROMPTS[kind] +
                    ' Return exactly one JSON object with key "values". Input: '+json.dumps(data))
        self.calls += 1
        row = bench.measure_request(body, 'warm' if warm else 'cold')
        resident, = bench.api('ps')['models']
        bench.resident_identity(resident,self.ids[model],model)
        row.update(model=model, pin=PINS[model], inputs=data, kind=kind, stage=stage,
                   vram_bytes=resident['size_vram'], correct=accurate(kind,data,row))
        self.samples.append(row)
        print('MEASURED',json.dumps(row),flush=True)
        return row


def run(trial, out):
    samples = {}
    for model in PINS:
        trial.run_case(model,'sort',[3,1,2],'load')
        samples[model] = {kind:[trial.run_case(model,kind,case,'calibration') for case in cases]
                          for kind,cases in CALIBRATION.items()}
    choices = {kind:choose(kind,samples) for kind in CALIBRATION}
    # Persist the decision before the first validation prompt is submitted.
    (out/'choices.json').write_text(json.dumps(choices,indent=2))
    print('ROUTES',json.dumps(choices),flush=True)
    validation = {}
    for kind,choice in choices.items():
        if choice['model']:
            row = trial.run_case(choice['model'],kind,HOLDOUT[kind],'holdout')
            validation[kind] = 'PASS' if row['correct'] else 'FAIL'
        else:
            validation[kind] = 'NOT_RUN'
    report = dict(choices=choices, validation=validation, calls=trial.calls, samples=trial.samples)
    (out/'measurements.json').write_text(json.dumps(report,indent=2))
    print('VALIDATION',json.dumps(validation),trial.calls,flush=True)
    require('FAIL' not in validation.values() and 'PASS' in validation.values(), 'validation failed')
    return report


if __name__ == '__main__':
    root = Path(sys.argv[1])
    run(Trial(root), root)
