---
name: sdlc-intake
description: Turn a request into an SDLC task contract with risk, acceptance criteria, and open questions
---

## Workflow

1. Read the request, repository instructions, and any existing task workspace.
2. State the user goal, affected users, expected result, baseline without AI, and non-goals.
3. Separate confirmed facts, assumptions, and unknowns. Do not fill gaps with guesses.
4. Classify risk as `low`, `medium`, or `high`; explain the consequence and reversibility.
5. Draft acceptance criteria as observable pass/fail checks and add stop conditions.
6. If a workspace is needed and shell is available, run `python3 scripts/sdlc.py new <id> --title <title> --owner <owner> --risk <risk>`.
7. Fill `task-contract.md` and `autonomy-plan.md`: least-privilege tools, filesystem/network scope, budgets, approval points, stop conditions, and kill switch.
8. Leave gates `pending` until evidence exists; never set human approval fields yourself.

## Output

Return a concise intake brief: goal, users, acceptance criteria, non-goals, risks, plan, stop conditions, and open questions. Reference the task workspace path and the next gate.

## Guardrails

- Do not mark a gate `pass`; only the owner can do that after evidence exists.
- Do not expand scope or permissions without explicit approval.
- Do not invent legal, security, or product facts.
- High-risk tasks require human approval and profile-specific review.
- Do not raise autonomy above the conservative manifest default without separate human approval and verified runtime enforcement.
