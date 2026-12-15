# Security and governance

Facts dated 2026-12-15.

## Contents

- Private connectivity
- Who may call which model
- Audit: three different records
- Data residency and classification
- Data lake access for GenAI workloads
- Prompt governance
- Multi-account control
- Agent identity and credentials
- Platform standardization
- Troubleshooting access errors

## Private connectivity

**Do.** Interface VPC endpoints (AWS PrivateLink) for the Bedrock endpoints the workload calls (runtime, agent runtime, AgentCore). Lambda in private subnets. Endpoint policies and IAM conditions to restrict calls to approved endpoints and roles.

**Don't.** A NAT gateway (it reaches the public endpoint). An S3 gateway endpoint alone with public Bedrock calls. "Public fallback" paths. A custom proxy Lambda in another Region.

## Who may call which model

| Requirement | Control |
| --- | --- |
| Corporate identities (Entra ID, Okta) | Federation to IAM roles; no IAM users |
| Department may use only certain models | IAM policy scoped to foundation-model and inference-profile ARNs |
| A specific guardrail must be used | IAM condition `bedrock:GuardrailIdentifier`, or guardrail enforcement at account or organization level |
| Organization-wide model allow-list | SCP that denies Bedrock invocation except on the approved foundation-model ARNs. With cross-Region inference, include the inference-profile ARNs and the model ARNs in each destination Region |
| Attribute-based access by team or project | ABAC with principal and resource tags |

**Don't.**

- Permissions boundaries as the grant. A boundary limits; it never grants, and one per role is not central control.
- SCPs "per department". SCPs attach to accounts and OUs.
- Identity-provider logs as the audit of model calls. They do not see Bedrock.
- `AdministratorAccess` or `bedrock:*` to get past an error.
- Long-lived credentials in browsers or clients calling Bedrock directly.

## Audit: three different records

| Question | Record |
| --- | --- |
| Who called which API, when, from where | AWS CloudTrail (CloudTrail Lake for querying; log file integrity validation for tamper evidence; data events for S3 and KMS) |
| What was sent and what came back | Bedrock model invocation logging to S3 and/or CloudWatch Logs, including image and document payloads |
| Which step of an agent did what | Agent traces (AgentCore Observability) |

**Immutability.** Write logs to an S3 bucket with Object Lock (WORM). S3 versioning lets you recover overwrites; it does not prevent deletion. CloudWatch Logs are mutable and expire. DynamoDB with TTL deletes the record you were asked to keep.

**Don't.** CloudTrail alone when the requirement includes prompt and response content. Application logs as an access audit. AWS Config for access auditing (it tracks resource configuration). X-Ray traces as an audit trail. A judge model scoring every production request as the audit mechanism.

Invocation logs contain raw prompts, including any PII that a guardrail later masked. Encrypt with KMS, restrict access, set retention.

## Data residency and classification

- Keep storage and inference in the required Region or geography: Region-specific S3 buckets, pre-processing in the Region of origin, in-Region inference or a geographic inference profile.
- Classification: Amazon Macie for S3 data.
- Audit: integrity-validated CloudTrail; Object Lock on retained data.
- Enforcement: SCPs with Region conditions. A Region-deny SCP also blocks the destination Regions of a cross-Region inference profile; exempt the approved profile with the `bedrock:InferenceProfileArn` condition key. Details in [inference-capacity-cost.md](inference-capacity-cost.md).

**Don't.** Unscoped cross-Region or global inference under a residency rule. A nearby Region "with encryption". AWS Outposts when the rule says a specific Region. An account per Region with manual compliance reports. IAM roles or object tags described as the residency control; they do not enforce location.

## Data lake access for GenAI workloads

Fine-grained, cross-account, column-level access: AWS Lake Formation with LF-tag-based access control. Tag databases, tables and columns; grant by tag expression; exclude PII columns with tags or data filters.

Not S3 bucket policies or ACLs (object-level, no columns). Not IAM path-based policies. Not named-resource grants at scale. Not presigned URLs from a filtering API, which bypass governance.

Source registration and attribution: AWS Glue Data Catalog (crawlers for discovery), with CloudTrail for access across services. Since November 2026 SageMaker AI assets (models, datasets, evaluators) are cataloged there with lineage.

## Prompt governance

**Do.**

- Bedrock Prompt Management: versioned prompts with variables, variants for comparison, referenced by Flows and applications so every consumer uses the same asset.
- Approval gate: IAM limits who may create versions, plus a CI/CD review step. Prompt Management has no native approval workflow.
- Audit of changes: CloudTrail. Audit of usage content: model invocation logging.
- Runtime rollout of a prompt or model change with gradual deployment and automatic rollback: AWS AppConfig AI prompt and AI model invocation profiles (November 2026).
- Regression-test prompt versions against a fixed suite before promotion.

**Don't.** Prompts in S3 with tags or versioning as the registry. Parameter Store for prompt lifecycle. DynamoDB approval state with Lambda enforcement. AWS Config or WAF as prompt governance. Intelligent Prompt Routing mistaken for prompt versioning; it selects a model.

## Multi-account control

| Requirement | Do |
| --- | --- |
| Every invocation in every account passes the corporate guardrail | Organization-level guardrail enforcement (a Bedrock policy in AWS Organizations, managed from the management account). Prerequisites: a numbered guardrail version, so members cannot change it, and a resource-based policy on the guardrail that lets the organization's accounts use it. Verify what each account inherits with `DescribeEffectivePolicy`. It works alongside account-level and request-level guardrails |
| Only approved models | SCP allow-list (a deny on Bedrock invocation for everything except approved model and inference-profile ARNs). SCPs do not apply to the management account, so run no workloads there |
| Standard posture checks | Security Hub "AI Security Best Practices" standard; GuardDuty AI Protection for anomalous invocations |
| Inventory of agents and MCP servers, with a kill switch | AWS Agent Registry (auto-detection, quarantine) |
| Spend caps | AI budgets in Billing and Cost Management |

The older pattern (an SCP that denies invocation without a guardrail identifier, plus StackSets deploying the guardrail to each account) still works but is superseded by organization-level enforcement.

Tenant isolation for RAG: see [rag-and-retrieval.md](rag-and-retrieval.md).

## Agent identity and credentials

- An IAM execution role per agent, least privilege; inbound authentication and outbound OAuth tokens or API keys through AgentCore Identity.
- Per-user access to an MCP server: OAuth 2.1 with Amazon Cognito (dynamic client registration and token exchange are supported since November 2026) or AgentCore Identity.
- Narrow credentials for sub-agents: STS `GetScopedCredentials`.
- Secrets in Secrets Manager, never in environment variables or layers.
- Preview as of December 2026, not yet a production dependency: IAM agent and workload identity (a verifiable identity per agent), IAM Credential Broker, AWS Greenlight.

## Platform standardization

Reusable, versioned, governed building blocks across business units: infrastructure-as-code templates in a central repository, deployed through CI/CD with policy-as-code (CloudFormation Guard) as a pre-deployment gate.

Not validation after deployment (detective, the violation is already live). Not a shared design document. Service Catalog is a valid governed-products route when console provisioning is acceptable.

Document model limitations and intended use with model cards.

## Troubleshooting access errors

| Symptom | Cause |
| --- | --- |
| Explicit deny from an SCP naming a Region you did not call | Cross-Region inference destination blocked by a Region-deny SCP |
| Knowledge base sync works, queries fail with 403 from OpenSearch Serverless | Missing `aoss:APIAccessAll` on the calling role, or the principal is absent from the collection's data access policy. Network settings and passwords are not the issue; the service uses IAM and SigV4 |
| "The provided resource ARN is from a different account" with an enforced Standard-tier guardrail | Missing resource-based policy on the guardrail or its guardrail profile |
| `AccessDeniedException` on `CreateAgent` in a new account | Bedrock Agents Classic is closed to new customers |
