# Creative capability benchmark v1 — terminal result

Run: https://github.com/phucnqm/repy-compute/actions/runs/50553021264
Source: eb00d5de8310e77726691618c4a9b6749733ec25. Offline tests job passed. Six cold public model contract samples completed generation (terminal stop), three passed frozen structural validator, zero production/editorial acceptance. No retries, six calls, 2311 generated tokens, 782 provider-reported prompt tokens. No paid API. All six downloaded ZIP SHA-256 values matched GitHub metadata; each contained a single result.json. Same brief digest 33793492539214b271f0ea2cf0a71a52bbddb7e5bd5af13060620db893cd1774; full manifest SHA-256 matches across both architectures for each model; reported residency identity matches. This is not independent hardware attestation.

| Model | Architecture | Wall seconds | Output tokens | Decode tokens/s | Structure | Editorial disposition |
|---|---|---:|---:|---:|---|---|
| Coder 3B | x64 | 18.012 | 223 | 16.51 | PASS | HOLD: repeated beat labels, lacks resolution |
| Coder 3B | ARM64 | 17.428 | 236 | 17.36 | PASS | HOLD: time labels, lacks visible repair |
| Gemma 4B | x64 | 78.797 | 631 | 8.37 | FAIL | HOLD: action lengths 845/601/653 vs 220, beat time labels |
| Gemma 4B | ARM64 | 50.577 | 608 | 13.36 | FAIL | HOLD: action lengths 670/531/558 vs 220, repeated beat timing, weak discovery |
| Qwen Instruct 7B | x64 | 56.552 | 296 | 6.97 | PASS | HOLD: single-word beat labels; clear causal arc, concise actions |
| Qwen Instruct 7B | ARM64 | 46.100 | 317 | 8.61 | FAIL | HOLD: second action 222 vs 220; beat labels; repeated opposing motion in discovery |

Artifact ZIP SHA-256:
- 17336450311 Gemma ARM64: 7fbd216c216dc612a8525311eb3242a516987786ff7bfb86bc41d8fc19fca81e
- 17336196576 Qwen7 x64: 56818515bdcdb7d583cce55c63e8664f35aef3b22b6c8b77231cff5f71ba1d15
- 17336076867 Coder3 ARM64: eb708d3b810a84d28dac737de73a75c8cef4775f58aae309b29df1f4a72f775b
- 17335697875 Coder3 x64: 10f172720469c0efe53d6be44fdacea47e2539a557d03318cc0ef33fb29fe98f
- 17335592569 Qwen7 ARM64: 69275f9e05db856e80412c60f3c1b6b57297efea893c0b2371ed92e13c66a36f
- 17335353518 Gemma x64: c0ec0d84f2594cba94cf77dcbbfc7411c2025855ec8373171e51e30da95f333c

Full model pins: Coder3 f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225; Gemma4 68ceab7e468a31c988b44d5a4984a0e21f58c4f7158c6ce29c1804babac38df7; Qwen7 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e. Runtime amd64 6145ff43ff5238ad5ff4ddec271f45ab87e6f068dd6be8c288b95417e78c4bc2; ARM64 4bb660af9bfc4314f88ee6645860b95c261be56a1c8eaf1614cc97330dbaad1a. Gemma x64 reported nonzero size_vram; CPU-only attestation not established.

Interpretation: Qwen Instruct 7B x64 is the best current structurally valid creative candidate for this one brief, not a qualified director. ARM64 is a promising faster candidate with a narrow bound miss, not a pass. Gemma supplies richer staging but misses the frozen text bounds, and its x64 output exceeds 60s. Coder3 misses the final story resolution. Five of six responses within 60s, excluding download/provisioning; different output lengths and VM hardware prevent causal architecture comparison. Neither architecture is qualified for the full Academy schema. The benchmark schema did not express the local 220-character cap or sentence-length guidance precisely; future public contract design should align schema and validator without silently repairing generated outputs. No new inference authorized by this report. Native Genesis Film Direction and Clip 023 remain blocked on suitable authorized private execution and actual native creative evaluation. No production, merge, private source transfer, Mac M1 or additional calls.
