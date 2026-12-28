import re

import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from app.core import magfit as mf
from app.core.loader import LogData, Series
from app.core.logcut import crop
from app.ui.magfit import MagFitPage


@pytest.fixture
def recording():
    log = LogData()
    log.path = 'magfit-integration.bin'
    t = np.arange(900) / 10
    log.duration = t[-1]
    ones = np.ones_like(t)
    log.msgs['GPS'] = Series(t=t, Lat=40*ones, Lng=30*ones, Status=3*ones)
    log.msgs['ATT'] = Series(t=t, Roll=0*ones, Pitch=0*ones, Yaw=t*30 % 360)
    field, _ = mf.reference(log, t)
    current = 15 + 8*np.sin(t)
    log.msgs['BAT'] = Series(t=t, Curr=current)
    log.msgs['MAG'] = Series(t=t, MagX=field[:, 0] + current, MagY=field[:, 1] - 2*current,
                            MagZ=field[:, 2] + 3*current)
    # This command would also fit, but is not a measured signal.
    log.msgs['CTUN'] = Series(t=t, ThO=current / 30)
    return log


@pytest.fixture
def page(monkeypatch):
    monkeypatch.setenv('QT_QPA_PLATFORM', 'offscreen')
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr('app.ui.magfit.run_bg', lambda fn, on_done, **_: on_done(fn()))
    widget = MagFitPage()
    yield widget
    widget.close()
    widget.deleteLater()
    app.processEvents()


@pytest.mark.parametrize('vehicle', ['Copter', 'Rover'])
def test_automatic_page_compares_archive_without_form_or_mapping(page, recording, vehicle):
    recording.vehicle = vehicle
    page.bind(recording)

    assert 'Motor etkisi değerlendirilemedi' in page.summary.text()
    assert 'Gözlemsel karşılaştırma • BAT.Curr' in page.summary.text()
    assert 'Etki derecesi:' not in page.summary.text()
    assert '#126448' not in page.summary.styleSheet()
    assert 'Grafik kaynağı: BAT.Curr' in page.result.text()
    assert 'Arşiv karşılaştırması •' in page.result.text()


@pytest.mark.parametrize('params', [{}, {'Q_ENABLE': 1, 'ICE_ENABLE': 1}])
def test_unmapped_plane_uses_observational_comparison_only_for_whole_log(page, recording, params):
    recording.params.update(params)
    page.bind(recording)

    assert 'Gözlemsel karşılaştırma • BAT.Curr' in page.summary.text()
    assert 'herhangi bir motora veya itki koluna atanmadı' in page.summary.text()
    assert 'Arşiv karşılaştırması •' in page.result.text()
    assert ('VTOL Plane arşiv grubu' in page.result.text()) == bool(params)

    page.start.setValue(1)
    page.refresh()
    assert 'Gözlemsel karşılaştırma • BAT.Curr' in page.summary.text()
    selected, full = page.result.text().split('Orijinal kaydın tamamı', 1)
    assert 'Arşiv karşılaştırması •' not in selected
    assert 'Arşiv karşılaştırması •' in full
    t = recording.s('MAG').t
    recording.msgs['RPM'] = Series(t=t, rpm1=2500 + 300*np.sin(t))
    recording.msgs['BAT']['Curr'][:] = 15
    page.bind(recording)
    assert 'Gözlemsel karşılaştırma • RPM.rpm1' in page.summary.text()
    del recording.msgs['RPM']
    page.refresh()
    assert 'Gözlemsel karşılaştırma • BAT.Curr' in page.summary.text()
    assert 'Kaynak değeri sabit kaldı' in page.summary.text()
    assert 'Grafik kaynağı: CTUN.ThO' not in page.result.text()


def test_short_crop_keeps_full_mapped_fit_out_of_selected_rating_and_plot(page, recording):
    cut = crop(recording, 15, 20)
    page.bind(cut)
    page.system.setCurrentIndex(page.system.findData('electric'))
    control = page.mappings['lift_current']
    control.setCurrentIndex(control.findData('BAT.Curr'))
    page.refresh()

    selected, full = page.summary.text().split('Orijinal kaydın tamamı', 1)
    assert 'T+15.00–20.00 s' in selected
    assert 'Motor etkisi değerlendirilemedi' in selected
    assert 'Üç veri aynı anda çok az kez' in selected
    assert 'T+0.00–89.90 s' in full
    assert re.search(r'Etki derecesi: (Az|Orta|Çok)', full)
    assert '#126448' not in page.summary.styleSheet()
    residual_lines = page.canvas.figure.axes[-1].lines
    assert len(residual_lines) == 2  # Selected raw residual and peak marker.
    assert max(residual_lines[0].get_xdata()) <= 5


def test_full_evidence_displays_when_the_crop_has_no_mag_samples(page, recording):
    mag = recording.s('MAG')
    recording.msgs['MAG'] = Series({column: values[100:] for column, values in mag.items()})
    page.bind(crop(recording, 0, 5))

    selected, full = page.summary.text().split('Orijinal kaydın tamamı', 1)
    assert '0 geçerli MAG örneği' in selected
    assert 'Kayıtlı kaynakla ilişki görüldü' in full
    assert not len(page.canvas.figure.axes[-1].lines[0].get_xdata())


def test_incomplete_original_is_not_reported_as_full(page, recording):
    recording.truncated = True
    page.bind(recording)
    page.end.setValue(5)
    page.refresh()

    assert 'Okuma tamamlanmadığı için' in page.summary.text()
    assert 'Orijinal kaydın tamamı •' not in page.summary.text()


def test_petrol_avionics_current_and_throttle_remain_graph_context(page, recording):
    recording.params.update(ICE_ENABLE=1, Q_ENABLE=0)
    page.bind(recording)
    assert 'Grafik kaynağı: CTUN.ThO' in page.result.text()

    for source in ('CTUN.ThO', 'BAT.Curr'):
        page.source.setCurrentText(source)
        page.refresh()
        assert f'Grafik kaynağı: {source}' in page.result.text()
        assert 'yardımcı elektrik devresi' in page.summary.text()
        assert 'Arşiv karşılaştırması' not in page.result.text()
        assert 'Gözlemsel karşılaştırma' not in page.summary.text()
        assert len(page.canvas.figure.axes[-1].lines) == 2  # Raw residual and peak marker.

    t = recording.s('MAG').t
    recording.msgs['RPM'] = Series(t=t, rpm1=2500 + 300*np.sin(t))
    page.bind(recording)
    page.source.setCurrentText(mf.AUTO_SOURCE)
    page.refresh()
    assert 'Gözlemsel karşılaştırma • RPM.rpm1' in page.summary.text()
    assert 'Bu kol için doğrulanmış ölçüm kanalı yok' in page.summary.text()


def test_hybrid_page_rates_matched_branch_and_explains_unrated_branch(page, recording):
    recording.params.update(ICE_ENABLE=1, Q_ENABLE=1, ICE_RPM_CHAN=1)
    t = recording.s('MAG').t
    recording.msgs['RPM'] = Series(t=t, rpm1=np.full_like(t, 2500))
    page.bind(recording)
    control = page.mappings['lift_current']
    control.setCurrentIndex(control.findData('BAT.Curr'))
    page.refresh()

    electrical, petrol = page.summary.text().split('Benzinli itici', 1)
    assert 'Elektrikli kaldırma' in electrical
    assert re.search(r'BAT\.Curr.*Etki derecesi: (Az|Orta|Çok)', electrical)
    assert 'RPM.rpm1' in petrol
    assert 'kaynak değeri sabit kaldı' in petrol.lower()
    assert 'Manyetik koruma: Değişim gerekliliği bu kayıttan belirlenemedi' in petrol
