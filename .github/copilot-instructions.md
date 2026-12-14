# Repository instructions

Release Note resolves Markdown release notes for GitHub Actions and Forgejo Actions. Keep [README.md](../README.md), [action.yml](../action.yml), scripts, and tests in sync.

## Files

- `action.yml`: composite Action; input `version`, output `changelog_file`.
- `scripts/resolve-changelog.sh`: extracts a version section from `CHANGELOG.md`, then falls back to Git collection.
- `scripts/collect-changelog.sh`: categorizes Git commits and writes Markdown.
- `tests/test_changelog.py`: Git collector regressions.
- `tests/test_action.py`: CHANGELOG resolution and composite Action wiring.
- `.github/workflows/test.yml`: Linux and macOS tests.
- `.github/workflows/github-release.yml`: waits for tests, then publishes notes and the source archive to GitHub on `v*` tags.

## Behavior to preserve

- Support Bash 3.2; use indexed arrays instead of associative arrays.
- Prefer an exact version section in `CHANGELOG.md`; normalize a leading `v` in headings, keep prerelease versions distinct, and fail on empty or duplicate sections.
- Select the target from the version tag, then `GITHUB_SHA`, then `HEAD`. Find the previous reachable tag across all parents, excluding tags on the target itself.
- Complete shallow history from `origin`; fail on Git ownership, corruption, or fetch errors. Only unavailable Git or a non-repository may fall back to minimal notes.
- Categorize commit subjects by case-sensitive prefixes and preserve literal characters.
- Emit a workspace-relative `changelog_file` so later Actions and Docker Actions can reuse it.

## Validation

```bash
for script in scripts/*.sh; do /bin/bash -n "$script"; done
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```
