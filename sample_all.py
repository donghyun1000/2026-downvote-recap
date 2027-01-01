"""2026년 게임 전체의 비추천 리뷰에서 직접 분류할 리뷰 뽑기

실행: python sample_all.py          연습용 40건 (먼저 draft_all.py)
      python sample_all.py --gold   정답용 300건. 프롬프트를 더 고치지 않기로 정한 뒤에 뽑는다
결과: data/dev_all.xlsx, data/gold_all.xlsx             label_tool.py --dev, --all로 적는 파일. 이미 있으면 멈춘다
      data/dev_all_info.csv, data/gold_all_info.csv   게임 종류

연습용: 새로 만든 범주가 고르게 나오도록 단어로 나눠 뽑는다. 그래서 이 40건의 비율은 전체 비율이 아니다.
게임마다 1건까지, 15~600자인 리뷰만 뽑는다. 이미 읽은 리뷰(data/used_all_범주검토.csv)는 뺀다.
정답용: 게임 300개를 무작위로 고르고 게임마다 1건씩 뽑는다. 사이트가 게임별 비율의 평균을 쓰기 때문이다.
        글자 수로 거르지 않는다. 앞에서 읽거나 라벨링한 리뷰는 모두 뺀다.
"""
import argparse

import pandas as pd

from draft_all import GAMES, RESULT, REVIEWS
from sample_gold import DATA, SEED
from sample_gold_genre import seen_ids, write

GOLD_SIZE = 300
GROUPS = [
    ('그래픽·소리', 8, r'그래픽|모델링|일러스트|사운드|음악|효과음|더빙|성우|타격감|멀미|어지러|눈\s*아'),
    ('재미·지루함', 8, r'재미\s*(?:가|는|도)?\s*없|노잼|지루|지겨|도파민|뽕맛'),
    ('스토리', 6, r'스토리|서사|개연성|엔딩|결말|대사'),
    ('콘텐츠 분량', 5, r'분량|컨텐츠|콘텐츠|할\s*게\s*없|짧'),
    ('초벌에서 기타', 4, None),
    ('무작위', 9, r''),
]


def pick_dev():
    draft = pd.read_csv(RESULT)
    games = pd.read_csv(GAMES, keep_default_na=False)
    used = set(pd.read_csv(DATA / 'used_all_범주검토.csv')['review_id'])
    parts = []
    for g in games.itertuples():
        path = REVIEWS / f'{g.appid}.csv'
        if path.exists():
            df = pd.read_csv(path, keep_default_na=False, dtype={'text': str})
            parts.append(df[df['review_id'].isin(draft['review_id'])].assign(게임=g.이름, 종류=g.종류))
    pool = pd.concat(parts).merge(draft[['review_id', '기타']], on='review_id')
    pool = pool[~pool['review_id'].isin(used) & pool['text'].str.strip().str.len().between(15, 600)]
    pool = pool.sample(frac=1, random_state=SEED)
    picked = []
    for name, n, words in GROUPS:
        fit = pool[pool['기타'] == 1] if words is None else pool[pool['text'].str.contains(words)]
        # 종류가 한쪽으로 몰리지 않게, 종류마다 1건씩 돌아가며 뽑는다
        fit = fit.assign(차례=fit.groupby('종류').cumcount()).drop_duplicates('게임').sort_values('차례', kind='stable').head(n)
        picked.append(fit.assign(뽑은_이유=name))
        pool = pool[~pool['게임'].isin(fit['게임'])]
    return pd.concat(picked).sample(frac=1, random_state=SEED).reset_index(drop=True)


def pick_gold():
    seen = {int(i) for i in seen_ids()}
    for name in ('used_all_범주검토.csv', 'dev_all_info.csv', 'gold_genre_info.csv', 'dev_genre.csv', 'dev_sub2.csv'):
        seen |= set(pd.read_csv(DATA / name)['review_id'])
    parts = []
    for g in pd.read_csv(GAMES, keep_default_na=False).itertuples():
        path = next((p for p in (REVIEWS / f'{g.appid}.csv', DATA / 'reviews_2026' / f'{g.appid}.csv') if p.exists()), None)
        if path is None:
            print(f'  리뷰 파일이 없어서 뺀 게임: {g.이름}')
            continue
        df = pd.read_csv(path, keep_default_na=False, dtype={'text': str})
        df = df[(df['recommended'] == 0) & (df['text'].str.strip() != '') & ~df['review_id'].isin(seen)]
        parts.append(df.sample(min(len(df), 1), random_state=SEED).assign(게임=g.이름, 종류=g.종류, 뽑은_이유='무작위'))
    return pd.concat(parts).sample(GOLD_SIZE, random_state=SEED).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--gold', action='store_true', help='정답용 300건')
    gold = parser.parse_args().gold
    name = 'gold_all' if gold else 'dev_all'
    path, info = DATA / f'{name}.xlsx', DATA / f'{name}_info.csv'
    for p in (path, info):
        if p.exists():
            raise SystemExit(f'이미 있어서 멈춥니다: data/{p.name}')
    picked = pick_gold() if gold else pick_dev()
    write(picked, path, 'all_attributes.json')
    picked[['review_id', '게임', '종류', '뽑은_이유']].to_csv(info, index=False, encoding='utf-8-sig')
    print(f'저장: data/{path.name} ({len(picked)}건), data/{info.name}')
    print(picked['종류'].value_counts().to_string())


if __name__ == '__main__':
    main()
