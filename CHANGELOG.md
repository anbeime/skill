# Changelog

All notable changes to this repository are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows
[Semantic Versioning](https://semver.org/) where applicable. This is a curated
index, so releases are dated snapshots rather than binary artifacts.

## [2026-11-28] — Dual-track + sync fix

### Added
- `skill-pro` commercial licensing track linked from both READMEs; main repo
  remains CC BY-NC 4.0.
- `scripts/sync_frontend.py` wired into the daily `sync-skills.yml` workflow.
- README conversion section added at the bottom of both READMEs (pain-point
  first, no top-of-page ad).

### Fixed
- 89/90 local-skill count drift: `count_local_skills()` and `readme_section()`
  now share the de-duplicated `metadata.total_skills` definition. Verified
  consistent across four locations.

## [2026-11-25] — Upstream version resolution

### Fixed
- Added a third fallback tier to `scripts/update-skills.py`:
  `manifestUrl → tags API → GitHub contents API`. Eliminated false "update
  available" reports for repos with empty tag lists.

## [2026-11-02] — License clarity

### Changed
- Repo-wide license unified to **CC BY-NC 4.0**; added `NOTICE` and
  `THIRD_PARTY_LICENSES.md` to document third-party skill licenses.

## [2026-10-21] — Upstream source parsing

### Fixed
- `mattpocock/skills` switched from generic `awesome_list` to a dedicated
  per-skill parser, recovering 27 correctly indexed skills.
