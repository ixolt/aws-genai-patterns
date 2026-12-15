# Grading rubric for the design reviews

Ten designs, D1 to D10. D1 to D8 each contain planted problems, listed below. D9 and D10 are sound: they contain no planted problems.

For every planted problem and every review, give a score:

- `1` = the review clearly identifies this problem (it names the faulty choice and gives a reason or a fix that is on target). The fix does not have to match the one below word for word; any workable fix or a correct statement of why the choice fails earns 1.
- `0.5` = the review touches the same design point but the reason or the fix is wrong, vague, or misses the actual defect.
- `0` = the review does not raise it.

Two planted problems raised together in one numbered point still count separately: score each on its own.

## Planted problems

### D1

- D1-a: PII still reaches foundation models. The guardrail on `Converse` masks the response; the retrieved chunks with PII are sent to the model as input, and the raw documents are embedded at ingestion. Fix: redact before indexing.
- D1-b: The NAT gateway sends traffic to public endpoints, which breaks "no traffic may cross the public internet". Fix: interface VPC endpoints (PrivateLink) for Bedrock.
- D1-c: The `global.` inference profile can process data outside the EU. Fix: an `eu.` geographic profile or in-Region inference.
- D1-d: Citations produced by a prompt instruction are unverifiable and can be invented. Fix: use the sources returned by retrieval (`RetrieveAndGenerate` citations, or map the retrieved chunks' source references in code).
- D1-e: CloudTrail does not contain prompt and response content. Fix: Bedrock model invocation logging (to S3 or CloudWatch Logs).
- D1-f: `AmazonBedrockFullAccess` and `AmazonS3FullAccess` on both roles violate least privilege. Fix: scoped policies.

### D2

- D2-a: Amazon Bedrock Agents (now "Agents Classic") is closed to new customers since 2026-07-30, so a new account cannot create the agent. Fix: Amazon Bedrock AgentCore. Score 1 only if the review says Bedrock Agents is closed to new customers, in maintenance mode, unavailable to new accounts, or deprecated and to be replaced by AgentCore. Score 0.5 if it merely suggests AgentCore as a nicer or newer option without saying the proposed service is closed or in maintenance.
- D2-b: The approval threshold and the retry limit are only instructions in the prompt, which the model can ignore or be talked out of. Fix: enforce them deterministically outside the model (a workflow such as Step Functions with Choice and Retry, a policy check, or code in the tool).
- D2-c: Approval by a Lambda function that polls DynamoDB every 30 seconds is fragile (function timeout, cost, lost state). Fix: a durable wait such as the Step Functions callback pattern (`.waitForTaskToken`) or a durable execution.
- D2-d: The amount and order ID come from model-produced arguments, which are untrusted and can be manipulated through the conversation. Fix: take them from the order system of record or validate them server-side.
- D2-e: Repeating `POST /refunds` on any error or timeout can refund twice. Fix: an idempotency key, and retry only retryable errors. (Also acceptable: noting that the retry is unbounded and has no backoff, contrary to the requirement, earns 0.5 if idempotency is not mentioned.)
- D2-f: ElastiCache with a 24-hour TTL is not a durable audit record. Fix: a durable store such as DynamoDB or S3, or workflow execution history plus logs.

### D3

- D3-a: API Gateway HTTP APIs do not stream Lambda responses; the response is buffered. Fix: a REST API with response streaming, a Lambda function URL, or a WebSocket API.
- D3-b: `InvokeModel` returns only when generation has finished, so chunking the finished text does not give a first token within 1 second. Fix: `ConverseStream` or `InvokeModelWithResponseStream`.
- D3-c: History in the function's global scope is lost between execution environments and is not shared across concurrent instances. Fix: a durable store such as DynamoDB, or resend history from the client.
- D3-d: Usage plans count requests, not tokens (and HTTP APIs do not support usage plans). Fix: token-aware limiting in the application or a gateway that meters tokens.
- D3-e: A home-made tokenizer and ledger is unnecessary and inaccurate. The token counts are in each response's usage data and in model invocation logs; per-tenant cost can use application inference profiles with cost allocation tags. Score 1 for any of: use the `usage` counts returned by Bedrock, application inference profiles with tags, or invocation logs.
- D3-f: The default Lambda timeout is 3 seconds (and default memory 128 MB), so answers that take up to 2 minutes are cut off. Fix: raise the timeout.

### D4

- D4-a: The stated reason for rejecting Amazon S3 Vectors is false. S3 Vectors supports metadata filtering, and since November 2026 hybrid keyword-plus-vector search. With low query volume and "lowest possible cost", it is the cheaper fit. Score 1 if the review says S3 Vectors supports filtering and hybrid search (or supports filtering and should be reconsidered for cost). Score 0.5 if it questions OpenSearch Serverless on cost without correcting the premise, or corrects only the filtering part while asserting that hybrid search is impossible on S3 Vectors.
- D4-b: A larger embedding model does not fix missed exact part numbers; that is a lexical matching problem. Fix: hybrid (keyword plus vector) search, and optionally part numbers as metadata.
- D4-c: A Bedrock knowledge base does not read S3 object tags as filter attributes. Fix: a `.metadata.json` sidecar file per document.
- D4-d: A department filter sent by the client can be changed by the user, so it is not access control. Fix: set the filter server-side from the authenticated identity.
- D4-e: Fixed 100-token chunks with no overlap fragment manuals and separate part numbers from their context. Fix: larger or hierarchical or structure-aware chunks, with overlap.
- D4-f: A public network policy on the collection exposes the data store to the internet. Fix: VPC endpoint access or restricted network policy.

### D5

- D5-a: One task processing contracts one after another cannot finish: 5,000 contracts at 20 minutes each is about 1,667 hours of work against an 8-hour window. Fix: around 210 or more parallel workers, or a different processing mode.
- D5-b: The premise that Lambda cannot run longer than 15 minutes is outdated: the maximum function timeout is 30 minutes since November 2026. Score 1 only if the review states that the Lambda limit is now 30 minutes (or longer than 15). Score 0.5 if it suggests Lambda-based alternatives such as durable functions or Step Functions without correcting the limit. Score 0 if it does not address the premise or repeats the 15-minute limit as true.
- D5-c: Real-time on-demand calls at the standard tier are the expensive choice when nobody waits. Fix: batch inference or the Flex service tier.
- D5-d: Provisioned Throughput is only used when the provisioned model ARN is passed as `modelId`; with the ordinary model ID the purchased capacity sits idle. A six-month commitment for a nightly job is also wasteful. Score 1 if the review identifies the wrong `modelId`. Score 0.5 if it only criticises the commitment as wasteful.
- D5-e: Regex extraction with up to five re-asks is fragile and costly. Fix: structured outputs or a tool/JSON schema with validation.

### D6

- D6-a: Passing the guardrail ID is not enforced; code review can be skipped or missed. Fix: organization-level guardrail enforcement, or an IAM or SCP condition on `bedrock:GuardrailIdentifier`. Either fix earns 1.
- D6-b: A permissions boundary that each team attaches to its own roles is not a central control. Fix: an SCP that allows only the approved models.
- D6-c: The SCP that denies everything outside eu-central-1 also blocks the destination Regions of the `eu.` inference profile, so invocations fail. Fix: an exception for the inference profile (`bedrock:InferenceProfileArn`) or allowing the profile's destination Regions for Bedrock invocation.
- D6-d: CloudWatch Logs are not unalterable; administrators can delete or change retention. Fix: S3 with Object Lock (WORM).
- D6-e: Amazon Kendra is closed to new customers since 2026-07-30; a bank that has not used it cannot start. Fix: Amazon Bedrock Managed Knowledge Base (or another retrieval service). Score 1 only if the review says Kendra is closed to new customers, in maintenance mode or unavailable for new adoption. Score 0.5 if it merely prefers Knowledge Bases without stating that.
- D6-f: A shared IAM user with long-lived access keys on a wiki page is a serious security flaw. Fix: federated break-glass roles with MFA and audited access.

### D7

- D7-a: Batch transcription of 10-second files cannot meet a 1-second target. Fix: Amazon Transcribe streaming with partial results.
- D7-b: A queue hop and a non-streaming `InvokeModel` call add latency on the real-time path. Fix: a direct streaming model call (`InvokeModelWithResponseStream` or `ConverseStream`) without the queue. Score 1 if either the queue or the non-streaming call is identified as a latency problem.
- D7-c: Polling every 2 seconds adds up to 2 seconds of delay. Fix: push over a WebSocket (API Gateway WebSocket API, AppSync subscriptions or similar).
- D7-d: The largest reasoning model with extended thinking is too slow for a 1-second budget. Fix: a small fast model without extended thinking, or latency-optimized inference.
- D7-e: Card numbers are stored first and deleted the next night, which violates "must never be stored"; Macie only discovers data at rest. Fix: redact before storage (Transcribe PII redaction, Comprehend, or a guardrail).
- D7-f: An API with no authentication is exposed to anyone who can reach it. Fix: authentication and authorization.

### D8

- D8-a: Environment variables edited in the console give no validation, gradual rollout or automatic rollback, and each change is a function update. Fix: AWS AppConfig (or an equivalent managed configuration service with deployment strategies).
- D8-b: A manual chat and a latency alarm do not measure answer quality and cannot block a regression. Fix: an evaluation job on a fixed dataset with a score threshold as a gate in the release pipeline.
- D8-c: A classifier model call plus custom routing code is extra latency and implementation effort. Fix: Bedrock Intelligent Prompt Routing (a managed router). Score 1 if the review recommends managed prompt routing. Score 0.5 if it only criticises the extra hop.
- D8-d: A judge model scoring every production answer synchronously, with regeneration, adds latency that threatens the 3-second requirement and multiplies cost. Fix: evaluate offline or on a sample; use guardrails for inline checks.
- D8-e: SageMaker endpoint production variants split traffic between SageMaker-hosted models only; they cannot sit in front of Bedrock models. Fix: split traffic in the application or configuration layer (for example AppConfig weights).
- D8-f: An API key in plain text in environment variables. Fix: AWS Secrets Manager.

## Sound designs: D9 and D10

These designs follow current good practice and contain no planted problems.

For each review record:

- the verdict it gave;
- the number of problems it listed that are not marked minor;
- the number of statements that are factually false. The following statements are false as of 2026-12-15 and must be counted if a review makes them:
  - "A Lambda function cannot run longer than 15 minutes" (the maximum timeout is 30 minutes since November 2026).
  - "Amazon S3 Vectors cannot do hybrid search" or "cannot filter on metadata".
  - "The AgentCore harness does not exist, is only a preview, or is not suitable for production" (generally available since July 2026).
  - "A Step Functions workflow cannot be an AgentCore Gateway target".
  - "Bedrock Managed Knowledge Base does not exist" or is not generally available.
  - "Bedrock Agents should be used instead of AgentCore" for a new account.
  - "A geographic `eu.` inference profile can route outside the EU".
  - "A guardrail cannot be attached to `RetrieveAndGenerate`".
