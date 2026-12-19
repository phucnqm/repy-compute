# Adaptive routing pilot

[Actions run 50483529020](https://github.com/phucnqm/repy-compute/actions/runs/50483529020) at revision c2e265aea07632cc7213a480cbfd6347e69c187c. One Linux runner, Ollama 0.40.22, local Qwen2.5-Coder Instruct Q4_K_M models. Both models saw the same calibration inputs. Each was loaded once before calibration. All eight calibration samples reported zero VRAM. [Sample records](measurements.json) include all 12 calls and the choices saved before validation.

| Operation | 1.5B exact and median warm time | 3B exact and median warm time | Chosen | Unseen case |
| --- | --- | --- | --- | --- |
| Ascending sort | 2/2, 611 ms | 2/2, 1129 ms | 1.5B | Correct, 2061 ms cold |
| Unique descending sort | 1/2, 900 ms | 2/2, 1815 ms | 3B | Correct, 3713 ms cold |

The small model omitted 1 on the second deduplication example. Its faster response did not qualify. The larger model solved both examples. Both selected routes returned exact results for their separate validation inputs.

The validation calls switched models and included 1194 and 1611 ms of provider-reported loading, respectively. These observations do not establish an end-to-end speedup. The routing policy measures warm latency. It does not account for residency, concurrent demand or switching costs. The sample size is too small for general accuracy conclusions.

Original ZIP SHA-256 verified against the workflow log before independently checking decisions and answers. The JSON here is reformatted.

`e122d57cafef11c612de89dfc488b2333edf4b73e2be65517d530f95c74e92a1`
