import unittest

from model import DISTRICTS, YEARS, choose, fit_table, summarize, trend


class ModelTests(unittest.TestCase):
    def test_inclusive_cutoff_and_earliest_tie(self):
        candidates = {'2014-07': 95, '2014-04': 94.9999, '2014-05': 95}
        self.assertEqual(choose(candidates), '2014-05')
        self.assertIsNone(choose({'2014-05': 94.99999}))

    def test_actual_radiance_mask_controls_eligibility(self):
        self.assertEqual(summarize(95, 95, 100, 285), (95, 95, 3))
        self.assertEqual(summarize(96, 94, 100, 282), (96, 94, None))
        with self.assertRaises(ValueError):
            summarize(95, 99, 100, 285)

    def test_fit_rejects_an_ineligible_may(self):
        rows = [dict(bps=b, seri='mei_tetap', tahun=y, bulan=f'{y}-05',
                     avg_rad_nw_cm2_sr=3, status='lolos')
                for b in DISTRICTS for y in YEARS]
        self.assertEqual([r['n'] for r in fit_table(rows)], [12, 13, 12, 13])
        rows[6].update(avg_rad_nw_cm2_sr='', status='radiansi_di_bawah_95')
        with self.assertRaisesRegex(ValueError, '3313.*2020'):
            fit_table(rows)

    def test_centered_linear_fit_and_constant_series(self):
        result = trend([(2014, 2), (2016, 6), (2020, 14)])
        self.assertEqual(result['n'], 3)
        self.assertAlmostEqual(result['slope_per_year'], 2)
        self.assertAlmostEqual(result['r2'], 1)
        self.assertIsNone(trend([(2014, 4), (2016, 4)])['r2'])
        with self.assertRaises(ValueError):
            trend([(2014, 4), (2014, 5)])


if __name__ == '__main__':
    unittest.main()
