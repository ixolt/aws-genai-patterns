---
name: aws-genai-patterns
description: Use when designing, reviewing or choosing between approaches for a generative AI workload on AWS - RAG and Bedrock Knowledge Bases, agents and AgentCore, workflow versus agent orchestration, Guardrails and PII handling, model, capacity and inference choices (throttling, latency, cost, caching, cross-Region inference, data residency), evaluation and quality gates, observability and audit, prompt governance, streaming APIs. Also when asked which AWS service or feature fits a GenAI requirement, when checking whether Bedrock advice from before 2026 still holds, or when working through AIP-C01 (AWS Certified Generative AI Developer - Professional) scenarios.
license: MIT
metadata:
  version: "2026.12.0"
---

# AWS GenAI: the right approach at the right time

## Overview

A decision guide for generative AI architecture on AWS. For each situation it gives the default approach, the tempting alternatives, and the reason each alternative loses. It covers the AIP-C01 exam domains, is checked against AWS documentation, and is updated through re:Invent 2026. Facts are dated 2026-12-15.

This skill answers *which approach*. For API syntax and setup steps use the AWS docs, and the `amazon-bedrock` (Bedrock, AgentCore) and `aws-ai-ml` (SageMaker AI) skills from the Agent Toolkit for AWS if they are installed.

## How to use it

1. **Pull out the deciding constraints before naming any service.** Use the table below. Most wrong designs solve the right problem under the wrong constraint.
2. **Open the reference for the domain** (router at the bottom) and find the matching situation.
3. **Read [references/whats-new.md](references/whats-new.md)** when the design touches agents, knowledge bases, vector stores, endpoints or model choice, Lambda limits, or any service last used before mid-2026. Several defaults changed, and Bedrock Agents Classic, Amazon Kendra and Amazon Q Business no longer accept new customers, and the Amazon Q Developer IDE plugins and subscriptions are ending.
4. **Verify load-bearing facts in AWS docs** before committing: quotas, model IDs, Region availability, preview versus GA. This file ages; search the docs (for example with the AWS MCP server's `search_documentation` tool) for anything a design depends on. When this skill and another source disagree on a dated fact, the AWS docs decide.
5. **State the choice, its reason, and the alternative you rejected and why.** That is what makes a recommendation reviewable.

## Constraint → what it selects

| Requirement wording | Selects | Rules out |
| --- | --- | --- |
| "least operational overhead", "least development effort", "minimal custom code" | The native managed feature: Knowledge Bases, a Guardrails policy, an evaluation job, invocation logging, AppConfig, Flows | Lambda glue, self-hosted models, pipelines that rebuild a feature |
| "must never", "always", "exactly", "deterministic", thresholds, approvals | Enforcement outside the model: a tool with a schema, a workflow state, a guardrail, IAM or SCP, a gateway policy | Prompt instructions, agent reasoning |
| "within N ms", "users are waiting" | Streaming at every hop, parallel calls, a faster model, latency-optimized inference, Priority tier | Batch, queues, serial chains, a synchronous judge or human review |
| "spiky", "unpredictable", "no fixed cost" | On-demand with a cross-Region inference profile; Flex or batch for deferrable work | Capacity reserved for peak |
| "steady, high, predictable volume" | Reserved tier (base models) or Provisioned Throughput (custom models) | On-demand plus retries |
| "data must stay in the EU" (or another geography) | In-Region inference or a geographic inference profile, Regional guardrail, in-Region storage | Global profiles, "nearby Region plus encryption" |
| "immutable", "tamper-proof", "audit of every interaction" | Model invocation logging to S3 with Object Lock, plus CloudTrail | S3 versioning, CloudTrail alone, DynamoDB with TTL |
| "versus baseline", "thresholds must adapt" | CloudWatch anomaly detection | Static threshold alarms |
| "without redeploying" | AWS AppConfig | Lambda environment variables, stage variables |
| "cite sources", "only from approved documents" | Knowledge Bases `RetrieveAndGenerate` plus a contextual grounding check | "Cite your sources" in the prompt, fine-tuning |
| "chooses tools by reasoning", open-ended requests | An agent (AgentCore) | A static workflow |
| "fixed sequence of steps" | Bedrock Flows or Step Functions | An agent |

## Five rules behind most decisions

1. **Managed feature before glue.** When Bedrock or AWS ships the capability (connectors, metadata filters, hybrid search, reranking, query decomposition, PII masking, evaluation, prompt versions), a Lambda or SageMaker re-implementation is the anti-pattern, unless a stated requirement cannot be met by the feature.
2. **Enforce in the platform, not in the prompt.** A system prompt is guidance and is the thing under attack. Mandatory behaviour belongs in guardrails, tool schemas, workflow states, IAM and policies.
3. **Fix the layer that is broken.** Truncation is a token problem, not memory or timeouts. Throttling is a model-quota problem, not Lambda concurrency. Irrelevant retrieval is a filter, chunking or ranking problem, not embedding size. Hallucination is a grounding problem, not a content-filter or temperature problem.
4. **Filter and redact as early as the requirement demands.** Filter before vector search, not after. Redact before indexing when the model must never see the data; mask at inference when visibility depends on the caller.
5. **Capture inline, evaluate offline.** Log every invocation out of band, score quality in evaluation jobs, gate releases in CI/CD. Only cheap deterministic checks (guardrails) belong in the request path.

## Red flags: stop and re-check the design

- A Lambda function that retrieves, chunks, detects PII, routes models or scores quality where a managed feature exists.
- A business-mandatory rule implemented as a sentence in the system prompt.
- Guardrails asked to do something other than content policy: force content in, orchestrate, cap tokens, measure fairness.
- CloudTrail as the record of what was said; S3 versioning as immutability; static alarms for a drifting baseline.
- Provisioned Throughput bought to fix latency, or invoked with the base model ID.
- An agent for a fixed pipeline, or a static workflow for open-ended tool choice.
- A NAT gateway on a "private only" path; a global inference profile under a residency rule.
- Bigger embeddings, a new embedding model or a store migration to fix retrieval relevance.
- A judge model or human reviewer in the synchronous request path.
- New work on Bedrock Agents Classic, Amazon Kendra or Amazon Q Business (all closed to new customers in 2026).

More cross-domain anti-patterns, including the "wrong tool for the job" table: [references/anti-patterns.md](references/anti-patterns.md).

## References

| The question is about | Read |
| --- | --- |
| RAG, Knowledge Bases, chunking, retrieval quality, vector stores, citations | [references/rag-and-retrieval.md](references/rag-and-retrieval.md) |
| Agents, AgentCore, tools, MCP, workflows, human approval, multi-agent | [references/agents-and-orchestration.md](references/agents-and-orchestration.md) |
| API choice, throttling, latency, cost, caching, cross-Region inference with residency rules and SCPs, self-hosting | [references/inference-capacity-cost.md](references/inference-capacity-cost.md) |
| Guardrails, PII (including PII in RAG content), prompt injection, hallucination control, bias | [references/guardrails-and-safety.md](references/guardrails-and-safety.md) |
| IAM, private networking, audit, governance, multi-account, data lake access | [references/security-and-governance.md](references/security-and-governance.md) |
| Evaluation, quality gates, monitoring, tracing, symptom → cause | [references/evaluation-and-observability.md](references/evaluation-and-observability.md) |
| Streaming APIs, runtime configuration, rollouts, event-driven pipelines, IaC | [references/integration-and-deployment.md](references/integration-and-deployment.md) |
| Data preparation, documents, audio, video, customization, PoC scoping | [references/data-and-multimodal.md](references/data-and-multimodal.md) |
| What changed since mid-2026, closed services, re:Invent 2026 | [references/whats-new.md](references/whats-new.md) |
| Which tool is not for which job; cross-domain anti-patterns | [references/anti-patterns.md](references/anti-patterns.md) |
| AIP-C01 study: exam shape, working a scenario question, earlier versus current practice | [references/exam-notes.md](references/exam-notes.md) |
