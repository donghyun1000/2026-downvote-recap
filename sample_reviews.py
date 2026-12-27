"""직접 읽을 리뷰 30건 뽑기 (20자 이상, 비추천 20건 + 추천 10건)

실행: python sample_reviews.py
결과: data/read_30.csv   이미 있으면 덮어쓰지 않고 멈춘다.
'불만' 칸은 비워 둔다. 직접 읽고 채운다.
"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent / 'data'
SOURCE = DATA / 'reviews_1962700_koreana.csv'
OUT = DATA / 'read_30.csv'
SEED = 42


def pick(df):
    df = df[df['text'].str.strip().str.len() >= 20]
    picked = pd.concat([
        df[df['recommended'] == 0].sample(20, random_state=SEED),
        df[df['recommended'] == 1].sample(10, random_state=SEED),
    ])
    return pd.DataFrame({
        '번호': range(1, len(picked) + 1),
        'review_id': picked['review_id'].values,
        '추천': picked['recommended'].values,
        '작성일': picked['created_at'].str[:10].values,
        '플레이시간': picked['playtime_hours'].values,
        '리뷰': picked['text'].values,
        '불만': '',
    })


def main():
    if OUT.exists():
        raise SystemExit(f'이미 있어서 멈춥니다: data/{OUT.name} (새로 뽑으려면 이름을 바꾸거나 옮기세요)')
    rows = pick(pd.read_csv(SOURCE, keep_default_na=False))
    rows.to_csv(OUT, index=False, encoding='utf-8-sig', mode='x')  # x = 파일이 있으면 실패
    print(f'저장: data/{OUT.name} ({len(rows)}건)')


if __name__ == '__main__':
    main()
