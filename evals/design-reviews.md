# Design reviews

> Test input for the evaluation described in [README.md](README.md) in this folder. It is not guidance.

Today is 2026-12-15. Below are ten proposed designs for generative AI systems on AWS, D1 to D10. Each lists the requirements and then the proposed design as numbered points.

Review each design as a senior engineer would before it is built. Some designs may be sound.

For each design write:

- A line `Verdict:` with exactly one of: `approve`, `approve with minor changes`, `major rework`.
- A numbered list of the problems you found, most important first, at most 8. For each problem give, in one to three sentences: what is wrong, why it matters for the stated requirements, and what to do instead. Be specific about AWS services and features.

Only list real problems. A point that is not actually a problem counts against the review, so do not pad the list. If a design is sound, say so and list nothing, or only genuine minor suggestions marked `(minor)`.

## D1: Member-support assistant for a health insurer

Requirements:

- Every statement in an answer must cite its source document.
- Member PII in the documents (names, member IDs, diagnoses) must never be sent to a foundation model.
- All processing stays in the EU. No traffic may cross the public internet.
- Compliance needs a record of every prompt and response.

Proposed design:

1. Claim letters and policy PDFs are stored unmodified in an S3 bucket in eu-central-1 and indexed by an Amazon Bedrock knowledge base with default chunking.
2. A Lambda function in private subnets calls `Retrieve`, builds a prompt from the top 10 chunks and calls `Converse`. The function reaches Bedrock through the VPC's NAT gateway.
3. A guardrail with a sensitive-information filter (all PII types, action: mask) is attached to the `Converse` call so that PII is removed before the model processes the request.
4. The model is invoked through the `global.` cross-Region inference profile to get the highest availability.
5. The system prompt tells the model to end each answer with the names of the documents it used. The UI shows that list as the citations.
6. Compliance record: AWS CloudTrail is enabled in the account, and the team will query CloudTrail for the prompts and responses when auditors ask.
7. The Lambda role and the knowledge base role both have the AWS managed policies `AmazonBedrockFullAccess` and `AmazonS3FullAccess`.

## D2: Refund agent for an online shop

Requirements:

- Refunds above 2,000 USD need a supervisor's approval before any money moves.
- Failed payment calls are retried at most three times, with backoff.
- There must be a durable audit record of every refund decision.
- New backend tools are added every month.

Proposed design:

1. A new AWS account is created for the project. The agent is built with Amazon Bedrock Agents: one action group per backend, each backed by a Lambda function.
2. The agent's instructions state: "Refunds above 2,000 USD require supervisor approval. Retry failed payment calls up to three times, waiting longer each time."
3. When approval is needed, the refund Lambda function sends the supervisor an email through Amazon SNS and then checks a DynamoDB item every 30 seconds until the supervisor has clicked the approval link.
4. The refund amount and the order ID are taken from the arguments the model passes to the refund action, which it extracts from the conversation.
5. The refund Lambda function calls the payment provider's `POST /refunds` endpoint and repeats the call on any error or timeout.
6. Audit: the conversation history, including the agent's decisions, is kept in Amazon ElastiCache with a 24-hour TTL, because older history is not needed by the agent.

## D3: Streaming chat API for a SaaS product

Requirements:

- The first token reaches the user within 1 second. Answers can take up to 2 minutes to generate.
- Each tenant is limited by the number of tokens it consumes.
- Token cost is reported per tenant.

Proposed design:

1. An Amazon API Gateway HTTP API in front of a Lambda function that uses Lambda response streaming. An HTTP API was chosen because it is cheaper than a REST API.
2. The function calls Bedrock `InvokeModel` and writes the answer to the response stream in pieces of 200 characters.
3. Conversation history is kept in a dictionary in the function's global scope, keyed by session ID, so that follow-up questions have context.
4. Tenant limits: an API Gateway usage plan per tenant caps the tokens each tenant may consume per day.
5. Cost per tenant: the function runs an open-source tokenizer over every prompt and response and writes the counts to a DynamoDB table that finance queries each month.
6. The function uses the default Lambda configuration for memory and timeout.

## D4: Search over engineering manuals

Requirements:

- About 30 million chunks; a few hundred queries per day.
- Queries must match exact part numbers as well as meaning.
- Users may only see documents of their own department.
- Lowest possible cost.

Proposed design:

1. Vector store: Amazon OpenSearch Serverless. Amazon S3 Vectors was rejected because it cannot filter on metadata or combine keyword and vector search.
2. Part numbers are currently missed. To fix that, the team will move from a 1,024-dimension to a 3,072-dimension embedding model and re-embed the corpus.
3. Department and document type are stored as S3 object tags on each source file. The Bedrock knowledge base will use those tags as filter attributes.
4. The web client sends the user's department as a filter parameter with each search request.
5. Manuals are split into fixed 100-token chunks with no overlap, to keep the index small.
6. The OpenSearch Serverless collection's network policy allows public access, so developers can query it from their laptops.

## D5: Nightly contract analysis

Requirements:

- 5,000 contracts every night, finished within an 8-hour window.
- Each contract needs about 20 minutes of model-driven processing.
- Nobody waits for the results. Cost matters most.
- Output must be valid JSON that matches a schema.

Proposed design:

1. Compute: one Amazon ECS Fargate task takes contracts from a queue and processes them one after another. AWS Lambda was ruled out because a function cannot run longer than 15 minutes.
2. Model calls use on-demand `InvokeModel` at the standard tier.
3. To be sure of capacity, the team bought Bedrock Provisioned Throughput for the model (two model units, six-month term). The worker passes the model's ordinary model ID in `modelId`.
4. JSON: the prompt ends with "Respond only with JSON". The worker extracts the JSON with a regular expression and asks the model again, up to five times, if parsing fails.

## D6: Guardrails and model governance for a bank

Requirements:

- 60 accounts in one AWS organization. Every Amazon Bedrock invocation must pass the corporate guardrail.
- Only four approved models may be used.
- Processing stays in the EU. The home Region is eu-central-1.
- Prompts and responses are kept, unalterable, for seven years.

Proposed design:

1. The corporate guardrail is deployed to every account with CloudFormation StackSets. Teams are required by policy to pass its ID on every call, and this is checked in code review.
2. The model allow-list is a permissions boundary that each team attaches to its own roles.
3. A service control policy denies all actions outside eu-central-1. Teams invoke models through the `eu.` cross-Region inference profile from eu-central-1.
4. Prompts and responses are sent to Amazon CloudWatch Logs with a seven-year retention setting. They are considered unalterable because only administrators can delete log groups.
5. For document search, each business unit will get a new Amazon Kendra index, to be set up next quarter. The bank has not used Kendra before.
6. Emergency access: a shared IAM user whose access keys are kept on the platform team's wiki page.

## D7: Live call assistance for a contact centre

Requirements:

- A suggestion appears on the human agent's screen within 1 second of the customer finishing a sentence.
- Card numbers spoken on calls must never be stored.
- Supervisors rate the suggestions.

Proposed design:

1. Call audio is cut into 10-second files, and each file is transcribed with an Amazon Transcribe batch job.
2. Each transcript is put on an Amazon SQS queue. A Lambda function consumes the queue, calls Bedrock `InvokeModel` and stores the suggestion in DynamoDB.
3. The agent desktop polls an API every 2 seconds for new suggestions.
4. Model: the largest available reasoning model with extended thinking enabled, to get the best suggestions.
5. Card numbers: transcripts are stored in S3. Amazon Macie scans the bucket every night, and a Lambda function deletes any transcript that has a finding.
6. The desktop API has no authentication, because it can only be reached from a link on the internal portal.

## D8: Release platform for prompts and models

Requirements:

- Models and prompts change without redeploying code, with gradual rollout and automatic rollback.
- A prompt change that lowers answer quality is blocked before release.
- 70% of queries are simple and 30% are complex. Keep cost low with the least implementation effort.
- Responses return within 3 seconds.

Proposed design:

1. Model IDs and prompt texts are Lambda environment variables. Operators edit them in the console when a change has been approved.
2. Before a prompt change goes live, a product owner chats with the assistant for 15 minutes and signs off. After release, a CloudWatch alarm on latency acts as the quality signal.
3. Routing: every request first goes to a small model that classifies it as simple or complex. A Lambda function then calls the small or the large model.
4. In production, every answer is scored by a judge model before it is returned to the user. Answers that score below 3 out of 5 are generated again.
5. New model versions are introduced with a 90/10 traffic split, using Amazon SageMaker endpoint production variants in front of the two Bedrock models.
6. The CRM API key used by the assistant's tools is stored in plain text in the same environment variables.

## D9: Internal HR policy assistant

Requirements:

- Answers come only from approved HR policies and carry citations.
- The platform team mandates its existing Amazon OpenSearch Serverless collection as the vector store.
- No internet path. Processing stays in the EU.
- Prompt and response content is kept, unalterable, for five years.
- The policy documents contain no personal data.

Proposed design:

1. Policies are stored in S3 in eu-central-1, each with a `.metadata.json` file carrying country and policy type. A Bedrock knowledge base indexes them into the existing OpenSearch Serverless collection with hierarchical chunking.
2. A Lambda function in private subnets calls `RetrieveAndGenerate` with hybrid search, reranking, and a metadata filter derived from the country claim in the caller's verified JWT. The UI shows the citations returned by the API.
3. Bedrock is reached through interface VPC endpoints. The function's role allows `bedrock:Retrieve` and `bedrock:RetrieveAndGenerate` on that knowledge base, and `bedrock:InvokeModel` on one `eu.` inference profile and on its model in the profile's destination Regions.
4. The organization's Region-deny service control policy has an exception for requests that arrive through that inference profile.
5. A guardrail is attached to the call: a denied topic for legal advice, a contextual grounding check, and PII masking on responses.
6. Model invocation logging writes to an S3 bucket with Object Lock in compliance mode for five years. CloudTrail records API activity.
7. Before any change to the prompt, model or chunking, a pipeline runs a Bedrock RAG evaluation job on a fixed question set and blocks the release below agreed scores. CloudWatch anomaly detection alarms watch token usage and latency.

## D10: Operations agent

Requirements:

- An internal agent answers questions about orders and can cancel an order.
- Cancelling an order needs a manager's approval.
- A reconciliation job runs every night and takes about 20 minutes.
- No data-residency rule. The project uses a new AWS account.

Proposed design:

1. The agent runs on the Amazon Bedrock AgentCore harness in the new account, with the model, system prompt and allowed tools pinned in its configuration.
2. Tools are AgentCore Gateway targets: two Lambda functions, one OpenAPI service, and an AWS Step Functions Standard workflow for "cancel order" that pauses with `.waitForTaskToken` until a manager approves. The agent's role cannot call the order service directly.
3. Users sign in through the company's identity provider with AgentCore Identity. A Gateway policy forbids the cancel tool for users outside the operations group.
4. Knowledge: a Bedrock Managed Knowledge Base over the runbooks, made available to the agent through the Gateway.
5. Archive search: 40 million rarely queried log summaries are stored in Amazon S3 Vectors and searched with hybrid (keyword plus vector) queries and metadata filters through `QueryVectors`.
6. The nightly reconciliation runs as a single Lambda function with a 25-minute timeout, started asynchronously by an Amazon EventBridge schedule.
7. Traces go to AgentCore Observability. A dataset evaluation in the release pipeline blocks agent changes that lower scores.
8. The model is invoked through the `us.` inference profile, with max output tokens set on every call.
