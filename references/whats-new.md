# What changed: mid-2026 through re:Invent 2026

Compiled 2026-12-15 from AWS What's New posts, AWS documentation changelogs and re:Invent 2026 (November 30 to December 4). Items were confirmed on AWS pages; status labels are as published on that date.

This file is the part of the skill that ages fastest. Anything marked preview may have gone GA, changed name or been withdrawn. Check the docs.

## Contents

- Closed to new customers or ending
- Defaults that changed
- Numbers that older advice gets wrong
- New, generally available
- Preview: know it exists, do not depend on it yet
- Models
- Renames
- How to refresh this file

## Closed to new customers or ending

| Service | Status | Go to |
| --- | --- | --- |
| Amazon Bedrock Agents (now "Agents Classic") | Maintenance mode since 2026-06-30; closed to new customers 2026-07-30. Accounts without prior use get `AccessDeniedException` on `CreateAgent` | AgentCore harness; code-defined agents on AgentCore Runtime for what the harness cannot express |
| Amazon Kendra | Maintenance mode 2026-06-30; closed to new customers 2026-07-30 | Bedrock Managed Knowledge Base |
| Amazon Q Business | Maintenance since 2026-06-30; closed to new customers (AWS states no single date in its notice) | AWS Quick (formerly Amazon Quick); Managed Knowledge Base for retrieval |
| Amazon Q Developer IDE plugins and paid subscriptions | No new sign-ups since 2026-05-15; end of support 2027-04-30 | Kiro |
| Q Developer for GitHub app | No new installs since 2026-11-18; ends 2027-01-30 | Kiro |
| Stability AI models on Bedrock | Legacy since 2026-11-09; end of life 2027-05-09 | Another image model |
| SageMaker Ground Truth Plus | End of support 2026-06-30 | Ground Truth, SageMaker AI data preparation |
| AWS Labs skills and plugins for coding agents | Replaced (October 2026) | Agent Toolkit for AWS, AWS MCP Server |

Existing workloads on the first three keep running and are supported. The point is: do not start new work there, and plan migrations.

## Defaults that changed

| Was | Now | Why |
| --- | --- | --- |
| Bedrock Agents with action groups | AgentCore harness (managed loop) | Classic is closed to new customers; the harness has managed defaults, built-in tools and lifecycle hooks |
| Customer-managed knowledge base on OpenSearch Serverless as the starting point | Managed Knowledge Base (GA mid-2026) | AWS-recommended; managed storage, hybrid search, reranking, connectors, document ACLs, agentic retrieval, scheduled sync |
| `bedrock-mantle` for OpenAI-compatible APIs | `bedrock-runtime` for new applications | Docs recommend it; it serves Responses, Chat Completions, Messages, Converse and InvokeModel. Mantle stays supported for features only it has |
| Provisioned Throughput as the capacity lever for base models | Service tiers: Priority, Standard, Flex per request; Reserved for commitments. Provisioned Throughput mainly for custom models with steady volume (custom models also have on-demand deployments) | Tiers need no reservation for Priority and Flex and share one quota |
| SCP that requires a guardrail identifier, plus StackSets | Organization-level and account-level guardrail enforcement | Central, applies to every invocation without caller cooperation |
| `ApplyGuardrail` at every agent step | `InvokeGuardrailChecks` inside agent loops; guardrail checks in AgentCore Gateway policy | Resource-less, per-step scores; enforcement outside the agent |
| Custom tokenizers and a DynamoDB ledger for token accounting | `CountTokens` API, application inference profiles with cost allocation tags, IAM-principal cost allocation, AI Cost Dashboard and AI budgets | Native billing dimensions; budgets can block Bedrock spend |
| OpenSearch whenever hybrid search or rich metadata filters are needed | Consider S3 Vectors first for cost-sensitive RAG | It always had metadata filters; in late 2026 it added pre-filtering for selective filters (September), BM25 hybrid search (November) and a 40 KB filterable-metadata limit, up from 2 KB (November) |
| A separate vector store beside DynamoDB | DynamoDB vector indexes (GA August 2026) when vectors belong with operational items | `SearchVectors`, inline filters |
| Prompt-and-parse JSON with retries | Structured outputs | All Claude models on both endpoints since October 2026 |
| Client-side model fallback and retry code | AgentCore Gateway inference targets with fallback chains and a circuit breaker (October 2026) | One governed endpoint for the existing Bedrock SDK |
| Lambda function URLs, WebSocket APIs or custom adapters as the only ways to stream tokens over HTTPS | API Gateway REST API response streaming (`STREAM` transfer mode, since November 2025); Lambda Web Functions | A managed HTTPS front door with auth and usage plans. HTTP APIs never streamed Lambda responses and still do not |
| Generic AppConfig freeform configuration for model settings | AppConfig AI model invocation and AI prompt profiles (November 2026) | Typed, with gradual rollout and automatic rollback |
| A do-it-yourself agent memory on a vector database | AgentCore Memory, or Amazon OpenSearch Memory (GA November 2026) | Extraction, consolidation and retrieval are managed |
| A third-party search API plus scrape-and-cite code | AgentCore Web Search (`InvokeWebSearch`) and Web Answer (GA November 2026) | Stays inside AWS, returns citations, 5,000 free queries a month |
| Lambda authorizer and pre-registered Cognito clients for MCP auth | API Gateway native JWT authorizer for REST (November 2026); Cognito dynamic client registration, client ID metadata documents and token exchange (November 2026); AgentCore Identity consent portal (September 2026) | Built in; no authorizer function or self-hosted callback to run |
| AgentCore Runtime V1 | Runtime platform version V2 (default for new runtimes since 2026-11-12) | Snapshot starts under 2 s, scale to zero, x86, images to 10 GB. Pin `platformVersion` in IaC |
| Contextual grounding (now "Classic" tier) for chat and agent answers | Standard tier (October 2026) | Handles conversational and reasoning responses; needs a cross-Region guardrail profile |

## Numbers that older advice gets wrong

- Lambda function timeout maximum: 30 minutes (was 15), for synchronous, asynchronous and event-source invocations of standard on-demand functions. 90 minutes for asynchronous and event-source invocations on Lambda Managed Instances. API front doors keep their own, shorter limits.
- Lambda durable functions: 30,000 operations per execution (was 3,000); 1 MB checkpoints (was 256 KB).
- S3 Vectors filterable metadata: up to 40 KB per vector on an `ENHANCED` index (was 2 KB; `CLASSIC` indexes stay at 2 KB until moved with `UpdateIndexMode`).
- AgentCore Runtime: not ARM64-only (x86 on V2); sessions up to 8 vCPU and 32 GB.
- AgentCore Memory short-term retention: up to 10 years (was 1 year); short-term memory is priced by consumption.
- AgentCore Gateway default tool-call rate: 2,000 TPS (was 200).
- OpenSearch Serverless default refresh interval: 5 s (was 10 s).
- Claude on Bedrock accepts up to 600 PDF pages per request with the 1M-token context.
- Step Functions state payload is still 256 KiB.

## New, generally available

### Bedrock

- Amazon Ergo (`amazon.ergo-1.0`, 2026-12-01): Amazon's open-weight model for coding and agentic work. 1M context, fast, low price, reachable through `us.` and `global.` inference profiles only. Not supported with Knowledge Bases, Intelligent Prompt Routing or `CountTokens`.
- Web Search server-side tool for OpenAI models on `bedrock-runtime`.
- Advanced Prompt Optimization: rewrites and shortens prompts, system prompts and tool descriptions against your evaluation data.
- Cross-account guardrail safeguards (organization-level and account-level enforcement).
- AI cost governance: AI Cost Dashboard and AI budgets (user and group budgets in preview).

### AgentCore

- Harness (GA July 2026) with managed defaults, built-in tools (`todo_write`, `subagent`, `web_fetch`, file tools) and lifecycle hooks.
- Policy: third-party guardrail providers and guardrail effects on streamed responses.
- AWS Agent Registry (GA August 2026) with auto-detection and quarantine.
- Step Functions workflows as Gateway tools; inference targets with fallback.
- Payments for agents (x402 and wallets, GA August 2026).

### Retrieval and data

- Managed Knowledge Base connectors for ServiceNow, Salesforce, Zendesk, Confluence Data Center; scheduled sync; ACL debugging APIs; multimodal embeddings for video and audio.
- AWS Context (2026-12-01): a business context graph over Glue Data Catalog, S3, Redshift, Aurora, RDS, DynamoDB and SaaS sources, exposed to agents as MCP tools. Evaluate it before hand-building a semantic layer for text-to-SQL.
- Neptune Graph Sessions: per-task graphs that scale to zero.
- ElastiCache Serverless for Valkey: vector, full-text and hybrid search.
- OpenSearch 3.9: quantization and trillion-scale vector storage.

### Serverless and integration

- Lambda Web Functions (HTTP server with native streaming, Node.js at launch); Lambda MicroVMs for running untrusted or generated code; GPU functions on Lambda Managed Instances.
- EventBridge enhanced custom event bus (ordering, replay) and Webhook Events with HMAC verification.

### Security and operations

- AWS WAF AI Security rule group and discovery of LLM, MCP and A2A endpoints.
- GuardDuty AI Protection; Security Hub "AI Security Best Practices" standard and AI inventory.
- CloudWatch Omni (OpenTelemetry-based) with agent experiments as a CI gate.
- STS `GetScopedCredentials` for narrowing credentials given to sub-agents.
- AWS Nitro Sandboxes for agent code on EKS and ECS.
- SageMaker AI optimizer, AI data preparation, and automatic cataloging of AI assets in Glue Data Catalog.

## Preview: know it exists, do not depend on it yet

| Item | What it is |
| --- | --- |
| Amazon Bedrock Gateway and smart routing (gated preview) | A managed gateway in front of Bedrock and external providers: identity per request, per-user model access, dollar limits, fallback, per-request logs; a router that picks a model per request with a shadow mode |
| Stateful guardrails (gated preview) | `InvokeGuardrailChecks` checks that consider the system prompt and session history, plus a security-threat check on prompts and tool calls |
| Claude Managed Agents and Bedrock Managed Agents (preview) | Provider-built managed agent loops operated by AWS. AgentCore harness remains the model-agnostic option |
| AWS Greenlight (preview) | Drafts and verifies deterministic rules for agent actions and enforces them outside the agent |
| IAM agent and workload identity; IAM Credential Broker (preview) | A verifiable identity per agent on top of IAM roles; managed OAuth tokens and API keys for external systems |
| Strands Box on AgentCore Runtime; harness connections (preview) | In-session action policy for agents that run code; catalog-based MCP connectors |
| AgentCore cost views; evaluation dataset generation (preview) | Cost per session and trace; datasets built from production traces |
| AWS AI Factories with Claude and OpenAI models | Announced, no availability details |

## Models

Line-ups and prices changed several times in the second half of 2026, including time-boxed promotional prices. Do not hard-code model IDs or prices from memory or from this file. Check the model cards and `ListFoundationModels`, and re-run your own evaluation before switching.

As of 2026-12-15 on Bedrock: Anthropic Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5, plus Fable 5.2 at the top; OpenAI GPT-6 family; Amazon Ergo-1.0 and Nova 2.5 Sonic for speech; open-weight options with prompt caching such as Kimi and GLM. Many newer models are available only through cross-Region inference profiles, which interacts with residency rules.

## Renames

- Amazon Quick → AWS Quick; Amazon QuickSight → AWS Quick Sight.
- Amazon Q Developer in the console → AWS assistant.
- AWS Lambda functions → Lambda Event Functions (name only), alongside Lambda Web Functions.
- AWS DevOps Agent → AWS Ops Agent.
- EventBridge custom bus → "Custom event bus - classic".

## How to refresh this file

1. AWS docs search with the `current_awareness` topic for the service in question.
2. The Bedrock user guide document history and the AgentCore release notes.
3. The AWS What's New feed (<https://aws.amazon.com/new/>) for announcements since the date above.
4. The AWS Product Lifecycle page for services entering maintenance or sunset.

Update the date at the top when you do.
