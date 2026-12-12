# Datasets, embedding models and rerankers (Layer 3)

Read 2026-12-12. Training an embedding or reranker only pays off after retrieval has been measured
(`shadow-search`, `shadow-eval`) and the failure is "the model does not understand my domain's similarity".

## Datasets (`datasets` library)

- Pin the exact data: `load_dataset("repo", revision=<tag or commit>)`. Pass `data_files=` to avoid loading every
  file of a large repository.
- Splits: `split="train[:10%]"` style slices are supported and percentages round to the nearest integer. Create the
  validation and test sets once, and group by entity or document so related items stay together (layer 1).
- Streaming: `streaming=True` gives an `IterableDataset` without random access. Shuffle **before** `take`/`skip`
  (they lock shard order), call `set_epoch` each epoch, and save `state_dict()` to resume (examples in the shuffle
  buffer are lost on resume). For a local dataset `to_iterable_dataset(num_shards=)` is faster than streaming.
- Set `HF_HUB_OFFLINE=1` to use the cache only.
- Write a dataset card (README with YAML metadata: `license`, `language`, `task_categories`, tags) stating source,
  collection method, known gaps and personal data. Check the licence allows your use.

## Embedding models (Sentence Transformers)

- Components: model, dataset, loss, training arguments, evaluator, `SentenceTransformerTrainer`. This page was read
  partly as a summary: confirm class and argument names against the installed version.
- Dataset columns named `label`, `labels`, `score` or `scores` are the target; all other columns are inputs and
  **their order matters**. Use `select_columns` to fix it.
- No loss fits every task: pairs with similarity scores suit `CoSENTLoss`; (query, positive) pairs with in-batch
  negatives suit `MultipleNegativesRankingLoss`, and then use `batch_sampler=BatchSamplers.NO_DUPLICATES`.
- Evaluate with `InformationRetrievalEvaluator` on held-out queries from the **target** corpus, and compare with the
  base model and BM25 before shipping.
- Changing the embedding model means re-embedding and reindexing everything (`shadow-search`: alias swap).

## Rerankers (cross-encoders)

- A `CrossEncoder` scores a (query, passage) pair; `num_labels=1` for relevance scoring. Training uses
  `CrossEncoderTrainer`. The page was read mostly as a summary: verify names.
- `mine_hard_negatives` builds negatives from your corpus; remove false negatives (passages that do answer the
  query) before training, or the model learns to demote correct answers.
- Evaluate with a reranking evaluator on real queries. Report the latency added per query, since a reranker runs on
  every candidate.

## Sources

- [datasets: loading](https://huggingface.co/docs/datasets/loading), [streaming](https://huggingface.co/docs/datasets/stream),
  [dataset cards](https://huggingface.co/docs/hub/datasets-cards),
  [Sentence Transformers training](https://sbert.net/docs/sentence_transformer/training_overview.html),
  [cross-encoder training](https://sbert.net/docs/cross_encoder/training_overview.html)
- Adapted in part from `train-sentence-transformers` and `huggingface-datasets` in
  [huggingface/skills](https://github.com/huggingface/skills) (Apache-2.0). False-negative and latency advice is
  engineering practice.
