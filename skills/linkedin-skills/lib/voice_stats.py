"""Text statistics for the judge: the part of a voice check that needs no taste.

Standard library only, no network, no randomness: the same text always gives
the same numbers, so the judge can quote them and a test can pin them.

    stats(text)               -> dict of metrics for one post
    compare(gold_texts, draft) -> per-metric gold range, draft value, flag

CLI: `python3 scripts/voice_stats.py`.
"""
from __future__ import annotations

import re
import statistics
from typing import Iterable

SHORT_WORDS = 6
LONG_WORDS = 25

_WORD = re.compile(r"\w[\w'’\-]*", re.U)
_SENT_END = re.compile(r"(?<=[.!?…])\s+")
_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF\U0001F900-\U0001F9FF]")
_LIST = re.compile(r"^\s*(?:[-•*→✅▪︎]|\d+[.)])\s+")

#: Metrics compared against gold. Counts that scale with length (chars,
#: words) are reported but not flagged: a short draft is not a voice problem.
COMPARED = (
    "sentence_words_mean", "sentence_words_stdev", "short_sentence_share",
    "long_sentence_share", "paragraph_sentences_mean", "paragraph_words_mean",
    "blank_line_share", "emoji_per_100_words", "question_share",
    "em_dash_per_100_words", "list_line_share",
)


def _r(x: float) -> float:
    return round(float(x), 3)


def paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]


def sentences(text: str) -> list[str]:
    """Line breaks end a sentence too: LinkedIn lines often carry no full stop."""
    out = []
    for line in text.splitlines():
        line = _LIST.sub("", line).strip()
        if not line:
            continue
        out.extend(s.strip() for s in _SENT_END.split(line) if _WORD.search(s))
    return out


def words(text: str) -> list[str]:
    return _WORD.findall(text)


def stats(text: str) -> dict:
    text = text.replace("\r\n", "\n").strip()
    sents = sentences(text)
    lens = [len(words(s)) for s in sents] or [0]
    paras = paragraphs(text)
    para_sents = [len(sentences(p)) for p in paras] or [0]
    para_words = [len(words(p)) for p in paras] or [0]
    lines = text.split("\n") if text else []
    n_words = len(words(text))
    per100 = (100.0 / n_words) if n_words else 0.0
    return {
        "chars": len(text),
        "words": n_words,
        "sentences": len(sents),
        "paragraphs": len(paras),
        "sentence_words_mean": _r(statistics.fmean(lens)),
        "sentence_words_median": _r(statistics.median(lens)),
        "sentence_words_stdev": _r(statistics.pstdev(lens)),
        "short_sentence_share": _r(sum(l <= SHORT_WORDS for l in lens) / len(lens)) if sents else 0.0,
        "long_sentence_share": _r(sum(l >= LONG_WORDS for l in lens) / len(lens)) if sents else 0.0,
        "paragraph_sentences_mean": _r(statistics.fmean(para_sents)),
        "paragraph_words_mean": _r(statistics.fmean(para_words)),
        "blank_line_share": _r(sum(not l.strip() for l in lines) / len(lines)) if lines else 0.0,
        "emoji": len(_EMOJI.findall(text)),
        "emoji_per_100_words": _r(len(_EMOJI.findall(text)) * per100),
        "questions": sum(s.rstrip().endswith("?") for s in sents),
        "question_share": _r(sum(s.rstrip().endswith("?") for s in sents) / len(sents)) if sents else 0.0,
        "em_dash_per_100_words": _r(text.count("—") * per100),
        "list_line_share": _r(sum(bool(_LIST.match(l)) for l in lines if l.strip())
                              / max(1, sum(bool(l.strip()) for l in lines))),
    }


def compare(gold: Iterable[str], draft: str, slack: float = 0.25) -> dict:
    """Where the draft sits against the author's approved posts.

    A metric is flagged when the draft falls outside the gold range widened by
    `slack` x the gold mean on each side. Fewer than two gold posts: no flags,
    since one post is a sample, not a range."""
    gold_stats = [stats(g) for g in gold if g.strip()]
    d = stats(draft)
    out = {"gold_posts": len(gold_stats), "draft": d, "metrics": {}, "flags": []}
    for key in COMPARED:
        values = [g[key] for g in gold_stats]
        if not values:
            out["metrics"][key] = {"draft": d[key]}
            continue
        lo, hi, mean = min(values), max(values), statistics.fmean(values)
        pad = slack * abs(mean)
        row = {"gold_min": _r(lo), "gold_max": _r(hi), "gold_mean": _r(mean), "draft": d[key]}
        if len(values) >= 2 and not (lo - pad <= d[key] <= hi + pad):
            row["flag"] = "above" if d[key] > hi + pad else "below"
            out["flags"].append(f"{key}: draft {d[key]} vs gold {_r(lo)}-{_r(hi)} ({row['flag']})")
        out["metrics"][key] = row
    return out


def render(report: dict) -> str:
    """Plain-text table for a chat answer or the judge prompt."""
    lines = [f"gold posts: {report['gold_posts']}"]
    for key, row in report["metrics"].items():
        if "gold_mean" in row:
            mark = f"  <- {row['flag']}" if row.get("flag") else ""
            lines.append(f"{key:26} draft {row['draft']:>7}  gold {row['gold_min']}-{row['gold_max']}{mark}")
        else:
            lines.append(f"{key:26} draft {row['draft']:>7}")
    if report["gold_posts"] < 2:
        lines.append("(fewer than 2 gold posts: numbers shown, nothing flagged)")
    return "\n".join(lines)
