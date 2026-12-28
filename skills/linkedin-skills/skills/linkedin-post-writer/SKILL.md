---
name: linkedin-post-writer
description: "Draft a new LinkedIn post from a topic, notes or a transcript with one of 20 2026 hook formulas plus founder angles, picked by goal. Offers 2-3 hooks on different ideas, marks missing opinions [MY TAKE], keeps quotes verbatim, `--mode pair` assists a draft you write. Checks it against your rubric via the judge, schedules via Publora on approval. Use to write a post or find a hook. Not for reviewing existing drafts (use linkedin-humanizer --mode audit)."
license: MIT
metadata:
  author: Sergey Bulaev
---

# LinkedIn Post Writer

Ship long-form LinkedIn posts using hook formulas that actually performed in 2025-2026 (verified engagement multipliers).

## Before you start

These files are part of this skill, not background. Read them before the
first draft (paths are from this skill's folder; in a Claude Code plugin the
bundle root is `${CLAUDE_PLUGIN_ROOT}`):

- `../../references/voice-rules.md`: the voice rules every draft follows.
- `../../references/operating-rules.md`: the approval flow, how to run the
  bundle's code, known gotchas.
- `../../references/precedence.md`: which rule wins when two disagree.
- The author's Voice Profile and Story Bank: run
  `python3 "${CLAUDE_SKILL_DIR}/../../scripts/memory.py" where --plugin-data "${CLAUDE_PLUGIN_DATA}"`
  from the user's working folder (never `cd` into the bundle first: the lookup
  starts in the current folder) and read the `(read)` paths it prints. Outside a
  Claude Code plugin use `python3 <bundle root>/scripts/memory.py where`. They
  live outside the bundle so an update cannot wipe them: `../../references/memory.md`.

## When to use

- User says "write me a LinkedIn post about X"
- User has a topic + a rough angle and needs a hook + structure
- User wants to pick from known-winning formats and fill in their voice
- User wants to audit + schedule in one flow

## Formulas this skill can use

| Code | Formula | Reference eng | Best for |
|---|---|---|---|
| F1 | Platform Risk Anaphora | 4,240 | Category/platform posts, product-as-fix |
| F2 | R.I.P. Obituary | 3,822 | Era-ending claims, industry pivots |
| F3 | Year-over-Year Pivot | 494, 3.74x | Identity shifts, founder reflection |
| F4 | Time-Anchor Confession | 1,519+ | Vulnerability, voice reset, ICP re-targeting (2026: use with care, see caveats) |
| F5 | Self-Proving Meta | 1,082 / 435 comments | Commitment-based posts, tests in public |
| F6 | Comment-Gate Lead Magnet | 717-3,008 | List building (2026: use with care, real deliverable only, see caveats) |
| F7 | Odd-Precision Money Ledger | 1,755, 9.4x | Founder build-log, cost breakdowns (2026: strongest opener, number-first) |
| F8 | Paid-vs-Free Reversal | 550, 19.64x | Free framework give-away |
| F9 | Curiosity-Gap Teaser | 306, 4.25x | Emergent behavior, behind-the-scenes (2026: use with care, pay off in 2 lines) |
| F10 | Contrarian + Historical Receipts | 3,083 | Sacred-cow takes, AI/tech cycles |
| F11 | Emotional Cold-Open | high-reach* | Real story with emotional stakes (likes) |
| F12 | Permission Slip | comment-heavy* | Encouragement, reassurance (comments; 2026: use with care, needs a dated fact) |
| F13 | Bait-and-Switch Reversal | high-reach* | Policy/process change that's an upgrade (likes) |
| F14 | Named Gratitude / Tribute | repost-heavy* | Thanking mentors / team / departing colleague (reposts) |
| F15 | Explain-to-Kids | save-heavy* | Demystifying jargon (saves) |
| F16 | Status-Strip Humility | like-heavy* | Senior voice wanting warmth not distance (likes) |
| F17 | Controlled A/B Anecdote | structural† | One-variable comparison, delegation/AI takes (comments) |
| F18 | False-Binary Dissolve | structural† | "Both obvious answers fail" governance/strategy (comments/reposts; 2026: it is the post's one contrast) |
| F19 | Anecdote-Meets-Evidence Bridge | structural† | Personal noticing + a data stack (comments/saves) |
| F20 | Diverging-Curves Close | structural† | Two trajectories that diverge, quotable maxim (reposts) |

\* F11-F16 reach is absolute 2026-corpus reach (often source-driven: a reshare or a famous author), NOT a baseline multiplier like the F1-F10 numbers. The two columns measure different things and are not comparable: F11's "256k" is raw reach, F8's "550, 19.64x" is a format multiplier. Do not rank formulas by putting these side by side. See `../../references/hook-formulas.md` for each formula's real reference and caveats.

† F17-F20 are **structural formulas**: they shape the logic of a post (a controlled comparison, a false binary, an evidence bridge, two diverging curves) rather than its topic. They carry no reference number and are chosen by primary goal. They were built for the founders edition and several founder angles pin them by name.

Full skeletons in `../../references/hook-formulas.md`. F1-F10 are the long-form thought-leadership set; F11-F16 (validated against a 2026 corpus of above-average performers) skew shorter and emotional and each carries a primary engagement goal.

### 2026 reach caveats (Sep 2026 audit)

Read `references/reach-caveats-2026.md` before choosing a formula: it lists which formulas need care in 2026 (F4, F6, F9, F12, F18), the number-first and no-question-opener rules, and the density rule.

### Pick by goal first

If the user knows what they want the post to earn, start here, then narrow by topic. Canonical mapping: `../../references/hook-formulas.md` → Engagement-goal split.

| Goal | Reach for |
|---|---|
| Comments | F17, F10, F4, F12, F9 (F4/F12/F9 with their 2026 caveats) |
| Reposts | F14, F2, F8 |
| Likes | F11, F13, F16 |
| Saves | F15, F7, F8 |

## Modes

- default: topic, notes or an article in, post out (Steps below).
- `--mode transcript`: a voice memo or call transcript in; the post is built on the author's own phrases, not a summary. Procedure: `references/source-grounding.md` §4.
- `--mode pair`: the author writes the plan and the sentences; the skill fills only the bracket commands `[FIND: ...]`, `[EXPAND]`, `[CHART: ...]` and never rewrites the author's lines. Procedure: `references/pair-mode.md`.

## Steps

**Author memory (all drafts).** Resolve the memory folder (`../../references/memory.md`, print `memory: <path>`). If it holds an active **rubric.md**, its rules apply to this draft: severe ones as hard rules, mild ones as preferences. If `gold/` holds approved posts, read the newest few and match them; they are the author's real voice, stronger evidence than any profile line. Neither exists yet: say once that `linkedin-humanizer --mode rubric-setup` can build the rubric, then continue.

**Grounding (all drafts).** Opinions, quotes and figures come from the source or the author's memory only. A point that needs the author's position and has none in the source gets `[MY TAKE]`, never an invented view. Every quote is checked word for word against the source before the draft is shown. Rules and checks: `references/source-grounding.md`.

**Voice profile first (all drafts).** If the author's Voice Profile (see *Before you start*) has `filled: yes`, open that file and read all of it before drafting, and match the user's voice fingerprint, hard rules, and CTA/link style throughout. If it is not filled, mention once that `linkedin-humanizer --mode profile` can learn their voice from a few posts, then proceed with the generic voice rules. If the author's Story Bank (see *Before you start*) has `filled: yes`, open that file too and read all of it, and take concrete details (numbers, dates, named projects) from there instead of asking mid-draft. Never invent a figure that is not in it; if the bank has nothing that fits, ask the user or offer `linkedin-interviewer`.

**Founder mode (when the writer is a founder).** Before picking a formula, open `../../references/founder-topics.md` and offer a founder **angle** (A1-A10) that fits their goal. The angle picks the *territory* (reprice the category, the scarce-shots math, the delegation line, and so on); several angles pin the formula for you (A9 uses F17, A10 uses F18+F20). Founder angles compound trust with a narrow audience of investors, hires, and design partners rather than chasing broad reach. Fill the angle's bracketed slots with the founder's real numbers, then continue from step 3.

**Spine from an interview (skip the asking).** If `linkedin-interviewer --mode post` handed over a five-line spine (Moment, Number, Correction, Opposition, Ask), that spine is the skeleton: Moment opens the post, Number is the proof, Correction is the turn, Opposition fixes the audience, Ask is the close. Do not re-ask for anything the spine already carries, and do not fill a line the interview left labelled empty. Pick the formula that fits the spine rather than bending the spine to a formula; if none fits, say which line is the obstacle.

1. **Gather inputs.** Topic, angle, draft ideas if the user has them, target audience (founders / operators / marketers), desired length (short 300-500 / medium 900-1300 / long 1500-1900 chars).
2. **Offer 2-3 hooks on different ideas.** From the source, pick two or three distinct ideas (a different fact, moment, number or claim each) and write one opening line per idea, naming the idea and where it sits in the source. Not three phrasings of one idea: check with `lib.grounding.hooks_distinct`. The author picks; log the pick and their note with `lib.memory.log_choice` (procedure: `references/source-grounding.md` §1). Then pick the formula that carries the chosen idea.
   **Pick the formula.** First ask (or infer) the goal: comments, reposts, likes, or saves. Use the "Pick by goal first" table to shortlist, then suggest 2-3 formulas that also fit the topic and let the user pick. Show the reference engagement number next to each, plus the formula's 2026 caveat if it has one. Two hook rules apply regardless of formula: **never open with a question** (-34% median likes; the question goes at the close, +3%) and **prefer a number-first line** (+34% median likes; both MagicPost vendor data, proprietary AI-score). If the best hook you have is a question, invert it into the number that answers it.
3. **Draft the post.** Fill the formula skeleton with user voice. Respect the 2026 algorithm rules:
   - Hook in first 210 chars (before "… see more"); line 1 is a statement or a number, never a question, never "Here's what/how", never "Stop X, start Y"
   - Length: **the target the user picked in step 1 wins.** 900-1,300 chars is the default when they express no preference, not a ceiling over their choice. If they asked for long (1,500-1,900), write long and do not trim toward the sweet spot: 1,000+ chars and 20+ sentences carry a 1.18x / 1.14x reach lift (AuthoredUp, 3M posts), so the evidence runs with them, not against them. The one hard limit is LinkedIn's 3,000 characters.
   - Double line-breaks between ideas, not single; 1-2 sentence paragraphs are the recommended layout
   - One contrast and one triple per post maximum; no "The result?" / "Plot twist:" reveal bridges (Density rule in `../../references/hook-formulas.md`)
   - Close with a specific question, and add a one-line P.S. when there is a real follow-up (+7.5%)
   - 0-2 hashtags, placed at end
   - No external links in body (move to first comment)
   - `[MY TAKE]` wherever the author's position is needed and the source has none; quotes word for word (`lib.grounding.unverified_quotes` returns nothing)
4. **Humanizer pass.** Scrub 2026 AI vocab by density, cap em dashes (about one per 100 words), break stacked triads, generic openers and reveal bridges. Add at least 1 specific number, 1 named entity, 1 first-person concrete detail per 100 words.
5. **Judge or audit.** If the author has a rubric or gold posts, hand the draft to `linkedin-humanizer --mode judge`: a clean-context check against their rules, at most 3 revise-and-judge rounds, then the draft goes to the author with whatever is still open (contract: `../linkedin-humanizer/sub-skills/judge.md`). In `--mode pair` the judge reports only and nothing revises the author's lines. Without either, optionally run `linkedin-humanizer --mode audit` for the algorithm and generic voice checks.
6. **Optional illustration.** If the post would land better with a visual (or the user asks), offer one: draft an image and generate it with `lib.illustrate(prompt, kind="wide")`, pulling brand handle/color from Voice & Brand Profile §6 for the overlay. Show the returned `url` + `cost` in the approval card and attach it via `media_urls` on publish. For a **multi-image grid** (2-10 images in one post) use `lib.illustrate_set([p1, p2, ...], kind="wide", overlay=brand)` and pass every `url` in `media_urls=[...]`. For a **quote-card of the hook**, skip the model and typeset it: `lib.quote_card("<hook line>", handle="@handle", style="brand")` — crisp text, same `url` flow. Full workflow: `../linkedin-humanizer/sub-skills/illustration.md`. No Pixfaro key -> it drafts the prompt for the user to generate manually.
7. **Approval card.** No `[MY TAKE]` may remain. Show: formula used, judge result if one ran, full draft, char count, suggested posting window (Tue/Wed/Thu 7:30-9:00 AM local), reaction targets from likely commenters, and the illustration (if any).
8. **On approval.** Call `lib.publish(kind="post", draft_text=<approved>, target_url="https://www.linkedin.com/post/new/", platforms=[{"platform":"linkedin","platformId":<id>}], scheduled_time=<iso_or_None>, media_urls=<list_or_None>)`. The wrapper handles Publora / manual / diy routing. If the user reconsiders after approving, call `lib.unpublish(post_group_id=<postGroupId from the response>)` to cancel it before it goes out. On the publora tier the post is already queued, so the dashboard is otherwise the only way back.
9. **Keep the approved text.** Save it as a gold post: `lib.memory.add_gold(root, approved_text, source="approved", post_id=<postGroupId>)`; omit `post_id` when the publish response has no `postGroupId` (manual and diy tiers), never pass a placeholder. If the author later edits it before or after it goes out, `linkedin-humanizer --mode learn` diffs the two, saves the final and proposes rubric amendments, written only on their yes.

## Hard rules (from user feedback)

Global voice rules: `../../references/voice-rules.md`. Additional skill-specific rules:

- Never write the author's opinion for them. No position in the source: `[MY TAKE]`, resolved by the author before approval.
- Quotes are copied word for word from the source, or not quoted at all.
- Never frame LinkedIn as inferior in a LinkedIn post (algo penalty).
- Don't name-drop the user's product in a way that reads as self-promo. One mention max, and only when it's the natural conclusion, not the pitch.
- Include at least one moment of real vulnerability or concrete stakes. Pure insight posts don't land in 2026.
- Natural rhythm, not manufactured variance: one genuinely long sentence next to a short one per paragraph is fine; never alternate long/short across the post and never stack fragments (at most 2 standalone fragments per post). Touch a paragraph only if every sentence reads the same flat length.

## Anti-patterns (skill will refuse)

- All-caps first line ("THIS CHANGED EVERYTHING."). This holds even for F11 Emotional Cold-Open: carry the intensity with word choice, never caps.
- Question as the first line ("Ever wondered why...?"). Invert to a number, move the question to the close.
- "Here's what / here's how" or "Stop X, start Y" as the opener; "The result?" / "Plot twist:" as a reveal bridge
- Announced candor ("Let me be honest", "Confession:") with no dated fact behind it
- "Comment X to get Y" comment-gate phrasing
- Em dashes above the cap (more than about one per 100 words)
- "In today's fast-paced world" openers
- Rule-of-three lists without receipts
- "Game-changer", "deep dive", "leverage", "fundamentally"
- External links in the body
- Reused engagement-bait closers ("tag someone who needs this")

## Resources

- `../../references/hook-formulas.md` — all 20 formula skeletons with worked examples, per-formula 2026 reach notes, "What still lifts reach in 2026" and the Density rule
- `../../references/founder-topics.md` — founders-edition library of 10 founder angles (A1-A10) with fill-in templates
- `../../references/algorithm-heuristics.md` — 2026 posting rules (timing, format, length)
- `references/humanizer-checklist.md` — the full scrub list
- `references/source-grounding.md` — hook variants on different ideas, `[MY TAKE]`, word-for-word quotes, `--mode transcript`
- `references/pair-mode.md` — `--mode pair`: the author writes, the skill fills `[FIND]`, `[EXPAND]`, `[CHART]`
- `../../references/memory.md` — the author's memory: rubric, gold posts, choices, and the yes rule

## Related skills

- `linkedin-humanizer` — aggressive AI-tell scrubber, plus `--mode audit` for pre-publish review
- `linkedin-humanizer --mode judge` — clean-context check against the author's rubric and gold posts
- `linkedin-hook-extractor` — reverse-engineer a hook from a viral post you admire
