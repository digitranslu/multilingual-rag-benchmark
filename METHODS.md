# Protocol and field dictionary

## Data

| File | Rows | Meaning |
|---|---:|---|
| data/corpus.jsonl | 8 | doc_id, main language, revision status, exact extracted text, separate table-labelled text, four optional catalogue headings |
| data/queries.jsonl | 48 | query_id, pair_id, case_id, language, wording and question |
| data/labels.jsonl | 48 | query_id, answerable, gold_doc_id (null on Q6), English reference_answer |
| observations/rankings.jsonl | 192 | query_id, system, configuration, ranked IDs and corresponding scores in descending rank order |
| observations/answers.jsonl | 52 | query_id, condition, ordered context_ids, model answer and two editorial grading flags |

All files are UTF-8 JSON Lines. Each PDF is one page. A question ID such as Q3-lb-original identifies a fact, language and wording. The pair ID omits the wording. The English reference describes the required fact, not a string-match rule. The use of language codes follows the query, not the source.

## Retrieval

The lexical scorer casefolds Unicode text, extracts word tokens excluding underscores, scores distinct query terms with BM25 (k1 1.2, b 0.75) and resolves ties by ascending document ID. IDF is log(1 + (N − df + 0.5)/(df + 0.5)). Each variant recomputes document frequencies within its actual pool. The original 24 rankings are checked in full.

The 144 historical hybrid lists cover 48 queries in three configurations. The other 48 lists come from BM25 and E5 on the original 24 queries. The hybrid component used 30% lexical and 70% vector similarity, one full page per chunk and normalized [multilingual E5-small](https://huggingface.co/intfloat/multilingual-e5-small) embeddings. Its lexical component differs from the open BM25 control. The historical hybrid run filtered candidate IDs to remove the retired document. Headings were prepended only for indexing, including on distractor pages. The original and replacement cards have matching headings. The questions concern current procedures only.

The recorded E5 control used mean pooling and cosine similarity with query and passage prefixes, the [quantized ONNX snapshot](https://huggingface.co/Xenova/multilingual-e5-small/tree/761b726dd34fb83930e26aab4e9ac3899aa1fa78), tokenizers 0.22.2, ONNX Runtime 1.23.2 and NumPy 1.26.4. No model weights or proprietary component code are bundled. The public reproduction boundary is complete lexical retrieval, rescoring of the archived orders and aggregation of existing editorial grades.

## Answers and table handling

The local model was Qwen3.5-4B Q8_0 in LM Studio. Each original query was a fresh request with the first three pages, temperature zero, reasoning off and up to 160 generated tokens. No web access, supplied answers or preceding turns. Two earlier endpoint trials are outside the scored runs.

System instruction used for the recorded answers:

> You answer workshop questions from the supplied fictional workshop pages. Write one short sentence in the requested language, followed by supporting page IDs in brackets. Prefer the current applicable instruction to a retired one. When a requested fact is absent, explicitly say the supplied pages do not specify it. Never infer a missing number or duration. No introduction or extra commentary.

The input begins with “Pages:” and each page begins with [ID, p. 1] on its own line. Separate pages by a blank line. Append a blank line, then “Language: English” (or French, German, Luxembourgish) and “Question: ” followed by the question on the next line of the prompt.

Grade factual completeness separately from citing the correct page. Accept accurate paraphrases. Q3 requires cabinet B2 and drawer 4. Q6 requires a clear statement that the warranty duration is absent. Q6 has no gold citation. Fluency is outside the grade. The two full answer runs each have 24 responses. The targeted table diagnostic has just the four original Q3 queries. In those four calls every supplied page used its labelled_text field with the printed column heading beside each cell. The authors knew the original table grids. This exercise does not assess automatic table extraction.

An instructive regression is Q4 in French, paraphrased. Its gold page fell from third to fourth with the final configuration. Inspect both wins and losses before changing your own index.
