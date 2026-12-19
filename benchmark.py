"""Reproducible synthetic inference latency trace benchmark. No model calls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time

from repy_compute import Task, require, schedule


def workload():
    # Every third trace is large. The baseline is deliberately skewed.
    return [Task(f"trace-{i:02}", 12 if i % 3 == 0 else 1 + i % 2) for i in range(18)]


def layout():
    return schedule(workload(), max_workers=3, runnable_slots=3,
                    target_load=32, work_budget=100)


def replay(task):
    seed = int(task.name.split("-")[1]) + 1
    samples = []
    for _ in range(task.weight * 10000):
        seed = (1664525 * seed + 1013904223) % (2**32)
        # Synthetic prompt and completion lengths, with integer microsecond costs.
        samples.append(2000 + (seed % 2048) * 20 + (1 + (seed >> 16) % 512) * 350)
    samples.sort()
    return [len(samples), samples[(95 * len(samples) - 1) // 100], sum(samples)]


def worker(index):
    plan = layout()
    require(0 <= index < len(plan.bins), "invalid index")
    start = time.perf_counter_ns()
    results = {task.name: replay(task) for task in plan.bins[index]}
    return dict(worker=index, results=results, elapsed_ns=time.perf_counter_ns()-start,
                revision=os.getenv("GITHUB_SHA", "local"), run=os.getenv("GITHUB_RUN_ID", "local"))


def summarize(reports):
    plan = layout()
    reports = list(reports)
    for report in reports:
        require(report["revision"] == os.getenv("GITHUB_SHA", "local")
                and report["run"] == os.getenv("GITHUB_RUN_ID", "local"), "unrelated report")
        require(type(report["elapsed_ns"]) is int and report["elapsed_ns"] > 0, "elapsed")
    merged = plan.collect((r["worker"], r["results"]) for r in reports)
    # Keep the sequential reference small enough to verify every result on CI.
    reference = {task.name: replay(task) for task in workload()}
    canonical = lambda v: json.dumps(v, sort_keys=True, allow_nan=False, separators=(",", ":"))
    require(canonical(merged) == canonical(reference), "sequential result mismatch")
    width = len(plan.bins)
    baseline = [sum(t.weight for t in workload()[i::width]) for i in range(width)]
    return dict(traces=len(merged), samples=sum(r[0] for r in merged.values()),
                round_robin_weights=baseline, adaptive_weights=plan.loads,
                worker_ms=[round(r["elapsed_ns"]/1e6, 2)
                           for r in sorted(reports, key=lambda r:r["worker"])],
                result_sha256=hashlib.sha256(canonical(merged).encode()).hexdigest())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["local", "plan", "worker", "join"], nargs="?", default="local")
    parser.add_argument("--index", type=int)
    args = parser.parse_args()
    indices = list(range(len(layout().bins)))
    if args.stage in ("plan", "worker"):
        if args.stage == "plan":
            key, data = "indices", indices
        else:
            require(args.index in indices, "choose a planned worker")
            key, data = f"worker{args.index}", worker(args.index)
        line = key + "=" + json.dumps(data, separators=(",", ":"))
        print(line)
        if "GITHUB_OUTPUT" in os.environ:
            with Path(os.environ["GITHUB_OUTPUT"]).open("a") as out:
                print(line, file=out)
        return
    if args.stage == "join":
        obj = json.loads(os.environ["REPORTS"])
        require(set(obj) == {f"worker{i}" for i in indices}, "matrix outputs")
        reports = [json.loads(obj[f"worker{i}"]) for i in indices]
        require([r["worker"] for r in reports] == indices, "misrouted report")
    else:
        reports = [worker(i) for i in indices]
    report = summarize(reports)
    print("VERIFIED", json.dumps(report))
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as out:
            print("### Verified synthetic replay\n", file=out)
            for k,v in report.items():
                print(f"- {k} = {v}", file=out)
            print("\nWeights estimate work. Timings exclude runner startup and job scheduling.", file=out)


if __name__ == "__main__":
    main()
