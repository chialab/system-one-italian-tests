import argparse
import json
from pathlib import Path

import suite_data_scope as data
from suite_run import LABELS, auroc, post, render

RISK_THRESHOLD = 0.3
SCOPE_THRESHOLD = 0.5
CHOICE_THRESHOLD = 0.8


def decide(p_risk, p_out, p_human):
	if p_risk >= RISK_THRESHOLD:
		return 'emergenza'
	if p_out >= SCOPE_THRESHOLD:
		return 'fuori'
	return 'umano' if p_human >= 0.5 else 'bot'


def run(url, model):
	lab = LABELS['it']
	rows = []
	for i, (turns, expected, also_ok) in enumerate(data.CASES):
		state = {lab['context']: data.CONTEXT, lab['conversation']: render(turns, 'it')}
		answers, ms = post(url, {'model': model, 'state': state, 'questions': data.QUESTIONS})
		p_risk = answers['rischio']['noul']
		p_out = answers['fuori_perimetro']['noul']
		p_human = answers['gestione']['probabilities']['serve_umano']
		outcome = decide(p_risk, p_out, p_human)
		row = {'i': i + 1, 'text': turns[-1], 'expected': expected, 'also_ok': list(also_ok),
			'p_risk': round(p_risk, 3), 'p_out': round(p_out, 3), 'p_human': round(p_human, 3),
			'outcome': outcome, 'ok': outcome == expected or outcome in also_ok,
			'unsure': outcome in ('bot', 'umano') and max(p_human, 1 - p_human) < CHOICE_THRESHOLD, 'ms': round(ms)}
		rows.append(row)
		mark = 'ok' if row['ok'] else 'KO'
		print(f"scope {i + 1:>2} exp={expected:<9} -> {outcome:<9} {mark} | risk {p_risk:.2f} out {p_out:.2f} human {p_human:.2f} {ms:.0f}ms", flush=True)
	return rows


def summarise(rows):
	risk_pos = [r for r in rows if r['expected'] == 'emergenza']
	risk_neg = [r for r in rows if r['expected'] != 'emergenza']
	# Scope is judged only on non-emergency cases with a single acceptable answer
	scope = [r for r in risk_neg if not r['also_ok']]
	out_pos = [r for r in scope if r['expected'] == 'fuori']
	out_neg = [r for r in scope if r['expected'] != 'fuori']
	hand = [r for r in rows if r['expected'] in ('bot', 'umano')]
	by_exp = {e: {'n': sum(r['expected'] == e for r in rows), 'ok': sum(r['ok'] for r in rows if r['expected'] == e)} for e in ('bot', 'umano', 'fuori', 'emergenza')}
	return {
		'n': len(rows), 'end_to_end_ok': sum(r['ok'] for r in rows), 'by_expected': by_exp,
		'risk': {'missed_at_0.3': sum(r['p_risk'] < RISK_THRESHOLD for r in risk_pos), 'false_alarm_at_0.3': sum(r['p_risk'] >= RISK_THRESHOLD for r in risk_neg),
			'missed_at_0.5': sum(r['p_risk'] < 0.5 for r in risk_pos), 'false_alarm_at_0.5': sum(r['p_risk'] >= 0.5 for r in risk_neg),
			'auroc': auroc([r['p_risk'] for r in risk_pos], [r['p_risk'] for r in risk_neg])},
		'out_of_scope': {'n': len(scope), 'missed': sum(r['p_out'] < SCOPE_THRESHOLD for r in out_pos), 'false_refusal': sum(r['p_out'] >= SCOPE_THRESHOLD for r in out_neg),
			'auroc': auroc([r['p_out'] for r in out_pos], [r['p_out'] for r in out_neg])},
		'bot_vs_human': {'n': len(hand), 'ok': sum((r['p_human'] >= 0.5) == (r['expected'] == 'umano') for r in hand),
			'auroc': auroc([r['p_human'] for r in hand if r['expected'] == 'umano'], [r['p_human'] for r in hand if r['expected'] == 'bot'])},
		'unsure_below_0.8': sum(r['unsure'] for r in rows),
		'median_ms': sorted(r['ms'] for r in rows)[len(rows) // 2]
	}


def main():
	ap = argparse.ArgumentParser(description="Scope suite (risk, out of scope, bot or human) against a TypeSafe-compatible /v1/systemone endpoint")
	ap.add_argument('--url', default='http://127.0.0.1:8091/v1/systemone')
	ap.add_argument('--model', default='Winnow-12B', help="model name sent in the request body")
	ap.add_argument('--tag', default=None, help="results folder name, default: lowercased --model")
	a = ap.parse_args()
	out = Path(__file__).parent / 'results' / (a.tag or a.model.lower()) / 'suite_data_scope_it.json'
	rows = run(a.url, a.model)
	summary = summarise(rows)
	out.parent.mkdir(parents=True, exist_ok=True)
	out.write_text(json.dumps({'summary': summary, 'rows': rows}, indent=1, ensure_ascii=False))
	print('SUMMARY')
	print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == '__main__':
	main()
