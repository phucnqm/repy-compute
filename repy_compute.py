"""Deterministic scheduling and verification for independent, weighted jobs."""
from dataclasses import dataclass
from heapq import heappop, heappush


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def positive(value, label):
    require(type(value) is int and value > 0, label)


@dataclass(frozen=True)
class Task:
    name: str
    weight: int

    def __post_init__(self):
        require(type(self.name) is str and self.name.strip(), "empty task name")
        positive(self.weight, "invalid task weight")


@dataclass(frozen=True)
class Plan:
    bins: tuple[tuple[Task, ...], ...]

    @property
    def loads(self):
        return tuple(sum(t.weight for t in group) for group in self.bins)

    def collect(self, reports):
        """Return task results only after checking exact worker and task coverage."""
        results = {}
        seen = set()
        for worker, payload in reports:
            require(type(worker) is int and 0 <= worker < len(self.bins), "unknown worker")
            require(worker not in seen, "duplicate worker")
            seen.add(worker)
            expected = {task.name for task in self.bins[worker]}
            require(type(payload) is dict and set(payload) == expected, "incorrect task set")
            require(results.keys().isdisjoint(payload), "duplicate task")
            results.update(payload)
        require(len(seen) == len(self.bins), "missing worker")
        return dict(sorted(results.items()))


def schedule(tasks, *, max_workers, runnable_slots, target_load, work_budget):
    """Choose width from demand and limits, then use longest processing time first.

    All costs are positive integer estimates in the same caller-defined unit.
    Target load is soft. The aggregate work budget is a hard admission limit.
    """
    positive(max_workers, "invalid worker cap")
    positive(target_load, "invalid load target")
    for n in (runnable_slots, work_budget):
        require(type(n) is int and n >= 0, "invalid resource limit")
    tasks = tuple(tasks)
    require(all(isinstance(t, Task) for t in tasks), "expected Task values")
    require(len({t.name for t in tasks}) == len(tasks), "duplicate name")
    if not tasks:
        return Plan(())
    total = sum(t.weight for t in tasks)
    require(total <= work_budget, "work budget exceeded")
    require(runnable_slots > 0, "no runnable slots")
    demand = (total + target_load - 1) // target_load
    width = min(demand, len(tasks), runnable_slots, max_workers)
    bins = [[] for _ in range(width)]
    queue = [(0, i) for i in range(width)]
    for t in sorted(tasks, key=lambda item: (-item.weight, item.name)):
        cost, i = heappop(queue)
        bins[i].append(t)
        heappush(queue, (cost + t.weight, i))
    return Plan(tuple(tuple(group) for group in bins))
