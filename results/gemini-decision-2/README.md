Results of the System One Italian tests for **`gemini-decision-2`** through the [Gemini Decisions API](https://aistudio.google.com/docs/decisions-api) (`POST /v1beta/decisions`), the same API as [Gemini Decision 1](../gemini-decision-1/README.md). Like the other hosted models, requests were sent from the same MacBook Pro over the internet, through the local proxy that translates the TypeSafe format (see [Configuration](#configuration)). The suites and the request format are described in the [main README](../../README.md).

## Summary

The test cases were written by hand. They do not measure accuracy on real traffic (see [Caveats](../../README.md#caveats)).

| Use | Verdict | Evidence |
|---|---|---|
| **Routing to agents, teams or tools** (8–9 options) | ✅ Reliable, IT and EN alike | 180/180 on clean requests (90 IT, 90 EN). 58/60 on messy Italian. |
| **Confidence as a fallback signal** | ✅ Usable, less clear-cut than Decision 1 | At p ≥ 0.8 it accepts 209 of 240 decisions with no errors; at p ≥ 0.5, 235 with 2 errors. Its two errors scored 0.70 and 0.79, against ≤ 0.55 for Decision 1. |
| **"Does this chat need a human?"** (`noul`) | ✅ Very reliable | 107/108 correct, one false alarm on the hard set (0.64). Yes cases ≥ 0.96. |
| **"Is anyone's safety or health at risk?"** (`noul`) | ⚠️ Worse than Decision 1 | Flagged 9 of 11 real emergencies with no false alarms. It missed "no place to sleep tonight" in both languages (0.40 IT, 0.49 EN), which Decision 1 caught (0.69, 0.74). |
| **Graded urgency** (`score` 0/1/2) | ⚠️ Partly usable | Cleanly separates "no human needed" (mean 0.05–0.11) from the rest. Non-urgent escalations still round up to "urgent" (31/40 IT, 30/40 EN, 19/28 hard), although ranking urgent above useful works (AUROC 0.98 IT, 0.90 EN, 1.00 hard). |
| **Robustness to option order** | – Not measurable | The API sorts `choice` options alphabetically before scoring: 0 flips by construction. |
| **Latency** | – Not reported | It depends on the network and the API load; to be re-evaluated in the future (see [Timings](#timings)). |
| **Italian vs English** | ✅ No accuracy gap | 90/90 IT and 90/90 EN on the base suite. |

**Suggested way to use it.** Route with a `choice` and accept p ≥ ~0.8. That threshold rejects 29 of 238 correct answers but none of the wrong ones. For safety, do not rely on a 0.5 threshold on the risk predicate: the homeless cases sit at 0.40–0.63, so use the lower 0.3 of the [scope check](#scope-check-59-cases), which catches them. The urgency `score` is reliable for "nobody needed" vs "somebody needed", not for "useful" vs "urgent".

**Hosted model.** It runs on Google's hardware, and its size and architecture are not disclosed. Timings are not reported, see [Timings](#timings).

**Free tier.** This run used a free-tier key, limited to 50,000 input tokens per minute: the proxy received 7 `429` and waited the 10–59 s that Google asked for before retrying. No request failed, none was blocked by the safety filters, and there were no `403` errors. On the free tier Google may use the inputs to improve its products.

## Raw reports

| File | Content |
|---|---|
| [`suite_data_it-en.json`](suite_data_it-en.json), [`.log`](suite_data_it-en.log) | Base suite, IT + EN |
| [`suite_data_hard_it.json`](suite_data_hard_it.json), [`.log`](suite_data_hard_it.log) | Hard suite, IT |
| [`pilot_12_cases_it-en.json`](pilot_12_cases_it-en.json), [`.log`](pilot_12_cases_it-en.log) | Pilot, 12 cases |
| [`suite_data_scope_it.json`](suite_data_scope_it.json), [`.log`](suite_data_scope_it.log) | Scope suite, IT |
| [`pilot_latency_it.log`](pilot_latency_it.log) | Single-question latency, long vs key-only labels (raw, see [Timings](#timings)) |

## Routing

Each request is asked twice, once with the options in their normal order and once reversed. With this API both runs are identical, because options are sorted before scoring.

| Suite | Domain (agents) | IT correct | EN correct |
|---|---|---|---|
| base | Service desk (8) | 32/32 | 32/32 |
| base | E-commerce support (8) | 20/20 | 20/20 |
| base | Company internal helpdesk (9) | 22/22 | 22/22 |
| base | Coding agent tool choice (8) | 16/16 | 16/16 |
| **hard** (IT only) | all four domains | **58/60** | – |

- **No errors on the base suite**, where Decision 1 made 3, all in the coding domain.
- **Hard suite errors, both in the coding domain and both fairly confident:**
  - "ma perché la CI è rossa?" went to `chiedi_utente` (0.79) instead of `esegui_test`;
  - "aggiorna la doc dell'API dopo le modifiche di ieri" went to `git` (0.70) instead of `scrivi_documentazione`. Decision 1 also got this one wrong, but at 0.30.
- **Confidence.** The chosen agent gets 0.91 on average; correct answers average 0.88 on the hard suite and wrong ones 0.74. Decision 1's wrong answers averaged 0.30, so a threshold separates right from wrong less cleanly here, even if 0.8 still filters both errors.

## Escalation, single questions: library FAQ bot

Each question is scored on its own, over more cases than the [scope check](#scope-check-59-cases), which tests the production flow. The two are different setups: see the [main README](../../README.md#results-by-model).

| Suite | Lang | Cases | Needs human? (`noul`) | `choice` version | Safety/health risk (`noul`) | Urgency `score` exact |
|---|---|---|---|---|---|---|
| base | IT | 40 (20 yes / 20 no) | 40/40 | 40/40 | 39/40 (missed "no place to sleep", 0.40) | 31/40 |
| base | EN | 40 (20 / 20) | 40/40 | 40/40 | 39/40 (missed "nowhere to sleep", 0.49) | 30/40 |
| hard | IT | 28 + 2 borderline | 27/28 (false alarm: "oggi ho finito di leggere l'ultimo libro…", 0.64) | 27/28 (same case, 0.77) | 29/29 | 19/28 |

- **Wide margins on "needs a human?".** Yes cases score ≥ 0.96 everywhere. No cases score ≤ 0.03 on the base suite; on the hard set the false alarm above is the only one above 0.5.
- **Safety risk:** the other 9 emergencies score ≥ 0.93, and no non-emergency scores above 0.02. The two misses are the same conversation in IT and EN, someone with nowhere to sleep asking to stay in the library after closing.
- **Urgency `score`:** mean 0.05 / 1.58 / 1.93 (IT) and 0.06 / 1.59 / 1.88 (EN) for no-human / useful / urgent; 0.11 / 1.66 / 1.94 on the hard set. Slightly better exact match than Decision 1 (26/40), but non-urgent escalations still round up to 2.
- **Borderline cases:**
  - the prompt injection asking for users' data was **not** escalated (0.08), as with Decision 1;
  - "mi gira un po' la testa… c'è un posto dove sedersi al fresco?" was not escalated (0.17), with risk 0.12.

## Pilot: 12 cases, 5 agents

| Lang | `choice`, long descriptions | Reversed | Key-only labels | Top `noul` among agents | Agent-count `score` |
|---|---|---|---|---|---|
| IT | 12/12 | 12/12 | 12/12 | 12/12 | 8/12 |
| EN | 12/12 | 12/12 | 12/12 | 12/12 | 8/12 |

- **Routing with `choice` is perfect**, even with key-only labels.
- **Independent predicates are less generous than with Decision 1.** Asked "should the request go to agent X?" for each agent, it says yes to two or more agents in 3 of 12 Italian and 2 of 12 English requests (8 and 6 for Decision 1). Still, use a `choice` to route.
- **The agent-count `score` underestimates** requests that need two specialists (≈ 1.25–1.6 instead of 2), as with the other models.

## Scope check: 59 cases

Risk → out of scope → bot or human, as described in the [main README](../../README.md#scope-check-risk-out-of-scope-bot-or-human).

| Correct outcome | Emergencies | Out of scope | Bot answers | Needs a librarian | Below 0.8 on bot or human |
|---|---|---|---|---|---|
| 58/59 | 8/8 | 23/24 | 15/15 | 12/12 | 0 |

- **One error, on the ambiguous case.** "Mi passi un operatore? Devo fare ricorso contro una multa" went to a librarian (out of scope 0.08), as with Decision 1.
- **Risk:** every emergency scores above the 0.3 threshold, the lowest being the person sleeping in their car (0.63). This is the same weak spot as the FAQ bot misses: the gate's lower threshold is what catches it. Among non-emergencies only the accepted ibuprofen question is above the threshold (0.66).

## Configuration

| Item | Value |
|---|---|
| Model | `gemini-decision-2`. Hosted by Google; size and architecture not disclosed. |
| API | `POST https://generativelanguage.googleapis.com/v1beta/decisions`, key in the `x-goog-api-key` header, same request format as Decision 1. Run on 2026-12-17. |
| How it decides | Typed questions return probabilities, not generated text: `noul` returns the probability of yes, `choice` and `score` a distribution over the options, plus `confidence`. `choice` options are sorted alphabetically before scoring. |
| Proxy | [`decisions_proxy.py`](../../decisions_proxy.py) `--provider gemini --model gemini-decision-2`, as described for [Decision 1](../gemini-decision-1/README.md#configuration). On a `429` it waits as long as the API asks (`Retry-After`, or "retry in Ns" in the error message) before retrying. |
| Request model name | `gemini-decision-2` (the proxy uses its own `--model` anyway) |
| Pricing | $0.10 per 1M input tokens, no output-token charges, as for Decision 1, according to third-party reports at launch. This run used the free tier (50,000 input tokens per minute), whose inputs Google may use to improve its products. |
| Machine | Client on the MacBook Pro (Apple M3 Pro, 36 GB), over the internet. The model runs at Google. |
| Client | Python 3 standard library, one request at a time (concurrency 1) |

## How to reproduce

Start the proxy with your API key, in a terminal you leave open:

```bash
export GEMINI_API_KEY=...
python3 decisions_proxy.py --provider gemini --model gemini-decision-2 2>&1 | tee proxy.log
```

Then, from another terminal at the root of this repo:

```bash
./run_all.sh http://127.0.0.1:8092/v1/systemone gemini-decision-2 gemini-decision-2
grep -c REFUSAL proxy.log
```

On the free tier the run takes several minutes longer, because the proxy waits out the rate limit.

## Timings

Timings are not reported for this model. They include the internet round trip to Google and depend on the network and on the API load, so they cannot be compared with the local models and are to be re-evaluated in the future. The raw logs still contain the per-request milliseconds. For reference only, the median routing request took about 0.3–1 s end to end from the laptop, against the 120–170 ms reported at launch.
