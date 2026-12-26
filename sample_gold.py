"""직접 분류할 정답용 리뷰 200건 뽑기 (네 기간에서 50건씩, 추천과 비추천은 그 기간의 실제 비율대로)

실행: python sample_gold.py
결과: data/gold_200.xlsx       직접 적는 파일. 이미 있으면 덮어쓰지 않고 멈춘다
      data/gold_200_info.csv   리뷰별 기간, 작성일, 추천 여부. 다 적을 때까지 보지 않는다

추천 여부와 작성일을 보면 판단이 끌려갈 수 있어서 적는 파일에는 넣지 않는다.
앞에서 읽어 본 리뷰(read_30, keyword_check)는 뺀다.
"""
import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
OUT = DATA / 'gold_200.xlsx'
PERIODS = {'5/15~5/17': ('2026-05-15', '2026-05-17'), '5/18~5/20': ('2026-05-18', '2026-05-20'),
           '5/21~5/31': ('2026-05-21', '2026-05-31'), '6/1 이후': ('2026-06-01', '9999-12-31')}
PER_PERIOD, SEED = 50, 42
MARKS = ['불만 없음', '애매함']


def attributes():
    """백엔드와 같은 속성 목록을 쓴다: [(이름, 기준)]"""
    base = json.loads((ROOT / 'backend/reviews/fixtures/base.json').read_text(encoding='utf-8'))
    found = [r['fields'] for r in base if r['model'] == 'reviews.attribute']
    return [(a['name'], a['definition']) for a in sorted(found, key=lambda a: a['order'])]


def pick():
    df = pd.read_csv(DATA / 'reviews_1962700_koreana.csv', keep_default_na=False)
    seen = {i for name in ('read_30', 'keyword_check') for i in pd.read_csv(DATA / f'{name}.csv')['review_id']}
    df['작성일'] = df['created_at'].str[:10]
    parts = []
    for name, days in PERIODS.items():
        period = df[df['작성일'].between(*days)]
        new = period[~period['review_id'].isin(seen)]
        good = round(PER_PERIOD * period['recommended'].mean())  # 우연히 한쪽으로 쏠리지 않게 건수를 정해 둔다
        for value, n in ((1, good), (0, PER_PERIOD - good)):
            parts.append(new[new['recommended'] == value].sample(n, random_state=SEED).assign(기간=name))
    return pd.concat(parts).sample(frac=1, random_state=SEED).reset_index(drop=True)


def write(picked):
    names = attributes()
    header = ['번호', 'review_id', '리뷰', *(n for n, _ in names), *MARKS]
    book = Workbook()
    sheet, guide = book.active, book.create_sheet('적는 법')
    sheet.title = '정답'
    line = Border(bottom=Side(style='thin', color='D0D5DD'), right=Side(style='thin', color='E4E7EC'))
    sheet.append(header)
    for i, r in enumerate(picked.itertuples(), 1):
        sheet.append([i, str(r.review_id), None])
        text = ILLEGAL_CHARACTERS_RE.sub('', r.text).replace('\r\n', '\n').strip()  # 엑셀에 못 넣는 숨은 글자 제거
        cell = sheet.cell(i + 1, 3, text)
        cell.data_type = 's'  # '='로 시작하는 리뷰도 글자로 둔다
        lines = sum(max(1, -(-len(part) * 7 // 320)) for part in text.split('\n'))
        sheet.row_dimensions[i + 1].height = min(300, max(30, lines * 15 + 4))
    for row in sheet.iter_rows(min_row=1, max_col=len(header)):
        for cell in row:
            top = cell.row == 1
            cell.font = Font(name='맑은 고딕', size=10, bold=top, color='FFFFFF' if top else '1F2937')
            cell.alignment = Alignment(horizontal='left' if cell.column == 3 and not top else 'center',
                                       vertical='center' if top else 'top', wrap_text=True)
            cell.border = line
            if top:
                cell.fill = PatternFill('solid', fgColor='334155')
            elif cell.column > 3:
                cell.fill = PatternFill('solid', fgColor='FFF7CC' if cell.column <= 3 + len(names) else 'EEF2F6')
    sheet.row_dimensions[1].height = 32
    for column, width in {'A': 6, 'B': 12, 'C': 80}.items():
        sheet.column_dimensions[column].width = width
    for i in range(4, len(header) + 1):
        sheet.column_dimensions[sheet.cell(1, i).column_letter].width = 10
    sheet.freeze_panes = 'D2'
    last = sheet.cell(len(picked) + 1, len(header)).coordinate
    only_one = DataValidation(type='list', formula1='"1"', allow_blank=True, showErrorMessage=True,
                              errorTitle='1만 적을 수 있어요', error='불만이 있으면 1, 없으면 빈칸으로 두세요.')
    sheet.add_data_validation(only_one)
    only_one.add(f'D2:{last}')

    guide.append(['칸', '언제 1을 적나'])
    for row in [*names, ('불만 없음', '불만이 하나도 없을 때. 칭찬만 있거나 내용이 없을 때'), ('애매함', '정하기 어려울 때. 나중에 다시 본다'),
                ('', ''), ('규칙', '불만만 적는다. 칭찬은 적지 않는다'), ('', '한 리뷰에 불만이 여러 개면 모두 1을 적는다'),
                ('', '리뷰마다 적어도 한 칸에는 1이 있어야 한다')]:
        guide.append(row)
    for row in guide.iter_rows():
        for cell in row:
            cell.font = Font(name='맑은 고딕', size=11, bold=cell.row == 1 or cell.column == 1)
            cell.alignment = Alignment(vertical='top', wrap_text=True)
    guide.column_dimensions['A'].width, guide.column_dimensions['B'].width = 16, 80
    book.save(OUT)


def main():
    if OUT.exists():
        raise SystemExit(f'이미 있어서 멈춥니다: data/{OUT.name}')
    picked = pick()
    write(picked)
    picked[['review_id', '기간', '작성일', 'recommended']].to_csv(DATA / 'gold_200_info.csv', index=False, encoding='utf-8-sig')
    print(f'저장: data/{OUT.name} ({len(picked)}건), data/gold_200_info.csv')


if __name__ == '__main__':
    main()
