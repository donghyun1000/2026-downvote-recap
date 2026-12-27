"""대시보드가 읽는 파일 만들기. 서버 없이 화면만 배포하려고 계산이 끝난 값만 담는다

실행: python manage.py export_dashboard
결과: frontend/public/data.json

숫자는 기존 API(views.py)를 그대로 불러서 얻는다. 리뷰 원문과 review_id는 넣지 않는다.
"""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.timezone import localdate
from rest_framework.test import APIRequestFactory

from reviews import views
from reviews.models import LabelRun
from reviews.stats import rate, score

RUNS = {'koreana': 'qwen4-v2', 'english': 'qwen4-v2-영어'}
GOLDS = ['정답-100', '정답-100-1차']      # 확정한 정답, 혼자 적은 정답
SCORED = 'koreana'                        # 정답은 한국어로만 만들었다
CODES = ['combat', 'developer', 'content', 'bug']  # 정답과 비교했을 때 믿을 만했던 속성
FROM, TO = '출시 직후', '논란'
NEITHER = '둘 다 아님'


def api(view, params=None, **kwargs):
    """API와 같은 응답을 서버 없이 얻는다"""
    response = view.as_view()(APIRequestFactory().get('/', params), **kwargs)
    if response.status_code != 200:
        raise CommandError(f'{view.__name__}: {response.data}')
    return response.data


def only(attributes, key):
    """쓰기로 한 속성 4개만, 정해 둔 순서로"""
    found = {a[key]: a for a in attributes}
    if missing := [c for c in CODES if c not in found]:
        raise CommandError(f"속성이 없습니다: {', '.join(missing)}")
    return [found[c] for c in CODES]


def language_stats(appid, language, run):
    """기간별 추천 비율과, 속성별 언급 비율과 추천 비율"""
    periods = api(views.PeriodStats, {'language': language}, appid=appid)
    labeled = api(views.AttributeStats, {'run': run.pk}, appid=appid)
    for period, part in zip(periods, labeled, strict=True):
        if period['total'] != part['total']:
            raise CommandError(f"{language} {period['period']}: 리뷰 {period['total']}건 중 {part['total']}건만 분류돼 있습니다.")
    return {'language': language, 'total': sum(p['total'] for p in periods),
            'periods': [p | {'attributes': only(part['attributes'], 'code')} for p, part in zip(periods, labeled)]}


def change_parts(change):
    """네 묶음의 몫을 세 부분으로 합친다. llm_trend.py의 change()와 같은 방식"""
    neither, = (g for g in change['groups'] if g['name'] == NEITHER)
    either = [g for g in change['groups'] if g['name'] != NEITHER]

    def total(when, key):
        return sum(g[when][key] for g in either)

    def part(code, points, measure):
        return {'code': code, 'points': round(points, 1), 'percent': round(points / change['change'] * 100, 1),
                'before': measure('before'), 'after': measure('after')}

    return [
        # 두 불만을 쓴 리뷰가 늘어난 만큼. before, after = 두 불만을 쓴 리뷰의 비율
        part('more', sum(g['by_share'] for g in change['groups']),
             lambda when: rate(total(when, 'total'), total(when, 'total') + neither[when]['total'])),
        # 두 불만이 없는 리뷰의 추천 비율이 바뀐 만큼. before, after = 그 리뷰의 추천 비율
        part('without', neither['by_rate'], lambda when: neither[when]),
        # 두 불만을 쓴 리뷰의 추천 비율이 바뀐 만큼. before, after = 그 리뷰의 추천 비율
        part('within', sum(g['by_rate'] for g in either), lambda when: rate(total(when, 'count'), total(when, 'total'))),
    ]


def accuracy(run, gold):
    """속성별 정확도와 전체 F1"""
    result = api(views.RunScore, {'gold': gold.pk}, pk=run.pk)
    codes = [a['attribute'] for a in result['attributes']]

    def spread(labels):
        """전체 F1은 (리뷰, 속성) 한 칸을 1건으로 세서 같은 score()로 구한다"""
        return {(i, c): {'all'} if c in found else set() for i, found in labels.items() for c in codes}

    pooled = score(spread(views.RunScore.found(run)), spread(views.RunScore.found(gold)), ['all'])
    return {'gold': result['gold'], 'compared': result['compared'], 'unsure': result['gold_unsure'],
            'f1': pooled['attributes'][0]['f1'], 'f1_attributes': len(codes), 'attributes': only(result['attributes'], 'attribute')}


class Command(BaseCommand):
    help = '대시보드가 읽는 data.json을 만든다'

    def add_arguments(self, parser):
        parser.add_argument('--appid', type=int, default=1962700)
        parser.add_argument('--out', default=settings.BASE_DIR.parent / 'frontend' / 'public' / 'data.json')

    def handle(self, appid, out, **options):
        runs = {r.name: r for r in LabelRun.objects.filter(name__in=[*RUNS.values(), *GOLDS])}
        if missing := {*RUNS.values(), *GOLDS} - runs.keys():
            raise CommandError(f"분류 결과가 없습니다: {', '.join(sorted(missing))}. 먼저 import_labels를 실행하세요.")
        game = next((g for g in api(views.GameList) if g['appid'] == appid), None)
        if game is None:
            raise CommandError(f'게임 {appid}이(가) 없습니다.')
        scored, ids = runs[RUNS[SCORED]], {p['name']: p['id'] for p in game['periods']}
        change = api(views.ChangeStats, {'run': scored.pk, 'a': 'combat', 'b': 'developer', 'from': ids[FROM], 'to': ids[TO]}, appid=appid)
        data = {
            'created_on': localdate(),
            'game': game,
            'attributes': only(api(views.AttributeList), 'code'),
            'daily': api(views.DailyStats, appid=appid),
            'languages': [language_stats(appid, language, runs[name]) for language, name in RUNS.items()],
            'change': {'language': SCORED, 'from': FROM, 'to': TO, 'points': change['change'], 'parts': change_parts(change)},
            'accuracy': [accuracy(scored, runs[name]) for name in GOLDS],
        }
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, cls=DjangoJSONEncoder, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
        self.stdout.write(f'저장: {out} ({out.stat().st_size / 1024:.0f}KB)')
