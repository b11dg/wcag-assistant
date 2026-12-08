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
