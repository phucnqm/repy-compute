"""Pure provider selection. No dispatch, network, credentials, or authority."""
from dataclasses import dataclass
from enum import Enum


class Scope(str, Enum):
    PUBLIC_PROJECT_CI = "PUBLIC_PROJECT_CI"
    PRIVATE_DEVELOPMENT = "PRIVATE_DEVELOPMENT"
    LOCAL_ONLY = "LOCAL_ONLY"


class Provider(str, Enum):
    PUBLIC_ACTIONS = "PUBLIC_ACTIONS"
    PRIVATE_ACTIONS = "PRIVATE_ACTIONS"
    LOCAL = "LOCAL"


@dataclass(frozen=True)
class Workload:
    scope: Scope
    min_cpus: int
    min_ram_mib: int
    min_gpu_mib: int
    deadline_seconds: int


@dataclass(frozen=True)
class Capacity:
    provider: Provider
    available: bool
    authorized: bool
    isolation_verified: bool
    zero_cost_verified: bool
    age_seconds: int
    cpus: int
    ram_mib: int
    gpu_mib: int
    remaining_seconds: int | None
    estimated_seconds: int


@dataclass(frozen=True)
class Decision:
    provider: Provider | None
    status: str
    reasons: tuple[tuple[Provider, str], ...]


def _nat(value):
    return type(value) is int and value >= 0


def select(work: Workload, capacity: tuple[Capacity, ...]) -> Decision:
    """Advisory only: trusted host must recheck admission and reserve resources."""
    if (type(work) is not Workload or type(work.scope) is not Scope
            or not all(_nat(x) for x in (work.min_cpus, work.min_ram_mib,
                                          work.min_gpu_mib, work.deadline_seconds))
            or min(work.min_cpus, work.min_ram_mib, work.deadline_seconds) <= 0):
        raise ValueError("invalid workload")
    if type(capacity) is not tuple or len(capacity) > len(Provider):
        raise ValueError("invalid capacity inventory")
    seen = set()
    for c in capacity:
        if (type(c) is not Capacity or type(c.provider) is not Provider or c.provider in seen
                or not all(type(v) is bool for v in (c.available, c.authorized,
                                                    c.isolation_verified, c.zero_cost_verified))
                or not all(_nat(v) for v in (c.age_seconds, c.cpus, c.ram_mib,
                                              c.gpu_mib, c.estimated_seconds))
                or c.estimated_seconds == 0
                or (c.remaining_seconds is not None and not _nat(c.remaining_seconds))):
            raise ValueError("invalid or duplicate capacity")
        seen.add(c.provider)
    reasons = []
    eligible = []
    for c in sorted(capacity, key=lambda x: x.provider.value):
        if ((c.provider is Provider.PUBLIC_ACTIONS and work.scope is not Scope.PUBLIC_PROJECT_CI)
                or (work.scope is Scope.LOCAL_ONLY and c.provider is not Provider.LOCAL)):
            reason = "SCOPE_DENIED"
        elif not c.authorized:
            reason = "NOT_AUTHORIZED"
        elif not c.available:
            reason = "UNAVAILABLE"
        elif c.age_seconds > 60:
            reason = "STALE_CAPACITY"
        elif not c.isolation_verified:
            reason = "ISOLATION_UNVERIFIED"
        elif not c.zero_cost_verified:
            reason = "COST_UNVERIFIED"
        elif c.remaining_seconds is None:
            reason = "BUDGET_UNKNOWN"
        elif c.remaining_seconds < c.estimated_seconds:
            reason = "BUDGET_INSUFFICIENT"
        elif (c.cpus < work.min_cpus or c.ram_mib < work.min_ram_mib
              or c.gpu_mib < work.min_gpu_mib):
            reason = "CAPACITY_INSUFFICIENT"
        elif c.estimated_seconds > work.deadline_seconds:
            reason = "DEADLINE_INFEASIBLE"
        else:
            reason = "ELIGIBLE"
            eligible.append(c)
        reasons.append((c.provider, reason))
    if not eligible:
        return Decision(None, "BLOCKED", tuple(reasons))
    # Actions-first unless a qualified local machine is at least 2x faster.
    # Estimates come from trusted host input, not model-generated claims.
    actions = [c for c in eligible if c.provider is not Provider.LOCAL]
    best = min(actions or eligible, key=lambda c: (c.estimated_seconds, c.provider.value))
    local = next((c for c in eligible if c.provider is Provider.LOCAL), None)
    if local and 2 * local.estimated_seconds <= best.estimated_seconds:
        best = local
    return Decision(best.provider, "RECOMMENDED", tuple(reasons))
