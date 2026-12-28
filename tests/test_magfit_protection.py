import unittest
import numpy as np
from app.core.chart_status import protection_assessment

class ProtectionTest(unittest.TestCase):
    def setUp(self):
        time=np.arange(600)/10
        self.data=dict(t=time,x=np.where((time%10)<5,4.,24.),ref=np.tile([500.,0,0],(600,1)),residual=np.full(600,50.),model=(np.zeros(3),np.array([5.,0,0]),90.,25.))

    def status(self, source='BAT[0].Curr'):
        return protection_assessment(self.data,source)[0]

    def test_investigate(self):
        self.assertEqual(self.status(),'KORUMA DÜZENİNİ İNCELETİN')

    def test_quiet(self):
        self.data['model']=(np.zeros(3),np.zeros(3),20.,20.)
        self.assertEqual(self.status(),'DEĞİŞİM İÇİN BULGU YOK')

    def test_static(self):
        self.data['x'][:]=0
        self.assertIn('YETERSİZ',self.status())

    def test_proxy(self):
        self.assertIn('YETERSİZ',self.status('CTUN.ThO'))

    def test_unrepeated(self):
        self.data['x'][:300]=1
        self.data['x'][300:]=10
        self.assertIn('YETERSİZ',self.status())

    def test_unexplained(self):
        self.data['residual'][:]=400
        self.data['model']=(np.zeros(3),np.zeros(3),300.,298.)
        self.assertEqual(self.status(),'NEDENİ DOĞRULAYIN')
