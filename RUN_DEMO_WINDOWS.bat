@echo off
cd /d "%~dp0"
echo Running VibeShip QA Kit offline demo on sample_01_nextjs_auth.diff ...
python cli\run_vibeship_qa.py --mode demo --input examples\sample_01_nextjs_auth.diff --out _demo_out
echo.
echo Done! Inspect _demo_out\PR_QA_REPORT.md and _demo_out\03_release_gate.json
pause
