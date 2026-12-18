#!/usr/bin/env python3
"""
VibeShip QA Kit — Zero-Dependency Deterministic PR Audit & Release Gate CLI
Scans unified git diffs against anti_spec.json contracts and emits structured JSON
+ Markdown reports. Supports offline `--mode demo` (zero API keys) and optional
`--mode live-codex` (read-only Codex CLI verification).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
SEVERITY_PENALTY = {"critical": 28, "major": 14, "minor": 5}


def parse_unified_diff(diff_text: str) -> tuple[list[str], list[tuple[str, int, str]]]:
    """Return (changed_files, [(file_path, new_line_no, added_code_line), ...])."""
    changed_files: list[str] = []
    added_lines: list[tuple[str, int, str]] = []
    current_file = "unknown"
    skip_deleted = False
    line_no = 0
    hunk_re = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
    git_hdr_re = re.compile(r"^diff --git a/.+? b/(.+)$")

    for raw in diff_text.splitlines():
        gm = git_hdr_re.match(raw)
        if gm:
            current_file = gm.group(1).strip()
            skip_deleted = False
            line_no = 0
            if current_file not in changed_files:
                changed_files.append(current_file)
            continue
        if raw.startswith("+++ /dev/null"):
            skip_deleted = True
            continue
        if raw.startswith("+++ b/"):
            current_file = raw[6:].strip()
            skip_deleted = False
            if current_file not in changed_files:
                changed_files.append(current_file)
            continue
        if raw.startswith("+++ "):
            current_file = raw[4:].strip()
            skip_deleted = False
            if current_file not in changed_files:
                changed_files.append(current_file)
            continue
        hm = hunk_re.match(raw)
        if hm:
            line_no = int(hm.group(1))
            continue
        if skip_deleted or raw.startswith("--- "):
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            added_lines.append((current_file, max(1, line_no), raw[1:]))
            line_no += 1
        elif not raw.startswith("-"):
            line_no += 1

    return changed_files, added_lines


def run_deterministic_audit(
    diff_path: Path, anti_spec: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    diff_text = diff_path.read_text(encoding="utf-8")
    changed_files, added_lines = parse_unified_diff(diff_text)
    protected = anti_spec.get("protected_paths") or []
    touched_protected = [
        f for f in changed_files if any(p in f for p in protected)
    ]

    spec_check = {
        "pr_id": diff_path.stem,
        "target_branch": "main",
        "changed_files": changed_files or [diff_path.name],
        "diff_lines": len(added_lines),
        "protected_paths_touched": touched_protected,
        "human_review_required": bool(touched_protected),
    }

    findings: list[dict[str, Any]] = []
    patterns = anti_spec.get("forbidden_patterns") or []
    compiled = [
        (pat, re.compile(pat["regex"], re.IGNORECASE))
        for pat in patterns
    ]

    for fpath, lineno, code_line in added_lines:
        for pat, regex in compiled:
            if regex.search(code_line):
                findings.append({
                    "rule_id": pat["id"],
                    "severity": pat["severity"],
                    "file": fpath,
                    "line": lineno,
                    "snippet": code_line.strip()[:160],
                    "issue": pat["message"],
                    "fix": pat["remediation"],
                })

    qa_findings = {
        "diff_source": diff_path.name,
        "files_scanned": changed_files or [diff_path.name],
        "findings": findings,
    }

    crit = sum(1 for x in findings if x["severity"] == "critical")
    maj = sum(1 for x in findings if x["severity"] == "major")
    minr = sum(1 for x in findings if x["severity"] == "minor")
    score = max(0, 100 - crit * SEVERITY_PENALTY["critical"] - maj * SEVERITY_PENALTY["major"] - minr * SEVERITY_PENALTY["minor"])
    min_gate = int(anti_spec.get("min_gate_score", 80))
    block_merge = crit > 0 or score < min_gate
    verdict = "FAIL" if block_merge else "PASS"

    if block_merge:
        summary = (
            f"Merge BLOCKED: score {score}/100 (< {min_gate} or critical defects present). "
            f"Found {crit} critical, {maj} major, and {minr} minor findings across {len(qa_findings['files_scanned'])} file(s)."
        )
    else:
        summary = (
            f"Merge PASSED: score {score}/100 with zero critical defects across "
            f"{len(qa_findings['files_scanned'])} file(s)."
        )

    gate = {
        "verdict": verdict,
        "score": score,
        "min_gate_score": min_gate,
        "critical_count": crit,
        "major_count": maj,
        "minor_count": minr,
        "block_merge": block_merge,
        "summary": summary,
    }
    return spec_check, qa_findings, gate


def render_markdown_report(
    spec_check: dict[str, Any], qa_findings: dict[str, Any], gate: dict[str, Any]
) -> str:
    lines = [
        f"# VibeShip PR QA Report — `{spec_check['pr_id']}`",
        "",
        f"- **Verdict**: `{gate['verdict']}` (**{gate['score']}/100**, minimum required: {gate['min_gate_score']})",
        f"- **Merge Blocked**: `{gate['block_merge']}`",
        f"- **Findings**: {gate['critical_count']} critical, {gate['major_count']} major, {gate['minor_count']} minor",
        f"- **Protected Paths Touched**: {', '.join(spec_check['protected_paths_touched']) or 'None'}",
        "",
        "## Summary",
        gate["summary"],
        "",
        "## Detailed Findings",
    ]
    if not qa_findings["findings"]:
        lines.append("No anti-spec violations detected in added diff lines.")
    else:
        for idx, item in enumerate(qa_findings["findings"], 1):
            lines.extend([
                f"### {idx}. [{item['severity'].upper()}] `{item['rule_id']}` — `{item['file']}:{item['line']}`",
                f"- **Issue**: {item['issue']}",
                f"- **Snippet**: `{item['snippet']}`",
                f"- **Recommended Fix**: {item['fix']}",
                "",
            ])
    return "\n".join(lines).rstrip() + "\n"


def run_live_codex_check(diff_path: Path, schema_path: Path, out_path: Path) -> dict[str, Any]:
    prompt = (
        f"Perform a read-only security and anti-slop PR review of `{diff_path.name}`. "
        "Return strict JSON conforming to the provided release_gate schema."
    )
    proc = subprocess.run(
        [
            "codex", "exec", "-s", "read-only",
            "--output-schema", str(schema_path),
            "-o", str(out_path),
            "-",
        ],
        input=prompt + "\n\n" + diff_path.read_text(encoding="utf-8"),
        text=True,
        capture_output=True,
        timeout=180,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"codex exec failed ({proc.returncode}): {proc.stderr[-300:]}")
    return json.loads(out_path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="VibeShip QA Kit PR Audit CLI")
    parser.add_argument("--mode", choices=["demo", "live-codex"], default="demo")
    parser.add_argument("--input", required=True, help="Path to unified .diff file")
    parser.add_argument("--anti-spec", default=None, help="Path to anti_spec.json")
    parser.add_argument("--out", required=True, help="Output directory for audit artifacts")
    parser.add_argument("--fail-on-block", action="store_true", help="Exit with code 1 when verdict is FAIL")
    args = parser.parse_args()

    diff_path = Path(args.input).resolve()
    if not diff_path.is_file():
        print(f"ERROR: Diff file not found: {diff_path}", file=sys.stderr)
        return 2

    spec_path = Path(args.anti_spec).resolve() if args.anti_spec else (DEFAULT_ROOT / "examples" / "anti_spec.json")
    anti_spec = json.loads(spec_path.read_text(encoding="utf-8"))

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    spec_check, qa_findings, gate = run_deterministic_audit(diff_path, anti_spec)

    if args.mode == "live-codex":
        schema_path = DEFAULT_ROOT / "schemas" / "release_gate.schema.json"
        live_out = out_dir / "03_live_codex_gate.json"
        live_gate = run_live_codex_check(diff_path, schema_path, live_out)
        gate["live_codex_verdict"] = live_gate.get("verdict")

    (out_dir / "01_spec_check.json").write_text(json.dumps(spec_check, indent=2) + "\n", encoding="utf-8")
    (out_dir / "02_pr_findings.json").write_text(json.dumps(qa_findings, indent=2) + "\n", encoding="utf-8")
    (out_dir / "03_release_gate.json").write_text(json.dumps(gate, indent=2) + "\n", encoding="utf-8")
    (out_dir / "PR_QA_REPORT.md").write_text(render_markdown_report(spec_check, qa_findings, gate), encoding="utf-8")

    print(f"[vibeship-qa] {diff_path.name} -> {gate['verdict']} (score={gate['score']}/100, critical={gate['critical_count']}, major={gate['major_count']})")
    if args.fail_on_block and gate["block_merge"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
