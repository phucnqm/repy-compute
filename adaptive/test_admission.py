import unittest
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from adaptive_policy import Capacity, Provider, Scope, Workload
from admission import Admission, Grant


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.grant = Grant("owner", Scope.PRIVATE_DEVELOPMENT, 1000, 120,
                           frozenset({Provider.PRIVATE_ACTIONS, Provider.LOCAL}))
        self.a = Admission(self.grant, 10)
        self.w = Workload(Scope.PRIVATE_DEVELOPMENT, 4, 8192, 0, 60)
        self.c = Capacity(Provider.PRIVATE_ACTIONS, True, True, True, True,
                          0, 4, 16384, 0, 1000, 30)

    def reserve(self, key="one", principal="owner", work=None, inventory=None, now=11):
        return self.a.reserve(key, principal, work or self.w,
                              (self.c,) if inventory is None else inventory, now)

    def test_worst_case_charge(self):
        r, s = self.reserve()
        self.assertEqual(s, "RESERVED_OFFLINE")
        self.assertEqual(r.reserved_seconds, 60)
        self.assertEqual(self.a.remaining, 60)

    def test_duplicate_no_charge(self):
        self.reserve()
        self.assertEqual(self.reserve()[1], "DUPLICATE")
        self.assertEqual(self.a.remaining, 60)

    def test_revocation(self):
        self.a.revoke()
        self.assertEqual(self.reserve()[1], "GRANT_INACTIVE")

    def test_expiry_and_clock_rollback(self):
        self.assertEqual(self.reserve(now=1000)[1], "GRANT_INACTIVE")
        self.assertEqual(self.reserve(now=11)[1], "INVALID_TIME")

    def test_principal_and_scope(self):
        self.assertEqual(self.reserve(principal="other")[1], "SCOPE_DENIED")
        self.assertEqual(self.reserve(work=replace(self.w, scope=Scope.PUBLIC_PROJECT_CI))[1], "SCOPE_DENIED")

    def test_no_public_fallback(self):
        self.assertEqual(self.reserve(inventory=(replace(self.c, provider=Provider.PUBLIC_ACTIONS),))[1], "BLOCKED")

    def test_worst_case_fallback(self):
        a = replace(self.c, remaining_seconds=40)
        local = replace(self.c, provider=Provider.LOCAL, estimated_seconds=50)
        r, _ = self.reserve(inventory=(a, local))
        self.assertEqual(r.provider, Provider.LOCAL)

    def test_concurrent_no_overspend(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda i: self.reserve(key=str(i)), range(8)))
        self.assertEqual(sum(r is not None for r, _ in results), 2)
        self.assertEqual(self.a.remaining, 0)

    def test_expired_telemetry(self):
        self.assertEqual(self.reserve(inventory=(replace(self.c, age_seconds=61),))[1], "BLOCKED")

    def test_no_provider_grant(self):
        a = Admission(replace(self.grant, providers=frozenset({Provider.LOCAL})), 10)
        self.assertEqual(a.reserve("x", "owner", self.w, (self.c,), 11)[1], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
