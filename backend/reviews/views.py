"""읽기 전용 API. 주소와 응답 예시는 docs/API.md"""
from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Attribute, DailyCount, Game, Label, LabelRun, Review
from .serializers import AttributeSerializer, GameSerializer, ReviewSerializer, RunSerializer
from .stats import decompose, rate, score


def flag(request, name):
    """0이나 1로 받는 조건. 없으면 None"""
    value = request.query_params.get(name)
    if value not in (None, '0', '1'):
        raise ValidationError({name: '0이나 1로 적으세요.'})
    return None if value is None else value == '1'


def pick(request, name, queryset):
    """필수 조건으로 받은 번호(코드)의 행 1개"""
    value = request.query_params.get(name)
    if not value:
        raise ValidationError({name: '필요한 값입니다.'})
    try:
        return queryset.get(pk=value)
    except (queryset.model.DoesNotExist, ValueError) as e:
        raise ValidationError({name: f"'{value}'을(를) 찾을 수 없습니다."}) from e


def in_period(period, prefix=''):
    """기간 안에 쓴 리뷰를 고르는 조건 (한국 시간)"""
    q = Q(**{f'{prefix}created_at__date__gte': period.start})
    return q & Q(**{f'{prefix}created_at__date__lte': period.end}) if period.end else q


def labels_of(request, game):
    """고른 분류 결과에서 이 게임의 리뷰. 애매함으로 표시한 것은 뺀다"""
    run = pick(request, 'run', LabelRun.objects.all())
    labels = Label.objects.filter(run=run, review__game=game, unsure=False)
    if flag(request, 'unedited'):
        labels = labels.filter(review__updated_at=F('review__created_at'))
    return run, labels


class GameList(generics.ListAPIView):
    queryset = Game.objects.prefetch_related('periods', 'events').order_by('name')
    serializer_class = GameSerializer
    pagination_class = None


class AttributeList(generics.ListAPIView):
    queryset = Attribute.objects.all()
    serializer_class = AttributeSerializer
    pagination_class = None


class RunList(generics.ListAPIView):
    queryset = LabelRun.objects.prefetch_related('attributes').annotate(label_count=Count('labels'))
    serializer_class = RunSerializer
    pagination_class = None


class DailyStats(APIView):
    """언어별 일별 추천 비율"""
    def get(self, request, appid):
        game = get_object_or_404(Game, pk=appid)
        rows = DailyCount.objects.filter(game=game)
        if languages := request.query_params.get('language'):
            rows = rows.filter(language__in=languages.split(','))
        result = {}
        for r in rows:
            result.setdefault(r.language, []).append({'date': r.date, **rate(r.positive, r.total)})
        return Response([{'language': language, 'days': days} for language, days in result.items()])


class PeriodStats(APIView):
    """기간별 추천 비율"""
    def get(self, request, appid):
        game = get_object_or_404(Game, pk=appid)
        reviews = game.reviews.filter(language=request.query_params.get('language', 'koreana'))
        if flag(request, 'unedited'):
            reviews = reviews.filter(updated_at=F('created_at'))
        result = []
        for period in game.periods.all():
            n = reviews.filter(in_period(period)).aggregate(total=Count('pk'), positive=Count('pk', Q(recommended=True)))
            result.append({'period': period.name, **rate(n['positive'], n['total'])})
        return Response(result)


class AttributeStats(APIView):
    """기간별로 각 불만이 나온 비율과, 그 불만을 쓴 리뷰의 추천 비율"""
    def get(self, request, appid):
        game = get_object_or_404(Game, pk=appid)
        run, labels = labels_of(request, game)
        attributes, result = list(run.attributes.all()), []
        for period in game.periods.all():
            part = labels.filter(in_period(period, 'review__'))
            total = part.count()
            found = {r['attributes']: r for r in part.filter(attributes__isnull=False).values('attributes').annotate(
                n=Count('pk'), positive=Count('pk', Q(review__recommended=True)))}
            result.append({'period': period.name, 'total': total, 'attributes': [
                {'code': a.code, 'name': a.name, 'mentioned': rate(r['n'], total), 'recommended': rate(r['positive'], r['n'])}
                for a in attributes for r in [found.get(a.code, {'n': 0, 'positive': 0})]
            ]})
        return Response(result)


class ChangeStats(APIView):
    """두 기간의 추천 비율 차이를 불만 두 가지로 나눈 네 묶음의 몫"""
    def get(self, request, appid):
        game = get_object_or_404(Game, pk=appid)
        run, labels = labels_of(request, game)
        a, b = pick(request, 'a', run.attributes), pick(request, 'b', run.attributes)
        if a == b:
            raise ValidationError({'b': 'a와 다른 속성을 고르세요.'})
        before, after = (self.groups(labels, pick(request, key, game.periods), a, b) for key in ('from', 'to'))
        result = decompose(before, after)
        if result is None:
            raise ValidationError('고른 기간에 분류한 리뷰가 없습니다.')
        return Response(result)

    @staticmethod
    def groups(labels, period, a, b):
        names = {(True, False): f'{a.name}만', (False, True): f'{b.name}만', (True, True): '둘 다', (False, False): '둘 다 아님'}
        counts = {name: [0, 0] for name in names.values()}
        labels = labels.filter(in_period(period, 'review__')).annotate(
            has_a=Count('attributes', Q(attributes=a)), has_b=Count('attributes', Q(attributes=b)))
        for has_a, has_b, recommended in labels.values_list('has_a', 'has_b', 'review__recommended'):
            count = counts[names[bool(has_a), bool(has_b)]]
            count[0] += recommended
            count[1] += 1
        return counts


class RunScore(APIView):
    """분류 결과를 정답과 비교한 속성별 정확도"""
    def get(self, request, pk):
        run = get_object_or_404(LabelRun, pk=pk)
        gold = pick(request, 'gold', LabelRun.objects.filter(kind=LabelRun.Kind.HUMAN))
        if run == gold:
            raise ValidationError({'gold': '같은 결과끼리는 비교할 수 없습니다.'})
        codes = [a.code for a in run.attributes.all() if a in gold.attributes.all()]  # 양쪽에서 살펴본 속성만
        return Response({'run': run.name, 'gold': gold.name, 'gold_unsure': gold.labels.filter(unsure=True).count(),
                         **score(self.found(run), self.found(gold), codes)})

    @staticmethod
    def found(run):
        labels = run.labels.filter(unsure=False).prefetch_related('attributes')
        return {label.review_id: {a.code for a in label.attributes.all()} for label in labels}


class ReviewList(generics.ListAPIView):
    """조건에 맞는 리뷰 목록. 원문은 기본으로 빠진다"""
    serializer_class = ReviewSerializer

    def get_queryset(self):
        game, params = get_object_or_404(Game, pk=self.kwargs['appid']), self.request.query_params
        reviews = Review.objects.filter(game=game).order_by('-created_at', 'pk')
        if language := params.get('language'):
            reviews = reviews.filter(language=language)
        if params.get('period'):
            reviews = reviews.filter(in_period(pick(self.request, 'period', game.periods)))
        if (recommended := flag(self.request, 'recommended')) is not None:
            reviews = reviews.filter(recommended=recommended)
        if params.get('attribute'):
            run, attribute = pick(self.request, 'run', LabelRun.objects.all()), pick(self.request, 'attribute', Attribute.objects.all())
            reviews = reviews.filter(pk__in=Label.objects.filter(run=run, unsure=False, attributes=attribute).values('review'))
        return reviews
