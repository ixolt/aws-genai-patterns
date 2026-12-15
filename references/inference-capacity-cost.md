# Inference: API, capacity, latency, cost

Facts dated 2026-12-15. Prices and model line-ups move monthly; never hard-code them from this file.

## Contents

- API and endpoint
- Throttling and capacity ladder
- Latency
- Cost and attribution
- Three kinds of cache
- Consistent output
- Resilience
- Data residency for inference
- Hosting your own model

## API and endpoint

- **`Converse` / `ConverseStream` is the default.** One request shape across models, tool use, multi-turn through the `messages` array. Use `InvokeModel` only for a provider-specific body feature. The same model from several runtimes or SDKs: Converse with IAM roles everywhere, not per-language wrappers around InvokeModel.
- **Endpoint.** Use `bedrock-runtime` for new applications. It serves InvokeModel, Converse, and the OpenAI-compatible Responses and Chat Completions APIs and the Anthropic Messages API. Use `bedrock-mantle` only for features that exist only there. Advice that says "OpenAI models need bedrock-mantle" is stale since August 2026.
- **Converse is stateless.** Resend prior turns each call. Persist history in DynamoDB or AgentCore Memory. Not in process memory (lost across invocations), not a cache cluster whose only job is holding history.
- **Set max output tokens on every call.** Unset, it defaults to the model maximum and reserves quota you do not use, which shows up as throttling.
- **Structured outputs** (JSON schema) instead of prompt-and-parse with retry loops.

## Throttling and capacity ladder

Work down in order.

1. **Diagnose.** `InvocationThrottles` and the token metrics. Check max tokens is set. The bottleneck is model quota, so Lambda concurrency and auto scaling do nothing.
2. **Cross-Region inference profile.** More capacity at on-demand pricing, no routing charge, no client logic. Geographic or global: see residency below.
3. **Service tier per request**: `serviceTier: {"type": ...}` on Converse, `service_tier` on the OpenAI-compatible APIs. Priority for latency-sensitive customer paths at a premium. Standard is the default. Flex for work that tolerates delay (evaluations, summarization, background agents) at a discount. The three share one quota.
4. **Reserved tier** for steady mission-critical volume: committed input and output tokens per minute for 1 or 3 months, overflow to Standard instead of throttling. Access is gated through the account team.
5. **Retries**: SDK standard or adaptive mode, exponential backoff with jitter, a circuit breaker.
6. **Batch inference** for offline bulk work: asynchronous, cheaper.
7. **Custom (fine-tuned or distilled) models** have two options: an on-demand custom model deployment for variable load (pay per token, invoked by the deployment ARN), or Provisioned Throughput for steady high volume (fixed model units for a term, no auto scaling).

**The Provisioned Throughput trap.** Reserved capacity is used only when the request passes the provisioned model ARN as `modelId`. No other identifier reaches it: a base model ID or an inference profile is served from on-demand quota, and an on-demand custom model deployment ARN uses on-demand capacity. The symptom is "provisioned capacity shows unused while requests throttle". Buying more model units, adding backoff or switching to streaming does not fix it. With a fine-tuned model, a base model ID in the code also means users are getting the base model's answers.

Confirm it before changing anything: `GetProvisionedModelThroughput` shows the status and the model behind the capacity; CloudWatch `Invocations` and `InvocationThrottles` by the `ModelId` dimension, or the model invocation logs, show which identifier the application really sends.

**Don't.**

- Provisioned or reserved capacity sized for peak when traffic is spiky and the requirement says no fixed cost.
- A custom "fail over to a backup Region past an error threshold" routine. It reacts after users were throttled and can break residency.
- Spreading traffic across model versions as if versions were capacity.
- Fixed-delay retries. They synchronize into retry storms.
- Batch inference for anything with a latency target.

## Latency

| Goal | Lever |
| --- | --- |
| Shorter perceived wait | Streaming, end to end (`ConverseStream`, `InvokeModelWithResponseStream`) |
| Shorter real generation time | A smaller or faster model; latency-optimized inference (`performanceConfig.latency: "optimized"`, select models and Regions); Priority tier; fewer output tokens |
| A long prefix repeated on every call | Prompt caching |
| Several independent calls per request | Run them in parallel |
| Self-hosted model first-token latency | Warm instances, preloaded weights, streaming |

**Don't.**

- Provisioned Throughput to make tokens faster. It buys capacity, not speed.
- A response cache when most requests are unique.
- More Lambda memory or concurrency for a wait that is model generation time.
- Extended thinking or chain-of-thought self-verification under a tight latency budget.
- Condensing inputs or returning placeholders when the requirement forbids changing tokens or content.

When the model, tokens and capacity cannot change, streaming is the only lever left.

## Cost and attribution

**Levers, roughly in order of effort:** right-size the model; cap max tokens; retrieve instead of stuffing context; prompt caching; Flex tier and batch for deferrable work; Intelligent Prompt Routing for mixed-difficulty traffic; a confidence-gated model cascade; distillation or fine-tuning of a small model for a narrow high-volume task.

**Attribution.**

- Application inference profiles with cost allocation tags, per application or business unit. Create one from a foundation model or a system cross-Region profile, tag it, activate the tag for cost allocation, and invoke with the profile ARN as `modelId`.
- IAM-principal cost allocation; Bedrock attributes (model, provider, inference type) in Cost Explorer and Budgets.
- AI Cost Dashboard and AI budgets (December 2026): budgets can block new Bedrock spend at account level.
- Per-tool or per-feature token attribution: metric filters on model invocation logs, or embedded metric format with dimensions.
- Pre-flight check against model limits: the `CountTokens` API (free, uses the model's own tokenization). Not every model supports it (the supported list is on the `CountTokens` docs page; Amazon Ergo is not on it), and some Claude models are counted through Anthropic's `count_tokens` on `bedrock-mantle` instead. Where neither exists, use a conservative size check and the `usage` block of responses.
- Per-request attribution without a custom table: pass `requestMetadata` on Converse; it is written to the model invocation logs with the caller identity and token counts, and can be queried with Logs Insights or Athena.
- Per-user rate limits on requests and tokens: AgentCore Gateway.

**Don't.**

- Model-specific tokenizers in Lambda plus a DynamoDB usage ledger. This was the pre-2026 answer; native features replaced it, and hand-built tokenizers drift with every model release. A custom counter is justified only for real-time per-unit budget enforcement, and then it is fed from the `usage` block of each response.
- API Gateway usage plans to control tokens. They count requests.
- "Guardrail token quota policies". No such policy exists.
- A self-run LLM proxy only for budgets and attribution.

Alert on runaway usage with CloudWatch anomaly detection on `InputTokenCount` and `OutputTokenCount`, and AWS Cost Anomaly Detection.

## Three kinds of cache

| Cache | What it reuses | Notes |
| --- | --- | --- |
| **Prompt caching** | An identical prompt prefix (system prompt, tools, documents) up to a `cachePoint` | 5-minute TTL by default, up to 1 hour on some models; a minimum token count per checkpoint; scoped to account and Region; a hit is not guaranteed. Lowers input cost and time to first token. The model still runs |
| **Semantic cache** | A stored answer for a query close in meaning | You build it: embed the query, vector lookup with a similarity threshold, TTL. Handles paraphrases. With a multilingual embedding model it also matches the same question across languages, but the stored answer is in one language: either key entries by answer language (hits only within a language) or store one canonical answer and translate it on a hit with a small model. You own keys and invalidation |
| **Exact response cache** | A stored answer for a byte-identical request | Only literal repeats hit |

Do not serve cached answers across users when responses are user-specific or regulated.

## Consistent output

"Same input, different output" is fixed with temperature 0, a pinned prompt version, a pinned model version, and structured output. Deterministic values come from tools. A cache covers literal repeats.

Not Provisioned Throughput (capacity does not affect sampling) and not a guardrail.

## Resilience

- Retry only retryable errors, with backoff and jitter. A circuit breaker stops retries amplifying an outage.
- A Bedrock stream cannot be resumed from the last chunk. Buffer what arrived and re-invoke.
- Fallback models: AgentCore Gateway inference targets provide an ordered fallback chain with a circuit breaker (October 2026), replacing client-side fallback code.
- CloudTrail is not tracing. Use X-Ray or OpenTelemetry with annotations for model ID and parameters.

## Data residency for inference

| Requirement | Use |
| --- | --- |
| Must stay in one Region | In-Region inference (if the model offers it), in-Region storage, Bedrock interface VPC endpoints |
| Must stay in a geography (EU, US, APAC) | A geographic inference profile: ID prefix `eu.`, `us.`, `apac.` |
| No residency rule; want most capacity and lowest price | A global inference profile (`global.`) |

**Region-deny SCPs and cross-Region inference.** A request through a geographic profile is authorized against the inference profile in the source Region and the foundation-model ARN in every destination Region. A Region-deny SCP that blocks a destination produces an explicit-deny error naming a Region you never called.

- Fix it precisely. Preferred: keep the Region deny and exempt requests that arrive through the approved profile, using the `bedrock:InferenceProfileArn` condition key, so direct calls in the other Regions stay denied. Alternative: allow the profile's destination Regions, scoped to Bedrock invocation actions only, not for every service.
- Global profiles evaluate `aws:RequestedRegion` as `unspecified`.
- IAM also needs three things allowed: the inference profile in the source Region, the foundation model in the source Region, and the foundation model in every destination Region. Scope the model statements with `bedrock:InferenceProfileArn` so those Regions are usable only through the profile.
- The profile's destination Regions are listed in the inference profile documentation and returned by `GetInferenceProfile`. Re-check them when AWS extends a profile.
- IAM cannot override an SCP deny. Broader IAM policies or enabling model access in the other Region do not help.

Shape of the SCP exception (a sketch to validate against the docs and your existing statement, not a drop-in policy). Conditions in one statement are combined with AND, so the deny applies only to requests that are outside the approved Regions and did not arrive through the approved profile:

```json
{
  "Effect": "Deny",
  "Action": "*",
  "Resource": "*",
  "Condition": {
    "StringNotEquals": { "aws:RequestedRegion": ["eu-central-1"] },
    "ArnNotLike": {
      "bedrock:InferenceProfileArn": "arn:aws:bedrock:eu-central-1:*:inference-profile/eu.<model-id>"
    }
  }
}
```

The condition key is populated only on the foundation-model evaluations of a cross-Region request, so the exception cannot be used to make a direct call from another Region.

**Also.** Guardrails are Regional resources; the Standard tier uses a cross-Region guardrail profile, which matters under a residency rule. CloudTrail records the Region that actually served a request in `additionalEventData.inferenceRegion`.

**On premises.** Bedrock does not run in your data center (AWS AI Factories was announced in December 2026 with no availability details). For hybrid needs, self-host open-weight models.

## Hosting your own model

| Situation | Choice |
| --- | --- |
| Open model in a supported architecture; want the Bedrock API | Custom Model Import |
| Proprietary architecture or custom container | SageMaker AI real-time endpoint; apply safety with `ApplyGuardrail` from application code |
| Interactive chat with a p95 target | Minimum instance count above zero, weights preloaded at container start, response streaming, a small dynamic batching window |
| Predictable daily peak, idle otherwise, small CPU models | SageMaker Serverless Inference with provisioned concurrency for the peak. Check its memory, concurrency and no-GPU limits |
| Long-running or offline work | Asynchronous inference or batch transform |
| Event-driven GPU inference | GPU functions on Lambda Managed Instances (November 2026) |
| Retrain and redeploy on new data | S3 event → EventBridge → SageMaker Pipelines |

**Don't.**

- Scale-to-zero, lazy weight loading or multi-model endpoints for an interactive latency target: all add cold latency.
- Asynchronous endpoints for real-time requests.
- "Claude on SageMaker". Proprietary Bedrock models cannot be self-hosted.
- SageMaker endpoint variants to split traffic between Bedrock models. Variants weight SageMaker-hosted models only.
- SageMaker JumpStart as an import path into Bedrock.
- Self-hosting an embedding or reranking model when Bedrock offers one and "least overhead" is the goal.
