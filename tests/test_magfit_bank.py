import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.core.magfit_bank import compare_model, parse_bank, read_bank


GROUP = {'n': 25, 'q25': .125, 'median': .25, 'q75': .5}


def bank_document(groups):
    return json.dumps({'schema': 1, 'groups': groups})


class TestMagfitBank(unittest.TestCase):
    def test_only_measured_quadplane_source_families_are_eligible(self):
        groups = parse_bank(bank_document({f'QuadPlane|{family}': GROUP
                                           for family in ('BAT', 'CTUN', 'RPM')}))
        self.assertEqual(set(groups), {'QuadPlane|BAT', 'QuadPlane|CTUN'})

    def test_quartiles_include_negative_improvement_and_boundary_ties(self):
        groups = parse_bank(bank_document({'Copter|BAT': GROUP}))
        for after, expected in [(10, 1), (7, 2), (6, 3), (4, 4), (0, 4)]:
            with self.subTest(after=after):
                result = compare_model('Copter', 'BAT[1].Curr', (None, None, 8, after), groups)
                self.assertEqual(result.quartile, expected)
                self.assertEqual(result.current, (8 - after) / 8)
                self.assertEqual(result.n, 25)
                self.assertEqual(result.median, .25)

    def test_comparison_requires_matching_group_and_usable_errors(self):
        groups = parse_bank(bank_document({'Plane|CTUN': GROUP, 'Rover|RPM': GROUP}))
        model = (None, None, 8, 7)
        for vehicle, source in [('Plane', 'CTUN.ThO'), ('Rover', 'RPM[2].Rpm')]:
            self.assertIsNotNone(compare_model(vehicle, source, model, groups))
        for vehicle, source in [('Copter', 'CTUN.ThO'), ('Plane', 'VIBE.VibeX'), ('Rover', 'CTUN.ThO')]:
            self.assertIsNone(compare_model(vehicle, source, model, groups))
        for before, after in [(0, 0), (-1, 0), (1, -1), (float('nan'), 0), (1, float('inf'))]:
            self.assertIsNone(compare_model('Plane', 'CTUN.ThO', (None, None, before, after), groups))
        self.assertIsNone(compare_model('Plane', 'CTUN.ThO', None, groups))

    def test_invalid_groups_do_not_hide_valid_groups(self):
        bad_groups = [[], {}, dict(GROUP, n=19), dict(GROUP, n=25.0), dict(GROUP, n=True),
                      dict(GROUP, q25='0.1'), dict(GROUP, q25=True), dict(GROUP, q25=.75),
                      dict(GROUP, median=float('nan')), dict(GROUP, q75=float('inf')),
                      dict(GROUP, q75=1.01), dict(GROUP, q25=-(10**400))]
        for group in bad_groups:
            with self.subTest(group=group):
                groups = parse_bank(bank_document({'Copter|BAT': group, 'Plane|RPM': dict(GROUP, n=20),
                                                  'Heli|BAT': GROUP, 'Rover|VIBE': GROUP}))
                self.assertEqual(set(groups), {'Plane|RPM'})
                self.assertEqual(groups['Plane|RPM'].n, 20)
        for document in ('', '[]', '{}', '{"schema": 1, "groups": []}', '{"schema": true, "groups": {}}',
                         json.dumps({'schema': 2, 'groups': {'Copter|BAT': GROUP}})):
            self.assertEqual(parse_bank(document), {})

    def test_missing_file_and_cached_reads(self):
        path = Path('mock-magfit-bank.json')
        stat = SimpleNamespace(st_mtime_ns=1, st_size=100)
        with patch.object(Path, 'stat', side_effect=FileNotFoundError):
            self.assertEqual(read_bank(path), {})
        with (patch.object(Path, 'stat', return_value=stat),
              patch.object(Path, 'read_text', return_value=bank_document({'Copter|BAT': GROUP})) as read):
            first = read_bank(path)
            self.assertIs(read_bank(path), first)
            read.assert_called_once_with(encoding='utf-8')
            stat.st_mtime_ns += 1
            read.return_value = bank_document({})
            self.assertEqual(read_bank(path), {})
            self.assertEqual(read.call_count, 2)

