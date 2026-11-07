"""Original-Player scoring/session rules (docs/PLAYER-SCORING-RULES.md), synthetic inputs only."""
import tempfile
import unittest
from pathlib import Path
from exam_engine import (player_score, player_section_percent, player_item_correct,
                         player_passed, player_time_limit, PLAYER_TIME_LIMIT_RANGE)
from native_study import practice_exam
from vce_container import read_container
from test_vce_container import fixture


class PlayerScoreTests(unittest.TestCase):
    def test_weighted_by_item_points(self):
        # 1 of 1 point + 0 of 3 points -> 1/4 -> 250, not 1/2 of the items.
        self.assertEqual(player_score([(1, 1, False), (0, 3, False)]), 250)
        self.assertEqual(player_score([(2, 2, False), (3, 3, False)]), 1000)

    def test_round_half_to_even(self):
        # 1/16 * 1000 = 62.5 -> 62; 3/16 * 1000 = 187.5 -> 188.
        self.assertEqual(player_score([(1, 1, False)] + [(0, 1, False)] * 15), 62)
        self.assertEqual(player_score([(1, 1, False)] * 3 + [(0, 1, False)] * 13), 188)
        # 1/3 * 1000 = 333.33 -> 333 (ordinary rounding away from ties).
        self.assertEqual(player_score([(1, 1, False), (0, 1, False), (0, 1, False)]), 333)

    def test_no_points_scores_zero(self):
        self.assertEqual(player_score([]), 0)
        self.assertEqual(player_score([(0, 0, False)]), 0)

    def test_excluded_item_keeps_points_but_not_earned(self):
        # Flag +0x28: points still count toward the total, earned does not.
        self.assertEqual(player_score([(1, 1, True), (1, 1, False)]), 500)

    def test_section_percent(self):
        self.assertEqual(player_section_percent([(1, 1, False), (0, 1, False)]), 50)
        self.assertEqual(player_section_percent([(1, 8, False)]), 12)  # 12.5 -> 12
        self.assertEqual(player_section_percent([]), -1)

    def test_item_correct_and_pass(self):
        self.assertTrue(player_item_correct(2, 2))
        self.assertFalse(player_item_correct(1, 2))
        self.assertTrue(player_passed(800, 800))
        self.assertFalse(player_passed(799, 800))

    def test_time_limit_range(self):
        self.assertEqual(PLAYER_TIME_LIMIT_RANGE, (1, 999))
        self.assertEqual(player_time_limit(1), 1)
        self.assertEqual(player_time_limit(999), 999)
        for bad in (0, 1000, -5, None, 90.0, '90', True):
            self.assertIsNone(player_time_limit(bad))


class NativeTimeLimitTests(unittest.TestCase):
    def setUp(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'original.vce'
            path.write_bytes(fixture())
            self.container = read_container(path)

    def test_header_time_limit_is_used_when_in_range(self):
        self.assertEqual(self.container['metadata']['time_limit_minutes'], 30)
        self.container['metadata']['time_limit_minutes'] = 120
        exam, _ = practice_exam(self.container, 'source-id')
        self.assertEqual(exam['time_limit_minutes'], 120)

    def test_out_of_range_header_falls_back_to_default(self):
        for bad in (0, 1000, 0xFFFFFFFF):
            self.container['metadata']['time_limit_minutes'] = bad
            exam, _ = practice_exam(self.container, 'source-id')
            self.assertEqual(exam['time_limit_minutes'], 30)


if __name__ == '__main__':
    unittest.main()
