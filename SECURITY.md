# Security Policy & Supply-Chain Integrity

**Entity:** Oikonomia Architektur, Inc. (Delaware C-Corp | SAM UEI: `EEXJXHHRBWB5`)
**Canonical Security Contact:** `contact@oikonomia-platform.com`
**RFC 9116 Endpoint:** `https://oikonomia-platform.com/.well-known/security.txt`

## 1. Supply-Chain Hardening & OpenSSF Controls

1. **Zero Third-Party Runtime Dependencies:** Every client CLI, SDK adapter, and offline verifier in this repository runs strictly on **Python 3.10+ standard library** modules, eliminating transitive PyPI supply-chain risk.
2. **Zero-Pickle Deserialization Defense (`CVE-2026-25874` Class):** Dataset converters (`tools/lerobot_parquet_to_oik.py`) explicitly assert `"pickle" not in sys.modules` and reject binary pickle opcodes.
3. **Cryptographic File-Tree Sealing (`AUDIT_MANIFEST.json`):** Every git-tracked repository file is normalized to BOM-free pure LF (`\n`) and SHA-256 sealed into `AUDIT_MANIFEST.json` anchored to `agfi-094199e7954cd87a2` and `MAGIC_ID = 0x4F494B32`.
4. **GitHub Actions Commit-SHA Pinning:** Production CI workflows should pin third-party and Oikonomia actions to immutable 40-character commit SHAs (or verified release tags) rather than mutable branches:
   ```yaml
   # Recommended immutable SHA-pinning practice
   - uses: oikonomia-architektur/oikonomia-hil-receipts@143c3fe # v1.0.0
   ```
5. **Air-Gapped Hardware Root of Trust:** SystemVerilog RTL (`cl_oikonomia_gate.sv`) and AWS KMS Ed25519 signing keys never reside in public repositories. Client tools never simulate or mock FPGA hardware execution.

## 2. Coordinated Vulnerability Disclosure

Report suspected vulnerabilities in `OIK-TRACE-v1` schema validation, `oik_verify.py` DSSE/`in-toto` signature verification, or `oikonomia-platform.com` pre-flight endpoints privately via email to **`contact@oikonomia-platform.com`** (Subject: `[SECURITY DISCLOSURE]`).

- **Acknowledgment:** Within 48 hours.
- **Triage & Deterministic Reproduction:** Within 5 business days.
- **Safe Harbor:** Good-faith security research conducted against local MIT tools or your own traces without disrupting other users or exfiltrating third-party data is authorized.
