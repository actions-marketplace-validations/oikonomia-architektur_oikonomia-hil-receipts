"""
Zero-dependency OIK-TRACE-v1 emitter for AI agents, ROS 2, and MCP tools.
"""
import json
import time
from pathlib import Path


class OikTraceEmitter:
    def __init__(self, out_dir: str = "./traces"):
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self._last_epoch = 0

    def emit(self, cmd_val: int, auth_ok: bool, commit: bool, name: str = "step") -> Path:
        if cmd_val < 0:
            raise ValueError("cmd_val must be non-negative uint64")

        epoch = max(time.time_ns(), self._last_epoch + 1)
        self._last_epoch = epoch

        payload = {
            "$schema": "https://oikonomia-platform.com/schemas/oik-trace/v1.0.0.json",
            "cmd_val": int(cmd_val),
            "cmd_epoch": epoch,
            "auth_ok": 1 if auth_ok else 0,
            "commit_flag": 1 if commit else 0,
        }

        out_path = self.out_dir / f"{name}.{epoch}.oik-trace.json"
        out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return out_path
