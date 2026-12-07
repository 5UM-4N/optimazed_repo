---
name: graphify-context
description: Use the local code knowledge graph to trace components, imports, callers, and architecture before broad codebase exploration
---

## Workflow

1. Use Graphify for cross-file relationships, architecture orientation, likely affected components, or an impact query. For a small/local question, use exact search and read the files directly.
2. Check graph freshness. If missing or stale, rebuild with the pinned local package in code-only mode:
   `GRAPHIFY_BACKEND=none uvx --offline --python 3.13 --from 'graphifyy[mcp]==0.9.127' graphify extract . --code-only`
3. Query the connected `graphify` MCP tools (`query_graph`, `get_node`, `get_neighbors`, `shortest_path`, `affected`) with bounded depth/output.
4. Treat `EXTRACTED` edges as source observations and `INFERRED` edges as hypotheses. Confirm important conclusions in the actual source and tests.
5. Use `get_section` only when a graph result identifies a relevant document heading; otherwise read the file directly.
6. After source changes that affect structure, rebuild the local graph before relying on impact results.

## Output

Return relevant paths/symbols, graph provenance/confidence, source files independently confirmed, and unresolved edges or missing coverage. The graph is a navigation aid, not proof of behavior.

## Guardrails

- The configured Graphify run is local and code-only; do not enable a semantic/cloud backend without explicit approval.
- Do not index secrets, private data, vendored code, generated output, or directories outside this project.
- Do not use graph `INFERRED` relations as facts or as the sole basis for authorization/security decisions.
- Rebuilds write generated data under ignored `graphify-out/`; do not commit graph dumps by default.
- If graph freshness or target identity is uncertain, fall back to source search and tests.
