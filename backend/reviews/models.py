"""테이블 구조. 그림과 설계 이유는 docs/ERD.md"""
from django.db import models
from django.db.models import F, Q


class Game(models.Model):
    appid = models.PositiveIntegerField(primary_key=True)  # Steam 게임 번호
    name = models.CharField(max_length=100)
    released_on = models.DateField()


class Period(models.Model):
    """비교할 기간. 예: 출시 직후, 논란, 사과 후"""
    game = models.ForeignKey(Game, models.CASCADE, related_name='periods')
    name = models.CharField(max_length=50)
    start = models.DateField()
    end = models.DateField(null=True, blank=True)  # 마지막 날도 포함. 비어 있으면 계속

    class Meta:
        ordering = ['start']
        constraints = [
            models.UniqueConstraint(fields=['game', 'name'], name='unique_period_name'),
            models.CheckConstraint(condition=Q(end__isnull=True) | Q(end__gte=F('start')), name='period_end_after_start'),
        ]


class Event(models.Model):
    """그래프에 표시할 사건. 원인이라는 뜻은 아니다"""
    class Kind(models.TextChoices):
        RELEASE = 'release', '출시'
        NEWS = 'news', '보도'
        NOTICE = 'notice', '공지'
        PATCH = 'patch', '업데이트'

    game = models.ForeignKey(Game, models.CASCADE, related_name='events')
    date = models.DateField()
    kind = models.CharField(max_length=10, choices=Kind)
    title = models.CharField(max_length=100)
    note = models.CharField(max_length=200, blank=True)
    source_url = models.URLField(max_length=300)

    class Meta:
        ordering = ['date', 'id']


class Review(models.Model):
    """리뷰 1건. 작성자의 Steam ID와 프로필은 저장하지 않는다"""
    review_id = models.BigIntegerField(primary_key=True)  # Steam 리뷰 번호
    game = models.ForeignKey(Game, models.CASCADE, related_name='reviews')
    language = models.CharField(max_length=20)
    text = models.TextField(blank=True)
    recommended = models.BooleanField()  # 모은 시점의 값. 작성자가 나중에 바꿀 수 있다
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()
    playtime_hours = models.FloatField()  # 리뷰를 쓸 때까지의 시간
    early_access = models.BooleanField()
    steam_purchase = models.BooleanField()
    received_free = models.BooleanField()
    refunded = models.BooleanField()
    votes_up = models.PositiveIntegerField()

    class Meta:
        indexes = [models.Index(fields=['game', 'language', 'created_at'], name='review_game_lang_created')]


class DailyCount(models.Model):
    """언어별 하루 리뷰 수. 원문을 모으지 않은 언어도 비교하려고 개수만 둔다"""
    game = models.ForeignKey(Game, models.CASCADE, related_name='daily_counts')
    language = models.CharField(max_length=20)
    date = models.DateField()
    total = models.PositiveIntegerField()
    positive = models.PositiveIntegerField()
    collected_on = models.DateField()

    class Meta:
        ordering = ['language', 'date']
        constraints = [
            models.UniqueConstraint(fields=['game', 'language', 'date'], name='unique_daily_count'),
            models.CheckConstraint(condition=Q(positive__lte=F('total')), name='positive_not_over_total'),
        ]


class Attribute(models.Model):
    """불만 속성 9개"""
    code = models.SlugField(primary_key=True)
    name = models.CharField(max_length=30, unique=True)
    definition = models.CharField(max_length=200)
    order = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ['order']


class LabelRun(models.Model):
    """분류를 한 번 실행한 기록. 사람, 단어, LLM의 결과를 같은 모양으로 저장해 서로 비교한다"""
    class Kind(models.TextChoices):
        HUMAN = 'human', '사람'
        KEYWORD = 'keyword', '단어'
        LLM = 'llm', 'LLM'

    name = models.CharField(max_length=50, unique=True)
    kind = models.CharField(max_length=10, choices=Kind)
    model = models.CharField(max_length=50, blank=True)  # LLM 이름
    prompt_version = models.CharField(max_length=20, blank=True)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    attributes = models.ManyToManyField(Attribute, related_name='runs')  # 이번에 살펴본 속성

    class Meta:
        ordering = ['id']


class Label(models.Model):
    """리뷰 1건의 분류 결과. attributes가 비어 있으면 '불만 없음', 행이 없으면 '아직 안 봄'"""
    run = models.ForeignKey(LabelRun, models.CASCADE, related_name='labels')
    review = models.ForeignKey(Review, models.CASCADE, related_name='labels')
    unsure = models.BooleanField(default=False)
    attributes = models.ManyToManyField(Attribute, related_name='labels')  # 나온 불만

    class Meta:
        constraints = [models.UniqueConstraint(fields=['run', 'review'], name='unique_label_per_run')]
