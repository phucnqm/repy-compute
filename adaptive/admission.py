"""Offline admission model for the adaptive policy.

No execution, external I/O, credential handling, or permission creation.
An in-memory reference model, not a durable or distributed budget ledger.
"""
from dataclasses import dataclass, replace
from threading import Lock
from adaptive_policy import Capacity, Provider, Scope, Workload, select


@dataclass(frozen=True)
class Grant:
    principal: str
    scope: Scope
    expires_at: int
    max_seconds: int
    providers: frozenset[Provider]


@dataclass(frozen=True)
class Reservation:
    request_id: str
    principal: str
    provider: Provider
    reserved_seconds: int
    status: str


class Admission:
    """Synthetic trusted-host inputs only; no dispatch capability."""
    def __init__(self, grant: Grant, now: int):
        if (type(grant) is not Grant or not grant.principal
                or type(grant.scope) is not Scope or type(now) is not int or now < 0
                or type(grant.expires_at) is not int or grant.expires_at <= now
                or type(grant.max_seconds) is not int or grant.max_seconds <= 0
                or type(grant.providers) is not frozenset or not grant.providers
                or any(type(p) is not Provider for p in grant.providers)):
            raise ValueError("invalid grant")
        self._grant = grant
        self._lock = Lock()
        self._remaining = grant.max_seconds
        self._requests = {}
        self._revoked = False
        self._last_time = now

    @property
    def remaining(self):
        with self._lock:
            return self._remaining

    def revoke(self):
        with self._lock:
            self._revoked = True
            for key, value in self._requests.items():
                self._requests[key] = replace(value, status="REVOKED")

    def reserve(self, request_id, principal, work, inventory, now):
        with self._lock:
            if type(now) is not int or now < self._last_time:
                return None, "INVALID_TIME"
            self._last_time = now
            g = self._grant
            if self._revoked or now >= g.expires_at:
                return None, "GRANT_INACTIVE"
            if principal != g.principal or type(work) is not Workload or work.scope is not g.scope:
                return None, "SCOPE_DENIED"
            if type(request_id) is not str or not request_id or len(request_id) > 128:
                return None, "INVALID_REQUEST"
            if request_id in self._requests:
                return None, "DUPLICATE"
            # Validate the inventory before filtering; a caller cannot submit
            # duplicate entries to inflate available capacity.
            select(work, inventory)
            candidates = tuple(
                replace(c, remaining_seconds=min(c.remaining_seconds, self._remaining)
                        if c.remaining_seconds is not None else None)
                for c in inventory if c.provider in g.providers
            )
            decision = select(work, candidates)
            if decision.provider is None:
                return None, "BLOCKED"
            chosen = next(c for c in candidates if c.provider is decision.provider)
            # Capacity observations are not a provider-side reservation.
            # Charge the full task deadline as conservative worst case.
            worst = work.deadline_seconds
            candidates = tuple(c for c in candidates if c.remaining_seconds is not None
                               and c.remaining_seconds >= worst)
            decision = select(work, candidates)
            if decision.provider is None:
                return None, "BUDGET_BLOCKED"
            record = Reservation(request_id, principal, decision.provider, worst, "RESERVED_OFFLINE")
            self._remaining -= worst
            self._requests[request_id] = record
            return record, record.status
