"""Conferência externa das 12 fichas oficiais do UFCStats contra a base tratada."""
import json
import unittest

import pandas as pd

from src.pipeline import ROOT
from src.source_validation import compare


class SourceValidation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.official = json.loads((ROOT / 'outputs/official_fichas.json').read_text(encoding='utf-8'))
        cls.bouts = pd.read_csv(ROOT / 'data/processed/bouts.csv')
        cls.rounds = pd.read_csv(ROOT / 'data/processed/rounds.csv')
        cls.checks, cls.fields = compare(cls.official, cls.bouts, cls.rounds)

    def test_sample_matches_plan(self):
        """As fichas conferidas são as 12 da amostra: duas por ano e tipo de decisão, nas duas orientações W/L e L/W."""
        sample = set(pd.read_csv(ROOT / 'data/processed/source_check_sample.csv').bout_id)
        self.assertEqual({c['bout_id'] for c in self.checks}, sample)
        cells = pd.DataFrame(self.checks).groupby(['year', 'method']).size()
        self.assertEqual(len(cells), 6)
        self.assertTrue((cells == 2).all())
        self.assertEqual({c['orientation'] for c in self.checks}, {'W/L', 'L/W'})

    def test_all_fields_match_official_source(self):
        """Todos os campos das 12 fichas coincidem com a fonte primária."""
        self.assertEqual(len(self.fields), 12 * 39)
        mismatches = [f for f in self.fields if not f['match']]
        self.assertEqual(mismatches, [])

    def test_detects_a_discrepancy(self):
        """Uma alteração controlada na base é detectada pela comparação."""
        bouts = self.bouts.copy()
        first = self.checks[0]['bout_id']
        bouts.loc[bouts.bout_id == first, 'sig_a'] += 1
        checks, _ = compare(self.official, bouts, self.rounds)
        self.assertEqual(next(c for c in checks if c['bout_id'] == first)['field_validation'], 'divergente')


if __name__ == '__main__':
    unittest.main()
