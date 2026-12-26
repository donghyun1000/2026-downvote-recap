"""모은 리뷰 CSV를 DB에 넣기. 다시 실행하면 새 리뷰는 추가하고 바뀐 리뷰는 고친다

실행: python manage.py import_reviews ../data/reviews_1962700_koreana.csv
"""
import csv
from datetime import datetime

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.timezone import make_aware

from reviews.models import Game, Label, Review

FLAGS = ['recommended', 'early_access', 'steam_purchase', 'received_free', 'refunded']


def kst(value):
    return make_aware(datetime.strptime(value, '%Y-%m-%d %H:%M:%S'))


def to_review(row, game):
    if any(row[f] not in ('0', '1') for f in FLAGS):
        raise ValueError(f"0이나 1이어야 하는 칸: {', '.join(FLAGS)}")
    return Review(
        review_id=int(row['review_id']), game=game, language=row['language'], text=row['text'],
        created_at=kst(row['created_at']), updated_at=kst(row['updated_at']),
        playtime_hours=float(row['playtime_hours']), votes_up=int(row['votes_up']),
        **{f: row[f] == '1' for f in FLAGS},
    )


class Command(BaseCommand):
    help = '모은 리뷰 CSV를 DB에 넣는다'

    def add_arguments(self, parser):
        parser.add_argument('path')
        parser.add_argument('--appid', type=int, default=1962700)

    def handle(self, path, appid, **options):
        game = Game.objects.filter(pk=appid).first()
        if game is None:
            raise CommandError(f'게임 {appid}이(가) 없습니다. 먼저 python manage.py loaddata base 를 실행하세요.')
        reviews = {}
        with open(path, encoding='utf-8-sig', newline='') as f:
            for number, row in enumerate(csv.DictReader(f), 1):
                try:
                    review = to_review(row, game)
                except (KeyError, ValueError, TypeError) as e:
                    raise CommandError(f'{number}번째 리뷰를 읽을 수 없습니다: {e}') from e
                reviews[review.pk] = review

        old = dict(Review.objects.filter(pk__in=reviews).values_list('pk', 'text'))
        changed = [pk for pk, text in old.items() if text != reviews[pk].text]
        fields = [f.name for f in Review._meta.concrete_fields if not f.primary_key]
        with transaction.atomic():
            Review.objects.bulk_create(reviews.values(), batch_size=500, update_conflicts=True,
                                       unique_fields=['review_id'], update_fields=fields)
        self.stdout.write(f'새 리뷰 {len(reviews) - len(old):,}건, 이미 있던 리뷰 {len(old):,}건 (글이 바뀐 것 {len(changed):,}건)')
        stale = Label.objects.filter(review__in=changed).values('review').distinct().count()
        if stale:
            self.stdout.write(self.style.WARNING(f'글이 바뀐 리뷰 {stale:,}건은 예전 글로 분류돼 있습니다. 다시 분류하세요.'))
