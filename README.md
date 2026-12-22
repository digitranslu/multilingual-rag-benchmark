# Can multilingual RAG find the same page twice?

Ask when to inspect a pump. The retired English card says **400 hours**. The current German sheet says **250**. Now ask again, using different words. Will search still bring back the current sheet?

This small, multilingual document retrieval benchmark has eight fictional one-page PDFs, 48 questions in English, French, German and Luxembourgish, and an answer key kept outside the corpus. Five answerable facts × four languages give **20 pairs**. A sixth question tests whether an assistant invents a warranty duration.

[Read the research note](study.pdf) · [Zenodo report DOI 10.5281/zenodo.25528113](https://doi.org/10.5281/zenodo.25528113) · [Original experiment and walkthrough](https://digitrans.lu/blog/multilingual-rag-test-luxembourg/) · [Inspect all 60 hybrid pairs](https://digitrans.lu/downloads/multilingual-rag/paired-retrieval.csv)

[Browse the paired questions and rankings on Hugging Face](https://huggingface.co/datasets/digitrans/multilingual-rag-benchmark). For a workplace application, see [BusinessAI’s guide to internal knowledge search](https://businessai.lu/solutions/digirag/ai-internal-knowledge-search/).

## Run in under a minute

Use Python 3.10+ from the repository root. No package installation, network access, model weights, paid API or account is required.

```sh
python score.py
python -m unittest -v
python score.py --save-bm25 my-ranks.jsonl
python score.py --predictions my-ranks.jsonl
```

The first command computes three BM25 indexes from the supplied page text. It checks all 24 original lexical rankings against the archived run, then regrades saved hybrid rankings and tallies editorial answer assessments. The hybrid and answer models are **replayed from evidence**. The code does not invoke those models. The BM25 runs on paraphrases and the two modified indexes are new open controls for this release.

## What changes when the question changes?

Each cell is a count out of 20. Both means the correct current page cleared the cutoff for **each** wording of the same question in the same language.

| System and candidate pool | Original first | Rewrite first | Both first | Both in top 3 |
|---|---:|---:|---:|---:|
| BM25, all pages | 10 | 9 | 9 | 12 |
| BM25, current | 11 | 9 | 9 | 12 |
| BM25, current + headings | 15 | 10 | 10 | 13 |
| Recorded hybrid, all pages | 12 | 9 | 9 | 16 |
| Recorded hybrid, current | 13 | 11 | 11 | 16 |
| Recorded hybrid, current + headings | 18 | 14 | 14 | 18 |

The archived multilingual E5-small control covers original wording only. It returned the correct page first on 15/20 and within the first three on 17/20. We have no paraphrase result for that control.

**Check the answer too.** On original questions, complete answers with a supporting citation changed from 17/20 to 16/20 between the first and last hybrid settings. With headings, the assistant cited the correct gauge page in four languages but omitted the cabinet and drawer every time. A targeted follow-up kept the page order and attached printed column labels to the table cells. All four replies then included both details. This was a follow-up on a known failure. No new documents were tested.

## Try your own retriever

1. Index only the `text` fields of [the corpus](data/corpus.jsonl), or extract the [PDFs](pdf/) yourself. Use one page per candidate. Keep the question set, labels and observations out of the index.
2. Run each [question](data/queries.jsonl) independently. Write one JSON object per line, with a unique `query_id` and the complete ordered list of eligible document IDs. An example of the format follows.
3. Score all 48 queries with the matching configuration. `--config baseline` uses eight documents. `current-only` drops M17-A. `current-and-headings` also prepends four headings to the indexing text, in EN, FR, DE, LB order. Supply the original page text when generating answers.

```json
{"query_id":"Q1-en-original","ranking":["M17-A","M17-B","OUT-7","QH-4","LAG-6","EXP-3","EXP-2","OUT-2"]}
```

The output columns O, P and B refer to original wording, paraphrase and both. @1 and @3 specify the rank cutoff. Q6 has no target page and is excluded from all retrieval denominators. Evaluate abstention separately. Use the same policy for unknown answers in your own system.

## Study design and limits

- The fixture and first runs date from 20 November 2026. The matched-question analysis appeared on 19 December. See [the methods and field dictionary](METHODS.md) for reproduction details.
- This is a diagnostic on five facts and a missing fact. The 20 pairs share underlying facts. A different editor wrote the paraphrases. Headings were designed with knowledge of the original questions. There is no independent test collection or basis for ranking languages.
- The fictional pages are test material. They are unsuitable for equipment operation or workplace decisions. The text layer is supplied, so this is not an OCR evaluation.
- Digital Transformation Luxembourg Sàrl-s develops DigiRAG and ran the comparison. The recorded hybrid experiment exercised a retrieval component locally. It did not benchmark an entire deployed service.

## Reuse and citation

[MIT](LICENSE) covers the new Python code. [CC BY 4.0](LICENSE-DATA.md) covers the benchmark materials, documentation and research note. Cite the organisation, study, version and [repository](https://github.com/digitranslu/multilingual-rag-benchmark). Indicate modifications. See [CITATION.cff](CITATION.cff) for machine-readable citation metadata.
