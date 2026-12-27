import json
import tempfile
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from reviews.management.commands.export_dashboard import CODES, GOLDS, RUNS
from reviews.models import Attribute, DailyCount, Label, LabelRun, Review

ORIGINAL = '원문이 밖으로 나가면 안 됨'
FIRST_ID = 987654321000  # 다른 숫자와 우연히 겹치지 않는 번호
KST = timezone(timedelta(hours=9))


def keys(value):
    """안쪽까지 모든 열 이름"""
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in keys(v)}
    return {k for v in value for k in keys(v)} if isinstance(value, list) else set()


class ExportTest(TestCase):
    fixtures = ['base']

    @classmethod
    def setUpTestData(cls):
        # (작성일, 추천, 분류한 불만, 확정한 정답, 혼자 적은 정답)
        rows = [
            ('2026-05-15', True, [], [], []),
            ('2026-05-16', True, ['combat'], ['combat'], []),
            ('2026-05-17', True, [], [], []),
            ('2026-05-18', False, ['combat', 'developer'], ['combat'], ['combat']),
            ('2026-05-19', False, ['developer'], ['developer', 'fun'], ['fun']),
            ('2026-05-20', True, [], [], []),
        ]
        cls.runs = {name: LabelRun.objects.create(name=name, kind='human' if name in GOLDS else 'llm') for name in [*RUNS.values(), *GOLDS]}
        for run in cls.runs.values():
            run.attributes.set(Attribute.objects.all())
        number = FIRST_ID
        for language, name in RUNS.items():
            for day, recommended, found, gold, first in rows:
                created = datetime.fromisoformat(day).replace(tzinfo=KST)
                review = Review.objects.create(
                    review_id=number, game_id=1962700, language=language, text=ORIGINAL, recommended=recommended, created_at=created,
                    updated_at=created, playtime_hours=1, early_access=True, steam_purchase=True, received_free=False, refunded=False, votes_up=0)
                number += 1
                labels = {name: found} | ({GOLDS[0]: gold, GOLDS[1]: first} if language == 'koreana' else {})
                for run, codes in labels.items():
                    Label.objects.create(run=cls.runs[run], review=review).attributes.set(codes)
        DailyCount.objects.create(game_id=1962700, language='english', date='2026-05-15', total=10, positive=9, collected_on='2026-12-26')

    def export(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'public' / 'data.json'
            call_command('export_dashboard', out=str(out), stdout=StringIO())
            return out.read_text(encoding='utf-8')

    @override_settings(SHOW_REVIEW_TEXT=True)  # 원문 보기를 켜 둔 채 실행해도 나가면 안 된다
    def test_no_review_text_or_id(self):
        text = self.export()
        self.assertNotIn(ORIGINAL, text)
        self.assertNotIn(ORIGINAL, json.dumps(json.loads(text), ensure_ascii=False))
        for pk in Review.objects.values_list('pk', flat=True):
            self.assertNotIn(str(pk), text)
        self.assertFalse(keys(json.loads(text)) & {'review_id', 'review', 'reviews', 'text', 'text_length'})

    def test_numbers_match_api(self):
        data = json.loads(self.export())
        korean = data['languages'][0]
        api = self.client.get('/api/games/1962700/attributes/', {'run': self.runs['qwen4-v2'].pk}).json()
        for period, expected in zip(korean['periods'], api, strict=True):
            self.assertEqual([a['code'] for a in period['attributes']], CODES)
            self.assertEqual(period['total'], expected['total'])
            for a in period['attributes']:
                self.assertIn(a, expected['attributes'])
        self.assertEqual(korean['total'], 6)
        self.assertEqual(data['daily'][0]['days'][0]['rate'], 90.0)

    def test_change_parts_add_up(self):
        change = json.loads(self.export())['change']
        self.assertEqual(change['points'], -66.67)  # 3건 모두 추천 → 3건 중 1건
        self.assertAlmostEqual(sum(p['points'] for p in change['parts']), change['points'], delta=0.2)
        more, without, within = change['parts']
        self.assertEqual((more['before']['count'], more['after']['count'], more['after']['total']), (1, 2, 3))
        self.assertEqual((without['before']['rate'], without['points']), (100.0, 0.0))
        self.assertEqual((within['before']['rate'], within['after']['rate']), (100.0, 0.0))

    def test_accuracy_against_both_golds(self):
        final, first = json.loads(self.export())['accuracy']
        # 확정한 정답: 정답 4개, 찾은 것 4개, 맞은 것 3개 / 혼자 적은 정답: 정답 2개, 맞은 것 1개
        self.assertEqual((final['gold'], final['compared'], final['f1']), (GOLDS[0], 6, 75.0))
        self.assertEqual((first['gold'], first['f1']), (GOLDS[1], 33.3))
        self.assertEqual([a['attribute'] for a in final['attributes']], CODES)

    def test_stops_when_something_is_missing(self):
        Label.objects.filter(run__name='qwen4-v2').first().delete()
        with self.assertRaisesMessage(CommandError, '건만 분류돼'):
            self.export()
        self.runs[GOLDS[1]].delete()
        with self.assertRaisesMessage(CommandError, GOLDS[1]):
            self.export()
