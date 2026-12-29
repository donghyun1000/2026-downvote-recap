"""장르 분석 사이트가 읽는 파일 만들기. 계산이 끝난 값만 담는다

실행: python export_genre.py --sample
결과: frontend/public/genre.json

- 진짜 값: 게임 정보(data/games_2026.xlsx에서 넣기가 1), 월별 리뷰 수와 추천 수(data/reviews_2026/)
- 예시 값: 불만 건수와, 그 불만을 쓴 리뷰의 추천 수. 난수로 만들고 분류 결과는 읽지 않는다

리뷰 원문과 review_id는 읽지도 넣지도 않는다. 종류와 전체 비율은 게임별 비율의 평균이다.
"""
import argparse
import json
import random

import pandas as pd

from backend.reviews.stats import average, rate
from list_games import KINDS
from sample_gold import DATA, ROOT, SEED

OUT = ROOT / 'frontend' / 'public' / 'genre.json'
CRITERIA = json.loads((ROOT / 'genre_attributes.json').read_text(encoding='utf-8'))
NAMES = [c['name'] for c in CRITERIA['categories']]
MIN_REVIEWS, MIN_GAMES = 30, 3  # 이보다 적으면 small. 화면에 '참고만'이라고 적는다


def flag(stat):
    return stat | {'small': stat['total'] < MIN_REVIEWS}


def load_games():
    """게임 정보와 월별 추천 비율"""
    sheet = pd.read_excel(DATA / 'games_2026.xlsx', keep_default_na=False)
    games, last = [], ''
    for g in sheet[sheet['넣기'].isin([1, '1'])].to_dict('records'):
        if g['종류'] not in KINDS:
            raise SystemExit(f"종류가 비었거나 목록에 없습니다: {g['게임']} ({g['종류']})")
        df = pd.read_csv(DATA / 'reviews_2026' / f"{g['appid']}.csv", usecols=['recommended', 'created_at'])
        month = df['created_at'].str[:7]
        last = max(last, df['created_at'].max()[:10])
        games.append({
            'appid': g['appid'], 'name': g['게임'], 'released': g['처음 나온 날'], 'early_access': g['앞서 해보기'] == '예',
            'korean': g['한국어 지원'], 'kind': g['종류'], 'recommended': flag(rate(int(df['recommended'].sum()), len(df))),
            'months': df.groupby(month)['recommended'].agg(['sum', 'count']),
        })
    for g in games:  # 리뷰가 없는 달도 0건으로 넣는다
        found = g['months']
        span = pd.period_range(found.index.min(), last[:7], freq='M').astype(str)
        g['months'] = [{'month': m} | flag(rate(int(k), int(n))) for m, k, n in found.reindex(span, fill_value=0).itertuples()]
        assert sum(m['total'] for m in g['months']) == g['recommended']['total']
    return games, last


def sample_counts(games):
    """예시 불만: {appid: {범주: (그 불만을 쓴 리뷰 수, 그중 추천 수)}}

    추천 리뷰와 비추천 리뷰에서 따로 뽑아서, 실제 추천 수와 어긋나는 숫자가 나오지 않는다.
    """
    rng = random.Random(SEED)
    chance = {(kind, name): rng.uniform(0.02, 0.2) for kind in KINDS for name in NAMES}
    gap = {name: rng.uniform(1, 4) for name in NAMES}  # 비추천 리뷰가 이 불만을 몇 배 더 쓰는지
    result = {}
    for g in games:
        up, total = g['recommended']['count'], g['recommended']['total']
        result[g['appid']] = counts = {}
        for name in NAMES:
            p = chance[g['kind'], name] * rng.uniform(0.6, 1.4)
            good, bad = rng.binomialvariate(up, p), rng.binomialvariate(total - up, min(p * gap[name], 0.9))
            counts[name] = (good + bad, good)
    return result


def summary(games):
    """여러 게임을 묶은 값. 모두 게임별 비율의 평균"""
    def mean(name, key):
        return flag(average([c[key] for g in games for c in g['complaints'] if c['name'] == name]))

    return {
        'games': len(games), 'recommended': flag(average([g['recommended'] for g in games])),
        'complaints': [{'name': name} | {key: mean(name, key) for key in ('mentioned', 'against', 'recommended')} for name in NAMES],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sample', action='store_true', help='불만 숫자를 난수로 만든 예시로 채운다')
    if not parser.parse_args().sample:
        raise SystemExit('실제 분류 결과를 넣는 기능은 아직 준비되지 않았습니다. 예시로 만들려면 --sample을 붙이세요.')

    games, last = load_games()
    counts = sample_counts(games)
    for g in games:
        total = g['recommended']['total']
        g['complaints'] = [{
            'name': name,
            'mentioned': flag(rate(k, total)),       # 이 불만을 쓴 리뷰
            'against': flag(rate(k - good, total)),  # 이 불만을 쓰고 비추천한 리뷰
            'recommended': flag(rate(good, k)),      # 이 불만을 쓴 리뷰 중 추천
        } for name, (k, good) in counts[g['appid']].items()]
    groups = {kind: [g for g in games if g['kind'] == kind] for kind in KINDS}
    data = {
        'sample': True, 'last_review': last, 'min_reviews': MIN_REVIEWS, **CRITERIA,
        'overall': summary(games),
        'kinds': [{'name': kind, 'small': len(part) < MIN_GAMES or sum(g['recommended']['total'] for g in part) < MIN_REVIEWS}
                  | summary(part) for kind, part in groups.items()],
        'games': games,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f"저장: {OUT.relative_to(ROOT)} (게임 {len(games)}개, 리뷰 {data['overall']['recommended']['total']:,}건, 불만 숫자는 예시)")


if __name__ == '__main__':
    main()
