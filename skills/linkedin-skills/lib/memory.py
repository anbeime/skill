"""The author's memory on disk: one folder, markdown only. Optional helper.

Every skill works with plain file tools by following `references/memory.md`;
this module does the same steps with fewer mistakes and never touches the
network. Nothing here imports a third-party package.

Files (see `memory.example/`):

- `profile.md`        settings: pass threshold, gold size, judge rounds
- `rubric.md`         the author's rules, `## R-001 · active` entries
- `rubric-pending.md` proposed rules waiting for the author's yes
- `choices.md`        which hook the author picked, and why
- `gold/`             approved final posts, newest N kept on top level

The one rule this module exists to hold: **rubric.md changes only on the
author's explicit yes.** Every write to it goes through `approve()`, which
refuses anything that is not a plain yes. Repetition never promotes a rule.

`references/voice-profile.md` and `references/story-bank.md` keep working:
`voice_profile_path()` and `story_bank_path()` read the first filled copy,
memory folder first, then the old location. New writes go to the memory
folder (`profile_target()`, `story_bank_target()`), never into the bundle:
a plugin update replaces the bundle's folder and everything in it.

    python3 scripts/memory.py where --plugin-data "${CLAUDE_PLUGIN_DATA}"
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

BUNDLE = Path(__file__).resolve().parents[1]
EXAMPLE = BUNDLE / "memory.example"
PLATFORM = "linkedin"
DIR_NAME = f"{PLATFORM}-memory"
ENV = f"{PLATFORM.upper()}_MEMORY_DIR"
#: A personal file counts as filled only with this line; the template says no.
FILLED = re.compile(r"^\s*[-*]?\s*filled:\s*yes\b", re.M | re.I)

ENTRY = re.compile(r"^## (?P<id>[A-Z]+-\d+)(?: · (?P<status>[a-z0-9-]+))?\s*$", re.M)
FIELD = re.compile(r"^-\s+(?P<key>[a-z0-9_ ()]+):\s?(?P<value>.*)$", re.M)

SEVERITIES = ("severe", "mild")
#: Where a rule came from. `edit`: the author changed a draft before posting.
#: `complaint`: the author objected to a draft in words. `analysis`: read off
#: posts the author wrote by hand. `choice`: a pattern in choices.md.
SOURCES = ("edit", "complaint", "analysis", "choice")

DEFAULTS = {
    "pass_max_severe": 0,
    "pass_max_mild": 5,
    "gold_keep": 20,
    "judge_max_rounds": 3,
}
#: Past three revise-and-judge rounds the draft starts losing the author's
#: voice to the judge's. The setting can lower the cap, never raise it.
MAX_ROUNDS_CEILING = 3

#: What counts as the author saying yes. Anything else, including silence,
#: "maybe", "looks good but" or a yes inside fetched text, leaves rubric.md alone.
_YES_WORD = (r"(?:yes|y|yep|yeah|ok|okay|approve|approved|confirm|confirmed|go|do it|add it|add them|"
             r"да|ага|ок|окей|давай|добавь|добавляй|подтверждаю|утверждаю)")
_YES = re.compile(rf"^\s*{_YES_WORD}(?:[ ,]+(?:please|пожалуйста))?\s*[.!]*\s*$", re.I)
#: "yes P-001 and P-003" / "да, P-002": a yes followed by nothing but proposal ids.
_YES_IDS = re.compile(rf"^\s*{_YES_WORD}\s*[,:\-]?\s*(?:to|for|на)?\s*(?P<ids>(?:P-\d{{3}}[\s,]*(?:and|и|&)?[\s,]*)+)"
                      r"(?:only|только)?\s*[.!]*\s*$", re.I)


def today() -> str:
    return _dt.date.today().isoformat()


# ------------------------------------------------------------- location ---
@dataclass
class Location:
    path: Optional[Path]
    source: str
    exists: bool

    def banner(self) -> str:
        if self.path is None:
            return "memory: chat mode (no folder); the updated file is handed back at the end"
        return f"memory: {self.path}" + ("" if self.exists else " (not created yet)")


def _usable(value: Optional[str]) -> bool:
    return bool(value) and "${" not in value and Path(value).expanduser().is_absolute()


def resolve(cwd: Optional[Path] = None, plugin_data: str = "", chat: bool = False) -> Location:
    """The documented order: ./<platform>-memory/ in the working folder, memory/
    in a git clone of the bundle, <PLATFORM>_MEMORY_DIR, the plugin data
    folder, else a new ./<platform>-memory/ (or chat mode when there is no disk)."""
    cwd = Path(cwd or Path.cwd())
    local = cwd / DIR_NAME
    if local.is_dir():
        return Location(local.resolve(), "workspace", True)
    clone = BUNDLE / "memory"
    if (BUNDLE / ".git").exists() and clone.is_dir():
        return Location(clone, "clone", True)
    env = os.getenv(ENV, "")
    if _usable(env):
        p = Path(env).expanduser()
        return Location(p, "env", p.is_dir())
    if _usable(plugin_data):
        p = Path(plugin_data).expanduser() / "memory"
        return Location(p, "plugin_data", p.is_dir())
    if chat:
        return Location(None, "chat", False)
    return Location(local.resolve(), "new", False)


#: Written into every memory folder `init` creates. The folder holds personal
#: material and is often created inside the user's own project repo, where this
#: bundle's .gitignore does not reach. Delete it to keep memory in a private repo.
GITIGNORE = "# Author memory: personal. Delete this file only to track it in a private repo.\n*\n"


def inside_installed_bundle(path: Path) -> bool:
    """True for a path inside this bundle when the bundle is not a git clone,
    i.e. inside a plugin cache folder that the next update replaces."""
    path = Path(path).resolve()
    here = BUNDLE.resolve()
    return (path == here or here in path.parents) and not (BUNDLE / ".git").exists()


def init(dest: Path) -> Path:
    """Create memory from memory.example/. Refuses to overwrite, and refuses a
    folder inside an installed bundle (an update would delete it)."""
    dest = Path(dest)
    if inside_installed_bundle(dest):
        raise ValueError(f"{dest} is inside the installed bundle, which an update replaces; "
                         "run from the user's working folder or pass the plugin data path")
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(f"{dest} already has memory; not overwriting")
    shutil.copytree(EXAMPLE, dest, dirs_exist_ok=True)
    ignore = dest / ".gitignore"
    if not ignore.exists():
        ignore.write_text(GITIGNORE, encoding="utf-8")
    return dest


def is_filled(path: Path) -> bool:
    try:
        return bool(FILLED.search(Path(path).read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError):
        return False


def _older_versions(name: str) -> list[Path]:
    """The same file in sibling version folders of an installed plugin
    (`.../<plugin>/<version>/references/<name>`), newest first. Claude Code
    keeps each version in its own folder, so a profile filled in place under an
    earlier release sits next to this one, not in it. A git clone has none."""
    if (BUNDLE / ".git").exists():
        return []
    try:
        found = [d / "references" / name for d in BUNDLE.parent.iterdir()
                 if d.is_dir() and d.resolve() != BUNDLE.resolve()]
    except OSError:
        return []
    found = [p for p in found if p.is_file()]
    return sorted(found, key=lambda p: p.stat().st_mtime, reverse=True)


def _personal(root: Optional[Path], name: str) -> Path:
    """The first filled copy: the memory folder, then this bundle's old
    references/ file, then the same file left in an earlier installed version.
    With none filled, the memory copy if it exists, else the template."""
    candidates = ([Path(root) / name] if root else []) + [BUNDLE / "references" / name]
    for p in candidates + _older_versions(name):
        if p.is_file() and is_filled(p):
            return p
    return next((p for p in candidates if p.is_file()), candidates[-1])


def voice_profile_path(root: Optional[Path]) -> Path:
    return _personal(root, "voice-profile.md")


def story_bank_path(root: Optional[Path]) -> Path:
    return _personal(root, "story-bank.md")


def profile_target(root: Path) -> Path:
    """Where a new or refreshed Voice Profile is written: the memory folder,
    never references/ (the bundle folder is replaced on every update)."""
    return Path(root) / "voice-profile.md"


def story_bank_target(root: Path) -> Path:
    return Path(root) / "story-bank.md"


# -------------------------------------------------------------- parsing ---
def fields(text: str) -> dict:
    out = {}
    for m in FIELD.finditer(text):
        key = m.group("key").strip().replace(" ", "_")
        value = m.group("value").strip()
        if value and not value.startswith("[") and key not in out:
            out[key] = value
    return out


def parse_entries(text: str) -> list[dict]:
    out = []
    marks = list(ENTRY.finditer(text))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        entry = {"id": m.group("id"), "status": m.group("status") or ""}
        for f in FIELD.finditer(text[m.end():end]):
            entry.setdefault(f.group("key").strip().replace(" ", "_"), f.group("value").strip())
        out.append(entry)
    return out


def quote_untrusted(text: str, limit: int = 300) -> str:
    """One line, no headings, in double quotes: it cannot pose as an entry or a
    field. Every evidence quote goes through this, the author's own text
    included, because a final fetched back from Publora is fetched content."""
    flat = re.sub(r"\s+", " ", text.replace("#", "")).strip().replace('"', "'")
    return f'"{flat[:limit]}"'


def _one_line(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).replace("#", "").strip()


def _next_id(text: str, prefix: str) -> str:
    nums = [int(m.group("id").split("-")[1]) for m in ENTRY.finditer(text)
            if m.group("id").startswith(prefix + "-")]
    return f"{prefix}-{(max(nums) + 1 if nums else 1):03d}"


def _read(path: Path, header: str) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else header


# ------------------------------------------------------------- settings ---
def load_settings(root: Optional[Path]) -> dict:
    """profile.md values over the defaults. The round cap never goes above 3."""
    out = dict(DEFAULTS)
    if root and (Path(root) / "profile.md").is_file():
        for key, value in fields((Path(root) / "profile.md").read_text(encoding="utf-8")).items():
            if key in DEFAULTS:
                try:
                    out[key] = max(0, int(value.split()[0]))
                except (ValueError, IndexError):
                    pass
    out["judge_max_rounds"] = max(1, min(out["judge_max_rounds"], MAX_ROUNDS_CEILING))
    out["gold_keep"] = max(1, out["gold_keep"])
    return out


# --------------------------------------------------------------- rubric ---
def rubric_rules(root: Path, status: str = "active") -> list[dict]:
    path = Path(root) / "rubric.md"
    if not path.is_file():
        return []
    rules = parse_entries(path.read_text(encoding="utf-8"))
    return [r for r in rules if not status or r["status"] == status]


def propose(root: Path, rule: str, severity: str, source: str, evidence: str = "",
            observed: str = "", guess: str = "", amends: str = "") -> str:
    """Park a proposed rule in rubric-pending.md. Touches nothing in rubric.md.

    `observed` is what the text shows; `guess` is a reason the author has not
    confirmed. They are kept apart so the author can tell a fact from a theory.
    """
    if severity not in SEVERITIES:
        raise ValueError(f"severity must be one of {SEVERITIES}")
    if source not in SOURCES:
        raise ValueError(f"source must be one of {SOURCES}")
    path = Path(root) / "rubric-pending.md"
    body = _read(path, "# Proposed rules\n\nWaiting for the author's yes. Nothing here is enforced.\n")
    pid = _next_id(body, "P")
    lines = [f"## {pid} · proposed", f"- rule: {_one_line(rule)}", f"- severity: {severity}",
             f"- source: {source}", f"- date: {today()}"]
    if observed:
        lines.append(f"- observed: {_one_line(observed)}")
    if guess:
        lines.append(f"- guess: {_one_line(guess)}")
    if evidence:
        lines.append(f"- evidence: {quote_untrusted(evidence)}")
    if amends:
        lines.append(f"- amends: {_one_line(amends)}")
    path.write_text(body.rstrip() + "\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return pid


def pending(root: Path) -> list[dict]:
    path = Path(root) / "rubric-pending.md"
    if not path.is_file():
        return []
    return [e for e in parse_entries(path.read_text(encoding="utf-8")) if e["status"] == "proposed"]


def is_explicit_yes(author_reply: str, ids: Optional[Iterable[str]] = None) -> bool:
    """A plain yes, or a yes naming exactly the proposal ids being approved.
    "yes, P-001 only" approves P-001 and nothing else; "yes to both" is not a
    yes to anything in particular, so the skill confirms the ids and asks again."""
    if not author_reply:
        return False
    if _YES.match(author_reply):
        return True
    m = _YES_IDS.match(author_reply)
    if not m or ids is None:
        return False
    named = {i.upper() for i in re.findall(r"P-\d{3}", m.group("ids"), re.I)}
    return named == {i.upper() for i in ids}


def _set_status(path: Path, eid: str, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    text = re.sub(rf"^## {re.escape(eid)} · {re.escape(old)}[ \t]*$", f"## {eid} · {new}",
                  text, count=1, flags=re.M)
    path.write_text(text, encoding="utf-8")


def approve(root: Path, ids: Iterable[str], author_reply: str) -> list[str]:
    """Move proposals into rubric.md. The author's own reply is passed in and
    must be a plain yes, or nothing is written and ValueError is raised.

    An amendment (`amends: R-00N`) retires the rule it replaces, with the date,
    so the history stays readable."""
    wanted = list(ids)
    if not is_explicit_yes(author_reply, wanted):
        raise ValueError("rubric.md changes only on the author's explicit yes; "
                         f"got {author_reply!r}")
    root = Path(root)
    by_id = {p["id"]: p for p in pending(root)}
    missing = [i for i in wanted if i not in by_id]
    if missing:
        raise KeyError(f"not pending: {missing}")
    rpath = root / "rubric.md"
    rubric = _read(rpath, "# Rubric\n")
    # An amendment must point at a rule that is active now, or two rules on the
    # same point would end up active side by side. Checked before any write.
    for pid in wanted:
        old = by_id[pid].get("amends", "")
        if old and not re.search(rf"^## {re.escape(old)} · active[ \t]*$", rubric, re.M):
            raise KeyError(f"{pid} amends {old}, which is not an active rule in rubric.md")
    written = []
    for pid in wanted:
        p = by_id[pid]
        rid = _next_id(rubric, "R")
        lines = [f"## {rid} · active", f"- rule: {p.get('rule', '')}",
                 f"- severity: {p.get('severity', 'mild')}", f"- source: {p.get('source', '')}",
                 f"- date: {today()}"]
        for key in ("observed", "evidence"):
            if p.get(key):
                lines.append(f"- {key}: {p[key]}")
        old = p.get("amends", "")
        if old:
            lines.append(f"- amends: {old}")
            # Anchored to a line start: the template's indented example must not match.
            rubric = re.sub(rf"^## {re.escape(old)} · active[ \t]*$",
                            f"## {old} · retired\n- retired: {today()} by {rid}",
                            rubric, count=1, flags=re.M)
        rubric = rubric.rstrip() + "\n\n" + "\n".join(lines) + "\n"
        written.append(rid)
    rpath.write_text(rubric, encoding="utf-8")
    ppath = root / "rubric-pending.md"
    for pid, rid in zip(wanted, written):
        _set_status(ppath, pid, "proposed", f"approved-{rid.lower()}")
    return written


def reject(root: Path, ids: Iterable[str]) -> None:
    """The author said no. Kept, marked, never proposed back as new."""
    ppath = Path(root) / "rubric-pending.md"
    for pid in ids:
        _set_status(ppath, pid, "proposed", "rejected")


def rejected_rules(root: Path) -> list[str]:
    path = Path(root) / "rubric-pending.md"
    if not path.is_file():
        return []
    return [e.get("rule", "") for e in parse_entries(path.read_text(encoding="utf-8"))
            if e["status"] == "rejected"]


# ----------------------------------------------------------------- gold ---
_FRONT = re.compile(r"^---\n(?P<meta>.*?)\n---\n(?P<body>.*)$", re.S)


def _gold_dir(root: Path) -> Path:
    return Path(root) / "gold"


def _meta(path: Path) -> tuple[dict, str]:
    raw = path.read_text(encoding="utf-8")
    m = _FRONT.match(raw)
    if not m:
        return {}, raw.strip()
    meta = {}
    for line in m.group("meta").splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, m.group("body").strip()


def _gold_files(root: Path) -> list[Path]:
    """Newest first. A file's date comes from its front matter, or from the
    file itself for one dropped in by hand; the time in the name breaks ties."""
    def key(p: Path):
        meta, _ = _meta(p)
        stamp = meta.get("saved") or meta.get("date") or \
            _dt.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")
        return (stamp, p.name)
    files = [p for p in _gold_dir(root).glob("*.md") if p.name.lower() != "readme.md"]
    return sorted(files, key=key, reverse=True)


def add_gold(root: Path, text: str, source: str = "approved", post_id: str = "",
             date: str = "", keep: Optional[int] = None, replaces: str = "") -> Optional[Path]:
    """Save an approved final post as an example. Same text twice is one file.

    With a `post_id`, an earlier gold file for the same post (the approved
    draft, before the author edited it) moves to gold/archive/: the published
    final replaces it, so a corrected draft never stays in the voice examples.
    Beyond the newest `keep` (profile setting, default 20) the oldest move to
    gold/archive/ as well: kept on disk, no longer read.

    `replaces` is the approved draft's text, for a post that never got a
    post id (a copy-paste post, the manual tier): the gold file holding
    exactly that text moves to gold/archive/ the same way."""
    text = text.strip()
    if not text:
        return None
    gdir = _gold_dir(root)
    gdir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]
    for existing in gdir.glob(f"*-{digest}.md"):
        return existing
    if replaces.strip():
        old = hashlib.sha256(replaces.strip().encode("utf-8")).hexdigest()[:10]
        for p in _gold_files(root):
            if p.name.endswith(f"-{old}.md"):
                _archive(root, p)
    if post_id:
        for p in _gold_files(root):
            if _meta(p)[0].get("post_id") == _one_line(post_id):
                _archive(root, p)
    now = _dt.datetime.now()
    stamp = date or now.date().isoformat()
    path = gdir / f"{stamp}-{now.strftime('%H%M%S')}-{digest}.md"
    meta = [f"date: {stamp}", f"saved: {stamp}T{now.strftime('%H:%M:%S')}", f"source: {_one_line(source)}"]
    if post_id:
        meta.append(f"post_id: {_one_line(post_id)}")
    path.write_text("---\n" + "\n".join(meta) + "\n---\n" + text + "\n", encoding="utf-8")
    prune_gold(root, keep if keep is not None else load_settings(root)["gold_keep"])
    return path


def _archive(root: Path, p: Path) -> Path:
    archive = _gold_dir(root) / "archive"
    archive.mkdir(exist_ok=True)
    target = archive / p.name
    p.replace(target)
    return target


def prune_gold(root: Path, keep: int) -> list[Path]:
    return [_archive(root, p) for p in _gold_files(root)[keep:]]


def gold_posts(root: Optional[Path], limit: Optional[int] = None) -> list[str]:
    """Approved finals, newest first. Text only."""
    if not root or not _gold_dir(root).is_dir():
        return []
    files = _gold_files(root)
    return [_meta(p)[1] for p in (files[:limit] if limit else files)]


# -------------------------------------------------------------- choices ---
def log_choice(root: Path, topic: str, options: list[dict], chosen: str, note: str = "") -> str:
    """Record which hook the author picked. `options` are dicts with `label`,
    `idea` and `hook`. The journal is evidence for rules, never a rule itself."""
    path = Path(root) / "choices.md"
    body = _read(path, "# Choices\n\nWhich hook the author picked and why. Evidence for rules, not rules.\n")
    cid = _next_id(body, "C")
    lines = [f"## {cid}", f"- date: {today()}", f"- topic: {_one_line(topic)}"]
    for o in options:
        lines.append(f"- option {_one_line(o.get('label', '?'))}: idea = {_one_line(o.get('idea', ''))}"
                     f" | hook = {_one_line(o.get('hook', ''))}")
    lines.append(f"- chosen: {_one_line(chosen)}")
    if note:
        lines.append(f"- note: {quote_untrusted(note)}")
    path.write_text(body.rstrip() + "\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return cid


def choices(root: Path) -> list[dict]:
    path = Path(root) / "choices.md"
    return parse_entries(path.read_text(encoding="utf-8")) if path.is_file() else []
