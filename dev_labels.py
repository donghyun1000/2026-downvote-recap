"""직접 읽은 30건을 연습용 정답으로 바꾸기

실행: python dev_labels.py
입력: data/read_30.csv 의 '불만' 열
결과: data/dev_30.csv

프롬프트를 고칠 때는 이 30건으로 확인한다. 정답 200건으로 고치면 문제를 미리 보고 시험을 치는 셈이다.
"""
import pandas as pd

from sample_gold import DATA, MARKS, attributes

GROUPS = {
    '콘텐츠·스토리': ['콘텐츠 부족', '변화 부족', '스토리'],
    '버그·오류': ['버그', '실행 오류', '서버 오류', '저장 오류'],
    '편의성': ['불편함', '설명 부족'],
    '재미': ['재미없음', '지루함'],
    '기타': ['멀미', '소리'],
    MARKS[0]: ['없음'],
}
WORDS = {word: name for name, words in GROUPS.items() for word in words}


def main():
    df = pd.read_csv(DATA / 'read_30.csv', keep_default_na=False)
    names = [*(name for name, _ in attributes()), MARKS[0]]
    found = df['불만'].map(lambda text: {WORDS.get(w.strip(), w.strip()) for w in text.split(',')})
    unknown = sorted(set().union(*found) - set(names))
    if unknown:
        raise SystemExit(f"어느 속성인지 모르는 단어: {', '.join(unknown) or '빈칸'}. GROUPS에 추가하세요.")
    table = pd.DataFrame({'review_id': df['review_id'], **{name: found.map(lambda s, n=name: int(n in s)) for name in names}})
    table.to_csv(DATA / 'dev_30.csv', index=False, encoding='utf-8-sig')
    print(table[names].sum().rename('건수').to_string())
    print(f'저장: data/dev_30.csv ({len(table)}건)')


if __name__ == '__main__':
    main()
