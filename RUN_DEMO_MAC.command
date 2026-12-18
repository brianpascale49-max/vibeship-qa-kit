#!/bin/bash
cd "$(dirname "$0")"
python3 cli/run_vibeship_qa.py --mode demo --input examples/sample_01_nextjs_auth.diff --out _demo_out
echo "Done! Inspect _demo_out/PR_QA_REPORT.md and _demo_out/03_release_gate.json"
