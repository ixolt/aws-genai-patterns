# Evaluation and observability

Facts dated 2026-12-15.

## Contents

- Pick the evaluation type
- Rules for comparable results
- Quality gates in CI/CD
- Humans in evaluation
- What to monitor
- Static threshold or anomaly detection
- Attribution and correlation
- Tracing
- Symptom → where to look

## Pick the evaluation type

| Question | Use |
| --- | --- |
| Which model is best for my task | Bedrock model evaluation job: your prompt dataset (JSONL in S3), built-in or custom metrics, a judge model, results to S3 |
| Is retrieval finding the right content | RAG evaluation, retrieve-only (context relevance, coverage) |
| Is the end-to-end RAG answer good | RAG evaluation, retrieve-and-generate (correctness, completeness, faithfulness, citation metrics, custom judge metrics) |
| I already have outputs from another system | Bring-your-own-inference evaluation |
| Is my agent doing the task well | AgentCore Evaluations on sessions, traces and datasets; CloudWatch agent experiments as a CI gate |
| Subjective quality, brand voice, expert judgement | Human evaluation job |
| Is a self-hosted or SageMaker model biased or drifting | SageMaker Clarify, Model Monitor |

Evaluation jobs are offline batch work. They measure; they do not prevent anything in the request path. Inline prevention is a guardrail.

The Flex service tier suits evaluation traffic.

## Rules for comparable results

- **Same dataset, same judge, one variable changed.** Comparing models: one job per candidate with the candidate as generator and a fixed judge. The candidate is never its own judge.
- **Comparing chunking strategies or retrieval settings:** one evaluation job per knowledge base configuration, same dataset.
- **Test on the failing population.** A problem that appears on complex inputs needs a suite of complex inputs.
- **Multilingual consistency:** equivalent-meaning test cases per language, compared on similarity and hallucination thresholds.
- **Proof of concept:** a small anonymized dataset, managed RAG, a judge model across a few candidates. That yields numbers in weeks. Not fine-tuning first, not real customer records, not qualitative feedback only.

Custom prompt datasets in S3 need the evaluation role's IAM access and CORS configured on the bucket.

## Quality gates in CI/CD

**Do.** A pipeline (CodePipeline or equivalent) triggers evaluation jobs when a prompt, model, or retrieval configuration changes. The stage fails when scores fall below thresholds. Only passing configurations are promoted. For volume, run jobs in parallel.

**Don't.**

- Manual review as the gate.
- Latency and error alarms as a quality signal. They measure operational health.
- Load tests to find quality regressions.
- Sentiment analysis as a proxy for answer quality.
- Shadowing production traffic with variable inputs as the only comparison.
- Post-deployment audits. They block nothing.

Prompt regression: prompts under version control, a fixed test suite with quantified metrics, an automated comparison that records results per version.

## Humans in evaluation

Automate the bulk with a judge model and send only flagged, low-confidence or high-stakes cases to people (Amazon A2I, or human evaluation jobs).

Not experts scoring everything by hand. Not a fine-tuned judge model you must maintain when a managed judge works. Not end users as reviewers. Not CloudWatch Synthetics known-answer probes as an evaluation of open-ended answers.

## What to monitor

Bedrock publishes these CloudWatch metrics without extra pipelines: `Invocations`, `InvocationLatency`, `InvocationClientErrors`, `InvocationServerErrors`, `InvocationThrottles`, `InputTokenCount`, `OutputTokenCount`. Guardrails publish intervention metrics such as `InvocationsIntervened`.

For a RAG pipeline monitor every stage: ingestion rate, vector search latency, model latency, token counts. Gradual degradation with sufficient compute is rarely a CPU or memory problem.

Add your own signals as custom metrics: answer quality scores, business outcomes, per-feature usage.

**Dashboards and alerts.** CloudWatch dashboards and alarms; Amazon Managed Grafana reading CloudWatch for stakeholder views; SNS for notification; composite alarms to cut noise. CloudWatch Omni (GA September 2026) is the OpenTelemetry-based view for applications and agents.

**Don't.** QuickSight for real-time alerting (it is BI). CloudTrail for token or content data. An EventBridge → Firehose → OpenSearch pipeline to rebuild metrics that already exist. SageMaker Model Monitor on Bedrock inference (it watches SageMaker endpoints). Container Insights for an application that is not on containers. CPU and memory dashboards for a model-quality problem.

## Static threshold or anomaly detection

Wording such as "versus baseline", "thresholds must adjust automatically", "drift", "abnormal" or "traffic patterns change" selects **CloudWatch anomaly detection**. Static alarms suit fixed limits such as a hard budget or an SLO number.

Not thresholds updated by a Lambda function. Not batch analysis in Glue and Athena when the requirement is near real time.

## Attribution and correlation

| Need | Do |
| --- | --- |
| Token use per tool, feature or step | Model invocation logs to CloudWatch Logs with metric filters, or embedded metric format with dimensions |
| Token cost per application or business unit | Application inference profiles with cost allocation tags; IAM-principal cost allocation |
| Correlate technical and business metrics | Publish business metrics as CloudWatch custom metrics in the same dashboards; composite alarms |
| Cost per agent session | AgentCore Observability cost views (preview, December 2026) |
| Slice latency by model or parameters | Trace annotations for model ID and inference parameters |

## Tracing

- **Agents:** AgentCore Observability with OpenTelemetry instrumentation shows sessions, traces and spans for model calls and tool calls. It is built in; do not re-add a Lambda that extracts metrics from it.
- **Distributed applications:** X-Ray or OpenTelemetry across services.
- **Sensitive data in telemetry:** CloudWatch Logs data protection for masking.

CloudTrail is an API audit log, not a tracing tool.

## Symptom → where to look

| Symptom | Likely cause | Check |
| --- | --- | --- |
| Long inputs give truncated output, no error | Context window overflow | `InputTokenCount`; chunk and retrieve |
| Throttling at peak | On-demand quota in one Region | `InvocationThrottles`; cross-Region inference profile; max tokens set? |
| Provisioned capacity idle while requests throttle | Base model ID used instead of the provisioned model ARN | The `modelId` in code |
| Token usage surges with flat traffic | One tool or prompt path grew | Per-tool metrics from invocation logs |
| Latency creeps up over weeks | A pipeline stage degrading (index growth, retrieval) | Stage-level metrics with anomaly detection |
| A share of multi-step runs never finish | A specific step failing | Agent traces, not aggregate error counts |
| Answers cite irrelevant sections | Chunking or missing reranking | [rag-and-retrieval.md](rag-and-retrieval.md) |
| Inconsistent answers only on complex inputs | Prompt not robust on that class | Versioned prompts and a complex-input test suite |
| UI stalls then times out | Synchronous call waiting for the full generation | Streaming |
| Knowledge base queries return 403 | OpenSearch Serverless data access policy or `aoss:APIAccessAll` | [security-and-governance.md](security-and-governance.md) |
