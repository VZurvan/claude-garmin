# Development and releases (English)

[← Back to README](../README.md)

## Tech stack

- Python 3.11+
- [`mcp`](https://github.com/modelcontextprotocol/python-sdk) — official MCP SDK
- [`garminconnect`](https://github.com/cyberjunky/python-garminconnect) — Garmin Connect wrapper
- [`curl_cffi`](https://github.com/lexiforest/curl_cffi) — required for TLS fingerprinting against Garmin
- [`python-dotenv`](https://pypi.org/project/python-dotenv/) — `.env` loading
- `garmin_personal_api.py` — optional read-only client for Garmin's official personal API key (stdlib only, mimics the `garminconnect` methods the tools use). Offline tests: `python -m pytest tests/test_personal_api.py`

The server runs **only locally** on your computer (Windows or macOS), over stdio. No Garmin data leaves your machine outside the regular conversation between Claude Desktop (local) and Anthropic's API (when you chat).

---

## Releasing a new version (maintainers)

Versions follow [SemVer](https://semver.org). Every pull request with a `feat`, `fix`, `refactor` or `perf` title raises the version itself (in `manifest.json` and `pyproject.toml`) and adds a `## [X.Y.Z]` section to the [CHANGELOG](../CHANGELOG.md); `docs`/`test`/`build`/`ci`/`chore` keep the version. The workflow [`pr-check.yml`](../.github/workflows/pr-check.yml) checks this on every pull request (run it locally with `python scripts/check_version.py --base origin/main --title "<PR title>"`), together with the offline unit tests. It also builds a test package: open the run in the **Actions** tab, download `garmin-test-pr<N>-v<version>` under *Artifacts*, unzip it and double-click `garmin.mcpb`. Merge pull requests with **squash merge**, so the PR title becomes the commit message. Rules: [`.claude/rules/commits.md`](../.claude/rules/commits.md).

After the merge, every version gets a git tag `vX.Y.Z`. Pushing the tag starts the GitHub Action [`release.yml`](../.github/workflows/release.yml), which checks that the tag matches the version in `manifest.json` / `pyproject.toml`, runs a smoke test, builds `garmin.mcpb` and publishes it as a GitHub release.

```powershell
# Windows
.\scripts\release.ps1 -Version 1.2.0 -Push
```

```bash
# macOS / Linux
git checkout main && git pull
git tag -a v1.2.0 -m "Release v1.2.0" && git push origin v1.2.0
```

Without a terminal: on GitHub open *Releases → Draft a new release*, create the tag `v1.2.0` on `main` and publish; the workflow then attaches `garmin.mcpb`.

`scripts/release.ps1` sets the version in both files if it is not already set, commits, creates the tag and (with `-Push`) pushes commit and tag. Without `-Push` everything stays local. A release can be rebuilt later from the **Actions** tab (*Release → Run workflow*, enter the tag).

---

## Contributing

Issues and pull requests welcome. Areas of interest:
- Linux installer (macOS has `install.command`; on Linux `scripts/install.sh` works but writes to `~/.config/Claude`, untested with a real Claude client)
- Testing `install.command` on more macOS versions (Intel and Apple Silicon)
- Additional tools (sleep details, hydration, women's health metrics, swim-specific dynamics)
- Pinning more activity type keys in the swim/bike/run buckets
