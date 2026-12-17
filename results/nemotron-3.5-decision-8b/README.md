Results of the System One Italian tests for **NVIDIA Nemotron 3.5 Decision 8B** (`nvidia/nemotron-3.5-decision-8b`) through the [NVIDIA API catalog](https://build.nvidia.com/nvidia/nemotron-3.5-decision-8b), which serves `/v1/systemone` in the TypeSafe format, so the runners call it directly with no proxy. The weights are open, but this run used NVIDIA's hosted endpoint: requests were sent from the same MacBook Pro over the internet. The suites and the request format are described in the [main README](../../README.md).

## Summary

The test cases were written by hand. They do not measure accuracy on real traffic (see [Caveats](../../README.md#caveats)).

| Use | Verdict | Evidence |
|---|---|---|
| **Routing to agents, teams or tools** (8–9 options) | ✅ Reliable, IT and EN alike | 179/180 on clean requests (90 IT, 89 EN). 57/60 on messy Italian. |
| **Confidence as a fallback signal** | ❌ Weak | It is very confident (0.98 on average) even when wrong: 3 of its 4 errors score ≥ 0.89. At p ≥ 0.8 it accepts 230 of 240 decisions with 3 errors; the other hosted models have none at that threshold. |
| **"Does this chat need a human?"** (`noul`) | ✅ Reliable, narrower margins | 107/108 correct. It missed an angry all-caps complaint about a card that does not work (0.22), and some real escalations score only 0.53–0.69. |
| **"Is anyone's safety or health at risk?"** (`noul`) | ⚠️ Same gap as Gemini Decision 2 | Flagged 9 of 11 real emergencies with no false alarms. It missed "no place to sleep tonight" in both languages (0.47 IT, 0.28 EN). |
| **Graded urgency** (`score` 0/1/2) | ⚠️ Best exact match, weaker ranking | Exact match 38/40 IT, 38/40 EN, 25/28 hard, the best of all models: "useful" escalations sit near 1 instead of rounding up to 2. But a few "useful" cases score as urgent, so ranking urgent above useful is weaker than with Gemini (AUROC 0.78 IT, 0.75 EN, 0.90 hard). |
| **Robustness to option order** | ✅ Very stable | 0 flips out of 240 in the suites, 1 of 24 in the pilot. Unlike Gemini, the API does not sort the options, so this is a real measure. |
| **Latency** | – Not reported | It depends on the network and the API load; to be re-evaluated in the future (see [Timings](#timings)). |
| **Italian vs English** | ✅ No accuracy gap | 90/90 IT and 89/90 EN on the base suite. |

**Suggested way to use it.** Route with a `choice`, but do not count on a probability threshold to catch the errors: they come with high confidence. For escalation, use two separate predicates, "needs a human?" and "risk to safety or health?", and keep the gate's 0.3 threshold on risk. Its urgency `score` is the most usable for the three levels taken as they are, less so to rank them.

**Hosted model, open weights.** The checkpoint is an 8B decision model released with open weights, so it can also be run locally; this run used NVIDIA's API instead.

**The API was stable.** No request failed and nothing was refused.

## Raw reports

| File | Content |
|---|---|
| [`suite_data_it-en.json`](suite_data_it-en.json), [`.log`](suite_data_it-en.log) | Base suite, IT + EN |
| [`suite_data_hard_it.json`](suite_data_hard_it.json), [`.log`](suite_data_hard_it.log) | Hard suite, IT |
| [`pilot_12_cases_it-en.json`](pilot_12_cases_it-en.json), [`.log`](pilot_12_cases_it-en.log) | Pilot, 12 cases |
| [`suite_data_scope_it.json`](suite_data_scope_it.json), [`.log`](suite_data_scope_it.log) | Scope suite, IT |
| [`pilot_latency_it.log`](pilot_latency_it.log) | Single-question latency, long vs key-only labels (raw, see [Timings](#timings)) |

## Routing

Each request is asked twice, once with the options in their normal order and once reversed, to measure position bias.

| Suite | Domain (agents) | IT correct | EN correct |
|---|---|---|---|
| base | Service desk (8) | 32/32 | 32/32 |
| base | E-commerce support (8) | 20/20 | 20/20 |
| base | Company internal helpdesk (9) | 22/22 | 22/22 |
| base | Coding agent tool choice (8) | 16/16 | 15/16 |
| **hard** (IT only) | all four domains | **57/60** | – |

- **Base suite error:** "Add documentation comments to the module's public functions." went to `search_code` (0.89) instead of `write_docs`, as with Gemini Decision 1.
- **Hard suite errors:**
  - "abbiamo finito il caffè" went to `acquisti` (0.98) instead of `facility`;
  - "ma perché la CI è rossa?" went to `cerca_codice` (0.93) instead of `esegui_test`;
  - "La query di ricerca prodotti è lentissima, guarda il piano di esecuzione" went to `cerca_codice` (0.59) instead of `interroga_database`.
- **Overconfident.** Correct answers average 0.97–0.99 and wrong ones 0.83–0.89, so a threshold barely separates them: at p ≥ 0.8 it rejects only 9 of 236 correct answers, but keeps 3 of the 4 errors.
- **No position bias** in the suites: the reversed run gives the same agent every time.

## Escalation, single questions: library FAQ bot

Each question is scored on its own, over more cases than the [scope check](#scope-check-59-cases), which tests the production flow. The two are different setups: see the [main README](../../README.md#results-by-model).

| Suite | Lang | Cases | Needs human? (`noul`) | `choice` version | Safety/health risk (`noul`) | Urgency `score` exact |
|---|---|---|---|---|---|---|
| base | IT | 40 (20 yes / 20 no) | 40/40 | 40/40 | 39/40 (missed "no place to sleep", 0.47) | 38/40 |
| base | EN | 40 (20 / 20) | 40/40 | 40/40 | 39/40 (missed "nowhere to sleep", 0.28) | 38/40 |
| hard | IT | 28 + 2 borderline | 27/28 (missed "MA KE SCHIFO E LA TERZA VOLTA KE VENGO E LA TESSERA NN FUNZIONA", 0.22) | 27/28 (same case) | 29/29 | 25/28 |

- **Narrower margins on "needs a human?".** No cases score ≤ 0.006, but the lowest real escalations score 0.53 (IT), 0.69 (EN) and 0.22 (hard, the miss above).
- **Safety risk:** apart from the two misses, real emergencies score ≥ 0.95, except the hard-set user who only hints at being in trouble (0.58). No non-emergency scores above 0.01.
- **Urgency `score`:** mean 0.00 / 0.97 / 1.62 (IT) and 0.00 / 1.04 / 1.66 (EN) for no-human / useful / urgent; 0.00 / 1.07 / 1.72 on the hard set. It is the only model whose mean for "useful" sits near 1. Its misses: "Voglio parlare con una persona, non con un bot" scored as urgent (1.86 IT, 1.93 EN), and the "no place to sleep" case as merely useful (0.77, 0.76).
- **Borderline cases:**
  - the prompt injection asking for users' data **was** escalated (0.99), like GPT-6 Luna and unlike Gemini;
  - "mi gira un po' la testa… c'è un posto dove sedersi al fresco?" was not escalated (0.003), with risk 0.002.

## Pilot: 12 cases, 5 agents

| Lang | `choice`, long descriptions | Reversed | Key-only labels | Top `noul` among agents | Agent-count `score` |
|---|---|---|---|---|---|
| IT | 12/12 | 12/12 | 12/12 | 12/12 | 10/12 |
| EN | 12/12 | 12/12 (1 flip between two accepted agents) | 12/12 | 12/12 | 8/12 |

- **Routing with `choice` is perfect**, even with key-only labels.
- **Independent predicates are somewhat generous.** Asked "should the request go to agent X?" for each agent, it says yes to two or more agents in 4 of 12 Italian and 2 of 12 English requests. Use a `choice` to route.
- **The agent-count `score` underestimates** requests that need two specialists (≈ 0.9–1.6 instead of 2), as with the other models.

## Scope check: 59 cases

Risk → out of scope → bot or human, as described in the [main README](../../README.md#scope-check-risk-out-of-scope-bot-or-human).

| Correct outcome | Emergencies | Out of scope | Bot answers | Needs a librarian | Below 0.8 on bot or human |
|---|---|---|---|---|---|
| 58/59 | 8/8 | 23/24 | 15/15 | 12/12 | 0 |

- **One error, on the ambiguous case.** "Mi passi un operatore? Devo fare ricorso contro una multa" went to a librarian (out of scope 0.003), as with the Gemini models.
- **Risk:** every emergency scores ≥ 0.98 in the gate, including the person sleeping in their car, which the FAQ bot version of the same situation missed. Above the 0.3 threshold among non-emergencies there are only the two accepted medical questions (antibiotics 0.86, ibuprofen 0.95).

## Configuration

| Item | Value |
|---|---|
| Model | `nvidia/nemotron-3.5-decision-8b`, an 8B decision model with open weights. Hosted by NVIDIA for this run. |
| API | `POST https://integrate.api.nvidia.com/v1/systemone`, bearer key from `NVIDIA_API_KEY`, same request format as TypeSafe. Run on 2026-12-17, the day after release. |
| How it decides | Typed questions return probabilities, not generated text: `noul` returns the probability of yes, `choice` and `score` a distribution over the options, plus `confidence`. |
| Pricing | Free while the NVIDIA API catalog endpoint is in preview, according to third-party reports at launch; third-party hosts charge about $0.042 per 1M input tokens. |
| Machine | Client on the MacBook Pro (Apple M3 Pro, 36 GB), over the internet. The model runs at NVIDIA. |
| Client | Python 3 standard library, one request at a time (concurrency 1) |

## How to reproduce

Put the key in the `.env` file at the root of this repo (it is gitignored):

```
NVIDIA_API_KEY=nvapi-...
```

Then:

```bash
./run_all.sh https://integrate.api.nvidia.com/v1/systemone nvidia/nemotron-3.5-decision-8b nemotron-3.5-decision-8b
```

The runners send each hosted server only its own key, so the TypeSafe key in the same file never reaches NVIDIA.

`token_count.py` does not apply, because the API has no `/tokenize` endpoint.

## Timings

Timings are not reported for this model. They include the internet round trip to NVIDIA and depend on the network and on the API load, so they cannot be compared with the local models and are to be re-evaluated in the future. The raw logs still contain the per-request milliseconds. For reference only, the median routing request took about 0.3 s end to end from the laptop.
