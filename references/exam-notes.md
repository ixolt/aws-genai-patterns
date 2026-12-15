# AIP-C01 study notes

For the AWS Certified Generative AI Developer - Professional exam. Read this when the task is exam preparation or explaining an exam-style scenario. For real designs, the other references take precedence.

The AWS exam guide defines what the exam covers. These notes add study technique and a map from earlier practice to current practice.

## Contents

- Exam shape
- How to work a scenario question
- Earlier practice versus current practice

## Exam shape

Content domains and weightings from the AWS exam guide (confirm on the AWS Certification page, since the guide is revised):

| Domain | Weight | Reference in this skill |
| --- | --- | --- |
| 1. Foundation model integration, data management and compliance | 31% | rag-and-retrieval, inference-capacity-cost, data-and-multimodal |
| 2. Implementation and integration | 26% | agents-and-orchestration, integration-and-deployment |
| 3. AI safety, security and governance | 20% | guardrails-and-safety, security-and-governance |
| 4. Operational efficiency and optimization | 12% | inference-capacity-cost, evaluation-and-observability |
| 5. Testing, validation and troubleshooting | 11% | evaluation-and-observability |

When the exam moved from beta to its standard version in 2026, AWS added Amazon Bedrock AgentCore. As of December 2026 the guide's in-scope list names Amazon Bedrock AgentCore and Kiro. It also names Amazon Kendra, Amazon Q Business and Amazon Q Developer, which are closed to new customers or ending, so expect study material to cover both. The list is non-exhaustive and subject to change.

## How to work a scenario question

1. **Find the qualifier.** "LEAST operational overhead", "LEAST development effort", "MOST cost-effective", "minimal latency". It decides between options that would all work.
2. **List the hard constraints.** Private connectivity, residency, real time, immutability, determinism, "without retraining", "without redeploying". An option that breaks one is out, however elegant.
3. **Strike options that use a service for a job it does not do.** See the wrong-tool table in [anti-patterns.md](anti-patterns.md).
4. **Check that every feature exists.** An option that relies on a capability the service does not have is out.
5. **Among what is left, prefer the native managed feature** over Lambda, SageMaker or EC2 re-implementations, unless a constraint rules it out.
6. **"Select TWO/THREE":** each chosen option should cover a different requirement. Two options that solve the same requirement leave another one unmet.
7. **Watch identical-looking pairs.** They differ in one clause (REST versus HTTP API, mask versus block, geographic versus global profile, anomaly detection versus static threshold). That clause is the question.

Pairings worth memorising (requirement → native feature):

- Citations and grounding → Knowledge Bases `RetrieveAndGenerate`.
- Filter before search → metadata filtering.
- Exact terms missed → hybrid search; similar but irrelevant → reranking; multi-hop → GraphRAG; compound questions → query decomposition.
- Mask PII in responses → Guardrails sensitive information filter; hallucination → contextual grounding; custom subject → denied topic; competitor names → word filter.
- Non-Bedrock model → `ApplyGuardrail`.
- Throttling with spiky load → cross-Region inference; residency → geographic profile; idle provisioned capacity → provisioned model ARN.
- Perceived latency → streaming; unique requests and real latency → latency-optimized inference.
- Switch model without deploying → AppConfig.
- Human approval → Step Functions `.waitForTaskToken`; fixed Bedrock chain with one branch → Flows; dynamic tool choice → agent.
- Immutable audit → invocation logging to S3 Object Lock, plus CloudTrail.
- Baselines → CloudWatch anomaly detection.
- Compare models → evaluation job with a judge model on a fixed dataset; gate in CI/CD.
- Column-level cross-account data → Lake Formation LF-tags; private path → interface VPC endpoints.

## Earlier practice versus current practice

Courses, blog posts and sample code written before mid-2026 teach the left column, and the product has since changed. Recognise both when studying; design real systems from the right-hand column.

| Earlier practice | Current practice (December 2026) |
| --- | --- |
| Bedrock Agents with action groups; `InvokeAgent` traces (`OrchestrationTrace`, `FailureTrace`) | Bedrock Agents, now Agents Classic, is closed to new customers. AgentCore harness or Runtime; AgentCore Observability traces |
| Knowledge base on OpenSearch Serverless that you configure | Managed Knowledge Base as the default |
| Amazon Kendra, Amazon Q Business as retrieval or assistant options | Both closed to new customers. Bedrock Managed Knowledge Base for retrieval, AWS Quick for the assistant |
| Provisioned Throughput for predictable latency and throughput | Service tiers (Priority, Flex, Reserved); Provisioned Throughput mainly for custom models |
| SCP requiring a guardrail identifier plus StackSets | Organization-level guardrail enforcement |
| Custom tokenizers in Lambda plus a DynamoDB ledger | `CountTokens`, application inference profiles, native cost allocation |
| API Gateway plus Lambda authorizers for mixed webhook auth | Also EventBridge Webhook Events with HMAC verification |
| Transcribe plus a multimodal model for meeting video | Bedrock Data Automation covers transcript, scenes and on-screen text |
| Q Developer customizations and dashboards | Q Developer IDE plugins end support 2027-04-30; Kiro replaces them |
| "Lambda cannot exceed 15 minutes" as a reason to choose Step Functions or ECS | Lambda runs 30 minutes; durable functions cover long multi-step work |
| S3 Vectors ruled out for lack of hybrid search or rich metadata filters | BM25 hybrid search and 40 KB of filterable metadata on `ENHANCED` indexes since November 2026 |
