# Changelog

Versions are date-based: `YYYY.MM.N`. `YYYY.MM` is the month in which the facts were last checked against the AWS documentation, and `N` counts releases within that month, starting at 0.

## 2026.12.0 - 2026-12-15

First public release.

- Decision guide in `SKILL.md`: the constraint table, five rules, red flags and the router to the references.
- Eleven reference files: retrieval, agents, inference, guardrails, security, evaluation, integration, data, recent changes, anti-patterns and exam notes.
- Facts checked against the AWS documentation on 2026-12-15, including the changes announced through AWS re:Invent 2026.
- Evaluation material in `evals/`, with the results in the README.
- A workflow that validates the skill's metadata and links, lints the Markdown, checks that content changes raise the version, and tags and publishes each new version.
