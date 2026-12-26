"""단어로 센 결과가 얼마나 맞는지 계산하기

실행: python check_precision.py
입력: data/keyword_check_example.xlsx 의 '내 판단' 열 (1 = 그 주제 얘기가 있음, 0 = 없음)
결과: results/keyword_precision.csv
"""
import pandas as pd

from backend.reviews.stats import rate
from eda_korean import RESULTS, SOURCE

NOTE = '단어 목록을 고치기 전의 표본. 예시 답을 보고 확인해서 독립 검증은 아님'


def main():
    df = pd.read_excel(SOURCE.parent / 'keyword_check_example.xlsx', sheet_name='확인')
    checked = df[df['내 판단'].isin([0, 1])]
    rows = []
    for topic, part in [*checked.groupby('주제', sort=False), ('합계', checked)]:
        r = rate(int(part['내 판단'].sum()), len(part))
        rows.append({'주제': topic, '확인한 건수': r['total'], '맞은 건수': r['count'], '맞은 비율(%)': r['rate'],
                     '95% 하한(%)': r['low'], '95% 상한(%)': r['high'], '비고': NOTE})
    table = pd.DataFrame(rows)
    table.to_csv(RESULTS / 'keyword_precision.csv', index=False, encoding='utf-8-sig')
    print(table.drop(columns='비고').to_string(index=False))
    if len(checked) < len(df):
        print(f'아직 안 적었거나 ?로 둔 것: {len(df) - len(checked)}건')


if __name__ == '__main__':
    main()
