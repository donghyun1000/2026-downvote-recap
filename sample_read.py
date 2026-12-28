"""게임마다 직접 읽을 리뷰 3건씩 뽑기 (20자 이상, 비추천 2건 + 추천 1건)

실행: python collect_reviews.py --games   먼저 리뷰를 모은다
      python sample_read.py
결과: data/read_genre.xlsx   이미 있으면 덮어쓰지 않고 멈춘다

비추천이 모자라면 추천으로 채운다. 서브노티카 2는 이미 30건을 읽어서 뺀다.
'불만' 칸은 비워 둔다. 직접 읽고 채운다.
"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill

from collect_reviews import chosen_games
from sample_gold import DATA, SEED

PATH = DATA / 'read_genre.xlsx'
SUBNAUTICA2 = 1962700
PER_GAME, BAD, MIN_LENGTH = 3, 2, 20
WIDTHS = {'번호': 6, 'review_id': 12, '게임': 22, '추천': 6, '리뷰': 80, '불만': 40}


def pick(df):
    df = df[df['text'].str.strip().str.len() >= MIN_LENGTH]
    bad, good = df[df['recommended'] == 0], df[df['recommended'] == 1]
    n = min(BAD, len(bad))
    return pd.concat([bad.sample(n, random_state=SEED), good.sample(PER_GAME - n, random_state=SEED)])


def write(picked):
    book = Workbook()
    sheet = book.active
    sheet.title = '리뷰'
    sheet.append(list(WIDTHS))
    for i, r in enumerate(picked.itertuples(), 1):
        text = ILLEGAL_CHARACTERS_RE.sub('', r.text).replace('\r\n', '\n').strip()  # 엑셀에 못 넣는 숨은 글자 제거
        for column, value in enumerate([i, str(r.review_id), r.게임, r.recommended, text], 1):
            cell = sheet.cell(i + 1, column, value)
            if isinstance(value, str):
                cell.data_type = 's'  # '='로 시작해도 글자로 둔다
        lines = sum(max(1, -(-len(part) * 7 // 320)) for part in text.split('\n'))
        sheet.row_dimensions[i + 1].height = min(400, max(30, lines * 15 + 4))  # 엑셀의 최대 높이는 409
    for row in sheet.iter_rows(max_col=len(WIDTHS)):
        for cell in row:
            top = cell.row == 1
            cell.font = Font(name='맑은 고딕', size=10, bold=top, color='FFFFFF' if top else '1F2937')
            cell.alignment = Alignment(vertical='center' if top else 'top', wrap_text=True)
            if top:
                cell.fill = PatternFill('solid', fgColor='334155')
            elif cell.column == len(WIDTHS):
                cell.fill = PatternFill('solid', fgColor='FFF7CC')  # 직접 적는 칸
    for cell, width in zip(sheet[1], WIDTHS.values()):
        sheet.column_dimensions[cell.column_letter].width = width
    sheet.freeze_panes = 'A2'
    book.save(PATH)


def main():
    if PATH.exists():
        raise SystemExit(f'이미 있어서 멈춥니다: data/{PATH.name}')
    parts = [pick(pd.read_csv(DATA / 'reviews_2026' / f'{appid}.csv', keep_default_na=False)).assign(게임=name)
             for appid, name, _ in chosen_games() if appid != SUBNAUTICA2]
    picked = pd.concat(parts)
    write(picked)
    print(f"저장: data/{PATH.name} (게임 {len(parts)}개, {len(picked)}건, 비추천 {(picked['recommended'] == 0).sum()}건)")


if __name__ == '__main__':
    main()
