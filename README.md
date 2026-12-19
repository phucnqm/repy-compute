# Repy Compute

Repy Compute assigns independent tasks to workers given a work estimate, a concurrency limit and a budget. The included benchmark tests the scheduler with generated inference latency traces. It runs on Python 3.11+ with the standard library.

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

The 18 traces contain 900,000 generated samples. Weight balance alone does not establish a speedup. Worker timing excludes VM startup, queueing and verification. This synthetic replay loads no model. The budget applies to estimated work and does not enforce provider billing limits.

## CI scope

The synthetic workflow runs only this repository's tests and benchmark. It needs read access to this repository, no private dependencies or additional secrets. There is no remote task submission endpoint. The benchmark matrix is capped at three workers. Changes to that fixture width also require matching output keys in the workflow.

## Local model benchmark

The separate [inference experiment](inference/bench.py) uses the same scheduler to split six public integer sorting cases across three Linux CPU workers. Each pair has seven input integers in total. The first request starts with an unloaded model. The second follows a residency check on the same server. The reference is Python's exact sorted list.

Each VM downloads [Ollama v0.40.22](https://github.com/ollama/ollama/releases/tag/v0.40.22) and [Qwen2.5-Coder 3B Instruct Q4_K_M](https://ollama.com/library/qwen2.5-coder:3b-instruct-q4_K_M). The script checks the release and upstream manifest digests, verifies the model files, and runs inference on isolated loopback. There are no external inference providers, private repositories, user-provided prompts or required API keys.

Run the offline tests with Python 3.11 or later using `python3 -m unittest -v`. The live workflow is limited to an exact predecessor for each explicitly staged experiment. Pushes to unrelated files, pull requests and retries do not launch model calls. Each worker is limited to two requests, each with a 64-token output ceiling and a 60-second HTTP timeout.

The verifier checks worker coverage, distinct runner identities, model and revision binding, terminal status and exact integer outputs. Decode rate uses Ollama's reported evaluation count and duration. Wall time includes client overhead but excludes provisioning. Cold tasks have longer lists than warm tasks, so this small check cannot isolate the effect of caching or establish a throughput advantage. The scheduler weights are list lengths, not predictions of elapsed time.

### Interpreting backend reports

The worker requests CPU execution and disables NVIDIA, AMD and Vulkan devices for the local server. It checks the same verified model digest before accepting a pair. The test reports correctness separately from hardware classification. A nonzero Ollama VRAM reading is recorded as such and excluded from zero-VRAM medians. It does not independently prove a GPU was used. A green functional check alone cannot certify CPU-only execution. See the CPU_ONLY_CHECK line and per-sample VRAM in the job summary.

## Adaptive model routing

[Routing](inference/routing.py) compares Qwen2.5-Coder 1.5B and 3B Instruct Q4_K_M sequentially on a single standard Linux runner. The experiment uses local models and fixed public integer arrays. The runner verifies both manifests and their model layers before inference.

1. Load each model with one unscored prompt.
2. Measure two warm prompts per operation and model. The operations are sorting and deduplication followed by descending sort.
3. Exclude models with missing, incorrect or truncated responses for that operation. Prefer the lowest median wall time among the remaining models. Defer if none qualify.
4. Write choices before calling the selected models on a different array for each operation. Do not retry or substitute another model on a bad answer.

The cap is 12 requests including model loads. A deferred operation has no validation call. Holdout latency can include a model switch. The ranking targets warm requests and does not optimize switching costs. The two examples per operation are a smoke test. They cannot establish a general model ranking. A result applies only to this run, workload and runtime configuration.

The workflow saves choices and raw sample measurements as a short-lived artifact. Run the tests without a model using `python3 -m unittest -v`.

[View the first routing experiment and verified measurements](results/routing-01/README.md)
