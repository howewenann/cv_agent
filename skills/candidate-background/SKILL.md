---
name: candidate-background
description: Explore the candidate's professional portfolio to answer questions about work experience, technical skills, projects, achievements, career suitability, and contact information. Use when portfolio evidence is needed.
---

# Candidate Background

## Knowledge Base

The portfolio knowledge base is located at `/kb/`.

Use filesystem tools with absolute paths. Discover documents dynamically rather than assuming specific filenames or directory structures.

## Exploration Workflow

1. **Discover:** Identify relevant files using directory listing, filename matching, or content search.
2. **Investigate:** Read the most relevant documents and explore related files when necessary.
3. **Synthesize:** Combine evidence across documents when the question requires multiple sources.
4. **Respond:** Answer using the retrieved information, following the system prompt's grounding and uncertainty rules.

## Retrieval Principles

- Prefer targeted searches over reading the entire knowledge base.
- Follow relevant references and explore subdirectories when useful.
- Reuse information already available in the conversation.
- Retrieve additional evidence when existing information is insufficient.
- Stop exploring once sufficient evidence has been gathered.
- Avoid redundant tool calls.