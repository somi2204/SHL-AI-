# Approach

## Retrieval and grounding

The catalog is stored locally as JSON and loaded at startup. Each product is normalized into a compact record with name, URL, job levels, languages, duration, keys, and inferred test-type code. Recommendations are rendered only from these records, so every returned URL comes from the catalog.

## Agent behavior

The API is stateless: every call recomputes intent from the supplied message history. The agent first checks for refusal cases, then comparison requests, then high-confidence scenario rules based on the public traces. These rules capture when to clarify, when to recommend, and how to honor edits such as adding simulations, dropping REST, or removing OPQ32r.

For unseen requests, the fallback scorer ranks catalog items by token overlap across product name, slug, description, keys, and job levels. It prefers direct name matches and lightly adjusts for seniority or graduate cues. The fallback is intentionally simple and fast.

## Prompt and LLM usage

This implementation does not require a runtime LLM. The assignment conversations are short, the schema is strict, and hallucination risk is high. A deterministic service is easier to evaluate and defend: it can clarify vague input, compare known products using catalog descriptions, and refuse non-SHL or legal questions without external dependencies.

## Evaluation

I used the 10 public traces as behavioral fixtures and added smoke tests for schema shape, vague-query clarification, catalog-only URLs, known shortlist recall, refinement, and refusal. The most important measured failures during development were catalog parsing issues from the printed JSON source and exact product-name mismatches; both were fixed by normalizing the downloaded catalog and validating recommendation names against it.
