# Data preparation, multimodal content and customization

Facts dated 2026-12-15.

## Contents

- Preparing data for RAG and FMs
- Documents
- Audio and speech
- Video and images
- Customization ladder
- Scoping a proof of concept
- Developer assistants

## Preparing data for RAG and FMs

| Need | Do | Not |
| --- | --- | --- |
| Validate completeness, detect anomalies, score quality, with rule recommendations | AWS Glue Data Quality: recommended rules, DQDL rules such as `IsComplete`, quality scores, ML anomaly detection, CloudWatch metrics | Hand-written validation in Lambda; Athena SQL checks; SageMaker Model Monitor (endpoints, not source data) |
| Remove PII before data reaches a model | Glue Detect PII transform, Comprehend PII redaction, or Bedrock Data Automation in the pipeline. Glue Data Quality does not redact | Comprehend PII alone when quality scoring is also required |
| Central catalog with automatic discovery | Glue Data Catalog with crawlers | A mapping file; DynamoDB as a catalog |
| Bounded bulk embedding job | Step Functions orchestrating managed APIs into a serverless vector store | EMR Spark UDFs; SageMaker Processing with a self-hosted embedding model |
| Synthetic data, auto-labeling, dataset quality for fine-tuning | SageMaker AI data preparation (November 2026) | — |
| Citation metadata on generated artifacts | Source IDs carried as metadata (S3 object tags on the output, or fields in the record) and invocation logging | Comprehend to "find sources" afterwards |

Glue crawlers and Data Quality are built for tabular and semi-structured data. For raw documents, a knowledge base with the right parser and chunking usually fits better than a Glue ETL job that chunks text.

## Documents

- **Scans and forms to structured data:** Amazon Textract, with Amazon A2I human review for low-confidence fields, in the same Region when residency applies.
- **Mixed documents with tables and figures for RAG:** knowledge base parsing with a foundation model parser, Bedrock Data Automation, or Managed KB smart parsing, so metrics stay with their explanatory text.
- **Sanitize before inference:** redact PII between extraction and the model call; guardrail on the output.
- Claude models accept long PDFs directly (hundreds of pages with the 1M-token context), which suits one-off analysis. For repeated questions over a corpus, index it.

Not Kendra or OpenSearch for field extraction from scans. Not Rekognition labels as document understanding.

## Audio and speech

| Need | Do |
| --- | --- |
| Live call assistance: transcript and suggestions mid-utterance | Transcribe streaming with partial results → streaming model call → WebSocket or equivalent push |
| Speech-to-speech voice agent | Amazon Nova Sonic |
| Recorded audio, processed on arrival | S3 → EventBridge → Step Functions: Transcribe job, then a model call for summary and sentiment as JSON |
| Who said what | Transcribe speaker diarization |
| Search across audio and video without a transcribe-then-embed pipeline | Managed Knowledge Base with multimodal embeddings |

Not batch transcription on a live path. Not a sentiment step inserted before the model call when the latency budget is sub-second.

## Video and images

- **Meetings and recordings (speakers, slides, comments linked):** Bedrock Data Automation produces transcripts, scene summaries and on-screen text; or Transcribe diarization plus a multimodal model over transcript segments and frames. Index the output in OpenSearch for full-text search.
- **Whole-video understanding in one pass:** video-understanding models on Bedrock (for example TwelveLabs Pegasus).
- **Image moderation:** Amazon Rekognition content moderation or multimodal guardrail content filters.
- **Sensor, audio and video for natural-language Q&A:** convert each modality to curated text summaries, index in a knowledge base, restrict speculation with guardrails.

Not overlapping services stacked for the same job (Data Automation plus Transcribe plus Rekognition plus a custom correlator). Not DynamoDB when full-text search is required. Not a real-time collaboration feature built on SNS: use AppSync subscriptions. Version documents with S3 versioning, not Prompt Management.

## Customization ladder

Climb only as far as the requirement forces.

1. **Prompt engineering.** Including an explicit output indicator for required content and format. Advanced Prompt Optimization can rewrite and shorten prompts and tool descriptions against your evaluation set.
2. **RAG.** When the model lacks your facts or they change. Keeps citations and access control.
3. **Tools.** When values must be exact or actions must be taken.
4. **Fine-tuning or distillation.** When you need a behaviour, style or narrow task at lower cost or latency, and have data. Serverless model customization and open-weight models (for example Amazon Ergo) reduce the infrastructure burden. SageMaker AI optimizer (November 2026) helps decide between prompt work and tuning.
5. **Self-hosting.** When you need a model Bedrock does not offer, a proprietary architecture, or on-premises deployment.

**Don't.**

- Fine-tune to add knowledge that changes, or where answers must cite sources.
- Fine-tune on regulated records when retrieval over a controlled store meets the need.
- Change the embedding model or raise dimensions as the first response to poor retrieval.
- Train a custom classifier where a prebuilt detector exists (PII, toxicity, moderation).

## Scoping a proof of concept

A few weeks, privacy constraints, and a need for numbers:

- A small anonymized dataset.
- Managed RAG over a secured knowledge base.
- A judge-model evaluation across a few candidate models, measuring accuracy and processing time.

Not the "most powerful" model with real records and qualitative feedback. Not a multi-agent build. Not a fine-tune before a baseline exists.

## Developer assistants

Status changed in 2026. The Q Developer IDE plugins reach end of support on 2027-04-30 with Kiro as the replacement; the console assistant is now "AWS assistant".

For existing Q Developer Pro deployments:

- Suggestions aligned to internal libraries and style without touching projects: a customization built from approved repositories. Not rules folders in each project.
- Adoption in aggregate: the administrator dashboard.
- Per-user metrics such as accepted lines: user activity reports delivered to S3, analysed in a BI tool. The dashboard is aggregate only.
