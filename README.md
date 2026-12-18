# VibeShip QA Kit — Free Starter

Catch authentication bypasses, silent error swallows, and skipped regression tests introduced by Claude Code, Codex CLI, or Cursor before they reach `main`.

- **Live Interactive Demo**: https://brianpascale49-max.github.io/vibeship-qa-kit/#demo
- **Full Editions (Browser Config Builder, 6 Skills & GitHub Actions CI)**: https://relaycraftstudio.gumroad.com/l/vibeship-qa-kit

## Run the Offline Demo (Zero API Keys, Python 3.10+)
```bash
python cli/run_vibeship_qa.py --mode demo --input examples/sample_01_nextjs_auth.diff --out _demo_out
```
Inspect `_demo_out/PR_QA_REPORT.md` and `_demo_out/03_release_gate.json`.
