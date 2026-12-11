"""Executa todo o fluxo local e interrompe se algum teste falhar.

Ordem: coleta/KPIs -> modelo -> inferência -> previsão -> conferência das fichas oficiais -> visualizações/painel -> testes.
Grava outputs/execution_validation.json como evidência da execução.
Uso (na raiz):  python -m src.run_all
"""
import contextlib
import io
import json
import platform
import unittest
from datetime import datetime, timezone
from importlib.metadata import version

from .analytics import run as analytics
from .model_evaluation import run as evaluate_model
from .inference import run as inference
from .forecast import run as forecast
from .pipeline import ROOT, build
from .source_validation import run as source_validation
from .visuals import build as visuals


def main():
    stages = [('coleta e KPIs', build), ('modelo', analytics), ('comparação pareada e limiares', evaluate_model),
              ('inferência complementar', inference), ('previsão mensal', forecast), ('conferência das fichas oficiais', source_validation),
              ('visualizações e conclusão', visuals)]
    for label, action in stages:
        with contextlib.redirect_stdout(io.StringIO()):  # silencia a saída detalhada de cada etapa
            action()
        print('Concluído:', label)

    # Testes automatizados: unitários, integridade do banco e reconciliação.
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
    result = unittest.TextTestRunner(verbosity=2).run(suite)

    evidence = {'executed_at': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
                'packages': {p: version(p) for p in ['numpy', 'pandas', 'scikit-learn', 'scipy', 'matplotlib', 'ipython']},
                'tests': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
                'scope': 'Execução local. Não comprova execução no Colab hospedado. A conferência das 12 fichas oficiais é refeita a partir de outputs/official_fichas.json.'}
    (ROOT / 'outputs/execution_validation.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2))
    if not result.wasSuccessful():
        raise SystemExit('Testes falharam; verificar resultados.')
    print('Pipeline completo. Abra docs/index.html.')


if __name__ == '__main__':
    main()
