import unittest
from types import SimpleNamespace
import numpy as np
from app.ui.magfit import peak_description, result_card

class TestResultCard(unittest.TestCase):
    def test_peak(self):
        data = dict(t=[0,60.125,120], residual=np.array([np.nan,583.,17.]))
        for clock,expected in [(0,'1970-01-01 00:00:00.000 UTC'),(None,'GPS saati kaydedilmemiş')]:
            text = peak_description(data,SimpleNamespace(unix_at=lambda t:clock))
            self.assertIn('583.0 mG',text)
            self.assertIn('1 dk 00,125 sn',text)
            self.assertIn(expected,text)

    def test_missing(self):
        text = peak_description(dict(residual=[np.nan]),None)
        self.assertIn('bulunmuyor',text)
        self.assertEqual(result_card(text,'a','b').count('<b>'),3)
