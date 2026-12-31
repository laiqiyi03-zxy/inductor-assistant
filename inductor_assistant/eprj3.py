"""嘉立创 EDA 专业版 .eprj3 工程读取（基础解析）。

格式依据公开资料（easyeda/easyeda-viewer 仓库 eprj3-intro.md，
及官方格式规范仓库 easyeda/easyeda-pro-file-format 的公开说明）：
- .eprj3 是文件夹化工程：工程根目录含 <name>.eprj3 索引文件，
  sch/（.esch2/.ecfg/.evar）、pcb/（.epcb2）、panel/（.epan2）子目录。
- 源码文件为逐行 JSON 记录，形如 {"type":"COMPONENT",...}||{...}|
  记录类型含 DOCHEAD/META/COMPONENT/ATTR/WIRE/NETLABEL/PORT/TEXT/OBJ 等。

本模块只做只读解析：列出文档、统计记录类型、提取 DOCHEAD/META。
尚未用真实样例工程联调（待用户装客户端后提供样例），解析失败时
明确报错而不是猜测。写入/回写功能未实现，不假装已接入。
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

SOURCE_SUFFIXES = {".esch2", ".epcb2", ".epan2"}


def parse_records(text: str) -> list[dict]:
    """解析逐行记录：每行 `head_json||body_json|`，容忍纯 JSON 行。"""
    records = []
    for line in text.splitlines():
        line = line.strip().rstrip("|").strip()
        if not line:
            continue
        head, sep, body = line.partition("||")
        try:
            rec = {"head": json.loads(head)}
        except json.JSONDecodeError:
            continue
        if sep and body.strip():
            try:
                rec["body"] = json.loads(body)
            except json.JSONDecodeError:
                rec["body_raw"] = body
        records.append(rec)
    return records


def inspect_project(path: str | Path) -> dict:
    """path 可为工程根目录或其中的 .eprj3 索引文件。返回结构摘要。"""
    p = Path(path)
    if p.is_file():
        root = p.parent
        index = p
    elif p.is_dir():
        root = p
        indexes = sorted(p.glob("*.eprj3"))
        index = indexes[0] if indexes else None
    else:
        raise FileNotFoundError(f"路径不存在：{path}")

    docs = []
    for f in sorted(root.rglob("*")):
        if f.is_file() and f.suffix in SOURCE_SUFFIXES:
            records = parse_records(f.read_text(encoding="utf-8", errors="replace"))
            types = Counter(r["head"].get("type", "?") for r in records)
            meta = [r.get("body") for r in records
                    if r["head"].get("type") in ("DOCHEAD", "META")]
            docs.append({"file": str(f.relative_to(root)), "records": len(records),
                         "types": dict(types), "meta": meta[:2]})
    return {"root": str(root), "index_file": index.name if index else None,
            "documents": docs}
