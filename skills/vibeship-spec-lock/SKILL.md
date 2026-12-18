---
name: vibeship-spec-lock
description: Lock explicit scope boundaries, protected files, and forbidden anti-patterns before any coding agent edits code.
---

# VibeShip Spec Lock

## Objective
Stop scope creep and unintended file edits before a coding agent writes a single line of code.

## Workflow
1. Read `examples/anti_spec.json` (or your repo's `.vibeship/anti_spec.json`).
2. List the exact files allowed to change in this task and the `protected_paths` that require human review (e.g., auth middleware, billing webhooks, migrations).
3. Record non-negotiable invariants:
   - Never weaken existing unit tests or assertions to force green CI.
   - Never introduce silent `catch {}` or `except: pass` blocks.
   - Never bypass authentication, CSRF, or webhook signature verification.
4. Emit a short 5-line Scope Lock summary before editing files.
