# Security Policy

## Supported versions

Only the `main` branch receives security fixes. The repository is a curated
skill index plus static site — there is no hosted runtime service to patch.

## Reporting a vulnerability

Please **do not open a public issue** for security problems.

Email **anbeime@qq.com** with:

1. Affected file / skill / path
2. Reproduction steps or proof of concept
3. Impact assessment (what an attacker could do)

You should receive an acknowledgement within 7 days. Confirmed issues are fixed
before public disclosure; reporters are credited unless they prefer anonymity.

## Skill-specific risks

- Every skill under `skills/` is third-party content. **Review `SKILL.md` before
  running it.** Skills may request file, network, or shell permissions.
- Skills flagged as `Proprietary` or with no discoverable upstream license are
  index-only and must not be redistributed — see `THIRD_PARTY_LICENSES.md`.
- Prompt-injection and credential-exfiltration patterns are treated as
  high-severity. If you spot one, report it with the exact source line.

## Data handling

The accompanying Antinet Zhiyi project is local-first: on-device inference keeps
data on the machine. This skill repository itself collects no user data.
