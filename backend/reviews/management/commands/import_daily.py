"""언어별 일별 리뷰 수를 DB에 넣기. 같은 날짜가 있으면 새 값으로 바꾼다

실행: python manage.py import_daily ../results/daily_by_language.csv
"""
import csv

from django.core.management.base import BaseCommand, CommandError

from reviews.models import DailyCount, Game

LANGUAGES = {'한국어': 'koreana', '영어': 'english', '중국어 간체': 'schinese', '일본어': 'japanese'}


class Command(BaseCommand):
    help = '언어별 일별 리뷰 수를 DB에 넣는다'

    def add_arguments(self, parser):
        parser.add_argument('path')
        parser.add_argument('--appid', type=int, default=1962700)

    def handle(self, path, appid, **options):
        if not Game.objects.filter(pk=appid).exists():
            raise CommandError(f'게임 {appid}이(가) 없습니다. 먼저 python manage.py loaddata base 를 실행하세요.')
        with open(path, encoding='utf-8-sig', newline='') as f:
            try:
                counts = [DailyCount(
                    game_id=appid, language=LANGUAGES[row['언어']], date=row['날짜'],
                    total=int(row['리뷰 수']), positive=int(row['추천 수']), collected_on=row['수집일'],
                ) for row in csv.DictReader(f)]
            except (KeyError, ValueError) as e:
                raise CommandError(f'표를 읽을 수 없습니다: {e}') from e
        DailyCount.objects.bulk_create(counts, update_conflicts=True, unique_fields=['game', 'language', 'date'],
                                       update_fields=['total', 'positive', 'collected_on'])
        self.stdout.write(f'일별 리뷰 수 {len(counts):,}행 저장')
