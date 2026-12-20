from types import SimpleNamespace

import numpy as np
import pytest

from app.core.loader import LogData, Series
from app.core.mpassistant import gps_status, graph_fields, is_gps_status, is_takeoff_count, phase_query, unpack_model_answer


@pytest.mark.parametrize(('question', 'expected'), [
    ('Yüksekliği göster', ['POS.RelHomeAlt']),
    ('POS - RelAltHome', ['POS.RelHomeAlt']),
    ('Deniz seviyesine göre yükseklik', ['POS.Alt']),
    ('POS.RelOriginAlt çiz', ['POS.RelOriginAlt']),
    ('Hava hızı ve batarya akımını göster', ['ARSP.Airspeed', 'BAT.Curr']),
    ('BAT[1].Curr çiz', ['BAT[1].Curr']),
    ('İniş ne zaman?', ['POS.RelHomeAlt', 'ARSP.Airspeed']),
])
def test_question_selects_matching_real_series(question, expected):
    log = LogData()
    times = np.array([0.0, 1.0])
    for message, names in {
        'POS': ('Alt', 'RelHomeAlt', 'RelOriginAlt'),
        'ARSP': ('Airspeed',),
        'BAT': ('Curr', 'Volt'),
        'BAT[1]': ('Curr',),
    }.items():
        log.msgs[message] = Series(t=times, **dict.fromkeys(names, times))
    assert graph_fields(SimpleNamespace(L=log), question) == expected


@pytest.mark.parametrize('question', ['İniş ne zaman?', 'iniş ne zaman?', 'When was landing?', 'متى الهبوط؟'])
def test_landing_question_recognizes_phase(question):
    assert phase_query(question) == ['landing']


@pytest.mark.parametrize(('question', 'expected'), [
    ('Kaç adet kalkış var?', True),
    ('Kaç kalkış yapıldı ve saatleri nedir?', True),
    ('Kalkış saat kaçta?', False),
    ('How many takeoffs?', True),
])
def test_only_takeoff_counts_use_the_count_answer(question, expected):
    assert is_takeoff_count(question) is expected


def test_model_chart_fields_are_validated_against_the_current_log():
    log = LogData()
    log.msgs['POS'] = Series(t=np.array([1.0]), RelHomeAlt=np.array([2.0]))
    answer, fields = unpack_model_answer(SimpleNamespace(L=log),
                                        'Answer.\nGRAPH_FIELDS: POS.RelHomeAlt, BAT[1].Curr')
    assert answer == 'Answer.'
    assert fields == ['POS.RelHomeAlt']


def test_gps_status_uses_in_flight_samples_for_each_receiver():
    log = LogData()
    t = np.array([0., 1., 2., 3.])
    log.msgs['GPS'] = log.msgs['GPS[0]'] = Series(t=t, Status=np.array([0., 3., 2., 1.]),
                                                  NSats=np.array([0., 15., 10., 2.]),
                                                  HDop=np.array([99., 1., 1.9, 8.]))
    log.msgs['GPS[1]'] = Series(t=t, Status=np.array([1., 3., 6., 1.]))
    a = SimpleNamespace(L=log, flights=[(1., 2.)])
    assert is_gps_status('GPS durumu nasıl?') and not is_gps_status('GPS hızı ne?')
    assert not is_gps_status('GPS neden koptu?')
    assert graph_fields(a, 'GPS durumu nasıl?') == ['GPS[0].Status', 'GPS[0].NSats', 'GPS[0].HDop', 'GPS[1].Status']
    answer = gps_status(a, 'tr')
    assert '1/2' in answer and '2/2' in answer and '10–15' in answer and 'max 1.90' in answer
    assert '99' not in answer


def test_lm_studio_reports_timeout_and_successful_fallback(monkeypatch):
    from io import BytesIO
    import json
    from app.core import mpassistant

    primary, fallback = 'qwen/qwen3-32b', 'qwen3.5-9b'
    monkeypatch.setattr(mpassistant, '_local_config', lambda: {
        'tasks': {'mission_planner': [primary, fallback]},
    })
    monkeypatch.setattr(mpassistant, 'context', lambda *_: {
        'requested_fields': [], 'available_fields': {}, 'events': [], 'modes': [], 'tracking': [],
    })

    def response(value):
        return BytesIO(json.dumps(value).encode())

    def open_request(request, timeout):
        if isinstance(request, str):
            if request.endswith('/api/v1/models'):
                return response({'models': [{'key': primary, 'loaded_instances': ['active']}]})
            return response({'data': [{'id': primary}, {'id': fallback}]})
        if json.loads(request.data)['model'] == primary:
            raise TimeoutError
        return response({'model': fallback, 'choices': [{'message': {'content': 'Log özeti'}}]})

    monkeypatch.setattr(mpassistant, 'build_opener', lambda *_: SimpleNamespace(open=open_request))
    stages = []
    answer = mpassistant.local_answer(None, 'Logu özetle', 'tr', (), report=lambda *stage: stages.append(stage))
    assert answer == ('Log özeti', fallback)
    assert stages == [('checking',), ('waiting', primary), ('timeout', primary), ('loading', fallback)]
