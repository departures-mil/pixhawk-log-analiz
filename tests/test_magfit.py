import unittest
import numpy as np
from app.core.loader import LogData,Series
from app.core.magfit import analyze,fit,reference
from app.core.magfit_earth import field_ned

class TestMagfit(unittest.TestCase):
    def setUp(self):
        self.log = L = LogData()
        t = np.arange(600)/10
        a = np.ones_like(t)
        L.msgs['GPS']=Series(t=t,Lat=a*40,Lng=a*30,Status=a*3)
        L.msgs['ATT']=Series(t=t,Roll=a*0,Pitch=a*0,Yaw=t*30%360)
        field,_ = reference(L,t)
        self.x = 12+10*np.sin(t)
        L.msgs['BAT']=Series(t=t,Curr=self.x)
        L.msgs['MAG']=Series(t=t,**dict(zip(['MagX','MagY','MagZ'],(field+self.x[:,None]*[1,-2,3]).T)))

    def test_auto_skips_static_current(self):
        from app.core.magfit import analyze_selection, AUTO_SOURCE
        self.log.msgs['CTUN'] = Series(t=self.log.s('BAT').t,ThO=self.x.copy())
        self.x[:] = 0
        data = analyze_selection(self.log,'MAG',AUTO_SOURCE,0,60)
        self.assertEqual(data['source'],'CTUN.ThO')

    def test_auto_without_motor_data(self):
        from app.core.magfit import analyze_selection, AUTO_SOURCE
        self.x[:] = 0
        data = analyze_selection(self.log,'MAG',AUTO_SOURCE,0,60)
        self.assertEqual(data['source'],'')
        self.assertTrue(np.isfinite(data['residual']).all())

    def test_fit(self):
        data = analyze(self.log,'MAG','BAT.Curr',0,60)
        np.testing.assert_allclose(data['model'][1],[-1,2,-3],atol=1e-6)
        self.assertLess(data['model'][3],1e-6)

    def test_yaw(self):
        n,e,d=field_ned(40,30)
        v,_=reference(self.log,np.array([3.]))
        np.testing.assert_allclose(v[0],[e,-n,d])

    def test_missing(self):
        del self.log.msgs['GPS']
        data=analyze(self.log,'MAG','',1,20)
        self.assertIsNone(data['model'])
        self.assertTrue(np.isnan(data['ref']).all())
        with self.assertRaises(ValueError):
            analyze(self.log,'MAG','',15,10)

    def test_steady(self):
        self.x[:]=1
        self.assertIsNone(analyze(self.log,'MAG','BAT.Curr',0,60)['model'])

    def test_bad_sensor(self):
        self.log.msgs['MAG']['Health']=np.zeros_like(self.x)
        with self.assertRaises(ValueError):
            analyze(self.log,'MAG','BAT.Curr',0,60)
