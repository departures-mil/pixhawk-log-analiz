from types import SimpleNamespace

import numpy as np
import pytest

from app.core.loader import LogData, Series
from app.core.mpassistant import graph_fields, phase_query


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
