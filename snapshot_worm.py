#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
snapshot_worm.py — Snapshot imutável + ledger append
"""
from __future__ import annotations
import os, tarfile, hashlib, time, json
from typing import List

async def make_snapshot(paths: List[str], out_dir: str = "/root/worm") -> str:
    os.makedirs(out_dir, exist_ok=True)
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    tarpath = os.path.join(out_dir, f"snapshot_{ts}.tar.gz")
    with tarfile.open(tarpath, "w:gz") as tar:
        for p in paths:
            if os.path.exists(p):
                tar.add(p, arcname=os.path.basename(p))
    return await tarpath

async def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return await h.hexdigest()

async def append_ledger(tarpath: str, ledger: str = "/root/teis_worm.log", meta: dict | None = None) -> str:
    h = sha256_file(tarpath)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "snapshot": tarpath, "sha256": h}
    if meta: rec.update(meta)
    os.makedirs(os.path.dirname(ledger), exist_ok=True)
    with open(ledger, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return await h