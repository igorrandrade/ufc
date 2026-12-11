"""Conferência externa: compara as fichas oficiais do UFCStats com a base tratada.

As 12 fichas da amostra (duas por ano e tipo de decisão) foram abertas no
UFCStats em navegador e transcritas em outputs/official_fichas.json. O site
bloqueia acesso por script com uma verificação de navegador; por isso a captura
fica registrada em arquivo e a comparação abaixo pode ser refeita sem internet.

Campos conferidos por ficha (39): atletas, vencedor (W/L), evento, método,
round final em 5:00, formato 3 x 5 min e, para cada atleta e round, golpes
significativos conectados e tentados, quedas conectadas, knockdowns e tempo de
controle; mais os dois totais de golpes e a classificação C/D/E.

Saídas: outputs/source_checks.json (situação por ficha) e
outputs/source_validation_fields.csv (cada campo comparado).
Uso (na raiz):  python -m src.source_validation
"""
import json

import pandas as pd

from .pipeline import ROOT

METHODS = {'Decision - Unanimous': 'Unânime', 'Decision - Split': 'Dividida'}


def _seconds(text):
    minutes, seconds = text.split(':')
    return int(minutes) * 60 + int(seconds)


def compare(official, bouts, rounds):
    """Devolve (situação por ficha, linhas campo a campo)."""
    bouts = bouts.set_index('bout_id')
    rounds = rounds.set_index(['bout_id', 'fighter', 'round'])
    checks, fields = [], []
    for ficha in official['bouts']:
        bout_id = ficha['bout_id']
        base = bouts.loc[bout_id]
        items = []

        def add(field, official_value, base_value):
            items.append(dict(bout_id=bout_id, field=field, official=str(official_value),
                              base=str(base_value), match=str(official_value) == str(base_value)))

        names = [f['name'] for f in ficha['fighters']]
        winner = next(f['name'] for f in ficha['fighters'] if f['result'] == 'W')
        add('atletas', ' | '.join(sorted(names)), ' | '.join(sorted([base.fighter_a, base.fighter_b])))
        add('vencedor', winner, base.winner)
        add('evento', ficha['event'], base.event)
        add('método', METHODS.get(ficha['method'], ficha['method']), base.method)
        add('encerramento', f"R{ficha['final_round']} {ficha['final_time']}", 'R3 5:00')
        add('formato', ficha['time_format'], '3 Rnd (5-5-5)')
        totals = {}
        for r in ficha['rounds']:
            row = rounds.loc[(bout_id, r['fighter'], r['round'])]
            prefix = f"R{r['round']} {r['fighter']}"
            add(f'{prefix} golpes sig. conectados', r['sig_landed'], int(row.sig_landed))
            add(f'{prefix} golpes sig. tentados', r['sig_attempted'], int(row.sig_attempted))
            add(f'{prefix} quedas conectadas', r['td_landed'], int(row.td_landed))
            add(f'{prefix} knockdowns', r['kd'], int(row.kd))
            add(f'{prefix} controle (s)', _seconds(r['control']), int(row.control_seconds))
            totals[r['fighter']] = totals.get(r['fighter'], 0) + r['sig_landed']
        add('total sig. atleta A', totals[base.fighter_a], int(base.sig_a))
        add('total sig. atleta B', totals[base.fighter_b], int(base.sig_b))
        if totals[base.fighter_a] == totals[base.fighter_b]:
            status = 'E'
        else:
            status = 'C' if max(totals, key=totals.get) == winner else 'D'
        add('classificação C/D/E', status, base.status)

        discrepancies = [i for i in items if not i['match']]
        orientation = '/'.join(f['result'] for f in ficha['fighters'])
        checks.append(dict(bout_id=bout_id, url=ficha['url'], year=int(base.year), method=base.method,
                           orientation=orientation, checked_at=official['captured_at'],
                           fields_checked=len(items), discrepancies=len(discrepancies),
                           field_validation='validada' if not discrepancies else 'divergente',
                           detail=[f"{i['field']}: oficial={i['official']} base={i['base']}" for i in discrepancies]))
        fields.extend(items)
    return checks, fields


def run():
    official = json.loads((ROOT / 'outputs/official_fichas.json').read_text(encoding='utf-8'))
    bouts = pd.read_csv(ROOT / 'data/processed/bouts.csv')
    rounds = pd.read_csv(ROOT / 'data/processed/rounds.csv')
    checks, fields = compare(official, bouts, rounds)
    (ROOT / 'outputs/source_checks.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding='utf-8')
    pd.DataFrame(fields).to_csv(ROOT / 'outputs/source_validation_fields.csv', index=False)
    validated = sum(c['field_validation'] == 'validada' for c in checks)
    total_fields = sum(c['fields_checked'] for c in checks)
    total_disc = sum(c['discrepancies'] for c in checks)
    print(f'{validated}/{len(checks)} fichas validadas; {total_fields} campos; {total_disc} divergências')
    return checks


if __name__ == '__main__':
    run()
