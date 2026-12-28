"""직접 읽고 범주를 정한 54건을 연습용 정답으로 바꾸기

실행: python dev_genre.py
입력: data/read_genre_정리.xlsx 의 '맞춰 보기' 시트. '고칠 것'에 적은 게 있으면 '큰 범주' 대신 쓴다
결과: data/dev_genre.csv   '애매함'인 리뷰는 뺀다

프롬프트를 고칠 때는 이 연습용으로만 확인한다. data/gold_genre.xlsx는 마지막 평가에만 쓴다.
"""
import pandas as pd

from compare_labels import GENRE
from sample_gold import DATA, MARKS


def main():
    df = pd.read_excel(DATA / 'read_genre_정리.xlsx', sheet_name='맞춰 보기', keep_default_na=False)
    ids = pd.read_excel(DATA / 'read_genre.xlsx', keep_default_na=False)
    if not df[['번호', '리뷰']].equals(ids[['번호', '리뷰']]):
        raise SystemExit('read_genre.xlsx와 리뷰 순서가 달라서 멈춥니다.')
    fixed = df['고칠 것 (다르면 적기)'].str.strip()
    found = fixed.where(fixed != '', df['큰 범주']).map(lambda text: {w.strip() for w in text.split(',')})
    names = [*GENRE, MARKS[0]]
    unknown = sorted(set().union(*found) - {*names, MARKS[1]})
    if unknown:
        raise SystemExit(f"모르는 범주: {', '.join(unknown) or '빈칸'}")
    table = pd.DataFrame({'review_id': ids['review_id'], **{name: found.map(lambda s, n=name: int(n in s)) for name in names}})
    table = table[~found.map(lambda s: MARKS[1] in s)]
    table.to_csv(DATA / 'dev_genre.csv', index=False, encoding='utf-8-sig')
    print(table[names].sum().rename('건수').to_string())
    print(f"저장: data/dev_genre.csv ({len(table)}건, 애매함 {len(df) - len(table)}건 제외, 고친 것 {(fixed != '').sum()}건)")


if __name__ == '__main__':
    main()
