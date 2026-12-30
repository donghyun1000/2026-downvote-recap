"""장르 분류(v3.3)를 직접 적은 정답 150건과 비교하기

실행: python evaluate_genre.py
입력: data/llm_genre_v3.3.csv
      data/gold_genre_최종.xlsx, gold_genre_1차_*.xlsx, gold_genre_review.json (읽기만 한다)
결과: results/genre_accuracy.json   숫자만 담는다. 리뷰 원문과 review_id는 넣지 않는다

- final: 최종 정답. 1차 답과 AI 답이 갈린 리뷰를 본인이 다시 보고 정했다
- first: 1차 정답. 본인이 혼자 적었다. 적는 동안 나눠 저장한 파일 세 개를 합친다
- '애매함'은 빼고, '불만 없음'은 불만 0개로 센다
- 전체는 모든 범주를 합쳐서 센다(micro)
- F1의 95% 구간은 리뷰를 다시 뽑아서(부트스트랩) 구한다. 그 범주가 한 번도 안 뽑힌 회차는 뺀다
- weak: 정밀도나 재현율이 50% 미만인 범주. 이 기준은 점수를 본 뒤에 정했다
"""
import json

import numpy as np
import pandas as pd

from backend.reviews.stats import score
from compare_labels import GENRE, read
from sample_gold import DATA, ROOT, SEED

MODEL, FINAL = DATA / 'llm_genre_v3.3.csv', DATA / 'gold_genre_최종.xlsx'
REVIEW = DATA / 'gold_genre_review.json'  # 1차 답과 AI 답이 갈린 리뷰
FIRST = {'30건': (1, 30), '60건': (31, 60), '150건': (61, 150)}  # 파일마다 쓸 번호
OUT = ROOT / 'results' / 'genre_accuracy.json'
REPEATS, WEAK = 2000, 50


def numbers(path):
    """{번호: review_id}"""
    return pd.read_excel(path, usecols=['번호', 'review_id']).set_index('번호')['review_id'].to_dict()


def first_gold():
    gold, order = {}, numbers(FINAL)
    for name, (start, end) in FIRST.items():
        path = DATA / f'gold_genre_1차_{name}.xlsx'
        if numbers(path) != order:
            raise SystemExit(f'최종 정답과 리뷰 순서가 달라서 멈춥니다: {path.name}')
        ids = {order[n] for n in range(start, end + 1)}
        gold |= {i: found for i, found in read(path)[0].items() if i in ids}
    return gold


def intervals(predicted, gold):
    """범주별 F1과 전체 F1의 95% 구간: {이름: (하한, 상한)}. 전체의 이름은 None"""
    ids = sorted(gold)
    said, real = (np.array([[name in labels[i] for name in GENRE] for i in ids]) for labels in (predicted, gold))
    picks = np.random.default_rng(SEED).integers(0, len(ids), (REPEATS, len(ids)))
    hit, size = ((table[picks].sum(axis=1)) for table in (said & real, said.astype(int) + real))
    hit, size = (np.column_stack([t, t.sum(axis=1)]) for t in (hit, size))
    f1 = np.divide(2 * hit * 100, size, out=np.full(hit.shape, np.nan), where=size > 0)
    return {name: [round(float(v), 1) for v in np.nanpercentile(column, [2.5, 97.5])] if not np.isnan(column).all() else [None, None]
            for name, column in zip([*GENRE, None], f1.T, strict=True)}


def evaluate(predicted, gold):
    if missing := len(gold.keys() - predicted.keys()):
        raise SystemExit(f'모델 답이 없는 정답 리뷰가 {missing}건 있어서 멈춥니다.')
    ranges = intervals(predicted, gold)

    def line(hit, said, real, name=None):
        low, high = ranges[name]
        return {'gold': real, 'predicted': said, 'precision': round(hit / said * 100, 1) if said else None,
                'recall': round(hit / real * 100, 1) if real else None,
                'f1': round(2 * hit / (said + real) * 100, 1) if said + real else None, 'low': low, 'high': high}

    counts = {r['attribute']: (r['precision']['count'], r['precision']['total'], r['recall']['total'])
              for r in score(predicted, gold, GENRE)['attributes']}
    return {
        'reviews': len(gold), 'overall': line(*map(sum, zip(*counts.values(), strict=True))),
        # 정답이나 모델 답이 0건이면 점수를 알 수 없으므로 weak로 본다
        'categories': [{'name': name, **line(hit, said, real, name), 'weak': not said or not real or min(hit / said, hit / real) * 100 < WEAK}
                       for name, (hit, said, real) in counts.items()],
    }


def main():
    predicted = read(MODEL)[0]
    result = {'final': evaluate(predicted, read(FINAL)[0]), 'first': evaluate(predicted, first_gold())}
    labels = {'total': len(numbers(FINAL)), 'split': len(json.loads(REVIEW.read_text(encoding='utf-8')))}
    OUT.write_text(json.dumps({'labels': labels, **result}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for name, part in result.items():
        table = pd.DataFrame([{'name': '전체', **part['overall']}, *part['categories']])
        print(f"\n{name}: {part['reviews']}건\n{table.to_string(index=False, na_rep='-')}")
    print(f"\n라벨링 {labels['total']}건, 답이 갈린 것 {labels['split']}건\n저장: results/{OUT.name}")


if __name__ == '__main__':
    main()
