# Adaptive provider policy v1

A deterministic, offline **advisory** selector for public framework development.
No account-specific paths, credentials, machine discovery, command execution,
private workload submission, or live inference. All test inputs are synthetic.

Priority: eligible GitHub Actions, with local fallback if quota is exhausted or
unknown, the machine is unavailable, the job exceeds the deadline or hardware
capacity, or a verified local estimate is at least twice as fast. The 2x threshold
and 60-second inventory freshness are proposed defaults, not measured optimums.
Resource estimates and eligibility must come from a trusted host. A positive
decision is not a grant, reservation, or proof of isolation. The selector never
creates additional authority or bypasses provider limits. Public Actions are
eligible solely for public project's own CI; private workloads cannot route there.
Unknown cost, quota, isolation, or expired telemetry fail closed. Local eligibility
also requires operator approval, verified budget, and isolation.

Run from the repository root: python3 -m unittest discover -s adaptive -v

Future authorized integration: obtain real resource snapshots and budget reservations
from trusted provider interfaces; separately qualify an existing local execution
environment. No remote task bridge or runner is installed by this change.
