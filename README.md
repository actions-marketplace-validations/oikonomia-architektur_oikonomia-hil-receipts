[![Launch Isaac & Host Jitter Bench on NVIDIA Brev](https://img.shields.io/badge/NVIDIA_Brev-Launch_Isaac_%26_Host_Jitter_Bench-76B900?style=for-the-badge&logo=nvidia&logoColor=white)](https://brev.nvidia.com/launchable/deploy/now?launchableID=env-3Nu6snS9RhnYciJfFftPfezBpKi) [![Launch NemoClaw & OpenShell Gate on NVIDIA Brev](https://img.shields.io/badge/NVIDIA_Brev-Launch_NemoClaw_Agent_Spend_Gate-76B900?style=for-the-badge&logo=nvidia&logoColor=white)](https://brev.nvidia.com/launchable/deploy/now?launchableID=env-3NwFF7cnhT37Hp2W5UE6RyrS5o0)

# Oikonomia Hardware Safety Gate (`agfi-094199e7954cd87a2`) - Bare-Metal AWS F2 HIL Receipts & Trace Replay Kit

Empirical hardware-in-the-loop (HIL) silicon receipts, JSON schemas, and zero-dependency client trace formatting utilities for **Oikonomia Layer-0** executing on physical **AMD/Xilinx Virtex UltraScale+ (`VU47P`)** FPGA silicon on AWS EC2 `f2.6xlarge` (`PCIe BDF 0000:34:00.0`).

> **Verification Status:** 1,160,000+ live bare-metal HIL evaluations archived on physical AWS F2 FPGA silicon (`MAGIC_ID = 0x4F494B32` / `"OIK2"`, Vivado 2024.1 timing-closed at `+0.097 ns` WNS with `0` violated paths). Not a CPU simulation or software mock.

---

## 1. Empirical AWS F2 (`VU47P`) Silicon Benchmarks

All multi-vertical benchmarks were executed bare-metal in C over memory-mapped PCIe `BAR0` (`O_RDWR | O_SYNC` with `mfence`/`lfence` barriers, CPU-pinned via `sched_setaffinity` + `mlockall`):

| Workload Suite | Commands Evaluated | Pass / Shunted | CPU-Pinned BAR0 Latency (`p50` / `p99`) | Verified Hardware Safety & Audit Invariant |
| :--- | :--- | :--- | :--- | :--- |
| **Core Silicon Bring-Up** | `10,000` (unpinned) | `5,000` / `5,000` | `1,300 ns` / `1,411 ns` | `250.003-250.004 MHz` live clock (`4.000 ns` gate period); `5/5` fault shunts verified |
| **Surgical & Healthcare Actuation** | `50,000` | `40,000` / `10,000` | **`1,110 ns` / `1,130 ns`** | `egress_val = 0` on `10,000 / 10,000` injected faults; hardware counter parity OK |
| **Robotics & Servo Control Loops** | `100,000` | `90,000` / `10,000` | **`1,110 ns` / `1,130 ns`** | **`0` missed deadlines** against both `100 us` (10 kHz) and `1 ms` (1 kHz) control budgets |
| **Electronic Trading & Risk Kill-Switch** | `1,000,000` | `750,000` / `250,001` | **`1,280 ns` / `1,300 ns`** | **`414.76 kOPS`** sustained (`2.411 s`); **0-overshoot** hardware ceiling cutoff |
| **Deep Bijective State Unwind** | `10,000` fwd + `10,000` inv | `STEP_IDX = 0` | `20.50 ms` total sweep | **`0` bits drift** across 256-byte reversible state manifold for post-incident forensics |

Raw machine-readable receipts are archived in [`receipts/oikonomia_hil_silicon_receipt.json`](receipts/oikonomia_hil_silicon_receipt.json) and [`receipts/oikonomia_multivertical_silicon_receipt.json`](receipts/oikonomia_multivertical_silicon_receipt.json).

---

## 2. Two-Minute Local Quickstart (Test Your Own Trace Schema)

No proprietary model weights, ROS 2 nodes, or trading strategies leave your machine. Format a sanitized 4-column integer CSV (`cmd_val,cmd_epoch,auth_ok,commit_flag`):

```bash
# 1. Observe your local OS scheduler wakeup tail spikes vs. a 100 us control budget
python tools/measure_host_os_jitter.py

# 2. Validate & SHA-256 hash a 1,000-row surgical, ROS 2, or pre-trade sample trace
python tools/format_trace.py samples/surgical_dosing_fault_1k.csv 500 50000
```

---

## 3. Run Your Trace on Physical AWS F2 `VU47P` Silicon (Zero VPC / Driver Install)

Oikonomia provides **Verification-as-an-Output** - executing your sanitized command trace directly against locked `agfi-094199e7954cd87a2` hardware and returning the signed JSON silicon receipt and engineering report without requiring third-party AMI deployment or kernel drivers:

1. **Free 1,000-Row Live Smoke Test (Async JSON Silicon Receipt):**
   Email your `.csv` and `.manifest.json` (up to 1,000 rows) to **`contact@oikonomia-platform.com`** with subject `HIL SMOKE TEST`.
2. **[**Book Certified 100k-1M Command Trace-Replay & Fault-Injection Packet ($1,500, 48-Hr Turnaround)**](https://buy.stripe.com/14A28r6oyfzzdXL2dDb7y02):**
   Includes full CPU-pinned `BAR0` latency distribution (`p50` / `p99` / `p99.9` / `max`), `5/5` fault-injection zero-egress verification (`cap`, monotonic `epoch` anti-replay, `auth` token, `commit` flag, and cumulative `usage` ceiling), 10,000-step reversible manifold bit-drift check, and S3-archived JSON receipt suitable for internal **FDA 510(k) PCCP**, **ISO 10218**, or **Pre-Trade Risk** engineering appendices.

---

## 4. Scope & Diligence Guardrails

* **Physical Substrate:** All benchmarks reflect live FPGA silicon execution on AWS EC2 `f2.6xlarge` (`AMD/Xilinx VU47P`, `agfi-094199e7954cd87a2`) driven by CPU-pinned host C HIL harnesses - not a taped-out ASIC.
* **Regulatory Scope:** Verification packets provide repeatable hardware engineering evidence to support internal R&D and pre-submission preparation; they do not constitute standalone FDA clearance, ISO 13485 certification, or ISO 10218 certification.
* **IP Boundary:** Proprietary SystemVerilog RTL and routed DCPs remain encapsulated inside Oikonomia's AWS environment; client utilities and schemas in this repository are released under the MIT License.

## Isaac Sim 6.2 ROS 2 Tap, OpenShell Agent Backstop & Brev Launchable

### A. One-Command ROS 2 / Isaac Sim Joint-Torque Tap (`tools/isaac_to_oikonomia.py`)
Capture live `std_msgs/Float64MultiArray` or `sensor_msgs/JointState` actuation streams into a sanitized 4-column integer trace (zero neural weights or URDFs exported), or generate an offline demo trace anywhere:

```bash
python3 tools/isaac_to_oikonomia.py --demo --out samples/ros2_demo_1k.csv
python3 tools/format_trace.py samples/ros2_demo_1k.csv 250000 100000
```

### B. Autonomous Agent Hardware Spend & Action Ceiling (`OpenShell` / `NemoClaw` Backstop)
Enforces out-of-band numeric spend/action caps, monotonic tool-call replay nonces, and hardware capability tokens in `4.000 ns` on physical FPGA silicon:

```bash
python3 tools/nemoclaw_mcp_to_oikonomia.py --demo --out samples/nemoclaw_demo_1k.csv
python3 tools/format_trace.py samples/nemoclaw_demo_1k.csv 250000 100000
python3 tools/format_trace.py samples/openshell_agent_spend_ceiling_1k.csv 250000 100000
```

### C. NVIDIA Brev Launchable Notebook
Open `notebooks/oikonomia_brev_launchable.ipynb` in Jupyter or NVIDIA Brev to benchmark container scheduler wakeup spikes side-by-side against physical AWS F2 (`VU47P`, `agfi-094199e7954cd87a2`) receipts.

## Self-Serve Smoke Test, Automated Paywall & Offline Verifier (`OIK-TRACE-v1`)

Validate any 4-column `OIK-TRACE-v1` CSV (`schemas/oik-trace-v1.schema.json`) locally with zero software FPGA simulation, generate a watermarked Tier 1 smoke packet (`<=1,000` rows) or trigger Tier 2 Certified Replay (`>1,000` rows / `--certified`), and verify `in-toto` v1 hardware receipts offline:

```bash
# 1. Tier 1 Free Smoke Validation (<=1,000 rows -> watermarked SMOKE_RECEIPT.json)
python3 tools/oik_smoke.py samples/ros2_servo_100us_1k.csv --vertical robotics --cap 250000

# 2. Tier 2 Certified Hardware Replay (>1,000 rows or --certified -> $1,500 Stripe Checkout)
python3 tools/oik_smoke.py samples/openshell_agent_spend_ceiling_1k.csv --vertical agent --certified

# 3. One-Command Offline in-toto Verification + Dynamic GitHub README Badge
python3 tools/oik_verify.py receipts/oikonomia_reference_attestation.intoto.json --trace receipts/oikonomia_multivertical_silicon_receipt.json --badge
```

## Multi-Domain NVIDIA Ecosystem Taps, MCP Server, GitHub Action & Partner Kit

Every domain normalizer below converts real logs into the exact same 4-column `OIK-TRACE-v1` integer protocol (`cmd_val,cmd_epoch,auth_ok,commit_flag`) with **zero software FPGA mocks** and **zero RTL changes**:

| Domain / NVIDIA Stack Hook | MIT CLI Adapter / Module | Command Quickstart (`--demo` or Live Input) |
| :--- | :--- | :--- |
| **Isaac Sim 6.2 / ROS 2 Live Topics** | `tools/isaac_to_oikonomia.py` | `python3 tools/isaac_to_oikonomia.py --demo --out samples/ros2_1k.csv` |
| **Isaac Lab-Arena / Alpamayo / Offline `.mcap`** | `tools/mcap_ros2_to_oikonomia.py` | `python3 tools/mcap_ros2_to_oikonomia.py --demo --out samples/arena_1k.csv` |
| **NemoClaw / OpenShell / MCP Spend Gate** | `tools/nemoclaw_mcp_to_oikonomia.py` | `python3 tools/nemoclaw_mcp_to_oikonomia.py --demo --out samples/nc_1k.csv` |
| **NVIDIA `garak` Adversarial Red-Team JSONL** | `tools/garak_to_oikonomia.py` | `python3 tools/garak_to_oikonomia.py --demo --out samples/garak_1k.csv` |
| **NVIDIA NeMo Relay Durable Sim Agents** | `tools/nemo_relay_to_oikonomia.py` | `python3 tools/nemo_relay_to_oikonomia.py --demo --out samples/relay_1k.csv` |
| **NVIDIA Holoscan Finance 1.0 & Surgical 5.0** | `tools/holoscan_to_oikonomia.py` | `python3 tools/holoscan_to_oikonomia.py --mode finance --demo` |
| **AI Factory Power & Cooling (`DSX Air` / Redfish)** | `tools/aifactory_power_to_oikonomia.py` | `python3 tools/aifactory_power_to_oikonomia.py --demo` |
| **Orbital Space Compute & CCSDS Thrusters** | `tools/space_ccsds_to_oikonomia.py` | `python3 tools/space_ccsds_to_oikonomia.py --demo` |
| **Stdio MCP Pre-Flight Logger Server** | `tools/oik_mcp_preflight_server.py` | `python3 tools/oik_mcp_preflight_server.py --self-test` |
| **Pre-510(k) PCCP / Pre-Halos ISO 10218 / OWASP Annex** | `tools/oik_pccp_export.py` | `python3 tools/oik_pccp_export.py receipts/oikonomia_reference_attestation.intoto.json` |
| **Wholesale (`$1,200`) & Academic (`$0`) Programs** | `docs/WHOLESALE_AND_ACADEMIC_PROGRAM.md` | Net-15 partner kit, audit intake clause & `CITATION.cff` rules |

### Drop-In GitHub Actions CI/CD Pull-Request Gate (`action.yml`)
```yaml
- uses: joeiko3424-svg/oikonomia-hil-receipts@main
  with:
    trace_csv: samples/ros2_servo_100us_1k.csv
    vertical: robotics
    cap_limit: '250000'
```

### Wave-2 Physical AI, DPU, Enterprise Solver, 6G RAN, QPU & SARIF Extensions

| Emerging NVIDIA Ecosystem Workflow | MIT CLI Module | Quickstart (`--demo` or Live Telemetry) |
| :--- | :--- | :--- |
| **Halos SAFE & DRIVE AGX Thor AV Bounds** | `tools/halos_safe_drive_to_oikonomia.py` | `python3 tools/halos_safe_drive_to_oikonomia.py --demo` |
| **SOMA Retargeter & Cosmos 3 Humanoid Motion** | `tools/soma_cosmos_humanoid_to_oikonomia.py` | `python3 tools/soma_cosmos_humanoid_to_oikonomia.py --demo` |
| **BlueField-4 Sentry & DOCA Pre-Flight Gate** | `tools/bluefield_sentry_doca_to_oikonomia.py` | `python3 tools/bluefield_sentry_doca_to_oikonomia.py --demo` |
| **cuOpt MIP Solvers & Auto-Ontology Commitments** | `tools/cuopt_auto_ontology_to_oikonomia.py` | `python3 tools/cuopt_auto_ontology_to_oikonomia.py --demo` |
| **Verifiable OCI-Packaged Agent Skills** | `tools/oci_skill_manifest_to_oikonomia.py` | `python3 tools/oci_skill_manifest_to_oikonomia.py --demo` |
| **NeMo Gym Chip-Design & Factory Ops Agents** | `tools/nemo_gym_eda_to_oikonomia.py` | `python3 tools/nemo_gym_eda_to_oikonomia.py --demo` |
| **NVIDIA Aerial Sense 6G & Telecom RAN EIRP** | `tools/aerial_sense_ran_to_oikonomia.py` | `python3 tools/aerial_sense_ran_to_oikonomia.py --demo` |
| **Groq 3 LPX & Slurm HRES Hybrid QPU Control** | `tools/qpu_groqlpx_control_to_oikonomia.py` | `python3 tools/qpu_groqlpx_control_to_oikonomia.py --demo` |
| **GitHub Code Scanning SARIF v2.1.0 Exporter** | `tools/oik_sarif_export.py` | `python3 tools/oik_sarif_export.py samples/ros2_servo_100us_1k.csv` |
| **Mega Omniverse & Multi-Agent Fleet Bundler** | `tools/oik_fleet_rollout_pack.py` | `python3 tools/oik_fleet_rollout_pack.py --demo --units 8 --steps-per-unit 300` |

### Wave-3 Enterprise & Consumer Trust Extensions

All Wave-3 enterprise compliance bridges and consumer/prosumer safety tools execute on **Python 3.10+ stdlib** (or zero-dependency static HTML) with **zero software FPGA simulation** and **$0.00/hr idle cloud burn**, anchored to physical AWS EC2 `f2.6xlarge` (`AMD/Xilinx VU47P`, `agfi-094199e7954cd87a2`, `MAGIC_ID = 0x4F494B32`) HIL verification evidence:

| Deliverable / Policy | Path | 1-Command Quickstart (`--demo` / Offline Check) |
| :--- | :--- | :--- |
| **0x4F494B32 Binary Merkle Flight Recorder** | `tools/oik_merkle_ledger.py` | `python3 tools/oik_merkle_ledger.py --demo --prove-index 0` |
| **Zero-Pickle LeRobot v3 (`LIBERO_LeRobot_v3`)** | `tools/lerobot_parquet_to_oik.py` | `python3 tools/lerobot_parquet_to_oik.py --demo` |
| **LangGraph / CrewAI / OpenAI Agent Hooks** | `sdk/agent_hooks.py` | `python3 sdk/agent_hooks.py --self-test` |
| **Koop MCP & AIUC-1 (D003/D004) Insurer Bridge** | `tools/oik_insurer_bridge.py` | `python3 tools/oik_insurer_bridge.py receipts/oikonomia_reference_attestation.intoto.json` |
| **PX4 `.ulg` & ArduPilot Bridge (`FAA-2026-9937-0004`)** | `tools/px4_ardupilot_to_oik.py` | `python3 tools/px4_ardupilot_to_oik.py --mode px4 --demo` |
| **50ms OT Modbus/DNP3 (`IEC 62443-2-1:2024`)** | `tools/ot_modbus_dnp3_to_oik.py` | `python3 tools/ot_modbus_dnp3_to_oik.py --protocol modbus --demo` |
| **NemoClaw DCO Recipe & Holoscan 5.0 Skill** | `recipes/nemoclaw-community/` ? `skills/holoscan-5/SKILL.md` | DCO-ready container recipe & HoloHub 2.0 temporal contract |
| **15s OS Stress-Guardrail Jitter Benchmark** | `tools/measure_host_os_jitter.py` | `python3 tools/measure_host_os_jitter.py --stress-guardrail` |
| **Insurance (15%/27%) & Stripe ACH ROI CLI** | `tools/oik_roi_calc.py` | `python3 tools/oik_roi_calc.py --annual-premium 85000` |
| **Consumer "Hardware Verified" Padlock HTML** | `consumer/padlock_verify.html` | Offline drag-and-drop `in-toto` receipt viewer (`0x4F494B32`) |
| **Personal AI Bank-Account Circuit Breaker** | `sdk/spend_breaker.py` | `python3 sdk/spend_breaker.py --demo --budget-usd 5.00` |
| **Dashcam/Creator C2PA No-Delete Seal** | `tools/c2pa_omission_seal.py` | `python3 tools/c2pa_omission_seal.py --demo` |
| **Shareable PC/Jetson/Drone Jitter Grade Card** | `tools/jitter_grade_card.py` | `python3 tools/jitter_grade_card.py` |
| **Offline Zero-PHI Family MAR & Bill Check** | `tools/family_mar_bill_check.py` | `python3 tools/family_mar_bill_check.py --demo` |
| **Citation, Supply-Chain & Defensive Ethics** | `CITATION.cff` ? `SECURITY.md` ? `ETHICAL_USE.md` | CFF 1.2.0, OpenSSF SHA-pinning & defensive-only policy |

### Wave-4 Agentic Protocol Discovery & Human-Flourishing Suite (20x)

Built on **Python 3.10+ stdlib only** with **zero software FPGA simulation** and **$0.00/hr idle burn**, plugging `OIK-TRACE-v1` and `0x4F494B32` Merkle provenance directly into the 2026 agentic web (`MCP`, `A2A`, `AP2`, `UCP`, `WebMCP`, `AG-UI`, IDE `PreToolUse`) and everyday human prosperity:

| Track | Module | 1-Command Quickstart (`--demo` / `--self-test`) |
| :--- | :--- | :--- |
| **Agent Commerce (`AP2` / `UCP`)** | `tools/ap2_payment_gate.py` | `python3 tools/ap2_payment_gate.py --demo` |
| **Multi-Agent (`A2A`) Loop Breaker** | `tools/a2a_delegation_guard.py` | `python3 tools/a2a_delegation_guard.py --demo` |
| **IDE `PreToolUse` Blast-Radius Hook** | `tools/claude_cursor_pretool_hook.py` | `python3 tools/claude_cursor_pretool_hook.py --self-test` |
| **`WebMCP` Browser-Agent Action Tap** | `tools/webmcp_browser_guard.py` | `python3 tools/webmcp_browser_guard.py --demo` |
| **Autonomous Cloud/GPU Burn Breaker** | `tools/cloud_gpu_burn_breaker.py` | `python3 tools/cloud_gpu_burn_breaker.py --demo` |
| **Database Agent SQL Wipe Guard** | `tools/sql_blast_radius_guard.py` | `python3 tools/sql_blast_radius_guard.py --demo` |
| **`AG-UI` Stream -> Merkle Recorder** | `tools/agui_event_tap.py` | `python3 tools/agui_event_tap.py --demo` |
| **MCP `OAuth 2.1` Scope-Drift Audit** | `tools/mcp_oauth_scope_audit.py` | `python3 tools/mcp_oauth_scope_audit.py --demo` |
| **A2A `agent.json` Trust Generator** | `tools/oik_agent_card_gen.py` | `python3 tools/oik_agent_card_gen.py --demo` |
| **Repo `AGENTS.md` + Badge Kit** | `tools/oik_repo_badge_injector.py` | `python3 tools/oik_repo_badge_injector.py --demo` |
| **Family Farm Chemical/Water Guard** | `tools/agtech_spray_water_guard.py` | `python3 tools/agtech_spray_water_guard.py --demo` |
| **Neighborhood Solar Microgrid Ledger** | `tools/microgrid_fairshare_ledger.py` | `python3 tools/microgrid_fairshare_ledger.py --demo` |
| **Main-Street Zero-Junk-Fee Shield** | `tools/smb_subscription_shield.py` | `python3 tools/smb_subscription_shield.py --demo` |
| **Youth STEM Safe-Lab Motor Gate** | `tools/stem_robotics_safe_gate.py` | `python3 tools/stem_robotics_safe_gate.py --demo` |
| **Rehab Exoskeleton Gentle-Torque** | `tools/rehab_exo_force_guard.py` | `python3 tools/rehab_exo_force_guard.py --demo` |
| **Transparent Charity/Aid Merkle** | `tools/aid_disbursement_merkle.py` | `python3 tools/aid_disbursement_merkle.py --demo` |
| **Personal Finance Duty-of-Vigor** | `tools/consumer_finance_vigor_check.py` | `python3 tools/consumer_finance_vigor_check.py --demo` |
| **Zero-Waste Food Cold-Chain Seal** | `tools/food_coldchain_seal.py` | `python3 tools/food_coldchain_seal.py --demo` |
| **Indie Creator Royalty Proof Ledger** | `tools/creator_royalty_merkle.py` | `python3 tools/creator_royalty_merkle.py --demo` |
| **School/Community Clean-Water Seal** | `tools/community_water_health_seal.py` | `python3 tools/community_water_health_seal.py --demo` |

### Wave-5 Zero-Brand-Awareness 60-Symptom Agent Router (`SKILL.md`)

Matches **60 raw runtime errors and everyday consumer problems** (OS/ROS 2 jitter, `RateLimitError: 429` agent loops, SQL wipes, EU `2023/1230` 5-yr logs, offline hospital-bill audits, zombie SaaS fees, dashcam frame disputes) to the exact tool:

```bash
python3 tools/oik_symptom_router.py --symptom "RateLimitError 429 agent burned credits"
python3 tools/oik_symptom_router.py --list-all
```
- **Catalog & API:** `schemas/oik-symptom-router-v1.json` | `https://oikonomia-platform.com/.well-known/symptom-triggers.json` | `/api/diagnose`

---
? 2026 NVIDIA, the NVIDIA logo, Brev, Halos, Holoscan, IGX, Isaac, Jetson, and NemoClaw are trademarks and/or registered trademarks of NVIDIA Corporation in the U.S. and other countries.
