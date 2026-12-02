# Autonomy plan: {{title}}

- ID: {{id}}
- Owner: {{owner}}
- Risk: {{risk}}
- Date: {{date}}

## Autonomy level

Machine-readable policy source: `task.json` → `autonomy`. Defaults: `approve` for low/medium risk, `suggest` for high risk. The Markdown plan explains rationale; keep it consistent with the manifest.

## Task scope

- Goal:
- Allowed files/resources:
- Explicitly out of scope:

## Allowed tools and actions

- Read:
- Write:
- Network:
- Shell/tools:
- External side effects:

## Explicitly denied

- Production access unless separately approved.
- Credential creation, disclosure, or scope expansion.
- External publication, messages, payments, or irreversible data changes without approval.

## Budgets

Set `max_steps`, `max_tool_calls`, `max_retries`, `max_runtime_minutes`, `network_access`, `network_allowlist` and `filesystem_scope` in `task.json`.

These are declared limits. The SDLC CLI validates shape and high-risk approval evidence; it does not enforce runtime budgets or create a sandbox. The harness must enforce them.

## Human approval

- Approval points:
- `human_approver` in `task.json`:
- `approval_evidence` in `task.json`:
- Approval expires or is re-evaluated when:

## Stop conditions

- Acceptance criteria conflict or are not measurable.
- A required fact or evidence cannot be verified.
- The task reaches a budget, permission, or scope boundary.
- A tool requests broader access than this plan grants.
- A security, privacy, or high-impact risk appears.

## Kill switch and recovery

- Stop signal / command:
- How to cancel in-flight work:
- How to revoke credentials or tool access:
- Rollback / recovery owner:

## Audit and results

- Record task/run IDs, decisions, tool actions, approvals, and verification evidence.
- Do not store secrets, private prompts, or unnecessary personal data in the audit record.
- Completion result: pass | fail | partial | not verified.
- Human reviewer:
