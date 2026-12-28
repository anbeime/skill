"""Checks that keep a draft tied to its source and to the author's own words.

All deterministic, standard library only. The post writer runs them before
showing a draft; the evals grade with the same functions, so a check and its
grader cannot disagree. Contract: `skills/linkedin-post-writer/references/
source-grounding.md` and `pair-mode.md`.
"""
from __future__ import annotations

import difflib
import re

from . import voice_stats

MY_TAKE = "[MY TAKE]"
COMMAND = re.compile(r"\[(?P<cmd>FIND|EXPAND|CHART)(?::\s*(?P<arg>[^\]]*))?\]")
CHART_TEMPLATES = ("stat-card", "table-card", "checklist-card")

# Pairs of any length, filtered by word count afterwards: a short scare-quote
# must still consume its own closing mark, or the pairing shifts by one.
_QUOTE = re.compile(r"[\"“«„](?P<q>[^\"”»“]+)[\"”»“]")
_MY_TAKE = re.compile(r"\[MY TAKE(?::[^\]]*)?\]")
_TRANS = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "«": '"', "»": '"',
                        "„": '"', "—": "-", "–": "-", " ": " "})
_STOP = set("""a an the and or but if of to in on for with at by from as is are was were be been
it this that these those i we you he she they my our your their me us them not no so do does did
have has had will would can could just than then there here what when where which who why how
about into over more most very also only all any some such its it's i'm""".split())


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.translate(_TRANS)).strip()


# --------------------------------------------------------------- quotes ---
def quotes(text: str, min_words: int = 3) -> list[str]:
    """Quoted passages of at least `min_words` words. Shorter ones are usually
    scare quotes around a term, not a citation."""
    return [m.group("q").strip() for m in _QUOTE.finditer(text)
            if len(voice_stats.words(m.group("q"))) >= min_words]


def unverified_quotes(draft: str, source: str) -> list[str]:
    """Quotes in the draft that are not word for word in the source. Any hit
    means the quote is fixed or cut before the draft is shown."""
    src = norm(source).lower()
    return [q for q in quotes(draft) if norm(q).lower().strip(" .,") not in src]


# ------------------------------------------------------------- my take ---
def my_take_slots(text: str) -> int:
    """`[MY TAKE]` and `[MY TAKE: on X]` both count."""
    return len(_MY_TAKE.findall(text))


# ------------------------------------------------------------ pair mode ---
def commands(text: str) -> list[dict]:
    return [{"cmd": m.group("cmd"), "arg": (m.group("arg") or "").strip()} for m in COMMAND.finditer(text)]


def author_segments(author_text: str) -> list[str]:
    """The author's own words, with the bracket commands taken out."""
    out = []
    for line in COMMAND.sub("\n", author_text).splitlines():
        line = norm(line)
        if voice_stats.words(line):
            out.append(line)
    return out


def author_text_preserved(author_text: str, output: str) -> tuple[bool, list[str]]:
    """Every line the author wrote is in the output, word for word and in the
    same order. Returns (ok, the lines that went missing or moved)."""
    out = norm(output)
    pos, missing = 0, []
    for seg in author_segments(author_text):
        # Whole words only: a line "So" must not match inside "Social".
        m = re.compile(rf"(?<!\w){re.escape(seg)}(?!\w)").search(out, pos)
        if not m:
            missing.append(seg)
        else:
            pos = m.end()
    return not missing, missing


# ---------------------------------------------------------- hook ideas ---
def content_words(text: str) -> set[str]:
    return {w.lower() for w in voice_stats.words(text) if len(w) > 3 and w.lower() not in _STOP}


def overlap(a: str, b: str) -> float:
    x, y = content_words(a), content_words(b)
    return round(len(x & y) / len(x | y), 3) if x and y else 0.0


def hooks_distinct(hooks: list[str], limit: float = 0.5) -> tuple[bool, float]:
    """Hooks built on different ideas share few content words. Paraphrases of
    one idea share most of them. Returns (distinct, highest pairwise overlap)."""
    worst = max((overlap(a, b) for i, a in enumerate(hooks) for b in hooks[i + 1:]), default=0.0)
    return worst < limit, worst


# ------------------------------------------------------- transcript use ---
def ngrams(text: str, n: int) -> set[tuple]:
    w = [x.lower() for x in voice_stats.words(text)]
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def phrase_reuse(draft: str, transcript: str, n: int = 3) -> float:
    """Share of the draft's n-word runs that the author actually said. A
    paraphrase scores near zero; a post built on the author's phrases does not."""
    d = ngrams(draft, n)
    return round(len(d & ngrams(transcript, n)) / len(d), 3) if d else 0.0


# ---------------------------------------------- source vs a hand-written post
def source_coverage(source: str, post: str, threshold: float = 0.6) -> dict:
    """What the author did with a source when writing by hand: which source
    sentences they kept, which they dropped, what they added that the source
    does not say, and whether they reordered what they kept. Observations only."""
    src, out = voice_stats.sentences(source), voice_stats.sentences(post)

    def best(s, pool):
        scored = [(difflib.SequenceMatcher(a=norm(s).lower(), b=norm(p).lower()).ratio(), i)
                  for i, p in enumerate(pool)]
        return max(scored, default=(0.0, -1))

    kept_order, added = [], []
    for s in out:
        score, i = best(s, src)
        if score >= threshold:
            kept_order.append(i)
        else:
            added.append(s)
    kept = sorted(set(kept_order))
    return {
        "kept": [src[i] for i in kept],
        "dropped": [s for i, s in enumerate(src) if i not in kept],
        "added": added,
        "reordered": kept_order != sorted(kept_order),
        "source_order_used": kept_order,
    }
