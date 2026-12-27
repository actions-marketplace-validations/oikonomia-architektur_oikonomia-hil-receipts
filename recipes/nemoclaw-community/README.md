# Oikonomia Layer-0: NemoClaw & OpenShell Hardware Spend-Ceiling Recipe

**Organization:** Oikonomia Architektur, Inc. (Oikonomia Architektur is a member of NVIDIA Inception)
**Protocol:** `OIK-TRACE-v1` (`https://oikonomia-platform.com/schemas/oik-trace/v1.0.0.json`)
**Physical Silicon Witness:** AWS EC2 `f2.6xlarge` (`AMD/Xilinx VU47P`), signed AFI `agfi-094199e7954cd87a2`, `MAGIC_ID = 0x4F494B32` ("OIK2"), timing-closed `+0.097 ns` WNS @ `250.003 MHz` (`4.000 ns` gate period)

## Overview

Software sandboxes (`OpenShell`, container cgroups, Python decorators) isolate filesystems and networks, yet recursive multi-agent tool bursts (`NemoClaw`, MCP tool loops) still share host OS event loops and race-prone software counters. This zero-dependency recipe taps sanitized `spend_microusd` and capability delegation flags from NemoClaw/OpenShell runs into 4-column `uint64` `OIK-TRACE-v1` traces (`cmd_val,cmd_epoch,auth_ok,commit_flag`) with **zero prompts, weights, or API keys exported** and **zero software FPGA simulation**.

Aligns with public algorithmic containment docket reference `TREAS-DO-2026-0562-0008`.

## Quickstart (Container or Bare Host)

```bash
# 1. Build minimal DCO-ready recipe container from repository root
docker build -f recipes/nemoclaw-community/Dockerfile -t oikonomia-nemoclaw-gate .
docker run --rm oikonomia-nemoclaw-gate

# 2. Or run directly on Python 3.10+ stdlib
python3 tools/nemoclaw_mcp_to_oikonomia.py --demo --out /tmp/nemoclaw_1k.csv
python3 tools/oik_smoke.py /tmp/nemoclaw_1k.csv --vertical agent --cap 250000
python3 tools/oik_verify.py receipts/oikonomia_reference_attestation.intoto.json --trace receipts/oikonomia_multivertical_silicon_receipt.json
```

## DCO Upstream Contribution Checklist (`NVIDIA/nemoclaw-community`)

All commits submitted upstream must carry a Developer Certificate of Origin sign-off (`git commit -s`):

```bash
git checkout -b feat/oikonomia-layer0-spend-gate
git add recipes/nemoclaw-community/
git commit -s -m "Add Oikonomia Layer-0 OIK-TRACE-v1 spend-ceiling recipe"
```

## Scope & Compliance Note

Outputs constitute complementary bare-metal AWS EC2 F2 FPGA hardware-in-the-loop (HIL) verification evidence (`414.76 kOPS` sustained, `0` overshoot, `0` bits drift across `10,000`-step reversible ARX unwind) and do not constitute an ASIC tape-out or standalone regulatory certification. Self-serve verification: https://oikonomia-platform.com/silicon#oik-browser-gate

---
? 2026 NVIDIA, the NVIDIA logo, Brev, Halos, Holoscan, IGX, Isaac, Jetson, and NemoClaw are trademarks and/or registered trademarks of NVIDIA Corporation in the U.S. and other countries.
