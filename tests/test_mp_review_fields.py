from types import SimpleNamespace

import numpy as np
import pytest

from app.core.loader import LogData, Series
from app.core.mpassistant import graph_fields, is_takeoff_count, phase_query, unpack_model_answer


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
