# Repy Compute

Repy Compute assigns independent tasks to workers given a work estimate, a concurrency limit and a budget. The included benchmark tests the scheduler with generated inference latency traces. It runs on Python 3.10+ with the standard library.

## Quick start

```sh
python3 -m unittest -v
python3 benchmark.py
```

Local mode processes the partitions sequentially. The GitHub Actions workflow runs the same partitions as a three-job matrix and compares every output with a sequential reference.

## Plan a batch

```python
from repy_compute import Task, schedule

tasks = [Task("north", 9), Task("west", 4), Task("east", 5)]
plan = schedule(tasks, max_workers=3, runnable_slots=2,
                target_load=9, work_budget=18)
print(plan.loads)  # (9, 9)
print(plan.collect([(1, {"east": 21, "west": 7}), (0, {"north": 11})]))
```

The caller supplies available slots and weights in one consistent unit. A batch over budget is rejected before assignment. The worker count is the smallest of the configured cap, available slots, task count and total weight divided by target load rounded up. Empty inputs require no workers.

The scheduler assigns the heaviest remaining task to the lightest worker, breaking ties by task name and worker index. Planning costs O(n log n) time for n tasks. The target load is a preference. An indivisible task can exceed it. This heuristic does not guarantee an optimal schedule.

## What the benchmark measures

Each trace has a deterministic distribution of synthetic prompt and output lengths. Each worker computes a count, nearest-rank p95 and sum of modeled latency in microseconds. The verifier checks the run, revision, partition coverage and complete results before reporting a reproducible SHA-256 digest.

The fixture places heavy traces every third position to expose a weakness of round-robin assignment.

| Method | Worker 0 | Worker 1 | Worker 2 |
| --- | ---: | ---: | ---: |
| Round robin, estimated work | 72 | 9 | 9 |
| Weighted assignment, estimated work | 30 | 30 | 30 |

The 18 traces contain 900,000 generated samples. Weight balance alone does not establish a speedup. Worker timing excludes VM startup, queueing and verification. No model is loaded. The budget applies to estimated work and does not enforce provider billing limits.

## CI scope

The workflow runs only this repository's tests and benchmark. It needs read access to this repository, no private dependencies or additional secrets. There is no remote task submission endpoint. The benchmark matrix is capped at three workers. Changes to that fixture width also require matching output keys in the workflow.
