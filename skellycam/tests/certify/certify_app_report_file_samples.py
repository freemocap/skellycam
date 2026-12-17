"""The four sample report files of `test_certify_app_report_file.py`, as text.

`valid.md`, `valid-quick.md` and `refused-privacy.md` are copies of skellycertify `relay/samples/` at `9e6d575` (format
1.4.0, unchanged at `0966552`, format 1.5.0, and at `ba9a071`, format 1.6.0). `valid-component.md` is a file of
FreeMoCap: the writer built it (format 1.10.0) from a FreeMoCap module with `component` items and the first
skellytracker module of `valid-quick.md`. The four texts come from FreeMoCap `freemocap/tests/fixtures/certify/` at
`0766df7b`. They hold example values only.
"""

SAMPLES = {
    "valid.md": r"""# Certify report

freemocap 2.0.0 · 2026-11-19 10:00 UTC

- skellytracker 2.0.0 · full run · valid as evidence

- OS: Windows 11 26H2
- CPU: AMD Ryzen 7 7700X
- RAM: 32 GB

| GPU | Module | Result |
|---|---|---|
| NVIDIA RTX 3070 8 GB | TensorRT RTX | pass |
| NVIDIA RTX 3070 8 GB | CUDA | pass |
| NVIDIA RTX 3070 8 GB | CUDA GPU decode | pass |
| - | CPU | pass |
| Intel UHD 770 | | not checked |

| GPU | Module | Stage | ms/frame | FPS |
|---|---|---|---|---|
| NVIDIA RTX 3070 8 GB | CUDA | pipeline-1 | 12.4 | 80.6 |
| - | CPU | pipeline-1 | 95.0 | 10.5 |

Cameras: not checked on this system.

Note of the person:

> Example note: the run took about five minutes. This file is a sample for the relay tests. It holds example values only.

## Data

```json
{
 "schema": "skellycertify.report/1.4.0",
 "app": {
  "name": "freemocap",
  "version": "2.0.0",
  "commit": "89abcdef0123456789abcdef0123456789abcdef"
 },
 "modules": [
  {
   "schema": "skellycertify.report/1.4.0",
   "package": {
    "name": "skellytracker",
    "version": "2.0.0",
    "commit": "0123456789abcdef0123456789abcdef01234567",
    "tree_modified": false
   },
   "kind": "full",
   "created_utc": "2026-11-19T10:00:00Z",
   "host": {
    "os": {
     "name": "Windows",
     "release": "11",
     "version": "10.0.26300",
     "build": 26300,
     "label": "Windows 11 Home 26H2",
     "arch": "x86_64"
    },
    "cpu": {
     "name": "AMD Ryzen 7 7700X 8-Core Processor"
    },
    "memory_bytes": 34359738368,
    "gpus": [
     {
      "vendor": "nvidia",
      "name": "NVIDIA GeForce RTX 3070",
      "id": "10de:2484",
      "driver_version": "610.88",
      "vram_bytes": 8589934592
     },
     {
      "vendor": "intel",
      "name": "Intel(R) UHD Graphics 770",
      "id": "8086:4688",
      "driver_version": "32.0.101.6881",
      "vram_bytes": 134217728
     }
    ]
   },
   "summary": [
    {
     "group": "ep",
     "name": "TensorRT RTX",
     "device": "10de:2484",
     "result": "pass"
    },
    {
     "group": "ep",
     "name": "CUDA",
     "device": "10de:2484",
     "result": "pass"
    },
    {
     "group": "gpu-jpeg",
     "name": "CUDA",
     "device": "10de:2484",
     "result": "pass"
    },
    {
     "group": "ep",
     "name": "CPU",
     "device": null,
     "result": "pass"
    },
    {
     "group": "benchmark",
     "name": "CUDA",
     "device": "10de:2484",
     "stage": "pipeline-1",
     "ms_per_frame": 12.4,
     "fps": 80.6
    },
    {
     "group": "benchmark",
     "name": "CPU",
     "device": null,
     "stage": "pipeline-1",
     "ms_per_frame": 95.0,
     "fps": 10.5
    }
   ],
   "sections": [
    {
     "id": "1",
     "name": "Checkout and versions",
     "result": "pass",
     "reason": null,
     "seconds": 3.1,
     "exit_code": 0,
     "summary": "tree clean; Python 3.13.18; 0 package(s) differ from uv.lock",
     "details": {
      "onnx_stack": {
       "ort_distributions": {
        "onnxruntime-windowsml": "1.30.0.202609102321"
       },
       "ort_version": "1.30.0",
       "windowsml": "2.6.74rc0",
       "catalog_revision": "9f2c1b7e5d4a3c2b1a0f9e8d7c6b5a4938271605f4e3d2c1b0a9f8e7d6c5b4a3",
       "set_hash": "4abfaa7678817ed4a8ccb5f3e355ba28672589e8a3468bb6805e491dfe03a302",
       "ort_disable_telemetry": "1"
      }
     }
    },
    {
     "id": "3",
     "name": "EPs: install, verify and certify",
     "result": "pass",
     "reason": null,
     "seconds": 41.2,
     "exit_code": 0,
     "summary": "trt-rtx pass, cuda pass, cpu pass; 3 not run",
     "details": {
      "hardware_class": "nvidia-cc80-r580",
      "store": "isolated"
     }
    }
   ],
   "checks": [
    {
     "section": "1",
     "name": "checkout",
     "result": "pass",
     "reason": null,
     "numbers": {
      "changed_files": 0
     }
    },
    {
     "section": "1",
     "name": "python",
     "result": "pass",
     "reason": null
    },
    {
     "section": "1",
     "name": "packages",
     "result": "pass",
     "reason": null,
     "numbers": {
      "differ": 0,
      "pinned": 141
     }
    },
    {
     "section": "1",
     "name": "telemetry-switch",
     "result": "pass",
     "reason": null
    },
    {
     "section": "3",
     "name": "trt-rtx",
     "module": "TensorRT RTX",
     "result": "pass",
     "reason": null
    },
    {
     "section": "3",
     "name": "cuda",
     "module": "CUDA",
     "result": "pass",
     "reason": null
    },
    {
     "section": "3",
     "name": "amdgpu",
     "result": "not-run",
     "reason": "not-offered"
    },
    {
     "section": "3",
     "name": "migraphx",
     "result": "not-run",
     "reason": "os"
    },
    {
     "section": "3",
     "name": "cpu",
     "result": "pass",
     "reason": null
    }
   ],
   "cleanup": [],
   "details": {
    "suite_version": 1,
    "selected": [
     1,
     2,
     3,
     4,
     5,
     6,
     7
    ],
    "telemetry_database": {
     "before": false,
     "after": false
    },
    "scrub": {
     "exempted_terms": 0
    }
   },
   "evidence": {
    "valid": true,
    "reasons": []
   }
  }
 ],
 "note": "Example note: the run took about five minutes. This file is a sample for the relay tests. It holds example values only."
}
```
""",
    "valid-quick.md": r"""# Certify report

freemocap 2.0.0 · 2026-11-19 10:00 UTC

- skellytracker 2.0.0 · quick run · valid as evidence
- skellytracker 2.0.0 · quick run · not valid as evidence: check-failed

- OS: Windows 11 26H2
- CPU: AMD Ryzen 7 7700X
- RAM: 32 GB

| GPU | Module | Result |
|---|---|---|
| NVIDIA RTX 3070 8 GB | CUDA | pass |
| NVIDIA RTX 3070 8 GB | CUDA GPU decode | pass |
| NVIDIA RTX 3070 8 GB | TensorRT RTX | fail |
| NVIDIA RTX 3070 8 GB | TensorRT RTX GPU decode | pass |
| NVIDIA RTX 3070 8 GB | DirectML | pass |

Cameras: not checked on this system.

Checks that did not pass:

| Package | Module | Test | Result | Reason |
|---|---|---|---|---|
| skellytracker | TensorRT RTX | trt-rtx@10de-2484-0 | fail | image-failed |
| skellytracker | TensorRT RTX | trt-rtx@10de-2484-0:image | fail | output-mismatch |

Note of the person:

> Example note: two quick runs of skellytracker on one PC. This file is a sample for the relay tests. It holds example values only.

## Data

```json
{
 "schema": "skellycertify.report/1.4.0",
 "app": {
  "name": "freemocap",
  "version": "2.0.0",
  "commit": "89abcdef0123456789abcdef0123456789abcdef"
 },
 "modules": [
  {
   "schema": "skellycertify.report/1.4.0",
   "id": "3f2b8c1e-9a4d-4e7b-b6a1-0c5d2e8f7a90",
   "package": {
    "name": "skellytracker",
    "version": "2.0.0",
    "commit": "0123456789abcdef0123456789abcdef01234567",
    "tree_modified": false
   },
   "kind": "quick",
   "created_utc": "2026-11-19T10:00:00Z",
   "host": {
    "os": {
     "name": "Windows",
     "release": "11",
     "version": "10.0.26300",
     "build": 26300,
     "label": "Windows 11 Home 26H2",
     "arch": "x86_64"
    },
    "cpu": {
     "name": "AMD Ryzen 7 7700X 8-Core Processor"
    },
    "memory_bytes": 34359738368,
    "gpus": [
     {
      "vendor": "nvidia",
      "name": "NVIDIA GeForce RTX 3070",
      "id": "10de:2484",
      "driver_version": "610.88",
      "vram_bytes": 8589934592
     }
    ]
   },
   "summary": [
    {
     "group": "ep",
     "name": "CUDA",
     "device": "10de:2484",
     "result": "pass"
    },
    {
     "group": "gpu-jpeg",
     "name": "CUDA",
     "device": "10de:2484",
     "result": "pass"
    }
   ],
   "checks": [
    {
     "name": "cuda@10de-2484-0",
     "result": "pass",
     "reason": null
    },
    {
     "name": "cuda@10de-2484-0:probe",
     "result": "pass",
     "reason": null
    },
    {
     "name": "cuda@10de-2484-0:image",
     "result": "pass",
     "reason": null
    },
    {
     "name": "cuda@10de-2484-0:jpeg-decode",
     "result": "pass",
     "reason": null
    },
    {
     "name": "cuda@10de-2484-0:jpeg-preprocess",
     "result": "pass",
     "reason": null
    }
   ],
   "cleanup": [],
   "details": {
    "pipeline": "yolox-rtmw-wholebody@skellytracker",
    "eps": {
     "cuda@10de-2484-0": {
      "gpu": "10de:2484",
      "device": "gpu:10de:2484:0",
      "models": [
       {
        "key": "yolox-m",
        "version": "1.0.0",
        "size": "m",
        "precision": "fp16",
        "execution_provider": "cuda",
        "device": "gpu:10de:2484:0"
       }
      ],
      "warnings": [],
      "pack_version": "0.2.0"
     }
    },
    "versions": {
     "ort_distribution": "onnxruntime-gpu",
     "ort_version": "1.23.0",
     "windowsml": null,
     "catalog_revision": "9f2c1b7e5d4a3c2b1a0f9e8d7c6b5a4938271605f4e3d2c1b0a9f8e7d6c5b4a3",
     "set_hash": "4abfaa7678817ed4a8ccb5f3e355ba28672589e8a3468bb6805e491dfe03a302"
    },
    "scrub": {
     "exempted_terms": 0
    }
   },
   "evidence": {
    "valid": true,
    "reasons": []
   }
  },
  {
   "schema": "skellycertify.report/1.4.0",
   "id": "c1d2e3f4-5a6b-4c7d-8e9f-a0b1c2d3e4f5",
   "package": {
    "name": "skellytracker",
    "version": "2.0.0",
    "commit": "0123456789abcdef0123456789abcdef01234567",
    "tree_modified": false
   },
   "kind": "quick",
   "created_utc": "2026-11-19T10:12:30Z",
   "host": {
    "os": {
     "name": "Windows",
     "release": "11",
     "version": "10.0.26300",
     "build": 26300,
     "label": "Windows 11 Home 26H2",
     "arch": "x86_64"
    },
    "cpu": {
     "name": "AMD Ryzen 7 7700X 8-Core Processor"
    },
    "memory_bytes": 34359738368,
    "gpus": [
     {
      "vendor": "nvidia",
      "name": "NVIDIA GeForce RTX 3070",
      "id": "10de:2484",
      "driver_version": "610.88",
      "vram_bytes": 8589934592
     }
    ]
   },
   "summary": [
    {
     "group": "ep",
     "name": "TensorRT RTX",
     "device": "10de:2484",
     "result": "fail"
    },
    {
     "group": "gpu-jpeg",
     "name": "TensorRT RTX",
     "device": "10de:2484",
     "result": "pass"
    },
    {
     "group": "ep",
     "name": "DirectML",
     "device": "10de:2484",
     "result": "pass"
    }
   ],
   "checks": [
    {
     "name": "trt-rtx@10de-2484-0",
     "module": "TensorRT RTX",
     "result": "fail",
     "reason": "image-failed"
    },
    {
     "name": "trt-rtx@10de-2484-0:probe",
     "result": "pass",
     "reason": null
    },
    {
     "name": "trt-rtx@10de-2484-0:image",
     "module": "TensorRT RTX",
     "result": "fail",
     "reason": "output-mismatch"
    },
    {
     "name": "trt-rtx@10de-2484-0:jpeg-decode",
     "result": "pass",
     "reason": null
    },
    {
     "name": "trt-rtx@10de-2484-0:jpeg-preprocess",
     "result": "pass",
     "reason": null
    },
    {
     "name": "directml@10de-2484-0",
     "result": "pass",
     "reason": null
    },
    {
     "name": "directml@10de-2484-0:probe",
     "result": "pass",
     "reason": null
    },
    {
     "name": "directml@10de-2484-0:image",
     "result": "pass",
     "reason": null
    }
   ],
   "cleanup": [],
   "details": {
    "pipeline": "yolox-rtmw-wholebody@skellytracker",
    "eps": {
     "trt-rtx@10de-2484-0": {
      "gpu": "10de:2484",
      "device": "gpu:10de:2484:0",
      "models": [
       {
        "key": "yolox-m",
        "version": "1.0.0",
        "size": "m",
        "precision": "fp16",
        "execution_provider": "trt-rtx",
        "device": "gpu:10de:2484:0"
       }
      ],
      "warnings": [],
      "pack_version": "0.2.0"
     },
     "directml@10de-2484-0": {
      "gpu": "10de:2484",
      "device": "gpu:10de:2484:0",
      "models": [
       {
        "key": "yolox-m",
        "version": "1.0.0",
        "size": "m",
        "precision": "fp16",
        "execution_provider": "directml",
        "device": "gpu:10de:2484:0"
       }
      ],
      "warnings": [],
      "pack_version": "builtin"
     }
    },
    "versions": {
     "ort_distribution": "onnxruntime-windowsml",
     "ort_version": "1.30.0",
     "windowsml": "2.6.74rc0",
     "catalog_revision": "9f2c1b7e5d4a3c2b1a0f9e8d7c6b5a4938271605f4e3d2c1b0a9f8e7d6c5b4a3",
     "set_hash": "4abfaa7678817ed4a8ccb5f3e355ba28672589e8a3468bb6805e491dfe03a302"
    },
    "scrub": {
     "exempted_terms": 0
    }
   },
   "evidence": {
    "valid": false,
    "reasons": [
     "check-failed"
    ]
   }
  }
 ],
 "note": "Example note: two quick runs of skellytracker on one PC. This file is a sample for the relay tests. It holds example values only."
}
```
""",
    "valid-component.md": r"""# Certify report

freemocap 2.0.0 · 2026-11-19 10:00 UTC

- freemocap 2.0.0 · quick run · valid as evidence
- skellytracker 2.0.0 · quick run · valid as evidence

- OS: Windows 11 26H2
- CPU: AMD Ryzen 7 7700X
- RAM: 32 GB

| GPU | Module | Result |
|---|---|---|
| NVIDIA RTX 3070 8 GB | CUDA | pass |
| NVIDIA RTX 3070 8 GB | CUDA GPU decode | pass |

| Module | Result |
|---|---|
| Build identity | pass |
| Child process | pass |
| Bundle imports | pass |
| Data folder | pass |
| Post-hoc session | pass |
| Install facts | record |
| Blender | skipped (not installed) |

Cameras: not checked on this system.

Note of the person:

> Example note: freemocap's own quick report of format 1.10.0 beside a skellytracker report of format 1.4.0. This file is a sample for freemocap's tests. It holds example values only.

## Data

```json
{
 "schema": "skellycertify.report/1.10.0",
 "app": {
  "name": "freemocap",
  "version": "2.0.0",
  "commit": "89abcdef0123456789abcdef0123456789abcdef"
 },
 "modules": [
  {
   "schema": "skellycertify.report/1.10.0",
   "id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
   "package": {
    "name": "freemocap",
    "version": "2.0.0",
    "commit": "89abcdef0123456789abcdef0123456789abcdef",
    "tree_modified": false
   },
   "kind": "quick",
   "created_utc": "2026-11-19T10:00:00Z",
   "seconds": 21.4,
   "host": {
    "os": {
     "name": "Windows",
     "release": "11",
     "version": "10.0.26300",
     "build": 26300,
     "label": "Windows 11 Home 26H2",
     "arch": "x86_64"
    },
    "cpu": {
     "name": "AMD Ryzen 7 7700X 8-Core Processor"
    },
    "memory_bytes": 34359738368,
    "gpus": [
     {
      "vendor": "nvidia",
      "name": "NVIDIA GeForce RTX 3070",
      "id": "10de:2484",
      "driver_version": "610.88",
      "vram_bytes": 8589934592,
      "shared_memory_bytes": null
     }
    ]
   },
   "checks": [
    {"name": "build-identity", "result": "pass", "reason": null, "module": "Build identity"},
    {"name": "spawn-child", "result": "pass", "reason": null, "module": "Child process"},
    {"name": "bundle-imports", "result": "pass", "reason": null, "module": "Bundle imports"},
    {"name": "data-folder", "result": "pass", "reason": null, "module": "Data folder"},
    {"name": "posthoc-session", "result": "pass", "reason": null, "module": "Post-hoc session"},
    {"name": "install-facts", "result": "record-only", "reason": null, "module": "Install facts"},
    {"name": "blender", "result": "not-run", "reason": "not-installed", "module": "Blender", "numbers": {"found": false}}
   ],
   "cleanup": [],
   "evidence": {
    "valid": true,
    "reasons": []
   },
   "summary": [
    {
     "group": "component",
     "name": "Build identity",
     "device": null,
     "result": "pass"
    },
    {
     "group": "component",
     "name": "Child process",
     "device": null,
     "result": "pass"
    },
    {
     "group": "component",
     "name": "Bundle imports",
     "device": null,
     "result": "pass"
    },
    {
     "group": "component",
     "name": "Data folder",
     "device": null,
     "result": "pass"
    },
    {
     "group": "component",
     "name": "Post-hoc session",
     "device": null,
     "result": "pass"
    },
    {
     "group": "component",
     "name": "Install facts",
     "device": null,
     "result": "record-only"
    },
    {
     "group": "component",
     "name": "Blender",
     "device": null,
     "result": "skipped",
     "reason": "not-installed"
    }
   ],
   "test_media": [
    {
     "name": "quick_frames.zip",
     "sha256": "a973456f417eab8e24ea8aa3f118a48142aa55143af69c73ee6799cb4f94c1f4",
     "bytes": 6215661,
     "source": "bundled"
    }
   ]
  },
  {
   "schema": "skellycertify.report/1.4.0",
   "id": "3f2b8c1e-9a4d-4e7b-b6a1-0c5d2e8f7a90",
   "package": {
    "name": "skellytracker",
    "version": "2.0.0",
    "commit": "0123456789abcdef0123456789abcdef01234567",
    "tree_modified": false
   },
   "kind": "quick",
   "created_utc": "2026-11-19T10:00:00Z",
   "host": {
    "os": {
     "name": "Windows",
     "release": "11",
     "version": "10.0.26300",
     "build": 26300,
     "label": "Windows 11 Home 26H2",
     "arch": "x86_64"
    },
    "cpu": {
     "name": "AMD Ryzen 7 7700X 8-Core Processor"
    },
    "memory_bytes": 34359738368,
    "gpus": [
     {
      "vendor": "nvidia",
      "name": "NVIDIA GeForce RTX 3070",
      "id": "10de:2484",
      "driver_version": "610.88",
      "vram_bytes": 8589934592
     }
    ]
   },
   "summary": [
    {
     "group": "ep",
     "name": "CUDA",
     "device": "10de:2484",
     "result": "pass"
    },
    {
     "group": "gpu-jpeg",
     "name": "CUDA",
     "device": "10de:2484",
     "result": "pass"
    }
   ],
   "checks": [
    {"name": "cuda@10de-2484-0", "result": "pass", "reason": null},
    {"name": "cuda@10de-2484-0:probe", "result": "pass", "reason": null},
    {"name": "cuda@10de-2484-0:image", "result": "pass", "reason": null},
    {"name": "cuda@10de-2484-0:jpeg-decode", "result": "pass", "reason": null},
    {"name": "cuda@10de-2484-0:jpeg-preprocess", "result": "pass", "reason": null}
   ],
   "cleanup": [],
   "details": {
    "pipeline": "yolox-rtmw-wholebody@skellytracker",
    "eps": {
     "cuda@10de-2484-0": {
      "gpu": "10de:2484",
      "device": "gpu:10de:2484:0",
      "models": [
       {
        "key": "yolox-m",
        "version": "1.0.0",
        "size": "m",
        "precision": "fp16",
        "execution_provider": "cuda",
        "device": "gpu:10de:2484:0"
       }
      ],
      "warnings": [],
      "pack_version": "0.2.0"
     }
    },
    "versions": {
     "ort_distribution": "onnxruntime-gpu",
     "ort_version": "1.23.0",
     "windowsml": null,
     "catalog_revision": "9f2c1b7e5d4a3c2b1a0f9e8d7c6b5a4938271605f4e3d2c1b0a9f8e7d6c5b4a3",
     "set_hash": "4abfaa7678817ed4a8ccb5f3e355ba28672589e8a3468bb6805e491dfe03a302"
    },
    "scrub": {
     "exempted_terms": 0
    }
   },
   "evidence": {
    "valid": true,
    "reasons": []
   }
  }
 ],
 "note": "Example note: freemocap's own quick report of format 1.10.0 beside a skellytracker report of format 1.4.0. This file is a sample for freemocap's tests. It holds example values only."
}
```
""",
    "refused-privacy.md": r"""# Certify report

Schema `skellycertify.report/1.0.0`, app freemocap 2.0.0, created 2026-11-19T10:00:00Z (UTC).

**skellytracker 2.0.0:** valid as evidence.

| Module | Section | Result | Reason |
|---|---|---|---|
| skellytracker | 1. Checkout and versions | pass | |
| skellytracker | 3. EPs: install, verify and certify | pass | |

This file is a sample for the relay tests. It holds example values only.

## Data

```json
{
 "schema": "skellycertify.report/1.0.0",
 "app": {
  "name": "freemocap",
  "version": "2.0.0",
  "commit": "89abcdef0123456789abcdef0123456789abcdef"
 },
 "modules": [
  {
   "schema": "skellycertify.report/1.0.0",
   "package": {
    "name": "skellytracker",
    "version": "2.0.0",
    "commit": "0123456789abcdef0123456789abcdef01234567",
    "tree_modified": false
   },
   "kind": "full",
   "created_utc": "2026-11-19T10:00:00Z",
   "host": {
    "os": {
     "name": "Windows",
     "release": "11",
     "version": "10.0.26300",
     "build": 26300,
     "label": "Windows 11 Home 26H2",
     "arch": "x86_64"
    },
    "cpu": {
     "name": "Example 8-Core Processor"
    },
    "memory_bytes": 34359738368,
    "gpus": [
     {
      "vendor": "nvidia",
      "name": "NVIDIA GeForce RTX 3070",
      "id": "10de:2484",
      "driver_version": "610.88",
      "vram_bytes": 8589934592
     }
    ]
   },
   "sections": [
    {
     "id": "1",
     "name": "Checkout and versions",
     "result": "pass",
     "reason": null,
     "seconds": 3.1,
     "exit_code": 0,
     "summary": "tree clean; Python 3.13.18; 0 package(s) differ from uv.lock",
     "details": {
      "onnx_stack": {
       "ort_distributions": {
        "onnxruntime-windowsml": "1.30.0.202609102321"
       },
       "ort_version": "1.30.0",
       "windowsml": "2.6.74rc0",
       "catalog_revision": "9f2c1b7e5d4a3c2b1a0f9e8d7c6b5a4938271605f4e3d2c1b0a9f8e7d6c5b4a3",
       "set_hash": "4abfaa7678817ed4a8ccb5f3e355ba28672589e8a3468bb6805e491dfe03a302",
       "ort_disable_telemetry": "1"
      }
     }
    },
    {
     "id": "3",
     "name": "EPs: install, verify and certify",
     "result": "pass",
     "reason": null,
     "seconds": 41.2,
     "exit_code": 0,
     "summary": "trt-rtx pass, cuda pass, cpu pass; 3 not run",
     "details": {
      "hardware_class": "nvidia-cc80-r580",
      "store": "D:\\models\\cache"
     }
    }
   ],
   "checks": [
    {
     "section": "1",
     "name": "checkout",
     "result": "pass",
     "reason": null,
     "numbers": {
      "changed_files": 0
     }
    },
    {
     "section": "1",
     "name": "python",
     "result": "pass",
     "reason": null
    },
    {
     "section": "1",
     "name": "packages",
     "result": "pass",
     "reason": null,
     "numbers": {
      "differ": 0,
      "pinned": 141
     }
    },
    {
     "section": "1",
     "name": "telemetry-switch",
     "result": "pass",
     "reason": null
    },
    {
     "section": "3",
     "name": "trt-rtx",
     "result": "pass",
     "reason": null
    },
    {
     "section": "3",
     "name": "cuda",
     "result": "pass",
     "reason": null
    },
    {
     "section": "3",
     "name": "amdgpu",
     "result": "not-run",
     "reason": "not-offered"
    },
    {
     "section": "3",
     "name": "migraphx",
     "result": "not-run",
     "reason": "os"
    },
    {
     "section": "3",
     "name": "cpu",
     "result": "pass",
     "reason": null
    }
   ],
   "cleanup": [],
   "details": {
    "suite_version": 1,
    "selected": [
     1,
     2,
     3,
     4,
     5,
     6,
     7
    ],
    "telemetry_database": {
     "before": false,
     "after": false
    },
    "scrub": {
     "exempted_terms": 0
    }
   },
   "evidence": {
    "valid": true,
    "reasons": []
   }
  }
 ],
 "note": "Example note: the run took about five minutes."
}
```
""",
}
