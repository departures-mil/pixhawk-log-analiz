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

    def test_degree_needs_supported_model(self):
        from app.ui.magfit import motor_summary
        data=dict(source='BAT.Curr', x=np.tile([0.,20.],100),ref=np.tile([500.,0.,0.],(200,1)),residual=np.ones(200), model=None)
        self.assertEqual(motor_summary(data)[1],'Belirlenemedi')
        for slope, expected in [(1,'Az'),(5,'Orta'),(10,'Çok')]:
            data['model']=(0,np.array([slope,0,0]),60,20)
            self.assertEqual(motor_summary(data)[1],expected)
        data['model']=(0,np.array([10,0,0]),60,48)
        _, degree, basis = motor_summary(data)
        self.assertEqual(degree,'Belirlenemedi')
        self.assertIn('daha önce görmediği son üçte birde',basis)
        self.assertIn('60.0 mG',basis)
        self.assertIn('48.0 mG',basis)
        self.assertIn('%20',basis)
        self.assertIn('200 eşleşen örnek',basis)

        data['source'] = 'CTUN.ThO'
        self.assertIn('gaz komutudur',motor_summary(data)[2])
