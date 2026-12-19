"""A fixed CPU workload for testing a weighted scheduler with real model calls."""
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

from repy_compute import Task, require, schedule

MODEL = 'qwen2.5-coder:3b-instruct-q4_K_M'
MANIFEST = 'f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225'
LIMIT = 64
CASES = {
    'a': [6, 3, 8, 1, 4, 2],
    'b': [9, 4, 7, 2, 3],
    'c': [8, 2, 9, 5],
    'd': [4, 1, 6],
    'e': [5, 8],
    'f': [7],
}


def layout():
    return schedule([Task(k, len(v)) for k, v in CASES.items()],
                    max_workers=3, runnable_slots=3, target_load=7, work_budget=21)


def request(key):
    return dict(model=MODEL, stream=False, keep_alive='3m',
                prompt='Return the following integers sorted in ascending order. '
                       'Keep every integer exactly once. Return only the JSON object '
                       'with key "values". Input: ' + json.dumps(CASES[key]),
                format=dict(type='object', properties={'values': dict(type='array',
                            items=dict(type='integer'))}, required=['values'], additionalProperties=False),
                options=dict(num_gpu=0, num_ctx=2048, num_predict=LIMIT, temperature=0, seed=17))


def api(route, body=None):
    require(route in ('generate', 'ps', 'tags'), 'unknown local route')
    args = ['curl', '-q', '--noproxy', '*', '-fsS', '--max-time', '60',
            'http://127.0.0.1:11434/api/' + route]
    if body is not None:
        args += ['-H', 'Content-Type: application/json', '--data-binary', '@-']
    result = subprocess.run(args, input=json.dumps(body).encode() if body else None,
                            capture_output=True, check=True, timeout=61)
    return json.loads(result.stdout)


def verify_store(root, *, name=MODEL, pin=MANIFEST, manifest_file='manifest.json', multiple=False):
    # Compare every model layer and config against a pinned upstream manifest.
    raw = (root / manifest_file).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == pin, 'upstream manifest drift')
    upstream = json.loads(raw)
    path = root / 'models/manifests/registry.ollama.ai/library' / name.replace(':','/')
    local = path.read_bytes()
    doc = json.loads(local)
    require(doc['config'] == upstream['config'], 'model config drift')
    layers = doc['layers']
    count = len(upstream['layers'])
    require(layers[:count] == upstream['layers'] and len(layers) in (count, count+1),
            'model layer drift')
    if len(layers) > count:
        require(layers[-1]['digest'] == 'sha256:' + pin, 'unexpected extra layer')
    for item in [doc['config'], *layers]:
        filename = root / 'models/blobs' / item['digest'].replace(':','-')
        require(filename.stat().st_size == item['size'], 'blob size mismatch')
        with filename.open('rb') as f:
            actual = hashlib.file_digest(f, 'sha256').hexdigest()
        require('sha256:' + actual == item['digest'], 'blob content mismatch')
    digest = hashlib.sha256(local).hexdigest()
    models = api('tags')['models']
    if multiple:
        models = [item for item in models if item['name'] == name]
    model, = models
    require(model['name'] == name and model['digest'] in (digest, pin)
            and not model.get('remote_host') and not model.get('remote_model'), 'model identity')
    return {digest, pin}


def resident_identity(resident, verified, expected=MODEL):
    name = resident.get('name')
    sha = resident.get('digest', '').removeprefix('sha256:')
    vram = resident.get('size_vram')
    print('RESIDENCY', json.dumps(dict(name=name, digest=sha, vram=vram)), flush=True)
    require(name == expected, 'different model name')
    require(sha in verified, 'unverified model manifest')
    require(type(vram) is int and vram >= 0, 'missing residency measurement')
    return sha


def check_answer(key, answer):
    return (isinstance(answer, dict) and set(answer) == {'values'}
            and isinstance(answer['values'], list)
            and all(type(x) is int for x in answer['values'])
            and answer['values'] == sorted(CASES[key]))


def measure(key, phase):
    return measure_request(request(key), phase)


def measure_request(body, phase):
    start_ms = time.time_ns() // 1000000
    begin = time.perf_counter_ns()
    response = api('generate', body)
    elapsed = time.perf_counter_ns() - begin
    require(response['model'] == body['model'] and response['done'] is True, 'missing terminal record')
    try:
        value = json.loads(response['response'])
    except (ValueError, TypeError):
        value = None
    row = dict(phase=phase, start_ms=start_ms, wall_ns=elapsed,
               stop=response.get('done_reason'), answer=value)
    for field in ('load_duration','prompt_eval_count','prompt_eval_duration','eval_count','eval_duration'):
        row[field] = response[field]
    validate(row, phase)
    return row


def validate(row, phase):
    require(row['phase'] == phase and row['stop'] in ('stop','length'), 'phase or stop')
    for field in ('start_ms','wall_ns','load_duration','prompt_eval_count',
                  'prompt_eval_duration','eval_count','eval_duration'):
        require(type(row[field]) is int and row[field] >= 0, 'invalid metric')
    require(0 < row['eval_count'] <= LIMIT and row['eval_duration'] > 0
            and 0 < row['wall_ns'] <= 60_000_000_000, 'measurement bounds')


def context():
    return [os.environ['GITHUB_RUN_ID'], os.environ['GITHUB_SHA'], MANIFEST]


def worker(index, root):
    plan = layout()
    require(index in range(len(plan.bins)), 'worker index')
    tasks = plan.bins[index]
    require(len(tasks) == 2, 'expected one pair')
    identity = verify_store(root)
    require(api('ps')['models'] == [], 'expected unloaded model')
    rows = {}
    first = None
    for task, phase in zip(tasks, ('cold','warm')):
        rows[task.name] = measure(task.name, phase)
        print('SAMPLE', task.name, json.dumps(rows[task.name]), flush=True)
        resident, = api('ps')['models']
        current = resident_identity(resident, identity)
        rows[task.name]['vram_bytes'] = resident['size_vram']
        if first is None:
            first = current
        require(first == current, 'resident digest changed between calls')
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    machine = hashlib.sha256((context()[0] + boot).encode()).hexdigest()[:20]
    return dict(index=index, context=context(), machine=machine, rows=rows)


def summarize(reports, expected):
    plan = layout()
    require(all(r['context'] == expected for r in reports), 'run or model mismatch')
    merged = plan.collect((r['index'],r['rows']) for r in reports)
    require(len({r['machine'] for r in reports}) == len(plan.bins), 'machine reused')
    result = []
    for index, tasks in enumerate(plan.bins):
        for task, phase in zip(tasks, ('cold','warm')):
            r = merged[task.name]
            validate(r, phase)
            require(type(r['vram_bytes']) is int and r['vram_bytes'] >= 0, 'missing residency')
            correct = r['stop']=='stop' and check_answer(task.name, r['answer'])
            result.append(dict(worker=index, task=task.name, phase=phase, correct=correct,
                          wall_ms=round(r['wall_ns']/1e6,2), load_ms=round(r['load_duration']/1e6,2),
                          output_tokens=r['eval_count'], vram_bytes=r['vram_bytes'], decode_tps=round(r['eval_count']*1e9/r['eval_duration'],2)))
    return result


def emit(key, payload):
    with open(os.environ['GITHUB_OUTPUT'],'a') as out:
        print(key + '=' + json.dumps(payload, separators=(',',':'), allow_nan=False), file=out)


if __name__ == '__main__':
    action = sys.argv[1]
    if action == 'plan':
        emit('indices', list(range(len(layout().bins))))
    elif action == 'worker':
        i = int(sys.argv[2])
        emit(f'w{i}', worker(i, Path(sys.argv[3])))
    elif action == 'join':
        raw = json.loads(os.environ['REPORTS'])
        require(set(raw) == {'w0','w1','w2'}, 'worker output set')
        reports = [json.loads(raw[f'w{i}']) for i in range(3)]
        require([r['index'] for r in reports] == [0,1,2], 'misrouted result')
        rows = summarize(reports,context())
        print('BENCH_RESULT',json.dumps(rows))
        correct = sum(r['correct'] for r in rows)
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:
            print(f'### Exact answers {correct}/6\n',file=out)
            print('| VM | Task | Phase | Correct | Wall ms | Load ms | Output tokens | VRAM bytes | Decode tokens/s |',file=out)
            print('|---|---|---|---|---|---|---|---|---|',file=out)
            for r in rows:
                print('| ' + ' | '.join(map(str,r.values())) + ' |',file=out)
            for group in ('zero VRAM','nonzero VRAM'):
                for phase in ('cold','warm'):
                    times = [r['wall_ms'] for r in rows if r['phase']==phase
                             and (r['vram_bytes']==0)==(group=='zero VRAM')]
                    if times:
                        print(f'\n{group}, {phase}, n={len(times)}, median {statistics.median(times)} ms',file=out)
        print('CPU_ONLY_CHECK', 'PASS' if all(r['vram_bytes']==0 for r in rows) else 'NOT_ESTABLISHED')
        require(correct == len(rows), 'incorrect or truncated model output')
    else:
        raise SystemExit('expected plan, worker or join')
