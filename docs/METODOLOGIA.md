# Metodologia e critérios

## CRISP-DM

1. Negócio: apoiar a conferência editorial de estatísticas de UFC.
2. Compreensão: eventos, resultados e estatísticas por atleta/round no espelho público.
3. Preparação: verificar hashes, conciliar aliases por URL, padronizar textos e tipos, aplicar filtros e validar a grade completa de rounds.
4. Modelagem: KPIs em SQLite/Python e regressão logística com sete diferenças entre líder e adversário.
5. Avaliação: reconciliação SQL/Python, 41 testes (incluindo a conferência das 12 fichas oficiais), comparação temporal contra baseline e interpretação por tipo de decisão.
6. Implantação: notebook Colab e painel exportado. Código, notebook e painel disponíveis em https://github.com/igorrandrade/ufc.

## KPIs de negócio

A unidade de análise é a luta. C = líder venceu; D = líder perdeu; E = empate na contagem. N = C + D + E.

| Indicador | Fórmula | Uso editorial |
|---|---|---|
| Concordância | 100 C/(C+D) | Quantificar a frequência em que a contagem acompanha o resultado |
| Divergência | 100 D/(C+D) | Dimensionar casos que exigem análise contextual |
| Diferença entre decisões | Concordância unânimes menos divididas | Evitar aplicar a mesma leitura aos dois grupos |
| Cobertura classificável | 100(C+D)/N | Mostrar quanto do conjunto tem líder único |
| Volume analisado | N e contagens C, D, E | Tornar visíveis o tamanho do recorte e os denominadores |

Denominador zero é não calculável, nunca 0%. Os filtros recalculam numerador e denominador. A frequência dos empates é 100E/N. As taxas descrevem o período; não se define meta de aumentar concordância, pois o projeto não controla o resultado esportivo.

H1: concordância global acima de 50%, usada como referência aleatória. H2: taxa nas unânimes maior que nas divididas, contraste principal. São hipóteses descritivas; a inferência adicional é exploratória e não substitui esse critério. Os limites 100C/N e 100(C+E)/N mostram sensibilidade às duas atribuições extremas dos empates, não incerteza amostral.

## Predição

Alvo 1: concordância. Alvo 0: divergência. Momento informacional: após os três rounds completos. Variáveis explicativas, sempre líder menos adversário: acertos significativos, tentativas, precisão (acertos/tentativas), saldo de rounds em que cada um liderou a contagem, quedas conectadas, knockdowns e segundos de controle. Saldo de rounds de golpes não equivale a rounds vencidos nos cartões.

Método da decisão, vencedor, placares, URL e nomes não são entradas do classificador. O método é usado apenas para descrever a população e estratificar os resultados depois da previsão. A seleção retrospectiva restringe a validade aos combates elegíveis; não valida uso prospectivo antes de conhecer o tipo de encerramento.

Treino inicial: 204 lutas de 2022. Validação: 209 de 2023. Valores de C: 0,1; 1; 10. Menor log loss de validação selecionou C = 0,1. Treino final: 413 lutas de 2022–2023. Teste final: 247 lutas de 2024, sem ajuste posterior. Limiar 0,5. Pipeline: imputação mediana, padronização e regressão logística; estatísticas de transformação são ajustadas só no treino. Os campos utilizados não tiveram ausências no recorte, mas o procedimento evita usar informações do teste em futuras execuções.

A baseline usa probabilidade constante igual à taxa de concordância do treino final (316/413 = 76,51%). No limiar de 0,5, prevê vitória do líder em todos os casos. Métricas: acurácia, acurácia balanceada, precisão/recall/F1 da classe concordância, recall das divergências, ROC-AUC, log loss, Brier e matriz de confusão. A baseline foi comparada nos mesmos 247 registros do modelo.

O modelo acertou 211/247, contra 198/247 da baseline. Identificou 25/49 divergências e marcou outras 12 lutas como divergências incorretamente. Nas 59 decisões divididas, ambos acertaram 40/59. O ganho agregado não autoriza alegar superioridade em todos os segmentos.

## Operação e manutenção

Responsável proposto: autor/analista editorial. Atualização por lote quando houver novo período de estudo. A versão de 2022–2024 é congelada e não depende de atualização diária. Para outro período: registrar novo commit, revisar filtros e hashes, reexecutar testes e separar novo teste temporal. Não misturar dados novos no teste histórico sem informar a mudança de protocolo.

Antes de publicação de uma afirmação editorial, conferir a ficha e o resultado oficial. Sugestão de uso: consultar divergências, examinar rounds e contexto e redigir com denominador e período. Não há mensuração real de redução de tempo, aumento de audiência ou retorno financeiro neste projeto.

Referências técnicas: Google Colab FAQ; scikit-learn LogisticRegression e Common pitfalls. Fonte esportiva: UFCStats via snapshot Greco1899 indicado no README.

## Conclusão reproduzível

[CONCLUSAO.md](CONCLUSAO.md) apresenta a resposta à pergunta central, H1, H2 e as limitações. O módulo `src/conclusions.py` gera esse texto diretamente dos KPIs calculados.

## Inferência exploratória complementar

`src/inference.py` calcula Wilson a 95%, teste binomial bilateral contra 50% e Fisher bilateral para a tabela [[424,94],[90,52]]. O notebook executa esta etapa antes das visualizações. Os testes assumem independência, não ajustam atletas repetidos e não transformam o censo do recorte em amostra aleatória. Os valores e pressupostos ficam em `outputs/inference.json`. Fontes: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html e https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.fisher_exact.html.

## Previsão mensal anterior ao período previsto

A aba Previsão mensal complementa a classificação retrospectiva. O Ridge prevê C/(C+D) do mês seguinte usando os três meses anteriores, sem estatísticas do mês-alvo. Treino inicial: nove meses de 2022; validação: 2023; reajuste: 21 meses até 2023; teste: 12 previsões móveis de um passo em 2024, com coeficientes congelados. A referência é a concordância acumulada até o mês anterior. MAE no teste: Ridge 7,96 p.p.; referência 6,76 p.p. A referência também teve menor erro na validação. Não há evidência para substituí-la pelo Ridge. A série curta e a ausência de intervalo de previsão calibrado limitam o uso a planejamento exploratório. Código e previsões estão em `src/forecast.py` e `outputs/forecast_2024.csv`.


## Extração, transformação e limpeza

A coleta usa três CSVs do espelho Greco1899: eventos, resultados e estatísticas por atleta e round. O commit e os hashes SHA-256 esperados estão fixados em `src/pipeline.py`. O processo baixa arquivos ausentes, preserva os brutos e rejeita divergências de hash.

A integração relaciona a data ao evento e concilia aliases pela URL. O vencedor vem de OUTCOME na ordem dos atletas em BOUT. Campos como SIG.STR. são separados em acertos e tentativas; CTRL é convertido em segundos. Valores ausentes não viram zero.

A deduplicação reduz 669 registros elegíveis de resultados a 665 lutas e 4.014 registros de estatísticas a 3.990 linhas de atleta e round. Duas linhas globais sem data identificável ficam em `unresolved_dates.csv`. Os filtros exigem 2022–2024, três rounds previstos e completos, decisão unânime ou dividida e vencedor identificável.

Cada luta exige dois atletas e três rounds. Os testes verificam chaves, contagens, acertos não superiores às tentativas e integridade relacional. Os cinco empates em golpes permanecem no conjunto válido e ficam fora do denominador da concordância e do classificador.

O armazenamento gera CSVs tratados e SQLite em `data/processed/`. O manifesto e o relatório de qualidade ficam em `outputs/`. O painel incorpora CSVs e JSONs no HTML, sem consultar o banco pelo navegador. A conferência externa das 12 fichas oficiais foi concluída em 10/12/2026, sem divergências (`outputs/source_checks.json`).


## Comparação pareada e alertas

`python -m src.model_evaluation` compara as mesmas 247 previsões congeladas de 2024. O ganho de acurácia recebe IC percentil de 95% por bootstrap pareado por luta (20.000 amostras; semente 42 em cada grupo). McNemar exato bilateral usa apenas os pares discordantes. São análises exploratórias, sem ajuste de multiplicidade, e pressupõem independência entre lutas; atletas e eventos se repetem.

Ganho total: 5,26 p.p. (IC 0,40–10,12; p=0,0470). Unânimes: 6,91 p.p. (IC 2,13–11,70; p=0,0106). Divididas: zero (IC −11,86–11,86; p=1,0000; AUC 0,576). Os 13 acertos líquidos adicionais ocorreram nas unânimes.

A classe positiva do alerta é divergência: `1 - probability >= threshold`. Precisão = TP/(TP+FP), recall = TP/(TP+FN). O arquivo `outputs/alert_thresholds.csv` inclui limiares de 0,10 a 0,90, por grupo, com contagens e denominadores. A tabela é retrospectiva: não seleciona limiar operacional no teste. A decisão de uso exige definir custos de erros/capacidade de revisão e validar em dados futuros independentes.

A rotina `src.source_check` apenas testa o acesso automático, que o site bloqueia com verificação de navegador (25/11/2026). Por isso, em 10/12/2026 as 12 fichas foram abertas em navegador e a tabela por round de cada uma foi transcrita em `outputs/official_fichas.json`. A rotina `src.source_validation` confronta, para cada ficha, atletas, vencedor (W/L), evento, método, encerramento no R3 em 5:00, formato 3 × 5 min e, por atleta e round, golpes significativos conectados e tentados, quedas conectadas, knockdowns e tempo de controle, além dos totais e da classificação C/D/E: 39 campos por ficha, 468 no total. Resultado: 12/12 fichas validadas, 0 divergências. O teste `tests/test_source_validation.py` repete a comparação e confirma que uma alteração controlada na base é detectada. A conferência é amostral: confirma a fidelidade do espelho nas fichas sorteadas, não em todas as 665 lutas.

Referências técnicas: [McNemar exato](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html); [limiares e validação](https://scikit-learn.org/stable/modules/classification_threshold.html).
