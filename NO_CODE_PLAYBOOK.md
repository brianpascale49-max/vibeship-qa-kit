# VibeShip QA Kit — Zero-Install Quick Start

You do not need API keys or external packages to run the deterministic PR scanner.

## Offline CLI Scanner (All Editions)
- **Windows**: Double-click `RUN_DEMO_WINDOWS.bat`
- **macOS / Linux**: Double-click `RUN_DEMO_MAC.command` or run:
  ```bash
  python cli/run_vibeship_qa.py --mode demo --input examples/sample_01_nextjs_auth.diff --out _demo_out
  ```
- Inspect `_demo_out/PR_QA_REPORT.md` and `_demo_out/03_release_gate.json`.

## Browser Config Builder & Live Diff Linter (Standard, Pro & Team Editions)
1. Open the included zero-install browser studio HTML file inside `app/` in Chrome, Edge, Firefox, or Safari.
2. Inspect all 3 worked PR diffs in **Before / After PR Bug Catcher**.
3. Generate drop-in `CLAUDE.md`, `AGENTS.md`, `.cursorrules`, `anti_spec.json`, and GitHub Actions YAML in **Guardrail Config Builder**.
4. Paste any unified `git diff` into **Live Diff Quick-Linter** to scan locally with zero data leaving your computer.
