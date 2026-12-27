"""
Oikonomia Engine A Metered Verification Gateway
Dependencies: fastapi, uvicorn, pydantic
"""
import hashlib
import json
import time
from typing import Literal
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Oikonomia Engine A Verification API", version="1.0.0")

# Replace with Redis/Postgres + Stripe metered billing in production
API_KEYS = {
    "oik_live_demo_key": {"org": "design-partner-01", "quota_frames": 1_000_000, "used": 0}
}

AGFI_ID = "agfi-094199e7954cd87a2"
MAGIC_ID = "0x4F494B32"


class OikTraceFrame(BaseModel):
    cmd_val: int = Field(..., ge=0, description="Scaled uint64 magnitude")
    cmd_epoch: int = Field(..., ge=0, description="Strictly monotonic timestamp/nonce")
    auth_ok: Literal[0, 1]
    commit_flag: Literal[0, 1]


class BatchVerifyRequest(BaseModel):
    vertical: Literal["robotics", "agent", "clinical", "finance"]
    frames: list[OikTraceFrame] = Field(..., min_length=1, max_length=10_000)


def _dispatch_to_engine_a(frames: list[OikTraceFrame]) -> tuple[bool, str]:
    """
    Swap this stub with your PCIe/DMA call to agfi-094199e7954cd87a2 (1,110 ns p50).
    Returns (passed, receipt_sha256).
    """
    last_epoch = -1
    for f in frames:
        if f.cmd_epoch <= last_epoch or (f.commit_flag == 1 and f.auth_ok == 0):
            return False, ""
        last_epoch = f.cmd_epoch

    canonical = json.dumps([f.model_dump() for f in frames], sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(f"{AGFI_ID}:{MAGIC_ID}:{canonical}".encode()).hexdigest()
    return True, digest


@app.post("/v1/verify")
def verify_batch(req: BatchVerifyRequest, x_oikonomia_key: str = Header(...)):
    account = API_KEYS.get(x_oikonomia_key)
    if not account:
        raise HTTPException(status_code=401, detail="Invalid X-Oikonomia-Key")

    frame_count = len(req.frames)
    if account["used"] + frame_count > account["quota_frames"]:
        raise HTTPException(status_code=402, detail="Frame quota exceeded; upgrade tier")

    passed, receipt_hash = _dispatch_to_engine_a(req.frames)
    account["used"] += frame_count

    return {
        "status": "PASS" if passed else "HALT",
        "agfi_id": AGFI_ID,
        "magic_id_hex": MAGIC_ID,
        "vertical": req.vertical,
        "frames_verified": frame_count,
        "receipt_sha256": receipt_hash,
        "verified_at_unix": int(time.time()),
        "quota_remaining": account["quota_frames"] - account["used"],
    }
