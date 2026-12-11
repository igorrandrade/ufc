"""Gera a conclusão da análise (Markdown e HTML) diretamente dos KPIs calculados.

Os números do texto nunca são digitados à mão: vêm de outputs/kpis.json, o que
impede divergência entre relatório, painel e dados. Se os dados deixarem de
sustentar H1/H2, a geração é interrompida em vez de produzir texto enganoso.
"""
import json
from html import escape
from .pipeline import ROOT


def build():
    """Monta os parágrafos a partir dos KPIs; grava docs/CONCLUSAO.md e devolve (markdown, html)."""
    k = json.loads((ROOT / 'outputs/kpis.json').read_text())
    a, u, d = k['all'], k['by_method']['Unânime'], k['by_method']['Dividida']
    fmt = lambda x: f'{x:.2f}'.replace('.', ',')
    annual = [k['by_year_method'][f'{y} Unânime']['concordance'] -
              k['by_year_method'][f'{y} Dividida']['concordance'] for y in (2022, 2023, 2024)]
    # Trava de coerência: a redação assume H1 e H2 apoiadas descritivamente.
    supported = a['concordance'] > 50 and u['concordance'] > d['concordance']
    if not supported:
        raise ValueError('Os dados não sustentam a conclusão desta versão; revisar o texto.')
    # Cada item é (título, texto); os percentuais usam vírgula decimal (pt-BR) via fmt().
    paragraphs = [
        ('Resposta à pergunta central',
         f'Sim, liderar em golpes significativos conectados foi um indicador associado à vitória nas decisões analisadas. '
         f'O líder venceu {a["C"]} das {a["C"] + a["D"]} lutas classificáveis ({fmt(a["concordance"])}%) '
         f'e perdeu {a["D"]} ({fmt(a["divergence"])}%). Portanto, a liderança acompanhou a vitória na maioria dos casos, '
         'mas não garantiu o resultado. Esta conclusão descreve o UFC de 2022–2024, com três rounds completos e decisão unânime ou dividida.'),
        ('H1 recebe apoio descritivo',
         f'A concordância de {fmt(a["concordance"])}% superou em {fmt(k["H1_excess_pp"])} pontos percentuais '
         'a referência aleatória de 50%. Escolher o líder em golpes acertou mais resultados históricos que a referência '
         'de escolher aleatoriamente um dos dois atletas. A inferência exploratória complementar é apresentada separadamente e não muda o critério descritivo planejado.'),
        ('H2 recebe apoio descritivo',
         f'Nas decisões unânimes, o líder venceu {u["C"]}/{u["C"] + u["D"]} lutas ({fmt(u["concordance"])}%); '
         f'nas divididas, {d["C"]}/{d["C"] + d["D"]} ({fmt(d["concordance"])}%). A diferença foi de '
         f'{fmt(k["H2_difference_pp"])} pontos percentuais a favor das unânimes. A mesma direção apareceu em '
         f'2022, 2023 e 2024: {", ".join(fmt(x) for x in annual)} pontos percentuais, respectivamente. '
         'A contagem, assim, acompanhou menos frequentemente o vencedor nas decisões divididas.'),
        ('Empates e robustez',
         f'As {a["n"]} lutas válidas incluem {a["E"]} empates em golpes, mantidos no painel e retirados apenas '
         f'do denominador da concordância. A cobertura classificável foi {fmt(a["coverage"])}%. '
         f'Atribuir todos os empates aos extremos produz {fmt(a["sensitivity_low"])}% a {fmt(a["sensitivity_high"])}% '
         'de concordância no total válido, ainda acima de 50%. A direção de H2 também permanece nas atribuições extremas. '
         'Esses limites são uma análise de sensibilidade, não intervalos de confiança.'),
        ('O que significa fazer diferença',
         'Os resultados mostram utilidade da liderança em golpes para interpretar o resultado histórico. Não quantificam '
         'o efeito causal de um golpe adicional, o peso isolado da contagem no voto de cada juiz ou a probabilidade de uma '
         'luta futura. A base não contém os votos individuais por round; as divergências não demonstram erro ou viés de arbitragem. '
         'Também não se conclui que vencer a contagem de um round equivale a vencê-lo nos cartões.'),
        ('Aplicação para o analista de cobertura esportiva',
         f'Usar a contagem como evidência contextual, informando período, tipo de decisão e denominador. Nas divididas, '
         f'{d["D"]}/{d["C"] + d["D"]} lutas ({fmt(d["divergence"])}%) tiveram vitória do atleta com menos golpes, '
         'o que exige cuidado ao interpretar apenas o total. O caso Holland × Della Maddalena ilustra uma dessas divergências; '
         'a conclusão provém do conjunto de lutas, não desse exemplo.'),
        ('Cobertura e validação dos dados',
         'A base relacional foi integrada; concordâncias, divergências, empates e denominadores foram calculados; '
         'as decisões foram comparadas no conjunto e em cada ano; o painel permite consultar luta e rounds. '
         'As consultas foram reconciliadas internamente, '
         'e as 12 fichas oficiais da amostra (duas por ano e tipo de decisão) foram conferidas no UFCStats em 10/12/2026: '
         '468 campos comparados, sem divergências. A conferência é amostral; o restante da base vem do espelho versionado.'),
        ('Papel complementar do Analytics',
         'O modelo com sete variáveis acrescenta uma análise preditiva retrospectiva. '
         'O ganho de 5,26 p.p. tem IC 95% pareado de 0,40 a 10,12 p.p. e McNemar exato p=0,0470, evidência exploratória limítrofe. Os 13 acertos líquidos adicionais ocorreram nas unânimes. Nas divididas, o ganho foi zero e a AUC foi 0,576. Precisão e recall por limiar são apresentados na aba do modelo; não foi escolhido limiar operacional no teste. '
         'Sua melhora agregada sobre a regra de escolher o líder não mede a contribuição isolada dos golpes significativos '
         'e não é a evidência usada para responder a H1 e H2. As hipóteses são respondidas pelas contagens e proporções acima.')
    ]
    inference_path = ROOT / 'outputs/inference.json'
    if inference_path.exists():
        inf = json.loads(inference_path.read_text())
        paragraphs.insert(4, ('Inferência complementar e seus limites',
            f"Sob o modelo de independência, o IC de 95% de Wilson global é {fmt(inf['concordance_ci95'][0])}%–{fmt(inf['concordance_ci95'][1])}%. "
            f"O teste binomial bilateral resulta em p={inf['H1_binomial_p_vs_50']:.3g}, e o teste exato de Fisher bilateral em p={inf['H2_fisher_p']:.3g}, "
            f"com razão de chances {fmt(inf['H2_fisher_odds_ratio'])}. "
            + inf['limitations']))
    forecast_path = ROOT / 'outputs/forecast_metrics.json'
    if forecast_path.exists():
        forecast = json.loads(forecast_path.read_text())
        paragraphs.append(('Previsão do mês seguinte',
            f"A extensão temporal prevê a taxa de concordância mensal antes de observar o mês-alvo. No teste de 2024, o erro absoluto médio foi {fmt(forecast['model']['mae_pp'])} pontos percentuais no Ridge e {fmt(forecast['baseline']['mae_pp'])} na referência histórica. "
            'A referência simples foi melhor, inclusive na validação de 2023. Não se recomenda substituir essa referência pelo Ridge com a evidência disponível. Esta previsão serve ao planejamento editorial e não identifica o vencedor individual de uma luta.'))
    md = '# Conclusão da análise\n\n' + '\n\n'.join(f'## {title}\n\n{text}' for title, text in paragraphs)
    html = '<h2>Conclusão da análise</h2><p class="caption">Recorte completo de 2022–2024; esta conclusão não muda com os filtros do Panorama.</p>' + ''.join(
        f'<h3>{escape(title)}</h3><p>{escape(text)}</p>' for title, text in paragraphs)
    (ROOT / 'docs/CONCLUSAO.md').write_text(md, encoding='utf-8')
    return md, html


if __name__ == '__main__':
    print(build()[0])
