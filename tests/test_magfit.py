import sys
import unittest
from unittest.mock import patch
import numpy as np
from PySide6.QtWidgets import QApplication
from app.core.loader import LogData,Series
from app.core.magfit import AUTO_SOURCE, analyze, analyze_propulsion, analyze_selection, propulsion_system, reference
from app.core.magfit_bank import read_bank
from app.ui.magfit import MagFitPage, bank_description, motor_summary, propulsion_description
from app.core.magfit_earth import field_ned

class TestMagfit(unittest.TestCase):
    def setUp(self):
        self.log = L = LogData()
        t = np.arange(600)/10
        L.duration = t[-1]
        a = np.ones_like(t)
        L.msgs['GPS']=Series(t=t,Lat=a*40,Lng=a*30,Status=a*3)
        L.msgs['ATT']=Series(t=t,Roll=a*0,Pitch=a*0,Yaw=t*30%360)
        field,_ = reference(L,t)
        self.x = 12+10*np.sin(t)
        L.msgs['BAT']=Series(t=t,Curr=self.x)
        L.msgs['MAG']=Series(t=t,**dict(zip(['MagX','MagY','MagZ'],(field+self.x[:,None]*[1,-2,3]).T)))

    def test_auto_skips_static_current(self):
        self.log.msgs['CTUN'] = Series(t=self.log.s('BAT').t,ThO=self.x.copy())
        self.x[:] = 0
        data = analyze_selection(self.log,'MAG',AUTO_SOURCE,0,60)
        self.assertEqual(data['source'],'CTUN.ThO')
        headline, degree, basis = motor_summary(data)
        self.assertIn('Gaz komutu değişirken', headline)
        self.assertNotEqual(degree, 'Belirlenemedi')
        self.assertIn('gaz komutudur', basis)
        self.assertIn('akımı veya ürettiği gücü ölçmez', basis)

    def test_auto_without_varying_motor_data(self):
        self.x[:] = 0
        data = analyze_selection(self.log,'MAG',AUTO_SOURCE,0,60)
        self.assertEqual(data['source'],'')
        self.assertTrue(np.isfinite(data['residual']).all())
        self.assertIn('sabit kaldı veya çok az değişti', motor_summary(data)[2])

    def test_auto_without_motor_input(self):
        del self.log.msgs['BAT']
        data = analyze_selection(self.log, 'MAG', AUTO_SOURCE, 0, 60)
        _, degree, basis = motor_summary(data)
        self.assertEqual(degree, 'Belirlenemedi')
        self.assertIn('akım, devir veya gaz komutu verisi bulunamadı', basis)
        self.assertIn('0 eşleşen örnek / 600 geçerli pusula ölçümü', basis)

    def test_auto_with_sparse_motor_input(self):
        self.x[:580] = np.nan
        data = analyze_selection(self.log, 'MAG', AUTO_SOURCE, 0, 60)
        self.assertEqual(data['source'], '')
        self.assertIn('yeterince örtüşen bir kaynak bulamadı', motor_summary(data)[2])

    def test_fit(self):
        data = analyze(self.log,'MAG','BAT.Curr',0,60)
        np.testing.assert_allclose(data['model'][1],[-1,2,-3],atol=1e-6)
        self.assertLess(data['model'][3],1e-6)

    def test_instanced_compass_without_importing_charts(self):
        self.log.msgs['MAG[1]'] = self.log.msgs.pop('MAG')
        self.log.msgs['XKF4'] = Series(t=np.array([0., 30.]), PI=np.array([0., 1.]))
        self.log.msgs['XKFS[0]'] = Series(t=np.array([0.]), MI=np.array([1.]))
        self.log.msgs['XKFS[1]'] = Series(t=np.array([0.]), MI=np.array([0.]))
        with patch.dict(sys.modules, {'app.core.charts2': None}):
            data = analyze(self.log, 'MAG[1]', 'BAT.Curr', 0, 60)
        self.assertTrue(any('MAG[1] kullanım oranı %50.0' in note for note in data['notes']))

    def test_bank_comparison_uses_full_recording_and_selected_source(self):
        with patch('app.core.magfit_bank.read_bank', wraps=read_bank) as read:
            for start, end in [(1, 60), (0, 59.8)]:
                data = analyze_selection(self.log, 'MAG', AUTO_SOURCE, start, end)
                self.assertIsNotNone(data['model'])
                self.assertIsNone(data['bank_comparison'])
            self.log.truncated = True
            data = analyze_selection(self.log, 'MAG', AUTO_SOURCE, 0, 60)
            self.assertIsNone(data['bank_comparison'])
            read.assert_not_called()
            self.log.truncated = False
            data = analyze_selection(self.log, 'MAG', AUTO_SOURCE, 0, 60)
            self.assertEqual(data['source'], 'BAT.Curr')
            details = bank_description(data['bank_comparison'])
            baseline = read_bank()['Plane|BAT']
            median = f'{100 * baseline.median:.1f}'.replace('.', ',')
            self.assertIn(f'veri kaynağı ailesinde {baseline.n} ayrı log kaydı.', details)
            self.assertIn(f'hata azalması %100,0, arşiv grubunun ortancası %{median}.', details)
            self.assertIn('4. çeyrek', details)
            self.assertIn('ayrı kanıt', details)

    def test_quadplane_bank_uses_logged_enable_and_selected_source(self):
        self.log.msgs['CTUN'] = Series(t=self.log.s('BAT').t, ThO=self.x.copy())
        for vehicle, q_enable, counts in [
            ('Plane', None, (233, 34)), ('Plane', 0, (233, 34)),
            ('Plane', 1.0, (128, 20)), ('Plane', 2.0, (128, 20)),
            ('Plane', 3, (233, 34)), ('Copter', 2, (429, 116)),
        ]:
            self.log.vehicle = vehicle
            if q_enable is None:
                self.log.params.pop('Q_ENABLE', None)
            else:
                self.log.params['Q_ENABLE'] = q_enable
            for source, count in zip(('BAT.Curr', 'CTUN.ThO'), counts):
                with self.subTest(vehicle=vehicle, q_enable=q_enable, source=source):
                    data = analyze_selection(self.log, 'MAG', source, 0, 60)
                    self.assertEqual(data['bank_comparison'].n, count)
                    self.assertEqual(any('VTOL Plane' in note for note in data['notes']),
                                     vehicle == 'Plane' and q_enable in (1, 2))

    def test_ice_with_vtol_auto_is_hybrid(self):
        self.log.params.update(ICE_ENABLE=1, Q_ENABLE=2.0)
        self.assertEqual(propulsion_system(self.log, 'auto', {}, []),
                         ('hybrid', 'ICE_ENABLE=1 ve Q_ENABLE=2'))

    def test_quadplane_bank_label_appears_in_propulsion_details(self):
        self.log.params['Q_ENABLE'] = 2.0
        data = analyze_propulsion(self.log, 'MAG', AUTO_SOURCE, 0, 60,
                                  system='electric', mappings={'lift_current': 'BAT.Curr'})
        _, details = propulsion_description(data)
        self.assertIn('VTOL Plane', ' '.join(details))
        self.assertIn('128 ayrı log kaydı', ' '.join(details))

    def test_details_keep_individual_analysis_for_unsupported_bank_group(self):
        self.log.params['Q_ENABLE'] = 2.0
        self.log.msgs['RPM[1]'] = Series(t=self.log.s('BAT').t, Rpm=self.x.copy())
        groups = {'Plane|RPM': read_bank()['Copter|RPM']}
        with patch('app.core.magfit_bank.read_bank', return_value=groups):
            data = analyze_selection(self.log, 'MAG', 'RPM[1].Rpm', 0, 60)
        self.assertIsNone(data['bank_comparison'])
        np.testing.assert_allclose(data['model'][1], [-1, 2, -3], atol=1e-6)
        self.assertTrue(np.isfinite(data['preview']).any())

        qapp = QApplication.instance() or QApplication([])
        page = MagFitPage()
        try:
            page.log = self.log
            page.render_data(data)
            page.why.click()
            self.assertFalse(page.result.isHidden())
            details = page.result.text()
            _, degree, basis = motor_summary(data)
            self.assertIn(f'Etki derecesi: {degree}', page.summary.text())
            self.assertIn(basis, details)
            self.assertIn('Arşiv karşılaştırması yapılamadı.', details)
            self.assertIn('yeterli referans log kaydı yok', details)
            self.assertNotIn('ayrı log kaydı', details)
            self.assertNotIn('çeyrek', details)
        finally:
            page.close()
            page.deleteLater()
            qapp.processEvents()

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
        data = analyze_selection(self.log, 'MAG', 'BAT.Curr', 0, 60)
        self.assertIsNone(data['model'])
        basis = motor_summary(data)[2]
        self.assertIn('sabit kaldı veya çok az değişti', basis)
        self.assertIn('600 eşleşen örnek', basis)

    def test_no_reference_with_motor_input(self):
        for channel in ('GPS', 'ATT'):
            with self.subTest(channel=channel):
                series = self.log.msgs.pop(channel)
                data = analyze_selection(self.log, 'MAG', 'BAT.Curr', 0, 60)
                self.log.msgs[channel] = series
                _, degree, basis = motor_summary(data)
                self.assertEqual(degree, 'Belirlenemedi')
                self.assertIn('Beklenen manyetik alan hesaplanamadı', basis)
                self.assertIn('GPS', basis)
                self.assertIn('ATT', basis)
                self.assertIn('0 eşleşen örnek', basis)

    def test_count_only_includes_overlapping_valid_samples(self):
        self.x[:500] = np.nan
        self.log.msgs['GPS']['Status'][-10:] = 0
        data = analyze_selection(self.log, 'MAG', 'BAT.Curr', 0, 60)
        _, degree, basis = motor_summary(data)
        self.assertEqual(degree, 'Belirlenemedi')
        self.assertIn('90 eşleşen örnek / 600 geçerli pusula ölçümü', basis)
        self.assertIn('en az 150 eşleşme', basis)

    def test_variation_needed_in_control_section(self):
        self.x[400:] = 12.
        data = analyze_selection(self.log, 'MAG', 'BAT.Curr', 0, 60)
        self.assertIsNone(data['model'])
        self.assertIn('sondaki kontrol bölümünde yeterince değişmedi', motor_summary(data)[2])

    def test_narrow_heading_coverage(self):
        self.log.msgs['ATT']['Yaw'][:] = 0
        data = analyze_selection(self.log, 'MAG', 'BAT.Curr', 0, 60)
        self.assertIsNone(data['model'])
        self.assertIn('sekiz yön diliminin en az altısında', motor_summary(data)[2])

    def test_bad_sensor(self):
        self.log.msgs['MAG']['Health']=np.zeros_like(self.x)
        with self.assertRaises(ValueError):
            analyze(self.log,'MAG','BAT.Curr',0,60)
