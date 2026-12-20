# Offline admission reference

This module models the boundary between advisory selection and admission on
synthetic data. It requires a scoped, expiring grant, re-evaluates the provider
inventory, reserves the full declared deadline against a shared in-memory budget,
rejects duplicate IDs, and serializes concurrent reservations. Revocation blocks
new requests. No refunds or automatic retries are implemented. It neither
dispatches jobs nor reserves actual provider quota. It does not authenticate
principals, persist records, enforce wall-clock deadlines, stop external calls,
or verify isolation: trusted host integration is required for those properties.
No credentials, private code or private task data are used by this public CI.
No installation, remote access or live workload is authorized by this change.
