"""다른 언어의 리뷰를 기간마다 150건씩 뽑기

실행: python collect_reviews.py --language english   먼저 전체를 모은다 (영어 약 8만 7천 건)
      python sample_language.py --language english
결과: data/sample_{언어}.csv   이미 있으면 덮어쓰지 않고 멈춘다

기간 안에서 무작위로 뽑되, 추천과 비추천은 그 기간의 실제 비율대로 뽑는다.
"""
import argparse

import pandas as pd

from sample_gold import DATA, PERIODS, SEED

PER_PERIOD = 150


def pick(df):
    df = df.assign(날짜=df['created_at'].str[:10])
    parts = []
    for name, days in PERIODS.items():
        period = df[df['날짜'].between(*days)]
        good = round(PER_PERIOD * period['recommended'].mean())
        for value, n in ((1, good), (0, PER_PERIOD - good)):
            parts.append(period[period['recommended'] == value].sample(n, random_state=SEED).assign(기간=name))
        print(f"  {name}: 전체 {len(period):,}건 (추천 {period['recommended'].mean() * 100:.1f}%) 중 {PER_PERIOD}건")
    return pd.concat(parts).sample(frac=1, random_state=SEED).drop(columns='날짜')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--language', required=True)
    language = parser.parse_args().language
    out = DATA / f'sample_{language}.csv'
    if out.exists():
        raise SystemExit(f'이미 있어서 멈춥니다: data/{out.name}')
    df = pd.read_csv(DATA / f'reviews_1962700_{language}.csv', keep_default_na=False)
    assert df['review_id'].is_unique
    picked = pick(df)
    picked.to_csv(out, index=False, encoding='utf-8-sig', mode='x')
    print(f'저장: data/{out.name} ({len(picked)}건)')


if __name__ == '__main__':
    main()
