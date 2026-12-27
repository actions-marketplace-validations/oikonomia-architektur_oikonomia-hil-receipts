FROM python:3.11-slim

LABEL org.opencontainers.image.title="Oikonomia Layer-0 NemoClaw & OpenShell Pre-Flight Recipe"
LABEL org.opencontainers.image.description="Zero-dependency OIK-TRACE-v1 agent spend/action normalizer and offline in-toto receipt verifier (zero FPGA simulation)."
LABEL org.opencontainers.image.url="https://oikonomia-platform.com/silicon#oik-browser-gate"
LABEL org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /workspace
COPY schemas/ ./schemas/
COPY receipts/ ./receipts/
COPY sdk/ ./sdk/
COPY tools/nemoclaw_mcp_to_oikonomia.py tools/oik_smoke.py tools/oik_verify.py tools/oik_merkle_ledger.py ./tools/

RUN useradd --create-home --uid 10001 oikrunner && chown -R oikrunner:oikrunner /workspace
USER oikrunner

CMD ["sh", "-c", "python3 tools/nemoclaw_mcp_to_oikonomia.py --demo --out /tmp/nc_1k.csv && python3 tools/oik_smoke.py /tmp/nc_1k.csv --vertical agent --out /tmp/nc_smoke.json && python3 tools/oik_verify.py receipts/oikonomia_reference_attestation.intoto.json --trace receipts/oikonomia_multivertical_silicon_receipt.json && rm -f /tmp/nc_1k.csv /tmp/nc_smoke.json"]
