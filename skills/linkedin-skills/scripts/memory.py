#!/usr/bin/env python3
"""Where the author's memory is, and which Voice Profile and Story Bank count.

    python3 scripts/memory.py where --plugin-data "${CLAUDE_PLUGIN_DATA}"
    python3 scripts/memory.py init  --plugin-data "${CLAUDE_PLUGIN_DATA}"

`where` prints the memory folder (the order in references/memory.md), the
Voice Profile and Story Bank a skill should read, and the paths a new one is
written to. `init` creates the folder from memory.example/ when it does not
exist yet. Standard library only, and it loads lib/memory.py by path, so it
runs before `pip install -r requirements.txt` too. Pass --plugin-data exactly
as the skill text shows it: left as a literal `${...}` (outside a Claude Code
plugin) it is ignored.
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _memory():
    spec = importlib.util.spec_from_file_location("bundle_memory", ROOT / "lib" / "memory.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses resolve the module by name
    spec.loader.exec_module(mod)
    return mod


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("where", "init"))
    ap.add_argument("--plugin-data", default="", help="the value of ${CLAUDE_PLUGIN_DATA}, if any")
    ap.add_argument("--cwd", default=None, help="working folder (default: the current one)")
    args = ap.parse_args(argv)

    memory = _memory()
    here = Path(args.cwd or Path.cwd()).resolve()
    if (here == ROOT or ROOT in here.parents) and not (ROOT / ".git").exists():
        # The lookup starts in the current folder. Inside an installed bundle
        # that is the plugin cache, which every update replaces.
        print("warning: running inside the bundle folder; run this from the user's "
              "working folder, or ./<platform>-memory/ there is never found", file=sys.stderr)
    loc = memory.resolve(cwd=Path(args.cwd) if args.cwd else None, plugin_data=args.plugin_data)
    if args.cmd == "init":
        if not loc.exists:
            try:
                memory.init(loc.path)
            except ValueError as e:
                print(f"refused: {e}", file=sys.stderr)
                return 2
            loc = memory.resolve(cwd=Path(args.cwd) if args.cwd else None, plugin_data=args.plugin_data)
            print(f"created {loc.path} from memory.example/")
    print(loc.banner())
    root = loc.path if loc.exists else None
    files = [("voice-profile", memory.voice_profile_path(root), memory.profile_target(loc.path))]
    if (ROOT / "references" / "story-bank.md").is_file():  # bundles without a Story Bank skip it
        files.append(("story-bank", memory.story_bank_path(root), memory.story_bank_target(loc.path)))
    for label, read, write in files:
        filled = memory.is_filled(read)
        print(f"{label} (read): {read} [{'filled' if filled else 'not filled'}]")
        print(f"{label} (write): {write}")
        if filled and read != write:
            # An old copy (references/ or an earlier installed version): still
            # read, but the next update may remove it. Offer to move it.
            print(f"  move it: copy {read} to {write} (run `init` first) so updates cannot lose it")
    if not loc.exists:
        print("the folder does not exist yet: run `init` before writing")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
