# Host protocol live qualification — 2026-12-19

Run: https://github.com/phucnqm/repy-compute/actions/runs/50499838888
Exact source revision: `8cdad2adb27b7be7df268aaa2398798672fea45c`. Three jobs completed successfully (offline tests and two isolated host workers). Two bounded cold calls, no retry. Public synthetic workload only.

| Worker | Model | Operation | Result | Output tokens | Host wall ns |
|---|---|---|---|---:|---:|
| 0 | qwen2.5-coder:1.5b-instruct-q4_K_M | sort [8,2,5,2,1] | [1,2,2,5,8] | 22 | 2937794917 |
| 1 | qwen2.5-coder:3b-instruct-q4_K_M | unique_desc [4,1,8,4,3,1] | [8,4,3,1] | 19 | 4457013288 |

Downloaded original artifact ZIPs, verified against GitHub artifact SHA-256, then inspected JSON and recomputed canonical request digests and expected answers.

| Artifact ID | ZIP SHA-256 | JSON SHA-256 |
|---|---|---|
| 17314816027 | 57203a45d4272829b6f5bb371c20d42596f843dfa8df3ea5a8823d90d3a1837b | 63a806f2a76ad61b8e191f22fc1895d9c87de74d53394fde37063187e8cf3f39 |
| 17314343035 | 8c44364c976863261d2c880ca826626c0abeec50564a8af559af72963727e46e | 90947f7422989df29bfa8118aed72d7bf9663b15b107a1d897a65cfb0b580d30 |

Host results report LOCAL_MODEL_REPORTED with matching model pins, request digest, run and revision. Both results match the independently recomputed integer oracle. Wall time includes host subprocess and store verification; excludes provisioning. These are two samples, not a throughput or general reasoning benchmark. Hardware attestation not established. No private source or credentials supplied to the public workflow. Production authorization false.

Disposition: Compute host live qualification PASS for these two cases. Private Genesis/Platform live inference E2E remains NOT_RUN. No further live calls authorized by this evidence.
