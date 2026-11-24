---
name: mcp-evaluation
description: Evaluate MCP necessity, risk, and measured overhead
---

## Evaluation checklist

1. State the workflow gap the server addresses and whether a CLI or built-in tool is sufficient.
2. Verify the server's publisher, license, maintenance status, transport, and dependency chain.
3. Inventory tools, scopes, filesystem/network access, authentication, data retention, and trust boundaries.
4. Prefer least privilege, project-scoped configuration, explicit approvals for consequential actions, and no embedded secrets.
5. Estimate fixed prompt/tool-schema overhead, per-call output, latency, and operational burden.
6. Pilot one server on representative tasks; compare quality, total tokens/cost, time, failures, and security exposure.
7. Document version, setup, required environment variables (names only), limitations, and an uninstall/disable path.
8. Keep it only if measured value exceeds its context and risk costs; otherwise leave it disabled or remove it.

Do not connect a server merely because it is popular or available.
