"""Markdown tables of every submitted Meshy operation in the workspace, oldest first, with the running credit
total, and the prompt of every text operation.

Run: uv run --no-project python assets/meshy/tools/meshy_log.py [/workspaces/reso-world/worlds/asakusa01-meshy]

Credits follow the official price list checked on 2026-10-11 (https://docs.meshy.ai/en/api/pricing): meshy-6
preview 20, refine (2K/4K) 10. A FAILED or CANCELED task is charged 0 (Meshy reports 0 consumed credits).
The journal (``.resoloop/meshy-cli/operations/*.json``) gives the submission time of each operation.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

BUDGET = 900
PRICE = {"text": 20, "refine": 10}
JST = timezone(timedelta(hours=9))


def main() -> None:
    ws = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspaces/reso-world/worlds/asakusa01-meshy")
    started = {}
    for journal in (ws / ".resoloop" / "meshy-cli" / "operations").glob("*.json"):
        record = json.loads(journal.read_text(encoding="utf-8"))
        if record.get("task_id"):
            started[record["operation_id"]] = record["started_at"]
    rows = []
    for path in (ws / "content" / "generated" / "meshy").glob("*/operation.json"):
        op = json.loads(path.read_text(encoding="utf-8"))
        if not op["task"]["task_id"] or op["task"]["task_id"].startswith("offline"):
            continue
        status = op["task"]["status"] or op["stage"]
        credits = 0 if status in {"FAILED", "CANCELED"} else PRICE[op["kind"]]
        rows.append((started.get(op["operation_id"], ""), path.parent.name, op["kind"], op["task"]["task_id"],
                     status, op["downloads"]["state"], credits))
    rows.sort()
    print("| 送信（JST） | operation | 種類 | task ID | 状態 | download | クレジット | 累計 | 残り |")
    print("|---|---|---|---|---|---|---|---|---|")
    total = 0
    for when, name, kind, task, status, downloads, credits in rows:
        total += credits
        stamp = datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone(JST).strftime("%m-%d %H:%M:%S") if when else ""
        print(f"| {stamp} | `{name}` | {kind} | `{task}` | {status} | {downloads} | {credits} | {total} | {BUDGET - total} |")
    print(f"\n合計 {len(rows)} 件、{total} クレジット（上限 {BUDGET}、残り {BUDGET - total}）")
    print("\n## 送った prompt（text の操作）\n")
    print("| operation | prompt |")
    print("|---|---|")
    for when, name, kind, *_ in rows:
        if kind == "text":
            op = json.loads((ws / "content" / "generated" / "meshy" / name / "operation.json").read_text(encoding="utf-8"))
            print(f"| `{name}` | {op['request']['payload']['prompt']} |")
    print("\nrefine は texture_prompt を送っていない（preview の prompt を引き継ぐ）。")


if __name__ == "__main__":
    main()
