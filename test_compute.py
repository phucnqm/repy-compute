import itertools
import random
import unittest

import benchmark
from repy_compute import Task, schedule


def plan(tasks, **overrides):
    defaults = dict(max_workers=20, runnable_slots=20, target_load=5, work_budget=10000)
    return schedule(tasks, **{**defaults, **overrides})


class SchedulerTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(plan([], runnable_slots=0, work_budget=0).collect([]), {})

    def test_exact_budget(self):
        self.assertEqual(plan([Task("a", 7)], work_budget=7).loads, (7,))
        with self.assertRaises(ValueError):
            plan([Task("a", 7)], work_budget=6)

    def test_bad_inputs(self):
        for value in [0, -1, True, 1.5, None]:
            with self.assertRaises(ValueError):
                Task("x", value)
        for key in ("max_workers", "target_load", "runnable_slots", "work_budget"):
            with self.assertRaises(ValueError):
                plan([Task("x", 1)], **{key:False})
        with self.assertRaises(ValueError):
            plan([Task("x",1), Task("x",2)])
        with self.assertRaises(ValueError):
            plan([Task("x",1)], runnable_slots=0)

    def test_width_and_conservation(self):
        rng = random.Random(7)
        for n in range(1,81):
            tasks = [Task(str(i),rng.randint(1,20)) for i in range(n)]
            slots = rng.randrange(1,31)
            p = plan(tasks, runnable_slots=slots)
            self.assertEqual(len(p.bins), min(n,20,slots,(sum(t.weight for t in tasks)+4)//5))
            self.assertCountEqual(itertools.chain.from_iterable(p.bins), tasks)
            self.assertTrue(all(p.bins))
            self.assertEqual(p, plan(reversed(tasks), runnable_slots=slots))

    def test_small_load(self):
        self.assertEqual(plan([Task("a",1),Task("b",2)]).loads, (3,))

    def test_coverage(self):
        p = plan([Task("a",5),Task("b",5)])
        self.assertEqual(p.collect([(1,{"b":2}),(0,{"a":1})]), {"a":1,"b":2})
        for reports in [[], [(0,{"a":1})], [(0,{"b":2})], [(2,{})],
                        [(0,{"a":1}), (0,{"a":1})], [(0,{"a":1,"b":2})]]:
            with self.assertRaises(ValueError):
                p.collect(reports)

    def test_benchmark(self):
        rows = [benchmark.worker(i) for i in range(3)]
        result = benchmark.summarize(reversed(rows))
        self.assertEqual(result["adaptive_weights"], (30,30,30))
        self.assertEqual(result["samples"],900000)
        self.assertEqual(result["result_sha256"],"dc6d154da94199f4655626272fcc3d433cef519b94726f4c8aae5594a4096352")
        rows[0]["revision"] += "-different"
        with self.assertRaises(ValueError):
            benchmark.summarize(rows)
        rows[0]["revision"] = rows[0]["revision"][:-10]
        next(iter(rows[0]["results"].values()))[1] += 1
        with self.assertRaisesRegex(ValueError, "sequential result mismatch"):
            benchmark.summarize(rows)
