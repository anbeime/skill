# Contributing (English)

Thanks for contributing! This repository is a **curated index + static site**,
not a runtime framework. The fastest path is contributing a skill.

## Add a skill

```bash
cp -r skills/_template skills/your-skill/your-skill
# edit SKILL.md, then validate:
python tools/skill_validator.py validate skills/your-skill
```

Requirements for `SKILL.md`:

- YAML frontmatter with `name` and `description` (both required)
- Lowercase, hyphenated skill name matching the directory name
- At least one `#` heading and a working example
- No credentials, personal data, or unreviewed executable payloads

See [`docs/specification.md`](docs/specification.md) for the full spec (Chinese).

## Report a bug or request a skill

Open an issue with reproduction steps. For security issues, follow
[`SECURITY.md`](SECURITY.md) instead — do not open a public issue.

## Pull request checklist

- [ ] `python tools/skill_validator.py validate` passes
- [ ] Skill name is lowercase + hyphenated
- [ ] `SKILL.md` has complete frontmatter and an example
- [ ] No unrelated files changed
- [ ] Commit message follows `feat:`, `fix:`, `docs:`, or `chore:`

## Governance

This is a small maintainer-led project: **the maintainer makes the final merge
decision**. Constructive disagreement is welcome in issues — see
[`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

## License note

By contributing, you agree your contribution is licensed under **CC BY-NC 4.0**
unless you state otherwise. Do not submit third-party skills whose upstream
license forbids redistribution.
