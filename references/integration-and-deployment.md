# Integration and deployment

Facts dated 2026-12-15.

## Contents

- Streaming to the client
- Changing models, parameters and prompts at runtime
- Rolling out a model or prompt change
- Event-driven and asynchronous pipelines
- Webhooks and API front doors
- Conversation state
- Infrastructure as code

## Streaming to the client

Every hop must stream. One buffered hop cancels the benefit.

| Front door | Use when |
| --- | --- |
| API Gateway **REST API** with response streaming (`responseTransferMode: STREAM`) → Lambda response streaming | Standard HTTPS API with auth (IAM, Cognito, Lambda authorizer, native JWT authorizer since November 2026), throttling and usage plans. Streams up to 15 minutes; idle timeout is 5 minutes on Regional and private endpoints but 30 seconds on edge-optimized, so deploy Regional |
| Lambda function URL with response streaming; Lambda Web Functions (native HTTP streaming, Node.js at launch) | Simple endpoint, optionally behind CloudFront. A function URL has IAM auth only: no JWT authorizer, usage plans or built-in throttling |
| API Gateway **WebSocket API** | Bidirectional sessions, server push, long generations (push chunks with `PostToConnection`) |
| AWS AppSync subscriptions or the Amplify AI Kit | The application already uses AppSync GraphQL or Amplify |
| AgentCore Runtime | The backend is an agent; it streams natively |

Model side: `ConverseStream`, `InvokeModelWithResponseStream`, `RetrieveAndGenerateStream`.

Speech: Amazon Transcribe streaming with partial results into a streaming model call. For speech-to-speech voice agents, Amazon Nova Sonic.

**Don't.**

- **API Gateway HTTP API for Lambda response streaming.** Response streaming is supported on REST APIs only. Advice that presents HTTP API as the lighter streaming choice is wrong.
- Client polling to "simulate" streaming. Paginated GETs over cached complete responses.
- `InvokeModel` (non-streaming) anywhere on a path with a time-to-first-token target.
- An SQS hop, batch transcription or batch inference on a real-time path.
- Token limits enforced in the front end. Enforce them server-side.
- A re-architecture to WebSocket when the existing stack (AppSync, Amplify) can stream.
- Browser code calling Bedrock with long-lived IAM credentials.

Streaming limits buffering features: with REST streaming, endpoint caching and VTL response transforms are unavailable.

## Changing models, parameters and prompts at runtime

**Do.** AWS AppConfig.

- Model ID, inference parameters, routing rules and feature flags as configuration, read through the AppConfig Agent (a Lambda extension with a local cache and background polling), so there is no redeploy and no per-request network read.
- Validators (JSON schema or Lambda) reject bad values such as an out-of-range temperature before they deploy.
- Deployment strategies roll changes out gradually and roll back automatically on a CloudWatch alarm.
- Feature flags for A/B tests.
- Native AI model invocation and AI prompt configuration profiles since November 2026.

The Lambda function stays the decision point: it reads configuration and applies business logic (customer tier, transaction value, regulatory zone, cost) to pick the model.

**Don't.**

- Lambda environment variables. Every change is a function update with no validation or rollout.
- API Gateway stage variables or mapping templates. Too weak for multi-attribute logic.
- A Lambda authorizer evaluating routing rules. Authorizers are for authorization.
- One Lambda function per model.
- Parameter Store polling plus redeployments; DynamoDB read on every request; a cache cluster with hand-written validation.
- An S3 file referenced through AppConfig when hosted configuration does the job.

## Rolling out a model or prompt change

1. Evaluate offline first and gate on scores (see [evaluation-and-observability.md](evaluation-and-observability.md)).
2. Shift traffic gradually: AppConfig deployment strategy with alarm-based rollback, or a Step Functions workflow that shifts a stage, waits, checks CloudWatch metrics, then advances or rolls back.
3. Bedrock has no native weighted routing between models. The split lives in your router (AppConfig weights, Lambda alias weights) or in AgentCore Gateway inference targets.

Not SageMaker endpoint variants for Bedrock models. Not manual console switches.

## Event-driven and asynchronous pipelines

- File lands in S3 → EventBridge rule → Step Functions. Use direct service integrations (Transcribe start and poll, Bedrock `InvokeModel`) instead of Lambda glue. Ask for JSON output in the prompt or with structured outputs.
- Bulk ingestion (extract → remove PII → embed → store): Step Functions orchestrating Comprehend, Bedrock embeddings and the vector store. Distributed Map for fan-out. Not EMR clusters or self-hosted embedding models for a bounded job.
- Bursty requests that tolerate delay: SQS between tiers.
- Long model calls in a function: the Lambda timeout maximum is now 30 minutes (was 15). Start such work asynchronously (event, queue or workflow), because a synchronous front door will not hold the request that long; REST streaming ends at 15 minutes. Multi-step agent work with checkpoints: Lambda durable functions. Containers (ECS on Fargate) remain the right call when a run can exceed the limit or needs memory, GPUs or binaries Lambda does not offer, not because of the old 15-minute number.
- Ordering and replay across event consumers: the enhanced EventBridge custom event bus (September 2026).

## Webhooks and API front doors

- Mixed third-party webhook authentication, source systems unchanged: API Gateway REST API with Lambda authorizers per scheme, Lambda to Bedrock, results in DynamoDB (global tables for multi-Region). EventBridge Webhook Events (November 2026) gives a managed HTTPS URL with HMAC, static-token or basic-auth verification without API Gateway plus Lambda.
- OAuth or OIDC tokens in front of an agent or MCP API: API Gateway's native JWT authorizer for REST APIs.
- A Lambda authorizer does not receive the request body, so HMAC over the body needs verification in the function or the EventBridge webhook feature.

Not function URLs with `NONE` auth as the whole security model. Not SQS as the first hop when the caller needs authentication.

## Conversation state

| Need | Do |
| --- | --- |
| Multi-turn context for a model call | Send prior turns in `messages` |
| Durable history at high concurrency | DynamoDB on-demand, encrypted |
| A flow that pauses for the user to clarify | Step Functions Standard with the callback pattern |
| Agent memory across sessions | AgentCore Memory (short-term and long-term) |

Not RDS connections under thousands of concurrent Lambda invocations. Not one S3 object per interaction. Not Express workflows for a wait-for-user step. Not a cache as the system of record.

## Infrastructure as code

- One CDK or Terraform code base with per-environment configuration, deployed by one pipeline with a stage per environment. Reference on-demand models by model ID as configuration so product owners can switch them.
- Not a separate app and pipeline per environment (drift). Not provisioned-model ARNs in every environment (ties dev to purchased capacity). Not manual recreation of dev.
- Pin `platformVersion` for AgentCore Runtime in IaC; new runtimes default to V2.
- Guardrails, prompts and knowledge bases are versioned resources. Promote versions, not drafts.
