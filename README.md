# aws-genai-patterns

[![Checks](https://github.com/ixolt/aws-genai-patterns/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/ixolt/aws-genai-patterns/actions/workflows/check.yml)
[![Release](https://img.shields.io/github/v/release/ixolt/aws-genai-patterns?label=release)](https://github.com/ixolt/aws-genai-patterns/releases/latest)
[![Licence](https://img.shields.io/github/license/ixolt/aws-genai-patterns?label=licence)](LICENSE)

An agent skill that helps a coding agent choose the right approach for generative AI workloads on AWS, and steer away from the wrong one.

It is a decision guide, not a tutorial. For each situation it gives the default approach, the tempting alternatives, and the reason each alternative loses. It covers Amazon Bedrock, Bedrock AgentCore, Knowledge Bases, Guardrails, SageMaker AI and the serverless, security and observability services around them.

Facts are dated **2026-12-15** and include the changes announced through AWS re:Invent 2026.

## What you get

With the skill installed, an agent that is asked to design or review a GenAI system on AWS will:

1. Pull out the deciding constraints before naming any service ("least operational overhead", "must never", "within N ms", "data must stay in the EU").
2. Open the reference for the domain and find the matching situation.
3. Check what changed recently, so it does not build on a service that is closed to new customers or on a limit that no longer exists.
4. State its choice, the reason, and the alternative it rejected.

A few examples of what it knows:

| Situation | Default | Common mistake |
| --- | --- | --- |
| Stream model tokens through API Gateway | REST API with response streaming | HTTP API, which does not stream Lambda responses |
| PII must never reach the model in a RAG system | Redact before indexing | A guardrail on the answer, which runs after the model has seen the chunks |
| Users ask the same thing in different words | A semantic cache you build | Prompt caching, which only reuses an identical prefix |
| Refunds over a threshold need approval | A Step Functions workflow exposed to the agent as a tool | A rule in the agent's instructions |
| A new agent in a new account | AgentCore harness | Bedrock Agents Classic, closed to new customers since July 2026 |
| Retrieval misses exact part numbers | Hybrid search, then reranking | An embedding model with more dimensions |

## What testing shows

Three tests were run on 2026-12-15, each with and without the skill. In short: the skill reliably supplies facts that changed after a model was trained, and it did not measurably improve design judgement that does not depend on recent facts.

The test inputs, the rubrics and the procedure are in [evals/](evals/README.md), so the tests can be rerun.

**Setup.** Two models from the same family were tested, a large one and a small, fast one, both with training data that ends in mid-2026. Every run was closed-book, with no web search and no documentation tools, so the comparison isolates what the skill adds. Except where noted, a separate grader scored anonymised answers against a fixed rubric without knowing which run produced them.

### Test 1: twelve design decisions

Each scenario describes a requirement and a team's proposal, and asks for a recommendation. Score: 1 for correct, 0.5 for the right direction without the key fact, 0 for wrong.

| Model | Without the skill | With the skill |
| --- | --- | --- |
| Large (graded by the author, not blind) | 9.5 of 12 | 12 of 12 |
| Small | 8.5 of 12 | 12 of 12 |

Every point lost without the skill was on a fact that changed in 2026.

### Test 2: reviewing flawed designs

Eight design documents containing 47 planted problems. The score is the number of planted problems a review identified.

| Kind of planted problem | Large, without | Large, with | Small, without | Small, with |
| --- | --- | --- | --- | --- |
| Design flaws that do not depend on recent facts (35) | 35 | 35 | 33.5 | 35 |
| Flaws that depend on a 2026 change (4) | 2.5 | 4 | 2 | 4 |
| General cloud and security flaws outside the skill's subject (8) | 8 | 8 | 8 | 8 |
| Total (47) | 45.5 | 47 | 43.5 | 47 |

### Test 3: reviewing sound designs

Two designs with no planted problems, to check for false alarms. One uses long-established features; the other correctly uses features introduced in 2026.

| | Large, without | Large, with | Small, without | Small, with |
| --- | --- | --- | --- | --- |
| Verdict on the long-established design | approve | approve | approve with minor changes | approve with minor changes |
| Verdict on the 2026-features design | approve with minor changes | approve | major rework | approve with minor changes |
| False statements about the 2026-features design | 2 | 0 | 2 | 0 |

Without the skill, both models stated that a Lambda function cannot run longer than 15 minutes and that Amazon S3 Vectors has no hybrid search. Both statements were true once and are no longer. The small model rejected a sound design on that basis.

### What this shows

- **Recent facts: a clear gain.** Without the skill, both models missed or hedged on 2026 changes, stated outdated limits as current, and raised false alarms about valid new designs. With the skill, neither did.
- **Design judgement that does not date: no measurable gain.** The large model found all 35 such problems without the skill. The small model went from 33.5 to 35, which is too small a difference to call from a single run.
- **No harm.** The skill did not reduce the detection of general problems and caused no false alarms on sound designs.

So expect the skill to keep an agent current, and to make it check before it builds on a service that is closed or a limit that has moved. Do not expect it to make a capable model a better architect.

### Limits of these tests

- Each arm was run once, on one model family.
- The scenarios, the designs and the rubric were written by the skill's author, and the planted problems come from areas the skill covers.
- The planted problems were stated plainly enough that every run found almost all of them, so the tests cannot tell whether the skill helps on subtler designs.
- The runs were closed-book. An agent with live access to documentation could close part of the gap on recent facts, but only when it thinks to check.

### What it costs

`SKILL.md` is about 1,200 words. Each reference is between 800 and 2,100 words, and a typical question loads the main file plus one to three references.

## Contents

| File | Covers |
| --- | --- |
| [SKILL.md](SKILL.md) | How to use the skill, the constraint table, five rules, red flags, and the router to the references |
| [references/rag-and-retrieval.md](references/rag-and-retrieval.md) | Knowledge Bases, chunking, retrieval quality, vector stores, citations |
| [references/agents-and-orchestration.md](references/agents-and-orchestration.md) | AgentCore, tools, MCP, workflows, human approval, multi-agent |
| [references/inference-capacity-cost.md](references/inference-capacity-cost.md) | API choice, throttling, latency, cost, caching, cross-Region inference, self-hosting |
| [references/guardrails-and-safety.md](references/guardrails-and-safety.md) | Guardrails, PII, prompt injection, hallucination control, bias |
| [references/security-and-governance.md](references/security-and-governance.md) | IAM, private networking, audit, multi-account control, data lake access |
| [references/evaluation-and-observability.md](references/evaluation-and-observability.md) | Evaluation, quality gates, monitoring, tracing, symptom to cause |
| [references/integration-and-deployment.md](references/integration-and-deployment.md) | Streaming APIs, runtime configuration, rollouts, event-driven pipelines |
| [references/data-and-multimodal.md](references/data-and-multimodal.md) | Data preparation, documents, audio, video, customization |
| [references/whats-new.md](references/whats-new.md) | What changed since mid-2026, closed services, re:Invent 2026 |
| [references/anti-patterns.md](references/anti-patterns.md) | Which tool is not for which job, features that do not exist, a design review checklist |
| [references/exam-notes.md](references/exam-notes.md) | Study notes for the AWS Certified Generative AI Developer - Professional (AIP-C01) exam |

The agent reads `SKILL.md` first and opens a reference only when a question needs it. The [evals/](evals/README.md) folder holds test material and is never loaded by the skill.

## Install

The skill follows the [Agent Skills](https://agentskills.io) format: a folder with a `SKILL.md`. Put the folder where your agent looks for skills, and keep the folder name `aws-genai-patterns`.

Claude Code, for all your projects:

```bash
git clone https://github.com/ixolt/aws-genai-patterns ~/.claude/skills/aws-genai-patterns
```

Claude Code, for one project:

```bash
git clone https://github.com/ixolt/aws-genai-patterns .claude/skills/aws-genai-patterns
```

Other agents that support the format: clone or copy the folder into that agent's skills directory.

To update, run `git pull` in the folder.

## Use

The skill loads on its own when a request matches its description. You can also name it. Example requests:

- "Review this design: an HTTP API in front of a Lambda function that streams Bedrock responses."
- "We need RAG over support tickets, and PII must never be sent to the model. What should we build?"
- "Our Bedrock calls are throttled at peak, and we cannot commit to fixed capacity. What are the options?"
- "Should this refund process be an agent or a workflow?"
- "Is advice from 2025 about Bedrock Agents still valid?"

## How current is it

AWS generative AI services change every month. This skill handles that in three ways:

- Every reference states the date its facts were checked.
- [references/whats-new.md](references/whats-new.md) lists services closed to new customers, defaults that changed, limits that older advice gets wrong, and preview features that should not be depended on yet.
- The skill tells the agent to verify quotas, model IDs, Region availability and preview status in the AWS documentation before committing to a design.

Treat it as a well-informed colleague, not as the source of truth. When the skill and the AWS documentation disagree, the documentation is right.

## Versions

Versions are date-based: `YYYY.MM.N`. `YYYY.MM` is the month in which the facts were last checked against the AWS documentation, and `N` counts releases within that month. The version is in the `metadata.version` field of `SKILL.md`, each release is a git tag such as `v2026.12.0`, and changes are listed in [CHANGELOG.md](CHANGELOG.md).

Releases are cut by the workflow, not by hand. When a commit on `main` carries a version that has no tag yet, the workflow tags that commit and publishes a GitHub release with the version's changelog entry. A change to `SKILL.md` or to anything under `references/` that does not raise the version fails the check.

To stay on a known version, check out its tag after cloning. To follow updates, stay on `main` and run `git pull`.

## Scope

In scope: which approach to choose, when, and what to avoid.

Out of scope: API syntax, step-by-step setup and code samples. Use the AWS documentation for those, or the skills in the Agent Toolkit for AWS.

## Contributing

Corrections and additions are welcome. Please:

1. Cite the AWS documentation page or announcement that supports the change.
2. Keep the form of the file you edit: situation, what to do, what not to do and why.
3. Update the date line of the file, and [references/whats-new.md](references/whats-new.md) when a default or a limit changes.
4. When you change `SKILL.md` or anything under `references/`, raise `metadata.version` in `SKILL.md` and add an entry to [CHANGELOG.md](CHANGELOG.md). Changes to the README, the tests or the workflow need no new version.
5. Run `python3 .github/scripts/check_skill.py` before opening a pull request. The same check, a Markdown linter and the version check run on every pull request.

## Disclaimer

This is an independent project. It is not affiliated with, sponsored by or endorsed by Amazon Web Services. AWS service names are trademarks of Amazon.com, Inc. or its affiliates.

The guidance is provided as is, without warranty. Verify it against the AWS documentation and test it in your own environment before relying on it in production.

## Licence

[MIT](LICENSE)
