---
name: vibeship-pr-audit
description: Perform an independent read-only audit of a unified PR diff and emit structured severity findings with exact file and line citations.
---

# VibeShip PR Audit

## Objective
Review a pull request diff with zero implementation bias and surface merge-blocking defects cleanly.

## Checklist
1. Inspect every added line (`+`) in the diff alongside its file path.
2. Flag **Critical** defects immediately: auth bypasses, hardcoded secrets, raw SQL interpolation, missing webhook signature checks, or `dangerouslySetInnerHTML` with untrusted input.
3. Flag **Major** defects: empty catch blocks, `TODO`/`FIXME` stubs left in production code, `console.log` token dumps, or weakened test assertions (`expect(true).toBe(true)`).
4. Output findings matching `schemas/qa_findings.schema.json` with exact file path, line number, offending snippet, and concrete fix.
