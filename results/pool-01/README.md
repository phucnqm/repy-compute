# Model pool pilot — run 50484929005

[Workflow](https://github.com/phucnqm/repy-compute/actions/runs/50484929005), revision `3528c82b667e4c049c04de4784a4a90c1f552e2f`. Offline tests: 25/25. Two worker jobs and the join job succeeded. This is a bounded development benchmark using fixed public integer-array fixtures, not a production compute service.

## Observations

- qwen2.5-coder:1.5b-instruct-q4_K_M: 3/3 holdouts correct, median wall 1162.764 ms, median warm load 0.653 ms, reported VRAM 996891688 bytes.
- qwen2.5-coder:3b-instruct-q4_K_M: 3/3 holdouts correct, median wall 3004.641 ms, median warm load 0.784 ms, reported VRAM 1959840972 bytes.
- 16 calls total, six unseen holdouts correct. Recalibration preserved the prior assignment.
- The small model again omitted 1 in a deduplication calibration case; it remained ineligible for that class.
- Both workers reported nonzero VRAM despite the CPU-requested configuration. CPU-only execution is NOT_ESTABLISHED. The reported field alone does not establish actual GPU usage.
- Warm holdout load durations are low, but cross-run hardware differences, provisioning and queue time preclude a general speedup claim. No equivalent serial control was run. Sorting tasks are deterministic smoke tests, not evidence of general reasoning ability.
- Routing is based on frozen prior evidence, followed by per-worker recalibration and fail-closed deferral. No live cross-VM redispatch.

## Provenance

Artifact 17308209195, SHA-256 `921385f04d96f833561e2805b33fa89f304a68a7f984ce44859d8bdd2adba53f` (digest agreed between upload log and artifact metadata; ZIP bytes not independently downloaded or hashed). The records below were extracted from worker logs and answers independently checked against the integer oracle. The join summary is transcribed from the verify job log. No new inference calls were made to record this report.

```json
{
  "source": "workflow job logs",
  "job_ids": [
    155774817087,
    155774817089,
    155775083105
  ],
  "join": {
    "frozen_plan": {
      "bins": {
        "qwen2.5-coder:1.5b-instruct-q4_K_M": [
          "s1",
          "s2",
          "s3"
        ],
        "qwen2.5-coder:3b-instruct-q4_K_M": [
          "u1",
          "u2",
          "u3"
        ]
      },
      "deferred": [],
      "predicted_ms": {
        "qwen2.5-coder:1.5b-instruct-q4_K_M": 1834.446,
        "qwen2.5-coder:3b-instruct-q4_K_M": 5446.206
      }
    },
    "recalibrated_plan": {
      "bins": {
        "qwen2.5-coder:1.5b-instruct-q4_K_M": [
          "s1",
          "s2",
          "s3"
        ],
        "qwen2.5-coder:3b-instruct-q4_K_M": [
          "u1",
          "u2",
          "u3"
        ]
      },
      "deferred": [],
      "predicted_ms": {
        "qwen2.5-coder:1.5b-instruct-q4_K_M": 3482.343,
        "qwen2.5-coder:3b-instruct-q4_K_M": 9484.464
      }
    },
    "results": {
      "s1": "PASS",
      "s2": "PASS",
      "s3": "PASS",
      "u1": "PASS",
      "u2": "PASS",
      "u3": "PASS"
    },
    "calls": 16,
    "cpu_only": false
  },
  "stats": [
    {
      "model": "qwen2.5-coder:1.5b-instruct-q4_K_M",
      "calls": 8,
      "holdout_correct": 3,
      "holdout_median_ms": 1162.764266,
      "holdout_median_load_ms": 0.653115,
      "reported_vram_bytes": 996891688
    },
    {
      "model": "qwen2.5-coder:3b-instruct-q4_K_M",
      "calls": 8,
      "holdout_correct": 3,
      "holdout_median_ms": 3004.640582,
      "holdout_median_load_ms": 0.784137,
      "reported_vram_bytes": 1959840972
    }
  ],
  "samples": [
    {
      "phase": "cold",
      "start_ms": 1797681805474,
      "wall_ns": 2214015136,
      "stop": "stop",
      "answer": {
        "values": [
          1,
          2,
          3
        ]
      },
      "load_duration": 1031164919,
      "prompt_eval_count": 58,
      "prompt_eval_duration": 339222000,
      "eval_count": 16,
      "eval_duration": 836723000,
      "model": "qwen2.5-coder:1.5b-instruct-q4_K_M",
      "pin": "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668",
      "inputs": [
        3,
        1,
        2
      ],
      "kind": "sort",
      "stage": "load",
      "vram_bytes": 996891688,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681807696,
      "wall_ns": 1157413567,
      "stop": "stop",
      "answer": {
        "values": [
          1,
          4,
          6,
          8
        ]
      },
      "load_duration": 1154603,
      "prompt_eval_count": 61,
      "prompt_eval_duration": 139312000,
      "eval_count": 19,
      "eval_duration": 1009645000,
      "model": "qwen2.5-coder:1.5b-instruct-q4_K_M",
      "pin": "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668",
      "inputs": [
        6,
        1,
        4,
        8
      ],
      "kind": "sort",
      "stage": "calibration",
      "vram_bytes": 996891688,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681808863,
      "wall_ns": 1164148130,
      "stop": "stop",
      "answer": {
        "values": [
          2,
          5,
          7,
          9
        ]
      },
      "load_duration": 553676,
      "prompt_eval_count": 61,
      "prompt_eval_duration": 139882000,
      "eval_count": 19,
      "eval_duration": 1016732000,
      "model": "qwen2.5-coder:1.5b-instruct-q4_K_M",
      "pin": "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668",
      "inputs": [
        7,
        5,
        9,
        2
      ],
      "kind": "sort",
      "stage": "calibration",
      "vram_bytes": 996891688,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681810037,
      "wall_ns": 1689576316,
      "stop": "stop",
      "answer": {
        "values": [
          9,
          7,
          6,
          4,
          3,
          1
        ]
      },
      "load_duration": 615496,
      "prompt_eval_count": 78,
      "prompt_eval_duration": 337904000,
      "eval_count": 25,
      "eval_duration": 1343608000,
      "model": "qwen2.5-coder:1.5b-instruct-q4_K_M",
      "pin": "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668",
      "inputs": [
        4,
        7,
        1,
        4,
        6,
        7,
        3,
        9
      ],
      "kind": "unique_desc",
      "stage": "calibration",
      "vram_bytes": 996891688,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681811736,
      "wall_ns": 1381302119,
      "stop": "stop",
      "answer": {
        "values": [
          8,
          6,
          5,
          3,
          2
        ]
      },
      "load_duration": 1865431,
      "prompt_eval_count": 78,
      "prompt_eval_duration": 194657000,
      "eval_count": 22,
      "eval_duration": 1176978000,
      "model": "qwen2.5-coder:1.5b-instruct-q4_K_M",
      "pin": "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668",
      "inputs": [
        5,
        2,
        8,
        1,
        8,
        5,
        6,
        3
      ],
      "kind": "unique_desc",
      "stage": "calibration",
      "vram_bytes": 996891688,
      "correct": false
    },
    {
      "phase": "warm",
      "start_ms": 1797681813126,
      "wall_ns": 1164164723,
      "stop": "stop",
      "answer": {
        "values": [
          1,
          3,
          6,
          8
        ]
      },
      "load_duration": 578697,
      "prompt_eval_count": 61,
      "prompt_eval_duration": 140641000,
      "eval_count": 19,
      "eval_duration": 1015130000,
      "model": "qwen2.5-coder:1.5b-instruct-q4_K_M",
      "pin": "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668",
      "inputs": [
        8,
        3,
        1,
        6
      ],
      "kind": "sort",
      "stage": "holdout",
      "vram_bytes": 996891688,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681814299,
      "wall_ns": 1162764266,
      "stop": "stop",
      "answer": {
        "values": [
          1,
          2,
          4,
          7
        ]
      },
      "load_duration": 660220,
      "prompt_eval_count": 61,
      "prompt_eval_duration": 140145000,
      "eval_count": 19,
      "eval_duration": 1015408000,
      "model": "qwen2.5-coder:1.5b-instruct-q4_K_M",
      "pin": "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668",
      "inputs": [
        7,
        2,
        4,
        1
      ],
      "kind": "sort",
      "stage": "holdout",
      "vram_bytes": 996891688,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681815471,
      "wall_ns": 1147544503,
      "stop": "stop",
      "answer": {
        "values": [
          2,
          5,
          6,
          9
        ]
      },
      "load_duration": 653115,
      "prompt_eval_count": 61,
      "prompt_eval_duration": 139402000,
      "eval_count": 19,
      "eval_duration": 1000675000,
      "model": "qwen2.5-coder:1.5b-instruct-q4_K_M",
      "pin": "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668",
      "inputs": [
        5,
        9,
        2,
        6
      ],
      "kind": "sort",
      "stage": "holdout",
      "vram_bytes": 996891688,
      "correct": true
    },
    {
      "phase": "cold",
      "start_ms": 1797681795989,
      "wall_ns": 4215688888,
      "stop": "stop",
      "answer": {
        "values": [
          1,
          2,
          3
        ]
      },
      "load_duration": 1793775992,
      "prompt_eval_count": 58,
      "prompt_eval_duration": 820630000,
      "eval_count": 16,
      "eval_duration": 1591823000,
      "model": "qwen2.5-coder:3b-instruct-q4_K_M",
      "pin": "f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225",
      "inputs": [
        3,
        1,
        2
      ],
      "kind": "sort",
      "stage": "load",
      "vram_bytes": 1959840972,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681800215,
      "wall_ns": 2218345467,
      "stop": "stop",
      "answer": {
        "values": [
          1,
          4,
          6,
          8
        ]
      },
      "load_duration": 687086,
      "prompt_eval_count": 61,
      "prompt_eval_duration": 311645000,
      "eval_count": 19,
      "eval_duration": 1898250000,
      "model": "qwen2.5-coder:3b-instruct-q4_K_M",
      "pin": "f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225",
      "inputs": [
        6,
        1,
        4,
        8
      ],
      "kind": "sort",
      "stage": "calibration",
      "vram_bytes": 1959840972,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681802443,
      "wall_ns": 2209252962,
      "stop": "stop",
      "answer": {
        "values": [
          2,
          5,
          7,
          9
        ]
      },
      "load_duration": 688166,
      "prompt_eval_count": 61,
      "prompt_eval_duration": 314227000,
      "eval_count": 19,
      "eval_duration": 1885645000,
      "model": "qwen2.5-coder:3b-instruct-q4_K_M",
      "pin": "f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225",
      "inputs": [
        7,
        5,
        9,
        2
      ],
      "kind": "sort",
      "stage": "calibration",
      "vram_bytes": 1959840972,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681804664,
      "wall_ns": 3370112479,
      "stop": "stop",
      "answer": {
        "values": [
          9,
          7,
          6,
          4,
          3,
          1
        ]
      },
      "load_duration": 695737,
      "prompt_eval_count": 78,
      "prompt_eval_duration": 807011000,
      "eval_count": 25,
      "eval_duration": 2553727000,
      "model": "qwen2.5-coder:3b-instruct-q4_K_M",
      "pin": "f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225",
      "inputs": [
        4,
        7,
        1,
        4,
        6,
        7,
        3,
        9
      ],
      "kind": "unique_desc",
      "stage": "calibration",
      "vram_bytes": 1959840972,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681808044,
      "wall_ns": 2952863443,
      "stop": "stop",
      "answer": {
        "values": [
          8,
          6,
          5,
          3,
          2,
          1
        ]
      },
      "load_duration": 765128,
      "prompt_eval_count": 78,
      "prompt_eval_duration": 444771000,
      "eval_count": 25,
      "eval_duration": 2498369000,
      "model": "qwen2.5-coder:3b-instruct-q4_K_M",
      "pin": "f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225",
      "inputs": [
        5,
        2,
        8,
        1,
        8,
        5,
        6,
        3
      ],
      "kind": "unique_desc",
      "stage": "calibration",
      "vram_bytes": 1959840972,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681811009,
      "wall_ns": 3004640582,
      "stop": "stop",
      "answer": {
        "values": [
          8,
          7,
          5,
          3,
          2,
          1
        ]
      },
      "load_duration": 784137,
      "prompt_eval_count": 78,
      "prompt_eval_duration": 443644000,
      "eval_count": 25,
      "eval_duration": 2550618000,
      "model": "qwen2.5-coder:3b-instruct-q4_K_M",
      "pin": "f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225",
      "inputs": [
        3,
        8,
        3,
        5,
        2,
        8,
        7,
        1
      ],
      "kind": "unique_desc",
      "stage": "holdout",
      "vram_bytes": 1959840972,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681814024,
      "wall_ns": 3068060805,
      "stop": "stop",
      "answer": {
        "values": [
          9,
          7,
          6,
          4,
          2,
          1
        ]
      },
      "load_duration": 1467540,
      "prompt_eval_count": 78,
      "prompt_eval_duration": 463556000,
      "eval_count": 25,
      "eval_duration": 2594013000,
      "model": "qwen2.5-coder:3b-instruct-q4_K_M",
      "pin": "f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225",
      "inputs": [
        9,
        4,
        2,
        4,
        7,
        9,
        1,
        6
      ],
      "kind": "unique_desc",
      "stage": "holdout",
      "vram_bytes": 1959840972,
      "correct": true
    },
    {
      "phase": "warm",
      "start_ms": 1797681817104,
      "wall_ns": 2973165613,
      "stop": "stop",
      "answer": {
        "values": [
          9,
          8,
          5,
          4,
          3,
          2
        ]
      },
      "load_duration": 689107,
      "prompt_eval_count": 78,
      "prompt_eval_duration": 444408000,
      "eval_count": 25,
      "eval_duration": 2519040000,
      "model": "qwen2.5-coder:3b-instruct-q4_K_M",
      "pin": "f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225",
      "inputs": [
        8,
        2,
        5,
        8,
        3,
        2,
        9,
        4
      ],
      "kind": "unique_desc",
      "stage": "holdout",
      "vram_bytes": 1959840972,
      "correct": true
    }
  ]
}
```
