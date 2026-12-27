from datetime import datetime, timedelta, timezone

from django.test import TestCase, override_settings

from reviews.models import DailyCount, Label, LabelRun, Review

GAME = '/api/games/1962700/'
ORIGINAL = '원문이 밖으로 나가면 안 됨'
KST = timezone(timedelta(hours=9))  # 설정에 기대지 않고 한국 시간을 직접 정한다


class ApiTest(TestCase):
    fixtures = ['base']

    @classmethod
    def setUpTestData(cls):
        # (번호, 작성 시각, 추천, 수정했나, 단어로 찾은 불만, 사람이 적은 불만)
        rows = [
            (1, '2026-05-17 23:59:59', True, False, ['combat'], ['combat', 'bug']),
            (2, '2026-05-18 00:00:00', False, False, ['developer'], []),
            (3, '2026-05-20 23:59:59', False, True, ['combat', 'developer'], ['combat']),
            (4, '2026-05-21 00:00:00', True, False, [], ['combat']),
            (5, '2026-05-15 09:00:00', True, False, [], None),
        ]
        cls.keyword = LabelRun.objects.create(name='단어', kind='keyword')
        cls.keyword.attributes.set(['combat', 'developer'])
        cls.gold = LabelRun.objects.create(name='정답', kind='human')
        cls.gold.attributes.set(['combat', 'developer', 'bug'])
        for number, created, recommended, edited, words, human in rows:
            created = datetime.fromisoformat(created).replace(tzinfo=KST)
            review = Review.objects.create(
                review_id=number, game_id=1962700, language='koreana', text=ORIGINAL, recommended=recommended, created_at=created,
                updated_at=created.replace(month=6) if edited else created, playtime_hours=1, early_access=True,
                steam_purchase=True, received_free=False, refunded=False, votes_up=0)
            Label.objects.create(run=cls.keyword, review=review).attributes.set(words)
            if human is not None:
                Label.objects.create(run=cls.gold, review=review).attributes.set(human)
        DailyCount.objects.create(game_id=1962700, language='english', date='2026-05-15', total=10, positive=9, collected_on='2026-12-26')

    def get(self, url, status=200, **params):
        response = self.client.get(url, params)
        self.assertEqual(response.status_code, status, response.content.decode())
        return response.json()

    def test_lists(self):
        game, = self.get('/api/games/')
        self.assertEqual([p['name'] for p in game['periods']], ['출시 직후', '논란', '사과 후', '6월 이후'])
        self.assertEqual(len(game['events']), 9)
        self.assertEqual(len(self.get('/api/attributes/')), 9)
        self.assertEqual([r['label_count'] for r in self.get('/api/runs/')], [5, 4])

    def test_period_uses_korean_time(self):
        self.assertEqual([p['total'] for p in self.get(GAME + 'periods/')], [2, 2, 1, 0])
        self.assertEqual([p['total'] for p in self.get(GAME + 'periods/', unedited=1)], [2, 1, 1, 0])

    def test_daily(self):
        language, = self.get(GAME + 'daily/', language='english,japanese')
        self.assertEqual(language['days'][0]['rate'], 90.0)

    def test_attribute_stats(self):
        controversy = self.get(GAME + 'attributes/', run=self.keyword.pk)[1]
        combat, developer = controversy['attributes']
        self.assertEqual((controversy['total'], combat['mentioned']['count'], developer['mentioned']['count']), (2, 1, 2))
        self.assertEqual(developer['recommended']['rate'], 0.0)

    def test_change(self):
        params = {'run': self.keyword.pk, 'a': 'combat', 'b': 'developer', 'from': 1, 'to': 2}
        result = self.get(GAME + 'change/', **params)
        self.assertEqual(result['change'], -100.0)
        self.assertEqual([g['after']['total'] for g in result['groups']], [0, 1, 1, 0])
        self.get(GAME + 'change/', 400, **params | {'b': 'combat'})
        self.get(GAME + 'change/', 400, **params | {'b': 'bug'})  # 이 결과에서 살펴보지 않은 속성
        self.get(GAME + 'change/', 400, **params | {'to': 4})     # 리뷰가 없는 기간

    def test_score_compares_only_checked_attributes(self):
        result = self.get(f'/api/runs/{self.keyword.pk}/score/', gold=self.gold.pk)
        self.assertEqual(result['compared'], 4)
        self.assertEqual([a['attribute'] for a in result['attributes']], ['combat', 'developer'])
        combat = result['attributes'][0]
        self.assertEqual((combat['precision']['count'], combat['precision']['total'], combat['recall']['total']), (2, 2, 3))
        self.get(f'/api/runs/{self.gold.pk}/score/', 400, gold=self.keyword.pk)  # 정답은 사람이 한 것만

    def test_unsure_labels_are_left_out(self):
        self.gold.labels.filter(review_id=4).update(unsure=True)
        result = self.get(f'/api/runs/{self.keyword.pk}/score/', gold=self.gold.pk)
        self.assertEqual((result['compared'], result['gold_unsure']), (3, 1))
        self.assertEqual(self.get(GAME + 'attributes/', run=self.gold.pk)[2]['total'], 0)

    def test_reviews_hide_text_by_default(self):
        response = self.client.get(GAME + 'reviews/')
        self.assertNotIn(ORIGINAL, response.content.decode())
        self.assertEqual(response.json()['count'], 5)
        with override_settings(SHOW_REVIEW_TEXT=True):
            self.assertEqual(self.get(GAME + 'reviews/')['results'][0]['text'], ORIGINAL)

    def test_review_filters(self):
        found = self.get(GAME + 'reviews/', period=2, recommended=0, run=self.keyword.pk, attribute='combat')
        self.assertEqual([r['review_id'] for r in found['results']], [3])

    def test_wrong_conditions(self):
        self.get('/api/games/1/periods/', 404)
        self.get(GAME + 'periods/', 400, unedited='yes')
        self.get(GAME + 'attributes/', 400)
        self.get(GAME + 'attributes/', 400, run='abc')
        self.get(GAME + 'reviews/', 400, period=999)
        self.get(GAME + 'reviews/', 400, attribute='combat')

    def test_read_only(self):
        for method in (self.client.post, self.client.put, self.client.delete):
            self.assertEqual(method('/api/games/').status_code, 405)
