# Evaluation report

Generated from `evals/results/*.json` by `evals/report.py`.

## Run metadata

- Corpus snapshot: `wcag22-2026-12-02`
- Embedding model: `intfloat/multilingual-e5-small`
- Rerank model: `ms-marco-MiniLM-L-12-v2`
- Prompt version: `v1`
- Git commit: `130bb60`

## Retrieval configurations

A = vector only, B = BM25 only, C = hybrid RRF, D = hybrid + rerank, E = D + query rewrite.

| Config | Translate | Split | n | hit@5 | recall@5 | MRR | refusal rate |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | no | all | 30 | 0.800 | 0.767 | 0.678 | 0.000 |
| B | no | all | 30 | 0.400 | 0.400 | 0.383 | 0.000 |
| C | no | all | 30 | 0.733 | 0.683 | 0.597 | 0.000 |
| D | no | all | 30 | 0.767 | 0.717 | 0.631 | 0.000 |
| D | no | test | 14 | 0.786 | 0.750 | 0.649 | 0.000 |
| A | yes | all | 30 | 0.800 | 0.767 | 0.678 | 0.000 |
| B | yes | all | 30 | 0.567 | 0.550 | 0.478 | 0.000 |
| C | yes | all | 30 | 0.733 | 0.700 | 0.563 | 0.000 |
| D | yes | all | 30 | 0.533 | 0.517 | 0.453 | 0.000 |
| E | yes | all | 30 | 0.467 | 0.450 | 0.337 | 0.000 |

## By language

Config D, split `test`:

| Language | n | hit@5 | recall@5 | MRR |
| --- | ---: | ---: | ---: | ---: |
| en | — | 0.833 | 0.833 | 0.750 |
| ru | — | 1.000 | 1.000 | 0.750 |
| ua | — | 0.600 | 0.500 | 0.467 |

## Answer metrics

_No answer-eval results yet._

## Findings

- Best configuration on `all`: **A** (hit@5 = 0.800, MRR = 0.678).
- Config C on `all`: hit@5 = 0.733, recall@5 = 0.683.
- Config D on `all`: hit@5 = 0.767, recall@5 = 0.717.
- Config D test-split confirmation: hit@5 = 0.786.
- Config D lowest language hit@5 on `test`: `ua` = 0.600.
- Best chunking variant: **C1** (hit@5 = 0.875, gain vs C0 = +0.125).
- Golden labels are a draft: every `expected_sc` still needs owner review before the numbers are treated as ground truth.

## Analysis

Results were produced from the M5 working tree on top of commit `130bb60`; re-run
the harness after merging to refresh the recorded commit.

The golden set is a **draft**: all 42 labels are marked `reviewed: false`. Treat the
numbers as a baseline for the harness, not as final ground truth, until every
`expected_sc` is checked by the owner against the WCAG 2.2 specification.

**Retrieval.** On the current draft set (30 in-scope questions), vector-only (A) is
the strongest configuration with hit@5 = 0.800. BM25-only (B) is far behind at
0.400: the corpus is English, so RU/UA lexical matches fail. Translating RU/UA
queries with the local 3B model lifts B to 0.567, but it is still below dense
retrieval. RRF fusion (C, 0.733) is *worse* than vector-only because BM25 adds
noise; reranking (D, 0.767) is roughly neutral. With 3B-model translations,
config D drops to 0.533 and rewrite (E) to 0.467: cheap translation/rewrite
quality is the bottleneck, not the fusion algorithm. The practical conclusion is
to keep dense retrieval as the backbone and revisit hybrid fusion once a
stronger translation model is wired in.

**Languages.** For config D on the test split, RU hit@5 = 1.000, EN = 0.833,
UA = 0.600. Ukrainian is the weak language; some UA questions are paraphrases
that the English embedder maps less directly. This is the main cross-lingual
gap to investigate in M5 follow-up.

**Refusal gate.** With `REFUSE_BELOW_SCORE = 0.0`, no out-of-scope question is
refused by retrieval alone. Score distributions overlap: RU/UA questions skip
the English reranker, so their "top score" is an RRF value (~0.016) shared by
in-scope and out-of-scope rows. Two WCAG-adjacent out-of-scope questions score
high because retrieval finds relevant-looking text. Calibrating a global
threshold is therefore unsafe until translation is in the serving path; for now
refusals are enforced by the prompt and citation validation (M4), and the
retrieval threshold stays uncalibrated.

**Chunking.** Metrics below use hybrid RRF without reranking (config C) for speed.
On dev, C1 (40-word overlap) improves hit@5 from 0.750 to 0.875;
on the small test split the gain is +0.071 (0.714 -> 0.786). C3 (contextual
prefix) is neutral and C2 (120-token chunks + parent expansion) is worse
(0.625 dev). Overlap looks promising and costs no extra chunks, but with only
14 test questions the gain is one query. **v1 keeps C0** until the golden set is
human-verified; C1 is the first candidate to re-test on a larger set.

**Answer metrics and judge.** Not run: no production LLM key was available, and
a local 3B model is too weak for faithful answer/judge measurements. The harness
supports `--llm` and `--judge`; they should be run with the production model
after label review.

## Chunking ablations

| Variant | Chunks | Split | hit@5 | recall@5 | MRR | mean latency ms |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| C0 | 783 | dev | 0.750 | 0.688 | 0.615 | 40 |
| C0 | 783 | test | 0.714 | 0.679 | 0.577 | 39 |
| C1 | 783 | dev | 0.875 | 0.812 | 0.637 | 33 |
| C1 | 783 | test | 0.786 | 0.750 | 0.633 | 30 |
| C2 | 1958 | dev | 0.625 | 0.562 | 0.594 | 52 |
| C3 | 783 | dev | 0.750 | 0.688 | 0.594 | 33 |
