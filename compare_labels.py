"""분류 결과를 정답과 비교하기

실행: python compare_labels.py data/llm_v1.csv data/dev_30.csv
      python compare_labels.py data/llm_v1.csv data/gold_200.xlsx --save
      python compare_labels.py data/llm_genre_v3.2.csv data/dev_genre.csv   2026년 생존 게임
      python compare_labels.py data/llm_genre_v3.2.csv data/dev_sub2.csv    서브노티카 2. 양쪽에 다 있는 범주만 비교한다
      python compare_labels.py data/llm_all_v4.1.csv data/dev_all.xlsx      2026년 게임 전체
결과: 화면에 표시. --save를 붙이면 results/score_{분류}_{정답}.csv 로 저장

정밀도 = 있다고 한 것 중 맞은 비율, 재현율 = 실제로 있는 것 중 찾아낸 비율
"""
import argparse
import json
from pathlib import Path

import pandas as pd

from backend.reviews.stats import score
from sample_gold import MARKS, ROOT, attributes

GENRE = [c['name'] for c in json.loads((ROOT / 'genre_attributes.json').read_text(encoding='utf-8'))['categories']]
ALL = [c['name'] for c in json.loads((ROOT / 'all_attributes.json').read_text(encoding='utf-8'))['categories']]
KNOWN = {*(name for name, _ in attributes()), *GENRE, *ALL}


def read(path):
    """{리뷰 번호: 불만 속성 집합}과 살펴본 속성. 아직 안 적었거나 애매한 줄은 뺀다"""
    df = pd.read_excel(path) if Path(path).suffix == '.xlsx' else pd.read_csv(path)
    names = [name for name in df if name in KNOWN]
    marks = df.reindex(columns=[*names, *MARKS]).apply(pd.to_numeric).fillna(0).astype(bool)
    if MARKS[0] in df:
        keep = marks.any(axis=1) & ~marks[MARKS[1]]
        print(f'{Path(path).name}: {keep.sum()}건 사용, 안 적었거나 애매한 것 {(~keep).sum()}건 제외')
        df, marks = df[keep], marks[keep]
    return {int(i): {n for n in names if row[n]} for i, row in zip(df['review_id'], marks.to_dict('records'), strict=True)}, names


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('predicted')
    parser.add_argument('gold')
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    predicted, a = read(args.predicted)
    gold, b = read(args.gold)
    result = score(predicted, gold, [name for name in a if name in b])
    rows = []
    for r in result['attributes']:
        p, q = r['precision'], r['recall']
        rows.append({'속성': r['attribute'], '정답 건수': q['total'], '찾은 건수': p['total'], '맞은 건수': p['count'],
                     '정밀도(%)': p['rate'], '정밀도 하한': p['low'], '정밀도 상한': p['high'],
                     '재현율(%)': q['rate'], '재현율 하한': q['low'], '재현율 상한': q['high'], 'F1': r['f1']})
    table = pd.DataFrame(rows)
    print(f"\n비교한 리뷰 {result['compared']}건 (하한, 상한 = 95% 신뢰구간)\n{table.to_string(index=False, na_rep='-')}")
    ids, names = predicted.keys() & gold.keys(), {r['attribute'] for r in result['attributes']}
    hit = sum(r['precision']['count'] for r in result['attributes'])
    said, real = (sum(r[k]['total'] for r in result['attributes']) for k in ('precision', 'recall'))
    print(f"\n전체 정밀도 {hit / said * 100:.1f}, 재현율 {hit / real * 100:.1f}, F1 {2 * hit / (said + real) * 100:.1f}. "
          f'완전히 일치 {sum(predicted[i] & names == gold[i] & names for i in ids)} / {len(ids)}건')
    if args.save:
        out = ROOT / 'results' / f'score_{Path(args.predicted).stem}_{Path(args.gold).stem}.csv'
        table.to_csv(out, index=False, encoding='utf-8-sig')
        print(f'\n저장: results/{out.name}')


if __name__ == '__main__':
    main()
