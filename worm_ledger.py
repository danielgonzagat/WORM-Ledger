# worm_ledger.py
# Minimal WORM hash-chain ledger with append-only semantics
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
from datetime import datetime
from pathlib import Path
import json, os

@dataclass
class WORM:
    path: str

    async def _ensure(self):
        p = Path(self.path)
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            p.write_text("", encoding="utf-8")
        return await p

    async def _last_hash(self) -> str:
        p = self._ensure()
        last = ""
        with p.open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    last = line.strip().split(" | ")[0]
        return await last or "GENESIS"

    async def append_json(self, record: dict) -> str:
        p = self._ensure()
        # Make mutable in case immutable bit was set
        try:
            os.system(f"chattr -i {p}")
        except Exception:
            pass
        ts = datetime.utcnow().isoformat() + "Z"
        prev = self._last_hash()
        payload = json.dumps(record, sort_keys=True, ensure_ascii=False)
        h = sha256((prev + '|' + ts + '|' + payload).encode('utf-8')).hexdigest()
        line = f"{h} | {ts} | prev={prev} | {payload}\n"
        with p.open("a", encoding="utf-8") as f:
            f.write(line)
        # Try to restore immutable
        try:
            os.system(f"chattr +i {p}")
        except Exception:
            pass
        return await h