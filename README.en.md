# AI SDLC Control Plane — English summary

A practical ML lifecycle knowledge base and a local CLI for AI SDLC: task workspaces, artifacts, gates and evidence. The focus is verifiable recommendations and visible gaps, not a promise of complete coverage.

**Status: release `1.0.0`.** The CLI contract and the `task.json` v2 schema are fixed; breaking changes happen only in major versions. There is no SLA or support guarantee. See [Status and guarantees](#status-and-guarantees).

## Language scope

The deep documentation in this repository is written in Russian. This file is the English entry point: it summarizes the project and links to the primary material. Translation of individual guides is not in scope; if you need a specific topic in English, open an issue. A static docs site is published on GitHub Pages; the address is in the repository description.

## What it is

Two parts that keep each other honest:

- **Knowledge base** — guides covering the full cycle: problem framing, data, training and adaptation, RAG, agents, evaluation, security, operations, governance.
- **Local tooling** — the `sdlc` CLI, artifact templates, gate checks, the `automate.py` report and a weekly fingerprint check of primary sources. It runs offline, with no runtime dependencies, on Python 3.12+.

## Who it is for

- engineers and tech leads shipping AI features who want a process with evidence rather than an unchecked checklist;
- ML/AI specialists who need data, training, serving and evaluation procedures in one place;
- teams configuring agents and skills who want them bounded by checks;
- authors of internal standards: gates and templates can be adopted as a starting point and adapted.

It does not replace: a SaaS platform, legal advice, an audit, or certification.

## Why

AI-system decisions are usually scattered across chats, and "done" means different things to the author, a reviewer and an owner. This project makes the process explicit:

- gates with stop conditions and evidence, not just tracker statuses;
- artifacts — task contract, risk register, eval plan, release checklist — validated by a script;
- claim labeling: fact, observation, judgment, recommendation, unverified;
- volatile data is re-checked against the primary source instead of being copied into tables;
- bounded agent autonomy: high-risk decisions require explicit human approval;
- whole-system evaluation: quality, safety, latency, cost, reliability, maintainability;
- synchronized sources are treated as untrusted input, not as confirmed recommendations.

## Quick start

Editable install: the CLI reads templates from `docs/sdlc/templates` in the current checkout.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
sdlc --version
```

```text
sdlc 1.0.0
```

Validate the reference task (no network needed):

```bash
sdlc check examples/sdlc-demo
```

Create and track your own task:

```bash
sdlc init my-task --title "Validate input length" --owner team-or-person
sdlc status work/my-task
sdlc check work/my-task
```

Exit codes: `0` success, `1` validation error, `2` usage error, `3` open gates for `status`.

## What is inside

The guides below are in Russian:

- [AI SDLC Control Plane](docs/sdlc/README.md) — the full cycle with gates, artifact templates, the CLI and a worked example.
- [Documentation map](docs/README.md) — where to look for recommendations and how to read the material.
- [Quality and sources](docs/QUALITY.md) — how recommendations, figures and configurations are verified.
- [Project automation](docs/automation.md) — what runs automatically and what stays with a human.
- [Case study: quality gates](docs/case-studies/quality-gates.md) — what the local checks actually catch, with metrics and limits.
- [Remediation registry](docs/plans/remediation.md) — tasks, dependencies, blockers and evidence.
- [Roadmap](docs/ROADMAP.md) — stages and release criteria.

Runnable examples:

- [Offline RAG example](examples/rag-offline/README.md) — hybrid retrieval, rerank, access filtering and evaluation on a synthetic corpus.
- [RAG on a real corpus](examples/rag-real/README.md) — on-device embeddings, a SQLite vector store, BM25 and an entity graph, evaluated on this repository's documentation.
- [Offline agent/eval example](examples/agent-eval/README.md) — fake tools, allowlist, step tracing and an evaluation harness.
- [Cost harness](examples/cost-harness/README.md) — tokens, time and retries over recorded runs; no prices or currencies.

## Status and guarantees

Release `1.0.0`:

- **Works:** offline operation without runtime dependencies, the `init`, `status`, `check`, `learn` and `migrate` commands, `check_docs.py`, `automate.py`, `coverage_report.py`, ruff and pyright in CI, the docs site on GitHub Pages.
- **Stable:** the CLI contract, the `task.json` v2 schema and artifact templates; breaking changes only in major versions.
- **May change:** documentation structure and guide texts, added gates and checks, report formats.
- **Not promised:** an SLA, support for third-party models, providers and harnesses.
- **Limitations:** the material is not legal advice; legal review is not closed; there is no external reviewer — the release is confirmed by a documented self-review.

Release criteria and residual risks live in the [remediation registry](docs/plans/remediation.md) and the [execution log](docs/plans/remediation-log.md). The changelog is in [CHANGELOG.md](CHANGELOG.md).

## Checks

```bash
python3 scripts/check_docs.py
npx --yes markdownlint-cli2@0.24.2 "**/*.md"
python3 scripts/secret_scan.py
python3 scripts/reference_review.py --check
python3 scripts/sdlc.py check --all
python3 -m unittest discover -s tests -p 'test_*.py'
python3 scripts/automate.py --write reports/status.md
```

`check_docs.py` validates structure, internal links and anchors, and rejects external URLs. `markdownlint-cli2` checks Markdown formatting; repository rules live in `.markdownlint-cli2.yaml`. `secret_scan.py` looks for known token and key patterns in local files and does not print matched values. `reference_review.py` compares fingerprints against the review baseline. `sdlc.py` validates artifacts and gate closure; open gates exit non-zero. `automate.py` runs all checks and builds a report with a human review queue; CI runs it weekly.

## Contributing and support

- [Contributing](CONTRIBUTING.md) — scope, environment, checks and documentation rules.
- [Code of conduct](CODE_OF_CONDUCT.md) — expected behavior and how violations are handled.
- [Security policy](SECURITY.md) — supported versions, private reporting and disclosure.
- [Support](SUPPORT.md) — where to ask and what to include.
- [Governance](GOVERNANCE.md) — roles, decision making and bus factor.

## License

Code and documentation are distributed under the [MIT license](LICENSE) unless a file or directory states otherwise. Third-party material and licenses are listed in the [third-party notices](docs/reference/third-party.md).

Русская версия: [README.md](README.md).
