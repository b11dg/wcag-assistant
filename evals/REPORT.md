# Evaluation report / Отчёт об оценке

Generated from `evals/results/*.json` by `evals/report.py`. / Сгенерировано из `evals/results/*.json` скриптом `evals/report.py`.

## Run metadata / Метаданные запуска

- Corpus snapshot / Снимок корпуса: `wcag22-2026-12-02`
- Embedding model / Модель эмбеддингов: `intfloat/multilingual-e5-small`
- Rerank model / Модель реранкинга: `ms-marco-MiniLM-L-12-v2`
- Prompt version / Версия промпта: `v1`
- Git commit / Git-коммит: `130bb60`

## Retrieval configurations / Конфигурации поиска

A = vector only / только векторы; B = BM25 only / только BM25; C = hybrid RRF / гибрид RRF; D = hybrid + rerank / гибрид + реранк; E = D + query rewrite / D + переписывание запроса.

| Config / Конфиг | Translate / Перевод | Split / Сплит | n | hit@5 | recall@5 | MRR | refusal rate / доля отказов |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | no / нет | all | 30 | 0.800 | 0.767 | 0.678 | 0.000 |
| B | no / нет | all | 30 | 0.400 | 0.400 | 0.383 | 0.000 |
| C | no / нет | all | 30 | 0.733 | 0.683 | 0.597 | 0.000 |
| D | no / нет | all | 30 | 0.767 | 0.717 | 0.631 | 0.000 |
| D | no / нет | test | 14 | 0.786 | 0.750 | 0.649 | 0.000 |
| A | yes / да | all | 30 | 0.800 | 0.767 | 0.678 | 0.000 |
| B | yes / да | all | 30 | 0.567 | 0.550 | 0.478 | 0.000 |
| C | yes / да | all | 30 | 0.733 | 0.700 | 0.563 | 0.000 |
| D | yes / да | all | 30 | 0.533 | 0.517 | 0.453 | 0.000 |
| E | yes / да | all | 30 | 0.467 | 0.450 | 0.337 | 0.000 |

## By language / По языкам

Config / Конфиг D, split / сплит `test`:

| Language / Язык | n | hit@5 | recall@5 | MRR |
| --- | ---: | ---: | ---: | ---: |
| en | — | 0.833 | 0.833 | 0.750 |
| ru | — | 1.000 | 1.000 | 0.750 |
| ua | — | 0.600 | 0.500 | 0.467 |

## Answer metrics / Метрики ответов

_No answer-eval results yet. / Пока нет результатов оценки ответов._

## Findings / Выводы

- Best configuration on `all`: **A** (hit@5 = 0.800, MRR = 0.678).
- Лучшая конфигурация на `all`: **A** (hit@5 = 0.800, MRR = 0.678).
- Config C on `all`: hit@5 = 0.733, recall@5 = 0.683.
- Конфиг C на `all`: hit@5 = 0.733, recall@5 = 0.683.
- Config D on `all`: hit@5 = 0.767, recall@5 = 0.717.
- Конфиг D на `all`: hit@5 = 0.767, recall@5 = 0.717.
- Config D test-split confirmation: hit@5 = 0.786.
- Подтверждение на test для конфига D: hit@5 = 0.786.
- Config D lowest language hit@5 on `test`: `ua` = 0.600.
- Самый низкий hit@5 по языкам у конфига D на `test`: `ua` = 0.600.
- Best chunking variant: **C1** (hit@5 = 0.875, gain vs C0 = +0.125).
- Лучший вариант чанкинга: **C1** (hit@5 = 0.875, прирост к C0 = +0.125).
- Golden labels are a draft: every `expected_sc` still needs owner review before the numbers are treated as ground truth.
- Golden-метки — черновик: каждый `expected_sc` нужно проверить вручную, прежде чем считать цифры эталонными.

## Analysis / Анализ

Результаты получены из рабочего дерева M5 поверх коммита `130bb60`; после
мержа перезапусти харнесс, чтобы обновить записанный коммит.

### По-русски

Golden-набор — **черновик**: все 42 метки помечены `reviewed: false`. Цифры ниже
— база для харнесса, а не эталон, пока владелец не сверит каждый `expected_sc`
со спецификацией WCAG 2.2.

**Поиск.** На текущем черновом наборе (30 вопросов в теме) лучше всех работает
vector-only (A), hit@5 = 0.800. BM25-only (B) сильно отстаёт: 0.400 — корпус
английский, поэтому лексические совпадения для RU/UA не находятся. Перевод
RU/UA-запросов локальной 3B-моделью поднимает B до 0.567, но это всё ещё ниже
плотного поиска. Слияние RRF (C, 0.733) *хуже* vector-only, потому что BM25
добавляет шум; реранкинг (D, 0.767) примерно нейтрален. С переводами от 3B
конфиг D падает до 0.533, а rewrite (E) — до 0.467: узкое место — качество
дешёвого перевода/переписывания, а не сам алгоритм слияния. Практический вывод:
оставить плотный поиск основой и вернуться к гибриду после подключения более
сильной модели перевода.

**Языки.** Для конфига D на test: RU hit@5 = 1.000, EN = 0.833, UA = 0.600.
Украинский — слабейший язык: часть UA-вопросов являются перефразами, которые
английский эмбеддер отображает менее точно. Это главный кросс-языковой разрыв
для дальнейшего разбора.

**Порог отказа.** При `REFUSE_BELOW_SCORE = 0.0` ни один вопрос вне темы не
отклоняется только поиском. Распределения скоров пересекаются: для RU/UA
английский реранкер пропускается, поэтому «top score» — это RRF (~0.016),
одинаковый для вопросов в теме и вне её. Два вопроса вне темы, близких к WCAG,
получают высокий скор, потому что поиск находит похожий текст. Калибровать
общий порог небезопасно, пока перевод не встроен в serving; сейчас отказы
обеспечивают промпт и валидация цитат (M4), а порог поиска остаётся
некалиброванным.

**Чанкинг.** Метрики ниже используют гибрид RRF без реранкинга (конфиг C) для
скорости. На dev C1 (overlap 40 слов) улучшает hit@5 с 0.750 до 0.875; на
маленьком test прирост +0.071 (0.714 -> 0.786). C3 (контекстный префикс) —
нейтрален, C2 (чанки по 120 токенов + разворачивание в родителя) — хуже (0.625
dev). Overlap выглядит перспективно и не увеличивает число чанков, но на 14
test-вопросах прирост — это один запрос. **В v1 остаётся C0** до ручной проверки
golden; C1 — первый кандидат на перепроверку на большем наборе.

**Метрики ответов и судья.** Не запускались: production-ключа LLM не было, а
локальная 3B-модель слишком слаба для достоверных измерений answer/judge.
Харнесс поддерживает `--llm` и `--judge`; их нужно запустить production-моделью
после проверки меток.

### In English

Results were produced from the M5 working tree on top of commit `130bb60`; re-run
the harness after merging to refresh the recorded commit.

The golden set is a **draft**: all 42 labels are marked `reviewed: false`. Treat
the numbers as a baseline for the harness, not as final ground truth, until every
`expected_sc` is checked by the owner against the WCAG 2.2 specification.

**Retrieval.** On the current draft set (30 in-scope questions), vector-only (A)
is the strongest configuration with hit@5 = 0.800. BM25-only (B) is far behind at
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
gap to investigate.

**Refusal gate.** With `REFUSE_BELOW_SCORE = 0.0`, no out-of-scope question is
refused by retrieval alone. Score distributions overlap: RU/UA questions skip
the English reranker, so their "top score" is an RRF value (~0.016) shared by
in-scope and out-of-scope rows. Two WCAG-adjacent out-of-scope questions score
high because retrieval finds relevant-looking text. Calibrating a global
threshold is therefore unsafe until translation is in the serving path; for now
refusals are enforced by the prompt and citation validation (M4), and the
retrieval threshold stays uncalibrated.

**Chunking.** Metrics below use hybrid RRF without reranking (config C) for
speed. On dev, C1 (40-word overlap) improves hit@5 from 0.750 to 0.875; on the
small test split the gain is +0.071 (0.714 -> 0.786). C3 (contextual prefix) is
neutral and C2 (120-token chunks + parent expansion) is worse (0.625 dev).
Overlap looks promising and costs no extra chunks, but with only 14 test
questions the gain is one query. **v1 keeps C0** until the golden set is
human-verified; C1 is the first candidate to re-test on a larger set.

**Answer metrics and judge.** Not run: no production LLM key was available, and
a local 3B model is too weak for faithful answer/judge measurements. The harness
supports `--llm` and `--judge`; they should be run with the production model
after label review.

## Chunking ablations / Абляции чанкинга

| Variant / Вариант | Chunks / Чанки | Split / Сплит | hit@5 | recall@5 | MRR | mean latency ms / ср. задержка, мс |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| C0 | 783 | dev | 0.750 | 0.688 | 0.615 | 40 |
| C0 | 783 | test | 0.714 | 0.679 | 0.577 | 39 |
| C1 | 783 | dev | 0.875 | 0.812 | 0.637 | 33 |
| C1 | 783 | test | 0.786 | 0.750 | 0.633 | 30 |
| C2 | 1958 | dev | 0.625 | 0.562 | 0.594 | 52 |
| C3 | 783 | dev | 0.750 | 0.688 | 0.594 | 33 |
