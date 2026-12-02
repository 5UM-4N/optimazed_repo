# Autonomy plan: Проверка длины входного значения

- ID: sdlc-demo
- Owner: demo-owner
- Risk: low
- Date: 2026-11-30

## Autonomy level

`approve`. The agent may prepare a bounded diff; a human reviews before accepting changes.

## Task scope

- Goal: demonstrate validation of a user-name length contract.
- Allowed files/resources: synthetic SDLC artifacts only.
- Explicitly out of scope: production code, real API, deployment, user data.

## Allowed tools and actions

- Read repository source and tests.
- Edit task workspace in the target implementation repository after approval.
- Run local tests with bounded output.
- Network access is disabled.

## Explicitly denied

- No production access or deployment.
- No credential creation or permission expansion.
- No external publication or irreversible data changes.

## Budgets

Values enforced by a runtime harness must match `task.json` → `autonomy`.
This example documents limits; it does not execute an agent or enforce a sandbox.

## Human approval

- Approval points: accept code diff; release to production.
- `human_approver` in `task.json`: not applicable to this synthetic example.
- `approval_evidence` in `task.json`: not applicable.
- Re-evaluate on scope, data, tools, or risk change.

## Stop conditions

- Product semantics or length unit are unclear.
- Work requires touching production data or credentials.
- Any budget, permission, or scope boundary is reached.
- Verification evidence cannot be reproduced.

## Kill switch and recovery

- Stop the agent run in its host.
- Revoke task-scoped credentials if any were issued.
- Review the diff and revert only the task-owned changes.

## Audit and results

- Record task/run IDs, tool actions, approvals, and verification.
- Keep secrets and personal data out of logs.
- Completion result: `waived` for implementation, verification, review, and release gates.
- Human reviewer: demo-owner for the artifact structure only.
