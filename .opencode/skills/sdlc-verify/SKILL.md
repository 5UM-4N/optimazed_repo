---
name: sdlc-verify
description: Verify an implementation against acceptance criteria and produce reproducible evidence
---

## Workflow

1. Read the task contract, design, and current diff. Do not edit the code being verified.
2. Check each acceptance criterion separately; record pass, fail, or not verified.
3. Run the narrowest relevant tests, then broader checks if the change is cross-cutting.
4. Include negative, boundary, and failure cases; do not rely only on the happy path.
5. Record exact commands, versions, results, and limitations. Mark unavailable metrics as `н/д`.
6. Separate confirmed failures from uncertainty and from unrelated pre-existing issues.
7. Update `eval-plan.md` with criteria, evidence, results, and limitations only when the evidence is real.

## Completion gate

Before any claim that work is complete, fixed, or passing:

1. Identify the exact command or scenario that proves it.
2. Run the full check on the current state.
3. Read the complete output, exit code, and failure count.
4. Confirm the output supports the specific claim.
5. Only then report success.

Do not use "should work", "probably", "looks right", or a previous run as proof. If a check cannot be reproduced, report `not verified` and state what is missing.

## Output

Return a short verification report: criterion → result → evidence; failures; coverage gaps; and whether the verification gate can be considered.

## Guardrails

- Never mark a criterion pass because the implementation looks plausible.
- Do not weaken tests, disable checks, or change the code to make a test pass.
- Do not treat a model's confidence or a nice demo as evidence.
- If the environment cannot reproduce the check, report `not verified`.
- Do not treat a partial or failed source as proof that no data exists.
- Ask a reviewer to inspect the diff; do not rely only on the implementer's report.
