"""사이트가 읽는 파일 만들기 (2026년 게임 전체). 계산이 끝난 값만 담는다

실행: python export_all.py            분류가 모두 끝난 뒤
      python export_all.py --part     분류가 덜 끝났을 때 미리 보기용. 커밋하지 않는다
결과: frontend/public/games.json

- 게임과 종류: data/games_all_2026.csv
- 리뷰 수와 추천 수: data/reviews_all_2026/ (리뷰 전부)
- 불만: data/llm_all_v4.1.csv. 게임마다 비추천 리뷰를 최대 100건 뽑아 분류했다(classify_all.py)
- 정확도: results/all_accuracy.json. weak면 순위에 넣지 않는다

불만 비율(against) = 비추천 비율 × 분류한 비추천 리뷰 중 그 불만이 적힌 비율. 전체 리뷰 중 그 불만을 쓰고 비추천한 비율을 어림한 값이다.
추천 리뷰는 분류하지 않았다. 리뷰 원문과 review_id는 넣지 않는다. 종류와 전체 비율은 게임별 비율의 평균이다.
"""
import argparse
import json

import pandas as pd

from backend.reviews.stats import average, rate
from classify_all import CRITERIA, NAMES, PER_GAME, VERSION, order
from sample_gold import DATA, ROOT

OUT, ACCURACY = ROOT / 'frontend' / 'public' / 'games.json', ROOT / 'results' / 'all_accuracy.json'
MIN_REVIEWS, MIN_GAMES = 30, 5  # 월별 리뷰나 종류별 게임이 이보다 적으면 small. 화면에 '참고만'이라고 적는다
MIN_NEGATIVES = 30  # 분류한 비추천 리뷰가 이보다 적으면 few. 불만 순위가 한두 건에 바뀐다


def flag(stat):
    return stat | {'small': stat['total'] < MIN_REVIEWS}


def against(found, read, negatives, total):
    """분류한 비추천 read건 중 found건에 불만이 있을 때, 전체 리뷰 total건에서의 비율과 95% 구간

    비추천을 모두 분류했으면 그대로 세고, 일부만 분류했으면 두 비율의 구간을 합친다(MOVER).
    """
    if negatives and not read:  # --part에서 아직 하나도 분류하지 않은 게임
        return rate(0, 0) | {'found': 0}
    if read == negatives:
        return rate(found, total) | {'found': found}
    a, b = rate(negatives, total), rate(found, read)
    p, q = negatives / total, found / read
    low = p * q - ((q * (p - a['low'] / 100))**2 + (p * (q - b['low'] / 100))**2)**0.5
    high = p * q + ((q * (a['high'] / 100 - p))**2 + (p * (b['high'] / 100 - q))**2)**0.5
    # average()는 count / total로 평균을 낸다. 분류한 건수(found)가 아니라 어림한 건수를 넣어야 맞다
    return {'found': found, 'count': q * negatives, 'total': total, 'rate': round(p * q * 100, 1), 'low': round(max(0, low) * 100, 1), 'high': round(high * 100, 1)}


def load(labels, part):
    games, last, missing, skipped = [], '', 0, []
    table = pd.read_csv(DATA / 'games_all_2026.csv', keep_default_na=False)
    for g in table.to_dict('records'):
        path = next((p for p in (DATA / folder / f"{g['appid']}.csv" for folder in ('reviews_all_2026', 'reviews_2026')) if p.exists()), None)
        if path is None:
            skipped.append(g['이름'])
            continue
        df = pd.read_csv(path, usecols=['review_id', 'text', 'recommended', 'created_at', 'early_access'], keep_default_na=False, dtype={'text': str})
        last = max(last, df['created_at'].max()[:10])
        month = df['created_at'].str[:7]
        by_month = df.groupby(month)['recommended'].agg(['sum', 'count'])
        span = pd.period_range(month.min(), '2026-12', freq='M').astype(str)

        # classify_all.py와 같은 방법으로 뽑은 리뷰만 센다. 글이 없는 비추천에는 적힌 불만도 없다
        written = df[(df['recommended'] == 0) & (df['text'].str.strip() != '')]
        picked = written.loc[written['review_id'].map(order).sort_values().index[:PER_GAME], 'review_id']
        found = labels.reindex(picked).dropna()
        missing += len(picked) - len(found)
        total, up = len(df), int(df['recommended'].sum())
        games.append({
            'appid': g['appid'], 'name': g['이름'], 'released': g['처음 나온 날'], 'kind': g['종류'],
            'early_access': bool(df.sort_values('created_at')['early_access'].iloc[-1]),  # 가장 최근 리뷰가 앞서 해보기 때 쓴 것인지
            'recommended': flag(rate(up, total)),
            'months': [{'month': m} | flag(rate(int(k), int(n))) for m, k, n in by_month.reindex(span, fill_value=0).itertuples()],
            'read': len(found), 'few': len(found) < MIN_NEGATIVES,
            'complaints': [{'name': name, 'against': against(int(found[name].sum()), len(found), len(written), total)} for name in NAMES],
        })
    if (missing or skipped) and not part:
        raise SystemExit(f"분류가 안 된 리뷰 {missing:,}건, 리뷰 파일이 없는 게임 {len(skipped)}개({', '.join(skipped[:5])})가 있어서 멈춥니다.")
    return games, last, missing, skipped


def summary(games):
    """여러 게임을 묶은 값. 모두 게임별 비율의 평균"""
    return {
        'games': len(games), 'recommended': flag(average([g['recommended'] for g in games])), 'read': sum(g['read'] for g in games),
        'complaints': [{'name': name, 'against': average([c['against'] for g in games for c in g['complaints'] if c['name'] == name])} for name in NAMES],
    }


def slim(groups, keys):
    """화면에서 쓰는 값만 남긴다"""
    for group in groups:
        for c in group['complaints']:
            c['against'] = {key: c['against'][key] for key in keys}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--part', action='store_true', help='분류가 덜 끝나도 만든다. 미리 보기용')
    part = parser.parse_args().part
    labels = pd.read_csv(DATA / f'llm_all_{VERSION}.csv').set_index('review_id')
    if labels.index.has_duplicates or not labels[NAMES].isin([0, 1]).all(axis=None):
        raise SystemExit('분류에 겹치는 리뷰가 있거나 0과 1이 아닌 값이 있어서 멈춥니다.')
    games, last, missing, skipped = load(labels, part)

    score = json.loads(ACCURACY.read_text(encoding='utf-8'))
    parts, first = ({c['name']: c for c in score[key]['categories']} for key in ('final', 'first'))
    groups = {}
    for g in games:
        groups.setdefault(g['kind'], []).append(g)
    data = {
        'part': part, 'last_review': last, 'min_reviews': MIN_REVIEWS, 'min_negatives': MIN_NEGATIVES, 'per_game': PER_GAME,
        'rules': CRITERIA['rules'],
        'categories': [{'name': c['name'], 'definition': c['definition'], 'weak': parts[c['name']]['weak'],
                        'shaky': first[c['name']]['weak'] and not parts[c['name']]['weak'],  # 1차 정답으로 보면 정확도가 낮은 범주
                        'accuracy': {k: v for k, v in parts[c['name']].items() if k not in ('name', 'weak')}} for c in CRITERIA['categories']],
        'accuracy': {'labels': score['labels']} | {key: {'reviews': score[key]['reviews']} | score[key]['overall'] for key in ('final', 'first')},
        'overall': summary(games),
        'kinds': [{'name': kind, 'small': len(group) < MIN_GAMES} | summary(group)
                  for kind, group in sorted(groups.items(), key=lambda item: -len(item[1]))],
        'games': sorted(games, key=lambda g: -g['recommended']['total']),
    }
    slim([data['overall'], *data['kinds']], ('rate', 'low', 'high'))
    slim(games, ('found', 'rate', 'low', 'high'))
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f"저장: {OUT.relative_to(ROOT)} (게임 {len(games)}개, 리뷰 {data['overall']['recommended']['total']:,}건, 분류한 비추천 {data['overall']['read']:,}건)")
    if part:
        print(f"미리 보기용입니다. 분류가 안 된 리뷰 {missing:,}건, 빠진 게임 {len(skipped)}개")


if __name__ == '__main__':
    main()
