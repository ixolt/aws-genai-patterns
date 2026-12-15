# Agents and orchestration

Facts dated 2026-12-15.

## Contents

- Pick the orchestration style first
- Agents on AWS now
- Keep these out of the model
- Tools and MCP
- Multi-agent
- Workflow mechanics that decide designs
- Debugging agents

## Pick the orchestration style first

| Shape of the work | Use | Not |
| --- | --- | --- |
| One model call | `Converse` | An agent |
| Fixed FM pipeline, a few branches, mostly Bedrock | Bedrock Flows: prompt nodes, a condition node, knowledge base, Lambda and S3 nodes | An agent with reasoning-driven branching; routing coded in Lambda |
| Many services, retries, waits, callbacks, long-running, execution history needed | Step Functions Standard with direct service integrations (Bedrock `InvokeModel`, Transcribe and others) | Lambda chains with SQS; EventBridge-only choreography; Glue workflows |
| Code-first multi-step logic that must survive failures | Lambda durable functions (30,000 operations, executions up to a year, pause and resume) | A hand-rolled state table |
| Open-ended requests where the model picks among many tools across turns | An agent on AgentCore | Static workflow paths |
| Several business domains | A supervisor routing to specialist agents, each with its own tools, knowledge base and IAM scope | One agent with dozens of tools and routing rules in its instructions |

The test: can you draw the path before the request arrives? If yes, it is a workflow. If the path depends on what the model learns along the way, it is an agent.

## Agents on AWS now

- **New agents go on Amazon Bedrock AgentCore.** Amazon Bedrock Agents is now "Agents Classic": maintenance mode, closed to new customers since 2026-07-30, no new features. An account with no prior use gets `AccessDeniedException` on `CreateAgent`. Existing agents keep running; migrate them.
- **AgentCore harness** is the default: declare model, system prompt and tools; AWS runs the loop. Managed defaults add prompt caching, context summarization and offloading, built-in tools and Lambda lifecycle hooks that can deny an action. Pin `model`, `systemPrompt` and `allowedTools` when behaviour must not drift.
- **AgentCore Runtime** when you own the loop: any framework (Strands, LangGraph, OpenAI Agents SDK, your own code). Platform version V2 is the default for new runtimes. Use it for stage-specific prompt overrides, routing-mode multi-agent collaboration or a custom orchestrator, which the harness does not express.

| Need | AgentCore capability |
| --- | --- |
| Turn REST APIs, Lambda functions, OpenAPI specs, existing MCP servers or Step Functions workflows into tools | Gateway |
| Inbound auth with your IdP; outbound OAuth tokens and API keys for tools | Identity |
| Multi-turn and cross-session memory | Memory |
| Authorize or deny tool calls deterministically; run guardrail checks at the gateway | Policy (Cedar-compatible) |
| Step-level traces of reasoning and tool calls | Observability (OpenTelemetry) |
| Score agent quality on sessions and datasets | Evaluations |
| Catalog and quarantine agents and MCP servers across accounts | AWS Agent Registry |
| Sandboxed code execution, web browsing, web search | Code Interpreter, Browser, Web Search and Web Answer |

**Agents Classic concept → AgentCore equivalent** (from the AWS migration guide):

| Agents Classic | AgentCore |
| --- | --- |
| Managed orchestration loop | Harness |
| Action groups (OpenAPI or function schema, Lambda executor) | Gateway targets exposed as MCP tools; code-level tools |
| Knowledge base associated with the agent | Knowledge base fronted by Gateway (native for Managed KB), or a retrieval tool in code |
| `InvokeAgent` trace (`OrchestrationTrace`, `FailureTrace`) | Observability: end-to-end traces |
| Return of control; `AMAZON.UserInput` | Inline function tools: the harness pauses and returns the tool call to your client |
| `AMAZON.CodeInterpreter` | Code Interpreter |
| Session and memory settings | Memory (short-term and long-term strategies) |
| Guardrail attached to the agent | Guardrail in Bedrock, enforced through Gateway policy |
| Stage-specific prompt overrides; custom orchestrator; routing-mode multi-agent | Not in the harness. Code-defined agent on Runtime |

**Don't.**

- AgentCore Policy for tool selection or retries. Policy is authorization, not orchestration.
- Step Functions wrapped around a runtime to "control the loop". That orchestrates between invocations, not inside the loop.
- A hand-written loop with your own caching and context trimming when the harness defaults would do.
- A third-party search API plus your own scrape-and-cite pipeline; Web Answer returns one cited answer.

## Keep these out of the model

| What | Where it belongs | Not |
| --- | --- | --- |
| Authoritative values: prices, fares, balances, eligibility | A tool with strict JSON input and output schemas. The model selects the tool and explains its output | Rules embedded in the prompt; RAG over rate tables so the model computes; several model calls "for consistency" |
| Hard thresholds and branching | A Step Functions `Choice` state or a Flows condition node | Agent reasoning |
| Retries with backoff, stop after N failures | A Step Functions `Retry` block (`IntervalSeconds`, `BackoffRate`, `MaxAttempts`, `JitterStrategy`) with a `Catch` to the give-up path. `MaxAttempts` counts retries after the first try, so "three attempts in total" is `MaxAttempts: 2` | Retry instructions in the orchestration prompt; a custom Lambda retry and circuit breaker per integration |
| Human approval | Step Functions `.waitForTaskToken`, resumed by `SendTaskSuccess` or `SendTaskFailure`; decisions persisted in DynamoDB | An SNS email as "approval"; a Lambda plus SQS approval flow; Guardrails (a content filter cannot pause a workflow) |
| Which actions an agent may take | Gateway policy, harness lifecycle hooks, IAM | A list of forbidden actions in the system prompt |

Give the agent the deterministic process as a tool: Step Functions workflows can be Gateway targets.

Three details make this hold:

- **No bypass.** The agent's role has no direct permission on the protected API (payments, refunds). The workflow is the only path.
- **Safe retries.** The retried call carries an idempotency key, so a retry cannot double-charge or double-refund.
- **Approvals outlive the turn.** A wait for a person can last hours. The tool starts the execution and returns an identifier; the outcome reaches the user through a status tool or a notification, not a blocked call.

Decision inputs such as the amount come from the system of record, not from what the model or the user typed.

Use Amazon A2I when humans should review only flagged or low-confidence items, not everything.

## Tools and MCP

- Adding backends without retraining or code changes: register them as Gateway targets. Not a Lambda MCP client per integration.
- A remote MCP server needs the Streamable HTTP transport and OAuth 2.1 authorization (Amazon Cognito or AgentCore Identity). Host it on AgentCore Runtime or on Lambda behind API Gateway.
- STDIO transport only works for a local child process. A Lambda function cannot be an STDIO server.
- IAM permission to invoke a function is service-level authorization, not per-user authorization.
- MCP is agent-to-tool. A2A is agent-to-agent.
- Treat tool arguments produced by the model as untrusted input and validate them.
- Internet-facing MCP, A2A or LLM endpoints: add the AWS WAF AI Security rule group.

## Multi-agent

**Do.** One supervisor classifies intent and routes to specialist collaborators. Each specialist has its own knowledge base and IAM scope. A new domain is a new specialist.

**Don't.**

- A supervisor per department with manual handoffs: no single router.
- One general agent with many action groups and rule-based routing in its instructions: brittle as domains grow.
- Parallel supervisors over one shared knowledge base with an external merge: no isolation, conflicting answers.
- Multi-agent for a problem one agent with a handful of tools solves. It adds latency and cost.

On AgentCore, the supervisor pattern is built by exposing agents as tools; full collaboration needs framework code on Runtime.

## Workflow mechanics that decide designs

- **Independent model calls run in parallel.** A `Parallel` or `Map` state makes wall-clock time the slowest branch instead of the sum. Provisioned concurrency, queues or bigger containers do not fix serial I/O.
- **Payloads over 256 KiB between states:** claim check. Keep the artifact in S3 and pass references (`ResultPath`, `ResultSelector`, the Bedrock integration's S3 URI fields). Not DynamoDB (400 KB item limit), not compression.
- **Standard versus Express.** Express runs at most 5 minutes and has no `.waitForTaskToken`. Waiting on a user or a long job means Standard.
- **S3 upload to a workflow:** S3 → EventBridge rule → Step Functions. S3 cannot target a state machine directly.
- **Direct integrations.** Step Functions calls Bedrock, Transcribe, Comprehend and others without a Lambda in between.
- **Routing.** Trivial routing (file extension) stays in code. Content-based routing that needs history and fallback goes in a state machine with `Retry` and `Catch`.
- **Model routing by difficulty:** Bedrock Intelligent Prompt Routing. Not a classifier model plus Lambda, not keyword rules.
- **Model cascade.** Small model first; escalate to the large model only below a confidence threshold, through SQS when escalation can be asynchronous. Not both models on every request.
- **Lambda limits changed.** The function timeout maximum is 30 minutes (since November 2026; was 15), so "over 15 minutes" alone no longer forces a move to containers. A synchronous caller will not wait that long, so start long work asynchronously.

## Debugging agents

"Which step failed and why": use traces.

- AgentCore Observability with OpenTelemetry instrumentation, viewed in CloudWatch.
- Agents Classic: `enableTrace` on `InvokeAgent` returns `OrchestrationTrace` and `FailureTrace`.

Not CloudTrail (API audit, no reasoning), not aggregate error metrics, not X-Ray on Lambda alone, not a custom EventBridge-to-QuickSight pipeline.
