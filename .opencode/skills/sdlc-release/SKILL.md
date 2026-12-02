---
name: sdlc-release
description: Assess SDLC release readiness from gates, evidence, rollback, and residual risk
---

## Workflow

1. Read `task.json`, `autonomy-plan.md`, `release-checklist.md`, `risk-register.md`, `eval-plan.md`, and the system card.
2. Check that every gate is `pass` or `waived`; a waiver needs owner, evidence, and reason.
3. Confirm that release evidence covers tests, security/privacy findings, monitoring, rollback, and owner.
4. Identify blockers: missing evidence, open high risk, unverified rollback, absent on-call, or unresolved legal/compliance questions.
5. Separate release blockers from residual risks that the owner explicitly accepted.
6. Confirm the harness/runtime actually enforces the declared autonomy budgets, tool scopes, approval points, and kill switch; the CLI only validates the policy record.
7. Return `pass`, `conditional`, or `blocked`; never approve a high-risk release without human sign-off.

## Output

Return release readiness with: gate status, blockers, accepted residual risks, rollback status, owner, and the next action. Reference the exact files and fields used.

## Guardrails

- Do not edit the task workspace, code, or configuration.
- Do not treat a green test suite as a complete release review.
- Do not hide an open risk behind a `waived` gate without a reason and owner.
- Do not approve production access or irreversible actions.
- Do not treat a populated `autonomy-plan.md` as evidence that the runtime enforces it.
