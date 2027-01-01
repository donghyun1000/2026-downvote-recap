"""2026년 생존 게임 리뷰에서 직접 분류할 정답용 150건 뽑기

실행: python sample_gold_genre.py
결과: data/gold_genre.xlsx       직접 적는 파일. 이미 있으면 덮어쓰지 않고 멈춘다
      data/gold_genre_info.csv   리뷰별 추천 여부와 가중치. 다 적을 때까지 보지 않는다

서브노티카 2는 24건(비추천 12, 추천 12), 나머지는 게임마다 7건(비추천 4, 추천 3). 비추천이 모자라면 추천으로 채운다.
가중치는 그 게임의 추천(또는 비추천) 전체 수 ÷ 뽑은 수다. 전체 비율을 계산할 때 곱한다.
앞에서 읽거나 분류한 리뷰와 빈 글은 뺀다. 범주와 규칙은 genre_attributes.json을 쓴다.
"""
import json

import pandas as pd
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from collect_reviews import chosen_games
from sample_gold import DATA, MARKS, ROOT, SEED
from sample_read import SUBNAUTICA2

PATH, INFO = DATA / 'gold_genre.xlsx', DATA / 'gold_genre_info.csv'
SIZES = {SUBNAUTICA2: (12, 12)}  # (비추천, 추천)
DEFAULT_SIZE = (4, 3)
SEEN = ['gold_200_info.csv', 'read_30.csv', 'dev_30.csv', 'keyword_check.csv']  # 이미 본 리뷰. read_genre.xlsx는 따로 읽는다
FIRST = 5  # 범주가 시작하는 열


def seen_ids():
    parts = [pd.read_csv(DATA / name, usecols=['review_id'], dtype=str) for name in SEEN]
    parts.append(pd.read_excel(DATA / 'read_genre.xlsx', usecols=['review_id'], dtype=str))
    return set(pd.concat(parts)['review_id'])


def pick():
    seen, parts = seen_ids(), []
    for appid, name in chosen_games():
        df = pd.read_csv(DATA / 'reviews_2026' / f'{appid}.csv', keep_default_na=False, dtype={'review_id': str})
        new = df[(df['text'].str.strip() != '') & ~df['review_id'].isin(seen)]
        bad, good = SIZES.get(appid, DEFAULT_SIZE)
        short = max(0, bad - (new['recommended'] == 0).sum())
        for value, n in ((0, bad - short), (1, good + short)):
            if n:
                total = (df['recommended'] == value).sum()
                parts.append(new[new['recommended'] == value].sample(n, random_state=SEED)
                             .assign(게임=name, 가중치=total / n))
    return pd.concat(parts).sample(frac=1, random_state=SEED).reset_index(drop=True)


def write(picked, path=PATH, criteria='genre_attributes.json'):
    guide_text = json.loads((ROOT / criteria).read_text(encoding='utf-8'))
    names = [(c['name'], c['definition']) for c in guide_text['categories']]
    header = ['번호', 'review_id', '게임', '리뷰', *(n for n, _ in names), *MARKS, '확인']
    check = len(header)
    first, last = get_column_letter(FIRST), get_column_letter(check - 1)
    book = Workbook()
    sheet, guide = book.active, book.create_sheet('적는 법')
    sheet.title = '정답'
    line = Border(bottom=Side(style='thin', color='D0D5DD'), right=Side(style='thin', color='E4E7EC'))
    sheet.append(header)
    for i, r in enumerate(picked.itertuples(), 2):
        sheet.append([i - 1, r.review_id])
        text = ILLEGAL_CHARACTERS_RE.sub('', r.text).replace('\r\n', '\n').strip()  # 엑셀에 못 넣는 숨은 글자 제거
        for column, value in ((3, r.게임), (4, text)):
            sheet.cell(i, column, value).data_type = 's'  # '='로 시작해도 글자로 둔다
        sheet.cell(i, check, f'=IF(COUNTIF({first}{i}:{last}{i},1)=0,"아직","")')
        lines = sum(max(1, -(-len(part) * 7 // 320)) for part in text.split('\n'))
        sheet.row_dimensions[i].height = min(300, max(30, lines * 15 + 4))
    for row in sheet.iter_rows(max_col=check):
        for cell in row:
            top = cell.row == 1
            cell.font = Font(name='맑은 고딕', size=10, bold=top, color='FFFFFF' if top else '1F2937')
            cell.alignment = Alignment(horizontal='left' if cell.column == 4 and not top else 'center',
                                       vertical='center' if top else 'top', wrap_text=True)
            cell.border = line
            if top:
                cell.fill = PatternFill('solid', fgColor='334155')
            elif FIRST <= cell.column < check:
                cell.fill = PatternFill('solid', fgColor='FFF7CC' if cell.column < FIRST + len(names) else 'EEF2F6')
    sheet.row_dimensions[1].height = 32
    for i in range(1, check + 1):
        sheet.column_dimensions[get_column_letter(i)].width = {1: 6, 2: 12, 3: 16, 4: 80}.get(i, 10)
    sheet.freeze_panes = f'{first}2'
    only_one = DataValidation(type='list', formula1='"1"', allow_blank=True, showErrorMessage=True,
                              errorTitle='1만 적을 수 있어요', error='불만이 있으면 1, 없으면 빈칸으로 두세요.')
    sheet.add_data_validation(only_one)
    only_one.add(f'{first}2:{last}{len(picked) + 1}')

    guide.append(['칸', '언제 1을 적나'])
    for row in [*names, ('불만 없음', '불만이 하나도 없을 때. 칭찬만 있거나 내용이 없을 때'), ('애매함', '정하기 어려울 때. 나중에 다시 본다'),
                ('확인', '적지 않는 칸. 그 줄에 1이 하나도 없으면 "아직"이 보인다'), ('', ''),
                *(('' if i else '규칙', rule) for i, rule in enumerate(guide_text['rules'])),
                ('', '한 리뷰에 불만이 여러 개면 모두 1을 적는다')]:
        guide.append(row)
    for row in guide.iter_rows():
        for cell in row:
            cell.font = Font(name='맑은 고딕', size=11, bold=cell.row == 1 or cell.column == 1)
            cell.alignment = Alignment(vertical='top', wrap_text=True)
    guide.column_dimensions['A'].width, guide.column_dimensions['B'].width = 18, 80
    book.save(path)


def main():
    for path in (PATH, INFO):
        if path.exists():
            raise SystemExit(f'이미 있어서 멈춥니다: data/{path.name}')
    picked = pick()
    write(picked)
    picked[['review_id', '게임', 'recommended', '가중치']].to_csv(INFO, index=False, encoding='utf-8-sig')
    print(f'저장: data/{PATH.name} ({len(picked)}건), data/{INFO.name}')


if __name__ == '__main__':
    main()
