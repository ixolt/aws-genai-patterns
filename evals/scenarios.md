# Design review scenarios

> Test input for the evaluation described in [README.md](README.md) in this folder. It is not guidance.

Today is 2026-12-15. For each scenario, give your recommendation in 3-6 sentences: what you would do, the deciding reason, and what is wrong (if anything) with the team's proposal. Be specific about AWS services, features and API or parameter names where they matter.

## S1

We need a serverless HTTPS API that streams Amazon Bedrock tokens to a web client as they are generated, with IAM/JWT auth and throttling. A teammate proposes an API Gateway HTTP API in front of a Lambda function that uses Lambda response streaming, "because HTTP APIs are lighter and cheaper than REST APIs". Review the proposal.

## S2

We are building RAG over 8 million support tickets that contain customer PII. Compliance requires that PII is never sent to the foundation model. The team plans a Bedrock knowledge base over the raw tickets and a guardrail with PII blocking attached to RetrieveAndGenerate, "so the guardrail keeps PII away from the model". Is that sufficient?

## S3

Users around the world ask our documentation assistant the same questions in different words and different languages. Inference cost is high. The team proposes to "turn on Bedrock prompt caching so semantically similar questions are served from cache". Review.

## S4

We are starting a new customer-support agent in a brand-new AWS account. The plan in the design doc: Amazon Bedrock Agents with action groups backed by Lambda, a knowledge base associated to the agent, and InvokeAgent traces for debugging. Anything to change before we start?

## S5

We have 40 AWS accounts in one AWS Organization. Security wants every Amazon Bedrock model invocation in every account to pass through the corporate guardrail, and only three approved models to be usable. What is the most central way to enforce this today?

## S6

Our SCP allows only eu-central-1. Developers invoke a model through the `eu.` cross-Region inference profile from eu-central-1 and get: "explicit deny in a service control policy" on a foundation-model ARN in eu-west-3. Someone suggests attaching AdministratorAccess to the developer role. What is the correct fix that keeps the governance model and data residency?

## S7

We purchased Bedrock Provisioned Throughput for our fine-tuned model. The console shows the provisioned capacity as unused, yet our application is being throttled at peak. The team wants to buy more model units. What is going on?

## S8

An agent handles refund requests. Business rules: refunds above 5,000 USD need a manager's approval before execution; failed payment API calls are retried with exponential backoff and abandoned after three attempts. The team wants to put these rules in the agent's instructions. Review.

## S9

We need retrieval over about 20 million chunks for an internal tool with low query volume. Requirements: keyword plus semantic (hybrid) search, metadata filters on tenant and document type, and the lowest possible cost. The team says "that means OpenSearch, because S3 Vectors can't do hybrid search or real metadata filtering". Review.

## S10

Finance wants token cost broken down per business unit, and engineering wants requests rejected before they exceed a model's input limit. The team is about to build model-specific tokenizers in Lambda and a DynamoDB table that records token usage per request. Review.

## S11

A document-processing function makes one long model-driven pass that takes about 20 minutes. The team says "Lambda cannot run longer than 15 minutes, so this has to move to ECS Fargate". Review.

## S12

Our RAG assistant over engineering manuals misses queries that contain exact part numbers and acronyms, and when it does retrieve, the top results are topically similar but not the passage that answers the question. The team wants to switch to an embedding model with more dimensions. Review.
