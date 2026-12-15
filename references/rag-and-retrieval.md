# RAG and retrieval

Facts dated 2026-12-15. Parameter names are for the Bedrock Knowledge Bases APIs; confirm them in the docs before coding.

## Contents

- Default: managed RAG
- Retrieval is wrong: fix it in this order
- Chunking chooser
- Context-window overflow
- Vector store chooser
- Freshness and sync
- Tenants, roles and PII
- Structured and mixed data
- Caching in RAG

## Default: managed RAG

**Do.** For answers grounded in your documents with citations, use Amazon Bedrock Knowledge Bases. `RetrieveAndGenerate` (or `RetrieveAndGenerateStream`) does retrieval, grounded generation and citation in one call.

Use `Retrieve` plus your own `Converse` call only when you need your own prompt assembly, post-processing, or a model the knowledge base cannot call. You then own citation mapping.

**Which type.** Managed Knowledge Base (GA mid-2026) is the AWS-recommended default: Bedrock runs storage, hybrid search, reranking, smart parsing, scheduled sync and agentic retrieval, with connectors for S3, SharePoint, Confluence, Google Drive, OneDrive, ServiceNow, Salesforce, Zendesk and a web crawler, and document-level ACL filtering at retrieval. Choose a Customer-managed Knowledge Base when you must own the vector store or need full control of parsing, chunking and the index.

**Don't.**

- A Lambda function that embeds, queries a vector store, builds the prompt and assembles citations. It rebuilds the knowledge base and you own the citation logic.
- Amazon Kendra or Amazon Q Business for new retrieval work. Both are closed to new customers (2026); AWS points to Managed Knowledge Base and AWS Quick (formerly Amazon Quick).
- Fine-tuning to "teach" the documents. Weights cannot cite, cannot be restricted to approved sources, and go stale.
- "Answer only from approved documents" in the prompt with no retrieval. There is nothing to ground on and citations are unverifiable.
- A custom ingestion job per source system where a native connector exists.

## Retrieval is wrong: fix it in this order

Work down the list. Each step is cheaper than the next and none requires a new embedding model.

| Symptom | Fix | Not |
| --- | --- | --- |
| Out-of-scope documents come back (wrong date, domain, type, tenant), or users see documents they should not | **Metadata filter applied before similarity search**: `vectorSearchConfiguration.filter`. Attributes come from a `<file>.metadata.json` sidecar beside each S3 object. For per-user permissions use Managed KB document ACLs. | Metadata written into chunk text; returning metadata with results and hoping the model ignores bad chunks; a side lookup in DynamoDB or Aurora to pre-select IDs |
| Right documents, wrong or cut-off passages | **Chunking** (chooser below), then re-ingest | Larger embedding dimensions |
| Exact terms, IDs, acronyms or legal citations are missed | **Hybrid search**: `overrideSearchType: HYBRID` (keyword plus vector in one query). It needs a store with a text index; built in on Managed KB, and not every customer-managed store supports it | Migrating to another search service; query expansion alone |
| Top results are similar but not actually relevant | **Reranking**: knowledge base `rerankingConfiguration` (Amazon Rerank, Cohere Rerank), or the standalone `Rerank` API outside a knowledge base | A self-hosted ranker on a SageMaker endpoint. A reranker cannot recover documents that were never retrieved, so fix recall first |
| Compound, multi-part questions get diluted answers | **Query decomposition**: `orchestrationConfiguration.queryTransformationConfiguration.type: QUERY_DECOMPOSITION`, or Managed KB agentic retrieval | A hand-built chain of decomposition and expansion models |
| Answers need relationships across entities (multi-hop) | **GraphRAG**: knowledge base on Amazon Neptune Analytics | Sequential vector queries chained in Lambda; a hand-maintained relationship table |
| Weak evidence leaks into answers | Drop results below a `score` cut-off in the application (there is no built-in threshold parameter), then a contextual grounding check on the answer | Prompt tweaks |

Measure each step on a labelled query set (questions mapped to the passages that answer them) with a retrieve-only evaluation, so a change is judged by recall and ranking, not by impression. Identifiers that users search by exactly (part numbers, case IDs) are also worth extracting into metadata for exact filters.

S3 object tags and `x-amz-meta-*` user metadata are not read by a knowledge base. Filterable attributes must be in the sidecar file.

## Chunking chooser

| Strategy | Use when | Watch for |
| --- | --- | --- |
| `FIXED_SIZE` with overlap | Uniform prose; a first baseline | Splits linked content. Overlap keeps continuity across boundaries |
| `HIERARCHICAL` (child about 200–300 tokens for matching, parent about 1,000–1,500 returned) | Long documents where answers need surrounding context, or questions span sections | Returns parents, so fewer and larger results |
| `SEMANTIC` (`breakpointPercentileThreshold`, `bufferSize` 0–1, `maxTokens`) | Entries that mix unrelated topics; boundaries should follow meaning | Model cost at ingestion on large corpora; one resolution only |
| `NONE` | You pre-split: one file is one chunk | You own the splitting |
| Structure-aware parsing (FM parser, Bedrock Data Automation, Managed KB smart parsing) | Tables, figures and their explanatory text must stay together | Parsing cost |
| Custom transformation Lambda | None of the above fits | You own and operate it |

Hierarchical versus semantic is a judgement call on long documents and both are defensible. Choose hierarchical when the complaint is "the surrounding context is missing", semantic when it is "unrelated topics share a chunk".

**Don't.** Small fixed chunks for documents whose meaning spans paragraphs. Chunking at query time inside an agent or Lambda. Whole documents as one prompt.

## Context-window overflow

Signals: long inputs give truncated or incomplete output with no error; later sections are ignored; context-length errors.

**Do.** Treat it as a token-limit problem.

- Retrieve only the relevant chunks instead of sending the document.
- When every part must be considered (full summaries, audits), map-reduce: split, process segments in parallel, then one synthesis call.
- Watch `InputTokenCount`; use the `CountTokens` API to check before the call.

**Don't.** More Lambda memory, a bigger instance or longer timeouts (host resources do not change the model's window). Concatenating chunks up to the limit. Truncating by token count when all the data matters. `additionalModelRequestFields` to "raise the limit" (max tokens governs output). A larger-context model as the only change.

## Vector store chooser

For Customer-managed knowledge bases or your own retrieval tier.

| Primary need | Store |
| --- | --- |
| No strong preference, least to operate | Managed Knowledge Base storage |
| Sustained high QPS, low latency, very large corpora, advanced search features (aggregations, custom ranking, tuning) | Amazon OpenSearch Serverless; managed OpenSearch domains for tuning and very large scale (quantization, GPU index builds) |
| Lowest cost for a large corpus at low or infrequent QPS, including hybrid search and metadata filters | Amazon S3 Vectors. Metadata filters existed from launch; late 2026 added pre-filtering (better recall on selective filters), BM25 hybrid search in `QueryVectors`, and a filterable-metadata limit of 40 KB per vector (was 2 KB) |
| Data already in PostgreSQL, SQL joins, modest vector count | Aurora PostgreSQL with pgvector (Serverless v2) |
| Vectors beside operational items, agent memory | DynamoDB vector indexes (`SearchVectors`, GA August 2026) |
| Relationship traversal | Neptune Analytics |
| In-memory, single-digit-millisecond search or a semantic cache | ElastiCache for Valkey, MemoryDB |

**Don't.**

- pgvector inside the transactional database for hundreds of millions of vectors with a tight p95. Search competes with OLTP load.
- A graph engine with no relationship requirement.
- Hybrid search hand-rolled across two stores and merged in Lambda.
- Filtering on metadata declared non-filterable.
- OpenSearch by reflex when the only reason is hybrid search or metadata filters; S3 Vectors now covers both at lower cost. Hybrid is confirmed on the native `QueryVectors` API; check whether a knowledge base backed by S3 Vectors exposes `HYBRID` before relying on it through the knowledge base.

**When "lowest cost" is the stated constraint** it outranks "managed feature before glue". Try S3 Vectors behind a customer-managed knowledge base first, which keeps the managed ingestion and citation pipeline. Call the native API with your own retrieval code only when the knowledge base does not expose a feature you need.

**Scale caveat.** Around 10^8 items with a sub-500 ms p95 and high QPS, design the search tier explicitly (OpenSearch k-NN, the same embedding model for documents and queries) and load test it. "Use a knowledge base" is the least-effort answer, not a proven-latency one.

**Index algorithm.** A flat index is exact and fine for small sets; HNSW is approximate and is for large sets. MemoryDB vector search scales vertically.

## Freshness and sync

- Fast-changing records: direct ingestion (`IngestKnowledgeBaseDocuments`).
- Slow-changing bulk content: scheduled sync (`StartIngestionJob`). Managed KB has built-in daily, weekly and monthly schedules, so no EventBridge plus Lambda scheduler.
- Retention: S3 Lifecycle expiry plus sync removes aged documents.

## Tenants, roles and PII

| Requirement | Do | Not |
| --- | --- | --- |
| Tenant isolation | A knowledge base per tenant (strongest), or a shared one with a mandatory metadata filter set server-side from the caller's identity | Filters supplied by the client; one shared index with audit logs as the "control" |
| Same documents, PII visible to one role and hidden from another | Choose the guardrail (masking) by role at inference time | Redaction at ingestion (irreversible for every role); a second redacted knowledge base (duplicate storage and drift) |
| PII must never reach the model | Redact before indexing: Comprehend (for a large backlog, an asynchronous `StartPiiEntitiesDetectionJob` in redaction mode), the Glue Detect PII transform or Bedrock Data Automation in the ingestion path. Write redacted copies to a separate bucket and make it the knowledge base's only data source | Relying on a guardrail attached to `RetrieveAndGenerate`. It screens the user's query and the generated answer; the retrieved chunks have already been given to the model |

Under a "never reaches a model" rule, remember that ingestion itself calls models: raw text goes to the embedding model, and to a parser model when foundation-model parsing is on. Redaction has to happen before both. No detector has full recall, so sample-audit the redacted bucket (Amazon Macie), and handle PII typed into the user's question separately (see [guardrails-and-safety.md](guardrails-and-safety.md)).

## Structured and mixed data

- Questions over tables or a warehouse: a knowledge base with a structured data store (natural language to SQL over Amazon Redshift; RDS and Aurora through federated query or zero-ETL). For business-term-aware analytics agents, evaluate AWS Context (GA December 2026). Not embeddings of table rows.
- One assistant over documents and a database: one agent with both knowledge bases or tools. Not two agents plus a Lambda that merges results.
- Customer-owned content you must not copy: the customer keeps the index and grants access. The Amazon Q index "data accessor" pattern did this, but Q Business is closed to new customers; check current guidance.

## Caching in RAG

Prompt caching reuses an identical prompt prefix. It is not a semantic or cross-language cache.

For "users ask the same thing in different words or languages", run a semantic cache yourself: embed the query, look up neighbours in ElastiCache for Valkey or MemoryDB with a similarity threshold, apply a TTL. Accept that keys and invalidation are custom logic: scope entries by corpus version and the caller's entitlements, decide how a hit in another language is served (per-language entries, or one canonical answer translated on a hit), expire them when the documents change, and measure the false-hit rate before loosening the threshold. Exact-match response caches (DynamoDB, CloudFront, DAX) miss paraphrases.

See [inference-capacity-cost.md](inference-capacity-cost.md) for the three kinds of cache.
