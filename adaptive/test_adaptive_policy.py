import unittest
from dataclasses import replace
from adaptive_policy import Capacity, Provider, Scope, Workload, select


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.work = Workload(Scope.PRIVATE_DEVELOPMENT, 4, 8192, 0, 180)
        self.actions = Capacity(Provider.PRIVATE_ACTIONS, True, True, True, True,
                                10, 4, 16384, 0, 300, 90)
        self.local = replace(self.actions, provider=Provider.LOCAL, estimated_seconds=60)
        self.public = replace(self.actions, provider=Provider.PUBLIC_ACTIONS)

    def test_actions_first(self):
        self.assertEqual(select(self.work, (self.local, self.actions)).provider, Provider.PRIVATE_ACTIONS)

    def test_quota_exhausted(self):
        self.assertEqual(select(self.work, (replace(self.actions, remaining_seconds=0), self.local)).provider, Provider.LOCAL)

    def test_unknown_quota(self):
        self.assertEqual(select(self.work, (replace(self.actions, remaining_seconds=None), self.local)).provider, Provider.LOCAL)

    def test_public_never_private(self):
        result = select(self.work, (self.public,))
        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual(result.reasons, ((Provider.PUBLIC_ACTIONS, "SCOPE_DENIED"),))

    def test_public_project_ci(self):
        self.assertEqual(select(replace(self.work, scope=Scope.PUBLIC_PROJECT_CI), (self.public,)).provider, Provider.PUBLIC_ACTIONS)

    def test_gpu_adaptive(self):
        self.assertEqual(select(replace(self.work, min_gpu_mib=4096), (self.actions, replace(self.local, gpu_mib=8192))).provider, Provider.LOCAL)

    def test_faster_local(self):
        self.assertEqual(select(self.work, (self.actions, replace(self.local, estimated_seconds=40))).provider, Provider.LOCAL)

    def test_local_only(self):
        self.assertEqual(select(replace(self.work, scope=Scope.LOCAL_ONLY), (self.actions, self.local)).provider, Provider.LOCAL)

    def test_fail_closed(self):
        for change in (dict(authorized=False), dict(available=False), dict(age_seconds=61),
                       dict(isolation_verified=False), dict(zero_cost_verified=False),
                       dict(remaining_seconds=89), dict(estimated_seconds=181), dict(ram_mib=4096)):
            with self.subTest(change=change):
                self.assertEqual(select(self.work, (replace(self.actions, **change),)).status, "BLOCKED")

    def test_empty_and_invalid(self):
        self.assertEqual(select(self.work, ()).status, "BLOCKED")
        for candidates in ((self.actions, self.actions), (replace(self.actions, remaining_seconds=-1),),
                           (replace(self.actions, authorized="true"),)):
            with self.assertRaises(ValueError):
                select(self.work, candidates)

    def test_selection_not_authority(self):
        d = select(self.work, (self.actions,))
        self.assertEqual(d.status, "RECOMMENDED")
        self.assertFalse(hasattr(d, "grant"))


if __name__ == "__main__":
    unittest.main()
