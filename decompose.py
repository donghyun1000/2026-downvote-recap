"""추천 비율이 떨어진 폭을 네 묶음으로 나누기

실행: python decompose.py
결과: results/decompose.csv

리뷰를 겹치지 않게 '전투 불가만', '개발자 태도만', '둘 다', '둘 다 아님'으로 나눈다(단어로 센 결과).
5/15~5/17과 5/18~5/20의 추천 비율 차이 = 묶음별 (비율 몫 + 비중 몫)의 합
- 비율 몫: 평균 비중 × 추천 비율 변화
- 비중 몫: 비중 변화 × (묶음의 평균 추천 비율 - 전체 평균 추천 비율)
계산을 나눈 것일 뿐이며, 그 주제가 원인이라는 뜻은 아니다.
"""
import pandas as pd

from backend.reviews.stats import decompose, rate
from eda_korean import RESULTS
from keyword_timeline import load

PERIODS = {'5/15~5/17': ('2026-05-15', '2026-05-17'), '5/18~5/20': ('2026-05-18', '2026-05-20'),
           '5/21~5/31': ('2026-05-21', '2026-05-31')}
FROM, TO = '5/15~5/17', '5/18~5/20'
A, B = '전투 불가', '개발자 태도'
NAMES = {(True, False): f'{A}만', (False, True): f'{B}만', (True, True): '둘 다', (False, False): '둘 다 아님'}


def groups(df):
    """{묶음: (추천 수, 리뷰 수)}"""
    return {name: (int(part['recommended'].sum()), len(part))
            for (a, b), name in NAMES.items() for part in [df[(df[A] == a) & (df[B] == b)]]}


def main():
    df, rows = load(), []
    for basis, base in (('전체', df), ('수정 안 한 리뷰만', df[df['unedited']])):
        counts = {name: groups(base[base['날짜'].between(*days)]) for name, days in PERIODS.items()}
        change = decompose(counts[FROM], counts[TO])
        parts = {g['name']: g for g in change['groups']}
        for period, group in counts.items():
            total = sum(n for _, n in group.values())
            for name, (k, n) in group.items():
                r = rate(k, n)
                row = {'기준': basis, '기간': period, '묶음': name, '리뷰 수': n, '비중(%)': round(n / total * 100, 1), '추천 수': k,
                       '추천 비율(%)': r['rate'], '95% 하한(%)': r['low'], '95% 상한(%)': r['high']}
                if period == TO:  # 앞 기간과 비교한 값
                    g = parts[name]
                    row |= {'비율 몫(%p)': g['by_rate'], '비중 몫(%p)': g['by_share'], '차이 중 몫(%p)': g['change'],
                            '차이 중 몫(%)': round(g['change'] / change['change'] * 100, 1)}
                rows.append(row)
        print(f"\n[{basis}] {FROM} → {TO} 추천 비율 차이 {change['change']:+.1f}%p")
        for g in change['groups']:
            print(f"  {g['name']:<10} {g['change']:+6.1f}%p (비율 {g['by_rate']:+.1f}, 비중 {g['by_share']:+.1f})")
    table = pd.DataFrame(rows).assign(비고='단어로 센 결과. 원인을 뜻하지 않음')
    table.to_csv(RESULTS / 'decompose.csv', index=False, encoding='utf-8-sig')
    print(f'\n저장: results/decompose.csv ({len(table)}행)')


if __name__ == '__main__':
    main()
