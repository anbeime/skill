#!/usr/bin/env python3
"""Sentence, paragraph, emoji and question statistics: gold posts vs a draft.

    python3 scripts/voice_stats.py --draft draft.md                 # gold/ from memory
    python3 scripts/voice_stats.py --draft draft.md --gold a.md b.md
    python3 scripts/voice_stats.py --draft - < draft.md --json

Standard library only and deterministic: the same files give the same output,
which is why the judge uses it as its fixed half. Gold posts come from
`--gold` files, or from `gold/` in the author's memory (`--memory`, else the
documented lookup order in references/memory.md).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib import memory, voice_stats  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--draft", required=True, help="draft file, or - for stdin")
    ap.add_argument("--gold", nargs="*", help="gold post files (default: gold/ in memory)")
    ap.add_argument("--memory", help="memory folder (default: the documented lookup)")
    ap.add_argument("--plugin-data", default="", help="the CLAUDE_PLUGIN_DATA path the skill text shows")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    draft = sys.stdin.read() if args.draft == "-" else Path(args.draft).read_text(encoding="utf-8")
    if args.gold:
        gold = [Path(p).read_text(encoding="utf-8") for p in args.gold]
    else:
        if args.memory:
            root = Path(args.memory).expanduser()
            if not root.is_dir():
                raise SystemExit(f"--memory {args.memory}: no such folder")
            print(f"memory: {root.resolve()}", file=sys.stderr)
        else:
            loc = memory.resolve(plugin_data=args.plugin_data or os.getenv("CLAUDE_PLUGIN_DATA", ""))
            print(loc.banner(), file=sys.stderr)
            root = loc.path if loc.exists else None
        gold = memory.gold_posts(root, limit=memory.load_settings(root)["gold_keep"]) if root else []
    report = voice_stats.compare(gold, draft)
    if args.json:
        print(json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False))
    else:
        print(voice_stats.render(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
