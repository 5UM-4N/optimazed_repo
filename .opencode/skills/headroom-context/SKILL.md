---
name: headroom-context
description: Use local Headroom MCP to reversibly compress large repetitive tool output when it is safe and likely to reduce context
---

## When to use

Use only for large repetitive logs, search results, JSON records, or tool output that is not the source being edited. For short output, exact source code changes, policy instructions, security evidence, or user messages, keep the original.

## Workflow

1. Confirm the Headroom MCP server is connected and the content is allowed for local processing.
2. Call `headroom_compress` only when the expected reduction is worth the extra call.
3. Preserve the returned retrieval hash alongside the compressed result.
4. Inspect the compressed output for retained errors, identifiers, boundaries, and source references.
5. If a relevant detail may have been omitted, call `headroom_retrieve` with the hash and a focused query; do not infer missing content.
6. If compression fails or the MCP is unavailable, use the original output unchanged.
7. Report provider token savings only when provider telemetry confirms them; otherwise treat Headroom counts as estimates/proxies.

## Guardrails

- This integration is MCP-only: it does not wrap OpenCode, change provider routing, or compress requests automatically.
- The project config forces offline mode, disables the upload beacon and local telemetry, and uses an in-memory original store.
- Do not send secrets, personal data, private prompts, credentials, or restricted code to the compressor.
- Never compress code that must be edited byte-for-byte, system/security rules, approval evidence, or a full error trace needed for debugging.
- The original is retrievable only while the MCP process's in-memory store retains it; keep the original tool output in the current task context when recovery is important.
- Do not state that compression preserves meaning without checking the output against the task's acceptance criteria.
