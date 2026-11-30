---
name: fact-verification
description: Verify technical claims against current documentation or reproducible tests
---

## Workflow

1. Turn the assignment into a small set of answerable questions and fix the scope, period, and evidence threshold.
2. Verify product behavior against current official documentation and scientific claims against current, reproducible evidence.
3. Read the relevant material itself; a search summary is not verification.
4. Record the product/version, date checked, scope, test conditions, and uncertainty for fast-changing claims.
5. Label claims as **fact**, **measurement**, **estimate**, **recommendation**, or **unverified**. Keep one experiment separate from a general rule.
6. Include platform/provider scope and assumptions needed to reproduce a result.
7. Track source status: `no-results` is not the same as `partial`, `timeout`, `auth-failed`, `rate-limited`, `schema-drift`, or `error`.
8. Deduplicate by stable URL/ID, not title. Check entity grounding and recency.
9. Preserve citations to the exact item; never reconstruct or guess a URL.
10. Summarize in Russian. Keep only conclusions useful for agent-assisted software development, token/resource efficiency, skills, or MCP.
11. Keep repository guidance self-contained. Do not edit files unless the user asks for implementation.

## Quality bar

- Never fabricate a quote, version, price, benchmark score, or date.
- Prefer a narrower verified claim over a broad claim that cannot be checked.
- If documentation conflicts or is inaccessible, state that explicitly.
- Do not claim a source is empty when it was partial, blocked, or failed.
- Do not copy private code, secrets, personal data, or unlicensed material into the repository.
- For a larger research task, follow [research pipeline](../../../docs/agent-engineering/research-pipeline.md).
