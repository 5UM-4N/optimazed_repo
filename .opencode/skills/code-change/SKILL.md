---
name: code-change
description: Plan, implement, verify, and report a bounded code change in an existing repository
---

## Workflow

1. Read repository instructions and check the working tree before editing.
2. State the requested outcome, scope, acceptance criteria, and relevant risk.
3. Inspect only relevant source/tests; preserve unrelated user changes and make the smallest compatible edit.
4. Run the narrowest relevant checks, inspect actual output, then review the complete diff and artifacts.
5. Report changes, checks, and limitations; never infer success from generated code alone.

Stop and ask if scope is materially ambiguous, user data may be deleted/overwritten, or an unapproved install, network/data transfer, publication, push, production action, or expanded credential is required.
