# Guardrails and safety

Facts dated 2026-12-15.

## Contents

- Match the policy to the need
- Where a guardrail is applied
- Configuration choices
- What Guardrails cannot do
- PII: which control when
- Hallucination: which control when
- Prompt injection
- Bias and fairness
- Image and multimodal moderation

## Match the policy to the need

One policy type per job. Picking the wrong type is the most common guardrail mistake.

| Need | Policy | Not |
| --- | --- | --- |
| Hate, insults, sexual, violence, misconduct; jailbreaks and prompt injection | Content filters, per-category strength (`PROMPT_ATTACK` for attacks) | Word lists |
| A custom subject that is off-limits (investment advice, medical diagnosis) | Denied topics, each with a clear definition and sample phrases | Content filters (fixed harm categories only) |
| Exact terms: competitor names, profanity, code names | Word filters | Content filters or denied topics |
| PII and custom identifier patterns | Sensitive information filters: `BLOCK` or `ANONYMIZE` (mask) per entity type, plus regex | Regex alone; Macie |
| Answer must be supported by the source and relevant to the question | Contextual grounding check, with grounding and relevance thresholds. Higher is stricter | Content filters; "do not hallucinate" in the prompt |
| Answer must comply with formal rules (policy, eligibility, regulation) | Automated Reasoning checks | Prompt rules |

Contextual grounding has a Classic and a Standard tier. Standard (October 2026) handles conversational and reasoning-style answers and needs a cross-Region guardrail profile.

## Where a guardrail is applied

| Situation | Mechanism |
| --- | --- |
| Bedrock model call | Guardrail ID and version on `Converse` / `InvokeModel` |
| A model outside Bedrock (SageMaker endpoint, self-hosted, third party) | `ApplyGuardrail` from application code |
| Knowledge base answer | `guardrailConfiguration` in `RetrieveAndGenerate` |
| Different checks at different steps of an agent loop | `InvokeGuardrailChecks`: no guardrail resource, detect-only, returns scores so your code decides to block, redact, retry or escalate |
| Tool calls through AgentCore Gateway | Gateway policy with guardrail checks (Bedrock Guardrails and third-party providers) |
| Every invocation in an account or across an organization, with no reliance on callers | Guardrail enforcement: account-level, or organization-level through a Bedrock policy in AWS Organizations |
| Force a specific guardrail per role | IAM condition key `bedrock:GuardrailIdentifier` |
| Internet-facing LLM, MCP or A2A endpoint | AWS WAF AI Security rule group, which can call Guardrails at the edge |

`ApplyGuardrail` gives uniform block or mask enforcement for request-response applications. `InvokeGuardrailChecks` gives per-step scores for agents. Use both where each fits.

Organization-level enforcement replaces the older pattern of an SCP that requires a guardrail identifier plus CloudFormation StackSets to deploy the guardrail into every account. It does not support guardrails that contain an Automated Reasoning policy.

## Configuration choices

- **One guardrail, several policies.** A single guardrail holds content filters, topics, words, PII rules and grounding, with a different action per policy and per PII entity. Not a chain of single-policy guardrails in Step Functions, which adds serial latency.
- **Strength.** Start at medium with precise topic definitions. Everything at high and every PII type blocked over-blocks.
- **Detect before you block.** Run a policy in detect (no action) mode to see what it catches, tune, then block in production. Detect mode also serves "notify but do not block".
- **Mask versus block.** Mask when the answer is still useful with the value removed. Block when the content must not pass at all.
- **Input and output.** Evaluate both; set actions separately.
- **Selective evaluation.** Tag the untrusted part of the prompt so the guardrail evaluates user content and not your system prompt or retrieved context.
- **Per-role behaviour.** Choose the guardrail at request time from the caller's role or group.

## What Guardrails cannot do

- **Force content in.** A guardrail blocks or masks. Required text is a prompt-design problem (an explicit output indicator: what must appear, where, in what form) backed by validation in code.
- **Orchestrate or pause.** It cannot route to approval, retry or select tools.
- **Cap tokens or spend.**
- **Measure fairness** between demographic groups.
- **Fix missing knowledge.** A grounding check blocks an ungrounded answer; it retrieves nothing. Supply the source with RAG.
- **Mask what the model receives.** The mask action is documented for model responses. Under a compliance requirement, treat the prompt as reaching the model unmasked and redact before the call.
- **Keep data out of logs.** Model invocation logs hold the original, unmasked text, so encrypt and restrict them.
- **Stay in Region automatically.** Guardrails are Regional. A cross-Region guardrail profile moves processing. Under a residency rule deploy a guardrail copy per Region.

## PII: which control when

| Requirement | Control |
| --- | --- |
| Mask PII in model responses, least effort | Guardrails sensitive information filter, mask action |
| PII must never reach the model | Redact before the model sees it. For RAG content: at ingestion, before embedding and parsing (Comprehend, Glue Detect PII transform, Bedrock Data Automation), because a guardrail on the answer runs after the retrieved chunks were already given to the model. For the user's own question: an input-side `BLOCK` stops the call before the model runs; to let the request proceed without the PII, redact it first (`ApplyGuardrail` or Comprehend) and send the redacted text. With `RetrieveAndGenerate` the question is also embedded for retrieval, so under a strict rule screen it before calling the API, not only inside it |
| Visibility depends on the caller's role | Guardrail chosen by role at inference; keep source data intact |
| Discover and classify PII at rest in S3 | Amazon Macie |
| Column-level exclusion in a data lake | Lake Formation LF-tags or data filters |
| Comprehend is mandated as the filter | Synchronous checks run in parallel (toxicity, prompt safety, PII with redaction) so latency is the slowest check, not the sum |

**Don't.**

- Macie plus EventBridge plus Lambda moving objects between buckets to "mask responses". Macie finds data at rest; it does not sit in the inference path.
- Redaction at ingestion when one role legitimately needs the PII.
- Detection without redaction, or asynchronous checks, when the requirement is "before the model".
- A duplicate redacted knowledge base per audience.
- AWS WAF rules as a PII control.

## Hallucination: which control when

1. **Ground the model.** RAG over the authoritative source. A model that recommends items not in the catalog lacks the catalog.
2. **Check the answer inline.** Contextual grounding check with a high threshold.
3. **Formal rules.** Automated Reasoning checks where answers must satisfy explicit policy logic.
4. **Measure offline.** Evaluation jobs with faithfulness and correctness metrics; gate releases.
5. **Humans for the flagged tail.** A2I on low-confidence or flagged cases.

**Don't.** Raise temperature. Use content filters for factuality. Rely on chain-of-thought self-verification. Post-validate answers against a second store and cache responses, which rejects bad answers instead of producing good ones. Treat an offline evaluation job as an inline prevention control. Use Comprehend entity confidence as a groundedness score.

## Prompt injection

Layer the controls outside the model:

1. **Before the call:** screen input (prompt-attack filter; tag user content so it is evaluated separately).
2. **During inference:** guardrail on the invocation.
3. **After:** validate output before returning it or acting on it.
4. **Around tools:** least-privilege tool permissions, gateway policy on tool calls, validation of model-produced arguments. For agents, stateful guardrail checks that consider session history and tool results are in gated preview (November 2026).
5. **Detect:** log interventions (CloudWatch metrics and logs), GuardDuty AI Protection.

**Don't.**

- A hardened system prompt as the only defence.
- "Authenticated users are trusted". Authenticated users can be malicious or compromised.
- Logging to S3 for periodic review as the control. It blocks nothing.
- AWS WAF pattern rules alone for semantic injection. CloudTrail as the intervention log: it lacks the detail.
- Word filters for jailbreaks. They are trivially evaded.

## Bias and fairness

No guardrail policy measures demographic fairness.

- **Offline:** evaluation datasets split by group, scored with evaluation jobs or SageMaker Clarify foundation model evaluations; compare prompt variants on the same sets.
- **Inline, if mandated:** a custom classifier on each response that logs scores and blocks or routes flagged ones. Accept the latency.
- **Real-time fairness metrics:** custom CloudWatch metrics. `InvocationsIntervened` cannot express a discrepancy between groups.

Not weekly manual review of Clarify reports as an inference-time control; not WAF.

## Image and multimodal moderation

- Guardrails content filters cover image content for supported models.
- Amazon Rekognition content moderation for uploaded images.
- A serverless workflow (Step Functions) sequences guardrail, PII and image checks with nothing to host or train.

Not custom moderation models on SageMaker when managed APIs cover the categories. Not API Gateway request validation: schema checks are not moderation.
