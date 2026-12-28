#!/usr/bin/env python3
"""Build the clean-context judge brief, and read the judge's verdict back.

    python3 scripts/judge.py prompt --draft draft.md > brief.txt
    python3 scripts/judge.py check --verdict answer.txt --round 2

`prompt` writes everything a judge with no other context needs: the active
rules from rubric.md, the newest gold posts, the statistics, and the draft.
Hand it to a fresh subagent, a separate `codex exec`, or paste it into a new
chat. `check` parses the JSON answer and applies the pass rule and the round
cap (profile.md settings; at most 3 rounds). Severity comes from rubric.md,
not from the judge. Exit code 0 = ship, 1 = revise, 2 = hand the draft back
to the author with the open issues, 3 = the answer held no verdict JSON (run
the same round again).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib import judge, memory  # noqa: E402


def _root(arg, plugin_data=""):
    """The memory folder, announced on stderr. A --memory path that does not
    exist is an error: judging against an empty rubric would pass nearly
    anything, silently."""
    if arg:
        root = Path(arg).expanduser()
        if not root.is_dir():
            raise SystemExit(f"--memory {arg}: no such folder")
        print(f"memory: {root.resolve()}", file=sys.stderr)
        return root
    loc = memory.resolve(plugin_data=plugin_data or os.getenv("CLAUDE_PLUGIN_DATA", ""))
    print(loc.banner(), file=sys.stderr)
    return loc.path if loc.exists else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prompt", help="print the judge brief")
    p.add_argument("--draft", required=True, help="draft file, or - for stdin")
    p.add_argument("--memory")
    p.add_argument("--plugin-data", default="", help="the CLAUDE_PLUGIN_DATA path the skill text shows")
    c = sub.add_parser("check", help="apply the pass rule and round cap to a verdict")
    c.add_argument("--verdict", required=True, help="the judge's answer, or - for stdin")
    c.add_argument("--round", type=int, required=True, help="which round this verdict is (1-based)")
    c.add_argument("--memory")
    c.add_argument("--plugin-data", default="", help="the CLAUDE_PLUGIN_DATA path the skill text shows")
    args = ap.parse_args(argv)

    root = _root(args.memory, args.plugin_data)
    settings = memory.load_settings(root)
    if args.cmd == "prompt":
        draft = sys.stdin.read() if args.draft == "-" else Path(args.draft).read_text(encoding="utf-8")
        rules = memory.rubric_rules(root) if root else []
        gold = memory.gold_posts(root, limit=settings["gold_keep"]) if root else []
        print(judge.build_prompt(draft, rules, gold, settings))
        return 0

    text = sys.stdin.read() if args.verdict == "-" else Path(args.verdict).read_text(encoding="utf-8")
    loop = judge.JudgeLoop(settings)
    try:
        verdict = judge.parse_verdict(text, memory.rubric_rules(root) if root else [])
    except ValueError as e:
        # No usable verdict is not a pass and not a free extra round.
        at_cap = args.round >= loop.max_rounds
        print(json.dumps({"action": "hand_to_author" if at_cap else "judge_again",
                          "round": args.round, "error": str(e)}, indent=1))
        return 2 if at_cap else 3
    # Earlier rounds failed, or we would not be here; replay them as failures.
    filler = {"issues": [{"rule": "general", "severity": "severe", "quote": "", "fix": ""}]}
    for _ in range(min(args.round, loop.max_rounds) - 1):
        loop.record(filler)
    if args.round > loop.max_rounds:
        print(json.dumps({"action": "hand_to_author", "round": args.round,
                          "max_rounds": loop.max_rounds,
                          "note": "past the round cap: no more judge passes"}, indent=1))
        return 2
    result = loop.record(verdict)
    result.update({"score": verdict["score"], "voice": verdict["voice"], "top_fixes": verdict["top_fixes"]})
    print(json.dumps(result, indent=1, ensure_ascii=False))
    return {"ship": 0, "revise": 1, "hand_to_author": 2}[result["action"]]


if __name__ == "__main__":
    raise SystemExit(main())
