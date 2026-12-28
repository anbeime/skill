# Pair mode (`--mode pair`)

The author writes; the skill assists. The author's plan, theses and sentences
are theirs and are not rewritten, reordered, smoothed or "improved". The skill
only acts where the author put a bracket command, and only with material it can
point to.

## The author's text is fixed

Every line the author wrote comes back word for word, in the same order.
`lib.grounding.author_text_preserved(author_text, output)` checks it before the
result is shown; a failure means the output is redone, not explained.
Spelling slips: list them under the draft as suggestions, do not fix them
inline. The humanizer does not run over the author's lines in this mode; if
the author wants a scrub, they ask for one afterwards. The judge may run, but
in pair mode it **reports only**: its issues and fixes are shown to the author
as suggestions, and the revise-and-judge loop does not touch their lines.

## Commands

Commands sit in square brackets on their own line or at the end of a line. Each
is replaced by its result; everything around it stays.

| Command | Does | Source rule |
|---|---|---|
| `[FIND: what]` | finds one example, figure or quote that supports the line above, and inserts it with its link | a real source the author gave, or one fetched and linked; quotes word for word (`source-grounding.md` §3). Nothing found: `[FIND: what, nothing found]` stays in place |
| `[EXPAND]` | develops only the point it sits under into 2-4 sentences | only from the author's own notes or memory (Story Bank, gold posts). Nothing there: ask, and leave `[EXPAND]` in place |
| `[CHART: what]` | makes a Pixfaro card from data in the source: `stat-card` for one number, `table-card` for a small table, `checklist-card` for 3-5 points, via `lib.card(template, slots)` | every value on the card is in the source; `stat-card` and `table-card` take the source in their `source` slot, `checklist-card` (no such slot) in its `footer`. Inserts `[image: <url>]` and attaches it on publish via `media_urls`. No Pixfaro key: hands back the slots to render manually |

A command never edits the author's lines around it, never adds a new claim
outside its slot, and never adds an opinion (`[MY TAKE]` rules apply,
`source-grounding.md` §2).

## Output

The author's text with each command replaced, then a short list: what each
command inserted and from where, any command left unresolved, and the
suggested spelling fixes. Then the usual approval card.

## Hard rules

- Zero changes to the author's lines.
- No content without a source the author can check.
- An unresolved command stays visible; it is never silently dropped.
