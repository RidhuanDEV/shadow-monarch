# GraphRAG and questions about the whole corpus (Layer 5)

Read 2026-12-12. Use only when the question type needs it.

## When vector or hybrid RAG is not enough

Plain retrieval finds passages that resemble the question. It struggles with **global** questions such as "what are
the main themes across these reports?" or "how do these cases relate?", which need a summary over many documents.
The GraphRAG paper frames this as query-focused summarisation and reports better comprehensiveness and diversity
than a conventional RAG baseline on corpora of about one million tokens (arXiv preprint, abstract only read).

Do **not** add a graph for lookups, FAQ-style questions or single-document answers. Measure first: if hybrid
retrieval already answers the real questions, a graph adds cost and maintenance.

## What GraphRAG builds (Microsoft project docs)

1. Slice the corpus into text units.
2. Use an LLM to extract entities, relationships and key claims.
3. Cluster the graph hierarchically (Leiden) and generate **community summaries** bottom-up.

Query modes in the docs: **Global** (holistic questions over community summaries), **Local** (an entity and its
neighbourhood), **DRIFT** (local search with community context) and **Basic** (ordinary top-k vector search).
Use the CLI's `init` step carefully between minor versions, and tune prompts to your domain before judging results.

## Cost and risk

- Indexing calls an LLM over the whole corpus: estimate token cost on a sample before running, and set a budget
  (`shadow-finops`). Re-indexing after changes repeats it.
- Extraction errors become graph facts. Sample entities and relations, and keep source spans so every claim can be
  traced to text.
- Access control is hard: a community summary can mix documents with different permissions. Build separate graphs per
  permission scope, or do not summarise across scopes.
- Treat generated summaries as derived data with the same retention and deletion rules as their sources.

## Lighter alternatives to try first

Hierarchical summaries built by map-reduce over documents; metadata filters and routing; a `needs_more`
loop (`16`); a table of extracted entities in a normal database.

## Evaluate

Build a question set that includes global questions, answered by people from the corpus. Compare hybrid RAG,
hybrid plus agentic loop, and GraphRAG on quality, latency and cost. Keep the graph only if it wins on the
questions that matter.

## Sources

- Microsoft, [GraphRAG documentation](https://microsoft.github.io/graphrag/) (landing page only);
  Edge et al., [arXiv:2404.16130] `[PREPRINT]`, abstract only.
- Access-control, cost and alternatives advice is engineering practice.
