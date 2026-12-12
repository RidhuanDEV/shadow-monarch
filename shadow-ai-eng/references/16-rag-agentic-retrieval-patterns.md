# Agentic RAG patterns (Layer 5)

Read 2026-12-12. Builds on the hybrid RAG runtime (`04`); retrieval ranking belongs to `shadow-search` and grading
to `shadow-eval`.

## Start simple, then earn each loop

1. **Single-shot hybrid retrieval** (BM25 plus vectors, fused, reranked) with citations. Measure Recall@K and
   faithfulness on a fixed question set.
2. If the knowledge base is small (the Anthropic note gives under 200,000 tokens), putting it all in the prompt with
   prompt caching can beat building retrieval.
3. Add agentic steps **only for the failure classes the measurement shows**: vague questions, multi-part questions,
   or answers that need a second look. Each loop costs latency and money and can compound errors.

## Workflow patterns (Anthropic: workflows vs agents)

| Pattern | Use in RAG |
|---|---|
| Routing | choose a source or index per question (policy docs, tickets, tables) |
| Prompt chaining with a gate | rewrite the question, then retrieve, then check, with a programmatic check between steps |
| Parallelisation | split a multi-part question and retrieve for each part at once |
| Orchestrator-workers | the model decides subqueries at run time; use for research-style questions |
| Evaluator-optimiser | a grader judges the draft or the retrieved set and triggers a retry |

Prefer a fixed workflow when the steps are known; use a free-running agent only when they are not.

## A bounded retrieve-grade-rewrite loop

The LangGraph tutorial shape: decide whether to retrieve, retrieve, **grade** the documents with a structured
binary output, then either answer or **rewrite the question** and try again. Build it with hard limits:

- Maximum iterations (2 or 3 retrieval rounds) and a token and wall-clock budget per question.
- A sufficiency check that returns `answerable`, `needs_more` or `not_in_corpus`; the last must produce an honest
  "I could not find this in the sources", not a guess.
- Stop when a round adds no new relevant passage (deduplicate by document and chunk id).
- Log every step: query, filters, retrieved ids, grade, decision.

Corrective RAG (a retrieval evaluator that triggers other actions such as search or decompose-and-filter) and
Self-RAG (a model trained to retrieve and critique) are research ideas: both papers are `[PREPRINT]` and only
abstracts were read. Borrow the idea of grading retrieval; do not assume the published gains transfer to your data.

## Security at every hop

- Apply the user's **tenant and access filters inside every retrieval call**, from the session, never from model
  text. A rewritten or decomposed query must not widen access.
- Retrieved text is data: wrap it, and keep it from becoming tool arguments. Give tools narrow typed inputs and ask
  for human confirmation before any write (`02`).
- Cap the number of tool calls and the size of what each returns.

## Evaluate agentic against single-shot

Run both on the same questions. Report quality (retrieval at each round, faithfulness, citation accuracy), mean and
p95 latency, tokens and cost, and the share of questions where extra rounds helped. If the agent does not win by a
margin worth its cost, remove the loop. Trace grading is in `shadow-eval` (agent trace evaluation).

## Sources

- Anthropic, [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) (2024;
  the page notes tooling has since changed), [LangGraph agentic RAG](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- Self-RAG [arXiv:2310.11511] and Corrective RAG [arXiv:2401.15884]: `[PREPRINT]`, abstracts only.
- Limits and the evaluation protocol are engineering practice.
