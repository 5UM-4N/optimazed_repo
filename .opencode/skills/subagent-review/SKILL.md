---
name: subagent-review
description: Coordinate task briefs, independent review packages, fix loops, and verification-before-completion
---

## Workflow

1. Write one task brief per unit of work. Include context paths, constraints, acceptance criteria, stop conditions, and the report path.
2. Dispatch one implementer at a time. Do not run parallel implementers that may edit the same files.
3. Ask the implementer for changes, commands, actual results, limitations, and open questions.
4. Build a review package: brief, base/head or diff, tests run, known limitations, and reviewer focus.
5. Use a read-only reviewer. Ask for critical/important/minor findings, not a generic "check everything".
6. Run the fix loop: verify each finding, fix one item at a time, and re-review only changed areas and regressions.
7. Before claiming completion, run the full verification command, read the output and exit code, and confirm the claim.
8. Record durable lessons in a learning record when the pattern repeats.

## Output

Return the task brief path, review package path, findings summary, fix status, verification commands/results, and remaining risks.

## Guardrails

- Do not edit `AGENTS.md`, skills, permissions, or CI on behalf of a subagent without human approval.
- Do not put secrets, personal data, or unrelated session history in a brief or review package.
- Do not accept "looks good" as review evidence.
- Do not claim completion from an implementer's report alone; verify independently.
- If a check cannot be reproduced, report `not verified`.
