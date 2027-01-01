from django.test import SimpleTestCase

from reviews.stats import average, decompose, rate, score


class RateTest(SimpleTestCase):
    def test_known_value(self):
        self.assertEqual(rate(5, 10), {'count': 5, 'total': 10, 'rate': 50.0, 'low': 23.7, 'high': 76.3})

    def test_edges(self):
        self.assertIsNone(rate(0, 0)['rate'])
        self.assertEqual((rate(0, 10)['low'], rate(10, 10)['high']), (0.0, 100.0))


class AverageTest(SimpleTestCase):
    def test_each_game_counts_the_same(self):
        result = average([rate(900, 1000), rate(1, 10), rate(0, 0)])  # 90% (88.0~91.7), 10% (1.8~40.4)
        self.assertEqual((result['count'], result['total'], result['rate']), (901, 1010, 50.0))  # 합치면 89.2%
        self.assertEqual((result['low'], result['high']), (45.8, 65.2))  # 손으로 계산한 값

    def test_one_or_no_game(self):
        self.assertEqual(average([rate(5, 10)]), rate(5, 10))
        self.assertIsNone(average([rate(0, 0)])['rate'])

    def test_stays_between_0_and_100(self):
        self.assertEqual((average([rate(0, 5)] * 3)['low'], average([rate(5, 5)] * 3)['high']), (0.0, 100.0))


class DecomposeTest(SimpleTestCase):
    def test_parts_add_up_to_change(self):
        result = decompose({'가': (5, 20), '나': (60, 80)}, {'가': (8, 40), '나': (24, 60)})
        self.assertEqual(result['change'], -33.0)  # 65% → 32%
        first = result['groups'][0]
        self.assertEqual((first['by_rate'], first['by_share']), (-1.5, -5.2))  # 손으로 계산한 값
        self.assertAlmostEqual(sum(g['change'] for g in result['groups']), result['change'], places=1)

    def test_only_share_changed(self):
        result = decompose({'가': (0, 10), '나': (90, 90)}, {'가': (0, 50), '나': (50, 50)})
        self.assertEqual([g['by_rate'] for g in result['groups']], [0, 0])
        self.assertEqual(result['change'], -40.0)

    def test_empty_group_and_period(self):
        result = decompose({'가': (0, 0), '나': (8, 10)}, {'가': (1, 5), '나': (4, 5)})
        self.assertAlmostEqual(sum(g['change'] for g in result['groups']), result['change'], places=1)
        self.assertIsNone(decompose({'가': (0, 0)}, {'가': (1, 2)}))


class ScoreTest(SimpleTestCase):
    def test_counts_only_shared_reviews(self):
        predicted = {1: {'combat'}, 2: {'combat'}, 3: set(), 9: {'combat'}}
        gold = {1: {'combat'}, 2: set(), 3: {'combat'}}
        result = score(predicted, gold, ['combat', 'bug'])
        combat, bug = result['attributes']
        self.assertEqual(result['compared'], 3)
        self.assertEqual((combat['precision']['rate'], combat['recall']['rate'], combat['f1']), (50.0, 50.0, 50.0))
        self.assertIsNone(bug['f1'])
