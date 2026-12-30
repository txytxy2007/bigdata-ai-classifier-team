# -*- coding: utf-8 -*-
"""打包学习通提交压缩包（排除临时探测文件与无关大体积目录）。"""
import os
import zipfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP = "第13组_智联新媒体运营_分类器建模与评测"
OUT = os.path.join(BASE, TOP + ".zip")
EXCLUDE_DIRS = {"__pycache__", ".venv", "node_modules", "blind_evidence"}
EXCLUDE_FILES = {"_probe.jsonl", "zp_verify.png", "zp_after_click.png"}

count = 0
with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for root, dirs, files in os.walk(BASE):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS and d != os.path.basename(BASE)]
        for fn in files:
            if fn in EXCLUDE_FILES or fn.endswith(".zip") or fn.startswith("~$"):
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, BASE)
            z.write(full, os.path.join(TOP, rel))
            count += 1
print(f"WROTE {OUT} files={count} size={os.path.getsize(OUT)} bytes")
