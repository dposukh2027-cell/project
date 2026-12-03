import json
from pathlib import Path
from collections import Counter


def main():
    path = Path("logs/app.jsonl")
    rows = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    print(json.dumps({
        "events": len(rows),
        "by_event": dict(Counter(row.get("event") for row in rows)),
        "cache_hits": sum(row.get("event") == "cache_hit" for row in rows),
        "invalid_outputs": sum(row.get("event") == "invalid_output" for row in rows),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
