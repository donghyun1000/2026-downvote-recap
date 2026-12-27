import csv
import tempfile
from datetime import UTC, datetime
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from openpyxl import Workbook

from reviews.models import DailyCount, Label, LabelRun, Review

REVIEW = {'review_id': '1', 'language': 'koreana', 'text': '재밌어요', 'recommended': '1', 'created_at': '2026-05-15 00:30:00',
          'updated_at': '2026-05-15 00:30:00', 'playtime_hours': '3.5', 'early_access': '1', 'steam_purchase': '1',
          'received_free': '0', 'refunded': '0', 'votes_up': '2'}


class ImportTest(TestCase):
    fixtures = ['base']

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def csv(self, rows, name='t.csv'):
        path = self.folder / name
        with open(path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        return str(path)

    def run_command(self, *args, **options):
        out = StringIO()
        call_command(*args, stdout=out, **options)
        return out.getvalue()

    def add_reviews(self, *ids):
        self.run_command('import_reviews', self.csv([REVIEW | {'review_id': str(i)} for i in ids]))

    def labels(self, rows, **options):
        return self.run_command('import_labels', self.csv(rows), kind='human', name='정답', **options)

    def test_reviews_are_added_then_updated(self):
        self.add_reviews(1, 2)
        self.labels([{'review_id': 1, '전투 불가': 1}])
        out = self.run_command('import_reviews', self.csv([REVIEW | {'text': '못 싸워요', 'recommended': '0'}]))
        self.assertIn('글이 바뀐 리뷰 1건은 예전 글로 분류', out)
        self.assertEqual(Review.objects.count(), 2)
        self.assertFalse(Review.objects.get(pk=1).recommended)

    def test_time_is_read_as_korean_time(self):
        self.add_reviews(1)
        self.assertEqual(Review.objects.get().created_at, datetime(2026, 5, 14, 15, 30, tzinfo=UTC))

    def test_author_columns_are_not_stored(self):
        self.run_command('import_reviews', self.csv([REVIEW | {'steamid': '76561190000000000'}]))
        self.assertNotIn('76561190000000000', str(Review.objects.values().get()))

    def test_bad_review_stops_everything(self):
        with self.assertRaisesMessage(CommandError, '2번째 리뷰'):
            self.run_command('import_reviews', self.csv([REVIEW, REVIEW | {'review_id': '2', 'recommended': ''}]))
        self.assertEqual(Review.objects.count(), 0)

    def test_daily_counts_are_replaced(self):
        row = {'수집일': '2026-12-26', '언어': '한국어', '날짜': '2026-05-15', '리뷰 수': '10', '추천 수': '7'}
        self.run_command('import_daily', self.csv([row]))
        self.run_command('import_daily', self.csv([row | {'추천 수': '6'}]))
        self.assertEqual(DailyCount.objects.get().positive, 6)

    def test_no_complaint_is_kept_as_empty_label(self):
        self.add_reviews(1, 2)
        self.labels([{'review_id': 1, '전투 불가': 1, '최적화': 1}, {'review_id': 2, '전투 불가': 0, '최적화': ''}])
        run = LabelRun.objects.get()
        self.assertEqual({a.code for a in run.attributes.all()}, {'combat', 'performance'})
        self.assertEqual([x.attributes.count() for x in run.labels.order_by('review_id')], [2, 0])

    def test_wrong_rows_are_reported_and_nothing_is_saved(self):
        self.add_reviews(1, 2, 3)
        rows = [{'review_id': 1, '전투 불가': 1, '불만 없음': 1}, {'review_id': 1, '전투 불가': 1, '불만 없음': ''},
                {'review_id': 2, '전투 불가': 'ㅇ', '불만 없음': ''}, {'review_id': '2.26E+08', '전투 불가': 1, '불만 없음': ''},
                {'review_id': 99, '전투 불가': 1, '불만 없음': ''}]
        with self.assertRaises(CommandError) as caught:
            self.labels(rows)
        message = str(caught.exception)
        for expected in ('2행', '4행', '5행', '99: DB에 없는'):
            self.assertIn(expected, message)
        self.assertEqual(LabelRun.objects.count(), 0)

    def test_unread_rows_stop_unless_skipped(self):
        self.add_reviews(1, 2)
        rows = [{'review_id': 1, '전투 불가': '', '불만 없음': 1}, {'review_id': 2, '전투 불가': '', '불만 없음': ''}]
        with self.assertRaisesMessage(CommandError, '아직 안 적은 줄이 1개'):
            self.labels(rows)
        self.assertIn('건너뜀 1건', self.labels(rows, skip_empty=True))
        self.assertEqual(Label.objects.count(), 1)

    def test_same_name_needs_replace(self):
        self.add_reviews(1)
        rows = [{'review_id': 1, '전투 불가': 1}]
        self.labels(rows)
        with self.assertRaisesMessage(CommandError, '이미 있습니다'):
            self.labels(rows)
        self.labels(rows, replace=True)
        self.assertEqual(LabelRun.objects.count(), 1)

    def test_reads_excel(self):
        self.add_reviews(1, 2)
        book = Workbook()
        for row in (['번호', 'review_id', '리뷰', '전투 불가', '불만 없음', '애매함'], [1, '1', '글', 1, None, None], [2, '2', '글', None, None, 1]):
            book.active.append(row)
        book.save(self.folder / 'gold.xlsx')
        self.run_command('import_labels', str(self.folder / 'gold.xlsx'), kind='human', name='정답')
        self.assertEqual(list(Label.objects.order_by('review_id').values_list('unsure', flat=True)), [False, True])
