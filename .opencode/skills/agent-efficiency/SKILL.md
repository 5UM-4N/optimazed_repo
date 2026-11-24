---
name: agent-efficiency
description: Measure coding-agent cost without quality or safety regression
---

## Workflow

1. Define representative tasks and objective pass/fail criteria before changing the setup.
2. Record model/provider/version, harness and configuration, permissions, context, tool calls, retries, elapsed time, token categories, and cost when available.
3. Establish a baseline; change one factor at a time and rerun the same tasks.
4. Compare completed-task quality and total effort, not only input tokens or price per million tokens.
5. Include cache reads/writes, output, reasoning, retries, and failures where the provider exposes them; mark missing telemetry.
6. Keep an optimization only when the measured benefit is repeatable and quality/safety do not regress.
7. Report sample size, uncertainty, trade-offs, and conditions under which the result may not generalize.

Never send private project data to an external model or MCP server without authorization and an appropriate data policy.
