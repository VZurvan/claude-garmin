# Development and releases (English)

[← Back to README](../README.md)

## Tech stack

- Python 3.11+
- [`mcp`](https://github.com/modelcontextprotocol/python-sdk) — official MCP SDK
- [`garminconnect`](https://github.com/cyberjunky/python-garminconnect) — Garmin Connect wrapper
- [`curl_cffi`](https://github.com/lexiforest/curl_cffi) — required for TLS fingerprinting against Garmin
- [`python-dotenv`](https://pypi.org/project/python-dotenv/) — `.env` loading
- Code layout: `garmin_mcp.py` in the repo root is only the starter (Claude Desktop and manual setups call it). The server is the package `src/garmin_connect_mcp/`:
  - `app.py` — shared FastMCP instance, logging, `.env` loading
  - `auth.py` — sign-in (token cache, sign-in modes, cached client)
  - `login.py` — browser login page, tools `garmin_login` and `garmin_status`
  - `helpers.py` — `_safe`, `_full_login_only`, date, rounding and pace helpers, sport buckets
  - `tools/` — the data tools by topic: `health.py`, `activities.py`, `plans.py`, `sessions.py`, `snapshot.py`
  - `prompts.py` — ready-made prompts; `__main__.py` — entry point (`python -m garmin_connect_mcp [login]` from `src/`)
- `src/garmin_connect_mcp/personal_api.py` — optional read-only client for Garmin's official personal API key (stdlib only, mimics the `garminconnect` methods the tools use). Offline tests: `python -m pytest tests/test_personal_api.py`

The server runs **only locally** on your computer (Windows or macOS), over stdio. No Garmin data leaves your machine outside the regular conversation between Claude Desktop (local) and Anthropic's API (when you chat).

---

## Releasing a new version (maintainers)

Branch flow: `main` ← merge `develop` ← new features.

- New features and fixes are committed directly to `develop` as [Conventional Commits](https://www.conventionalcommits.org); user-facing changes go into the [CHANGELOG](../CHANGELOG.md) under "Unveröffentlicht". The workflow [`develop-check.yml`](../.github/workflows/develop-check.yml) checks every push (commit format since the last release, offline unit tests). Locally: `python scripts/check_version.py --base origin/main --lint`.
- `main` only holds released versions; the only way in is the release pull request from `develop`.

Versions follow [SemVer](https://semver.org): the highest commit since the last release decides (`feat` → minor, `fix`/`refactor`/`perf` → patch, `!` or `BREAKING CHANGE` → major, `docs`/`test`/`build`/`ci`/`chore` → none). Rules: [`.claude/rules/commits.md`](../.claude/rules/commits.md).

**Release:** on `develop`, commit `chore(release): vX.Y.Z` (new version in `manifest.json` and `pyproject.toml`, "Unveröffentlicht" renamed to `## [X.Y.Z]` in the CHANGELOG). Then open a pull request `develop` → `main` with the same title. [`pr-check.yml`](../.github/workflows/pr-check.yml) checks that it comes from `develop`, that the version matches the highest commit level, the CHANGELOG section and the tests, and builds a test package (Actions tab → run → *Artifacts* → `garmin-test-pr<N>-v<version>`, unzip, double-click `garmin.mcpb`). Merge it with **Create a merge commit** (not squash, so both branches stay in sync). The GitHub Action [`release.yml`](../.github/workflows/release.yml) then sees a version on `main` without a tag, runs a smoke test, builds `garmin.mcpb`, creates the tag `vX.Y.Z` and publishes the release with the notes from the CHANGELOG. If the version is already tagged, it does nothing. No terminal needed.

Fallback by hand (e.g. to release an older commit): push a tag `vX.Y.Z` that matches `manifest.json`.

```powershell
# Windows
.\scripts\release.ps1 -Version 1.2.1 -Push
```

```bash
# macOS / Linux
git checkout main && git pull
git tag -a v1.2.1 -m "Release v1.2.1" && git push origin v1.2.1
```

Without a terminal: on GitHub open *Releases → Draft a new release*, create the tag on `main` and publish; the workflow then attaches `garmin.mcpb`. A release can be rebuilt later from the **Actions** tab (*Release → Run workflow*, enter the tag).

---

## Contributing

Issues and pull requests welcome. Areas of interest:
- Additional tools (sleep details, hydration, women's health metrics, swim-specific dynamics)
- Pinning more activity type keys in the swim/bike/run buckets
