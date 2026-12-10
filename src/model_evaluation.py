"""Avaliação pareada e exploração de limiares nas previsões congeladas de 2024.
Não reajusta o modelo nem seleciona um limiar com os dados de teste.
"""
import json
import numpy as np
import pandas as pd
from scipy.stats import binomtest
from .pipeline import ROOT


def paired_comparison(frame, repetitions=20000, seed=42):
    y = frame.target.to_numpy(dtype=int)
    model = frame.predicted.to_numpy(dtype=int) == y
    base = (frame.baseline_probability.to_numpy() >= .5) == y
    delta = model.astype(int) - base.astype(int)
    b, c = int((delta == 1).sum()), int((delta == -1).sum())
    rng = np.random.default_rng(seed)
    boot = rng.choice(delta, (repetitions, len(delta)), replace=True).mean(axis=1)*100
    return dict(n=len(y), model_accuracy=float(model.mean()), baseline_accuracy=float(base.mean()),
                model_only_correct=b, baseline_only_correct=c, both_correct=int((model & base).sum()),
                both_wrong=int((~model & ~base).sum()), gain_pp=float(delta.mean()*100),
                ci95_pp=np.quantile(boot, [.025,.975]).tolist(),
                mcnemar_exact_p=float(binomtest(b,b+c,.5).pvalue) if b+c else 1.0)


def alert_metrics(frame, threshold):
    actual = frame.target.to_numpy() == 0
    alert = (1-frame.probability.to_numpy()) >= threshold
    tp, fp = int((actual & alert).sum()), int((~actual & alert).sum())
    fn, tn = int((actual & ~alert).sum()), int((~actual & ~alert).sum())
    return dict(threshold=threshold,n=len(frame),alerts=tp+fp,tp=tp,fp=fp,fn=fn,tn=tn,
                precision=tp/(tp+fp) if tp+fp else None, recall=tp/(tp+fn) if tp+fn else None)


def run():
    out = ROOT/'outputs'
    p = pd.read_csv(out/'predictions_2024.csv')
    if p.bout_id.duplicated().any() or p[['target','probability','predicted','baseline_probability']].isna().any().any():
        raise ValueError('Previsões duplicadas ou incompletas.')
    if not p.probability.between(0,1).all():
        raise ValueError('Probabilidade fora de [0,1].')
    groups = {'Todas':p, 'Unânime':p[p.method=='Unânime'], 'Dividida':p[p.method=='Dividida']}
    result = dict(method='Bootstrap percentil pareado por luta: 20000 reamostragens, semente 42 reiniciada em cada grupo; McNemar exato bilateral.',
        scope='Análise exploratória posterior à avaliação de 2024. Supõe independência entre lutas; atletas e eventos podem se repetir. ICs por subgrupo e testes não ajustados para multiplicidade.',
        alert_definition='Classe positiva: divergência. Alerta quando 1 - P(concordância) >= limiar. Não foi escolhido limiar operacional no teste.',
        groups={name:paired_comparison(df) for name,df in groups.items()})
    (out/'model_comparison.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    rows=[dict(group=name,**alert_metrics(df,t)) for name,df in groups.items() for t in [.1,.2,.3,.4,.5,.6,.7,.8,.9]]
    pd.DataFrame(rows).to_csv(out/'alert_thresholds.csv',index=False)
    return result


def html_summary():
    m=json.loads((ROOT/'outputs/model_comparison.json').read_text())
    df=pd.read_csv(ROOT/'outputs/alert_thresholds.csv')
    f=lambda x:f'{x:.2f}'.replace('.',',')
    rows=''.join(f'<tr><td>{name}</td><td>{g["n"]}</td><td>{f(g["gain_pp"])}</td><td>{f(g["ci95_pp"][0])} a {f(g["ci95_pp"][1])}</td><td>{g["mcnemar_exact_p"]:.4f}</td></tr>' for name,g in m['groups'].items())
    thresholds=''.join(f'<tr><td>{r.group}</td><td>{f(r.threshold)}</td><td>{r.alerts}</td><td>{r.tp}</td><td>{r.fp}</td><td>{r.fn}</td><td>{f(r.precision*100) if pd.notna(r.precision) else "—"}%</td><td>{f(r.recall*100) if pd.notna(r.recall) else "—"}%</td></tr>' for r in df.itertuples() if .2<=r.threshold<=.7)
    return f'''<article class="panel"><h3>Ganho pareado sobre o baseline</h3><table><tr><th>Decisão</th><th>n</th><th>Ganho (p.p.)</th><th>IC 95% (p.p.)</th><th>McNemar p</th></tr>{rows}</table><p>{m['method']} {m['scope']}</p><p>Os 13 acertos líquidos adicionais ocorreram nas unânimes. Nas divididas, sete acertos recuperados e sete perdidos; AUC 0,576. A evidência agregada é limítrofe a 5% e não demonstra ganho nas divididas.</p><h3>Precisão e recall dos alertas por limiar</h3><p>{m['alert_definition']} Precisão = TP/(TP+FP); recall = TP/(TP+FN). TP: divergências sinalizadas; FP: concordâncias sinalizadas; FN: divergências não sinalizadas.</p><table><tr><th>Decisão</th><th>Limiar</th><th>Alertas</th><th>TP</th><th>FP</th><th>FN</th><th>Precisão</th><th>Recall</th></tr>{thresholds}</table><p>Menor limiar amplia a cobertura e a carga de revisão. Nas divididas, 0,30 gera 25 alertas, precisão de 44,00% e recall de 57,89%; 0,50 gera 14 alertas, precisão de 50,00% e recall de 36,84%. Comparação retrospectiva exploratória; a escolha operacional depende de custos e de validação futura independente.</p></article>'''

if __name__=='__main__':
    print(json.dumps(run(),ensure_ascii=False,indent=2))
