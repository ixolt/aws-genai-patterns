# Cross-domain anti-patterns

The recurring ways a GenAI design on AWS goes wrong, independent of domain. Domain-specific lists are in the other reference files.

## Contents

- Wrong tool for the job
- Features that do not exist
- Anti-patterns by root cause
- A design review checklist

## Wrong tool for the job

Each service does one job. Most rejected designs use a real service for something it does not do.

| Service or feature | It is for | It is not for |
| --- | --- | --- |
| Bedrock Guardrails | Content policy on inputs and outputs: filter, deny, mask, grounding | Forcing content in, orchestration, approvals, token budgets, fairness metrics, removing data the model has already been given |
| System prompt | Guidance on behaviour | A security boundary, a compliance control, a guarantee |
| AWS WAF | HTTP-layer rules, rate limiting, and (with the AI Security rule group) calling Guardrails at the edge | Semantic bias detection, PII handling in responses on its own |
| AWS CloudTrail | Who called which API, when | Prompt and response content, step-level traces, distributed tracing |
| Model invocation logging | Full request and response payloads | Real-time enforcement |
| Agent traces | Step-by-step reasoning and tool calls | Identity-level audit |
| AWS X-Ray | Latency traces across services | Audit, reasoning records |
| Static CloudWatch alarm | A fixed limit | A baseline that drifts |
| Amazon QuickSight | BI over history | Real-time alerting |
| SageMaker Model Monitor, Clarify | SageMaker endpoints; offline bias and explainability reports | Bedrock inference; inline enforcement |
| Amazon Macie | Discovering and classifying sensitive data at rest in S3 | Inline redaction or response masking |
| Amazon Comprehend | Detecting PII, toxicity, sentiment, entities | Grounding checks, quality scoring, lineage |
| Amazon A2I | Human review of flagged or low-confidence items | Reviewing everything; a real-time path |
| AWS Config | Resource configuration and drift | Approvals, access audit, prompt governance |
| Prompt caching | Reusing an identical prompt prefix | Semantic or cross-language response caching |
| Provisioned Throughput | Reserved capacity for a model | Faster tokens, deterministic output, auto scaling |
| Bedrock evaluation jobs | Offline scoring | Inline prevention |
| Step Functions Express | Short, high-volume workflows | Callbacks, waits on people, long jobs |
| API Gateway usage plans | Request-count throttling | Token budgets |
| Lambda authorizer | Authentication and authorization | Routing logic, model selection |
| S3 versioning | Recovering overwrites | Immutability (use Object Lock) |
| Permissions boundary | Capping what a role can be granted | Granting access; central control |
| SCP | Account- and OU-wide maximum permissions | Per-department or per-user rules |
| Lake Formation | Fine-grained data permissions | Lineage |
| Glue Data Quality | Rules, scores and anomalies on datasets | PII removal |
| NAT gateway | Outbound internet from private subnets | A private path to AWS services |
| AgentCore Policy | Authorizing tool calls | Choosing tools, retries, orchestration |
| SNS | Notification | Approval, shared state, collaboration |
| DynamoDB TTL | Expiring transient data | Audit retention |

## Features that do not exist

Designs sometimes rely on invented capabilities. If a plan depends on one of these, it is wrong.

- Guardrail "token quota policies" or guardrail fairness policies.
- "Cross-Region guardrail replication".
- Auto scaling policies for Bedrock Provisioned Throughput; "Bedrock with auto scaling".
- "CloudTrail distributed tracing".
- Resuming a Bedrock response stream from the last chunk.
- Lambda response streaming through an API Gateway HTTP API.
- An S3 event notification that targets Step Functions directly.
- Native weighted traffic splitting between Bedrock models; traffic allocation in Bedrock Flows.
- A native approval workflow in Bedrock Prompt Management.
- A relevance-threshold parameter on knowledge base retrieval.
- Knowledge bases reading S3 object tags or `x-amz-meta-*` metadata as filter attributes.
- Hosting Claude or other proprietary Bedrock models on SageMaker or EC2.
- SageMaker endpoint variants splitting traffic between Bedrock models.
- An STDIO MCP server hosted in Lambda.
- Raising a model's context window with a request parameter.

When a design names a feature you cannot place, search the docs before building on it.

## Anti-patterns by root cause

**Rebuilding a managed feature.** Custom retrieval and citation code; a per-source ingestion pipeline where a connector exists; a classifier model plus Lambda for model routing; a hand-rolled approval state machine; custom token counters; a self-run LLM proxy for budgets; a scheduler to sync a knowledge base. Each is defensible only when a stated requirement rules out the managed feature.

**Prompt as policy.** Compliance text in a template; "never give investment advice" as an instruction; retry and approval rules in the orchestration prompt; "always include the disclaimer" with no validation; "only answer from the documents" with no retrieval.

**Wrong layer.** More memory for truncation; more Lambda concurrency for model throttling; a bigger embedding model for bad chunking; a new vector store for a missing filter; higher temperature for hallucination; a response cache for unique requests; a larger context window instead of retrieval.

**Too late.** Filtering after retrieval; validating templates after deployment; reviewing logs weekly for attacks; evaluating quality after release; alerting people when a quota spike should have been absorbed.

**Too early or irreversible.** Redacting at ingestion when one role needs the data; fine-tuning before a baseline; committing capacity before measuring load.

**Agent where a workflow fits, and the reverse.** Reasoning-driven branching on a hard threshold; an agent parsing a fixed template; a static state machine for open-ended tool choice across 50 APIs.

**Synchronous cost in the request path.** A judge model on every production request; manual review before every response; chained guardrails; sequential independent model calls; a sentiment step before the answer on a sub-second budget.

**Stale knowledge.** New work on Bedrock Agents Classic, Kendra or Q Business; "Lambda stops at 15 minutes"; "OpenAI models need bedrock-mantle"; "S3 Vectors cannot filter or do hybrid search"; "DynamoDB cannot be a vector store"; hard-coded model IDs and prices.

**Residency by assumption.** A global inference profile; a cross-Region guardrail profile; custom failover to "the nearest Region"; logs or evaluation data written to another Region.

## A design review checklist

Ask of any GenAI design on AWS:

1. Which stated constraint decided each major choice? If none, why is this not the simpler managed option?
2. What happens when the model ignores the prompt? Which control still holds?
3. Is every mandatory rule enforced by something other than the model?
4. Where could PII or restricted content enter the model's context, and what stops it there?
5. What is logged, where, who can read it, and can it be altered?
6. How is quality measured before release, and what blocks a regression?
7. What absorbs a traffic spike, and what does an idle hour cost?
8. Does every hop on the interactive path stream?
9. Which Regions can process the data, including through inference and guardrail profiles?
10. Which component here is closed to new customers, in preview, or newer than the team's knowledge?
