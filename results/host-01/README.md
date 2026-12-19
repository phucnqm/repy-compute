# Local host contract qualification (synthetic backend only)

Source revision `caf4771a0bafdd78f13e111604cd309f6f42d544` (host blob `b686c53fa77940616d76fb28f828b1a7e94ac2cf`, test blob `08c9eb70cab625decedebf82fa9c1fb69337f7ae`). Both executed file bytes were checked against Git blob IDs.

Local command: `python -m unittest -v inference.test_host`. Python 3.13.5, 6 tests passed in 0.003 s. Log SHA-256: `2cc85fef03337f19570062e21901d76554bbd51ed97ee415ec4898ec22dac298`.

Tests cover fixture labeling and backend non-use, invalid request refusal, single dispatch and route binding for both fixed operations, preflight failure before generation, and post-dispatch identity/truncation rejection without retry.

The backend is explicitly a synthetic test double. No real model generation, model-store verification against actual weights, daemon provisioning, or live cross-repository inference is established by this result. Local model runtime and weights were unavailable in the execution environment. No Actions job, new model call, or paid API invocation was used.

The next distinct qualification objective is two real cold invocations (one per pinned route) in an operator-authorized isolated runtime, verifying result, model identity and bounded output. No automatic retry or fallback. No live execution authority follows from this document.
