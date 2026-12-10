import unittest
import pandas as pd
from src.model_evaluation import paired_comparison, alert_metrics

class ModelEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.df=pd.DataFrame({'target':[0,0,1,1], 'probability':[.1,.6,.9,.4], 'predicted':[0,1,1,0], 'baseline_probability':[.75]*4})
    def test_paired_discordances(self):
        g=paired_comparison(self.df,1000)
        self.assertEqual((g['model_only_correct'],g['baseline_only_correct']),(1,1))
        self.assertEqual(g['mcnemar_exact_p'],1)
        self.assertEqual(g['gain_pp'],0)
    def test_alert_positive_class_and_denominators(self):
        g=alert_metrics(self.df,.5)
        self.assertEqual((g['tp'],g['fp'],g['fn'],g['tn']),(1,1,1,1))
        self.assertEqual(g['precision'],.5)
        self.assertEqual(g['recall'],.5)
    def test_no_alert_precision_is_undefined(self):
        self.assertIsNone(alert_metrics(self.df,1)['precision'])
    def test_lower_threshold_does_not_lose_true_alerts(self):
        self.assertGreaterEqual(alert_metrics(self.df,.3)['tp'],alert_metrics(self.df,.5)['tp'])
