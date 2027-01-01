"""2026년에 나온 생존 게임 목록 만들기 (API 키 필요 없음)

실행: python list_games.py   (약 2분)
결과: data/games_2026.xlsx           넣기와 종류는 직접 적는다. 이미 있으면 덮어쓰지 않고 멈춘다
      data/games_2026_excluded.csv   2026년 전에 쓴 리뷰가 있어서 뺀 게임

남기는 기준: 처음 나온 날이 2026년(한국 시간), 전체 리뷰 30건 이상, '생존' 태그가 5번째 안,
2026년 한국어 리뷰 30건 이상, 2026년 전에 쓴 리뷰가 없음.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from count_reviews import KST, OUT, count, rate, save

QUERY = 'https://api.steampowered.com/IStoreQueryService/Query/v1/'
ITEMS = 'https://api.steampowered.com/IStoreBrowseService/GetItems/v1'
TAGS = 'https://store.steampowered.com/tagdata/populartags/koreana'
CONTEXT = {'language': 'koreana', 'country_code': 'KR'}
SURVIVAL, TAG_RANK, MIN_REVIEWS = 1662, 5, 30
WORKERS = 4  # 동시에 보내는 요청 수. 호출 간격과 재시도는 get()과 count()가 맡는다
KOREAN = 4  # supported_languages의 elanguage 번호
START = int(datetime(2026, 1, 1, tzinfo=KST).timestamp())
# 끝을 지금으로 둔다. Steam은 실패한 응답도 저장해 두고 똑같은 요청에 되풀이해서, 실행할 때마다 요청이 달라야 한다
END = min(int(datetime(2027, 1, 1, tzinfo=KST).timestamp()) - 1, int(time.time()))
KINDS = ['탐험·제작', '공포·추격', '슈팅·약탈', '경영·기타']
PATH = OUT / 'games_2026.xlsx'
WIDTHS = {'appid': 10, '게임': 34, '처음 나온 날': 13, '한국어 리뷰': 11, '추천 비율': 10, '앞서 해보기': 11,
          '한국어 지원': 12, '상위 태그 6개': 52, 'Steam 주소': 46, '넣기': 8, '종류': 13, '메모': 30}


def get(url, params=None):
    if params:
        url += '?' + urllib.parse.urlencode({'input_json': json.dumps(params)})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=30) as res:
                data = json.load(res)
            time.sleep(1)
            return data
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
        except OSError:  # 연결 오류와 시간 초과
            pass
        time.sleep(10 * (attempt + 1))
    raise RuntimeError('5번 시도했지만 응답이 없습니다. 조금 뒤에 다시 실행하세요.')


def page(start):
    return get(QUERY, {'context': CONTEXT, 'query': {
        'start': start, 'count': 500,
        'sort': 2,  # 11은 페이지끼리 겹쳐서 빠지는 게임이 생긴다
        'filters': {'released_only': True, 'type_filters': {'include_games': True},
                    'tagids_must_match': [{'tagids': [str(SURVIVAL)]}]}}})['response']


def survival_ids(pool):
    """'생존' 태그가 붙은, 이미 나온 게임의 appid 전부"""
    first = page(0)
    total = first['metadata']['total_matching_records']
    pages = [first, *pool.map(page, range(500, total, 500))]
    ids = {i['appid'] for p in pages for i in p.get('ids', [])}
    print(f'생존 태그 게임 {len(ids):,}개 (Steam 표시 {total:,}개)')
    if len(ids) != total:
        raise SystemExit('Steam이 표시한 수와 달라서 멈춥니다. 다시 실행하세요.')
    return sorted(ids)


def details(ids):
    """게임 정보. 한 번에 100개까지"""
    data = get(ITEMS, {'ids': [{'appid': a} for a in ids], 'context': CONTEXT, 'data_request': {
        'include_release': True, 'include_reviews': True, 'include_tag_count': 20,
        'include_supported_languages': True}})
    return data['response']['store_items']


def released(item):
    """처음 나온 시각. 앞서 해보기로 먼저 나왔으면 그때"""
    release = item.get('release', {})
    return release.get('original_steam_release_date') or release.get('steam_release_date') or 0


def fits(item):
    reviews = item.get('reviews', {}).get('summary_filtered', {}).get('review_count', 0)
    return START <= released(item) <= END and reviews >= MIN_REVIEWS and SURVIVAL in item.get('tagids', [])[:TAG_RANK]


def korean_support(item):
    for language in item.get('supported_languages', []):
        if language['elanguage'] == KOREAN and language.get('supported'):
            return '글자+음성' if language.get('full_audio') else '글자'
    return '없음'


def write(rows):
    book = Workbook()
    sheet = book.active
    sheet.title = '게임'
    sheet.append(list(WIDTHS))
    for row in rows:
        sheet.append(row)
    for row in sheet.iter_rows():
        for cell in row:
            top = cell.row == 1
            cell.font = Font(name='맑은 고딕', size=10, bold=top, color='FFFFFF' if top else '1F2937')
            cell.alignment = Alignment(vertical='center', wrap_text=True)
            if top:
                cell.fill = PatternFill('solid', fgColor='334155')
            elif cell.column_letter in 'JKL':
                cell.fill = PatternFill('solid', fgColor='FFF7CC')  # 직접 적는 칸
    for cell, width in zip(sheet[1], WIDTHS.values()):
        sheet.column_dimensions[cell.column_letter].width = width
    for i in range(2, len(rows) + 2):
        sheet.cell(i, 2).data_type = 's'  # '='로 시작하는 이름도 글자로 둔다
        sheet.cell(i, 9).hyperlink = sheet.cell(i, 9).value
    sheet.freeze_panes = 'C2'
    for column, choices in (('J', ['1', '0']), ('K', KINDS)):
        choice = DataValidation(type='list', formula1=f'"{",".join(choices)}"', allow_blank=True, showErrorMessage=True,
                                errorTitle='목록에서 골라 주세요', error=', '.join(choices))
        sheet.add_data_validation(choice)
        choice.add(f'{column}2:{column}{len(rows) + 1}')
    book.save(PATH)


def main():
    if PATH.exists():
        raise SystemExit(f'이미 있어서 멈춥니다: data/{PATH.name}')
    names = {t['tagid']: t['name'] for t in get(TAGS)}
    with ThreadPoolExecutor(WORKERS) as pool:
        ids = survival_ids(pool)
        parts = pool.map(details, [ids[i:i + 100] for i in range(0, len(ids), 100)])
        found = [item for part in parts for item in part if fits(item)]
        print(f'2026년에 나왔고 리뷰와 태그 기준에 맞는 게임 {len(found)}개')
        counts = list(pool.map(lambda item: count(item['appid'], 'koreana', START, END), found))

    rows, excluded = [], []
    for item, (total, positive) in zip(found, counts):
        if total < MIN_REVIEWS:
            continue
        appid, name = item['appid'], item['name']
        day = datetime.fromtimestamp(released(item), KST).strftime('%Y-%m-%d')
        old, _ = count(appid, 'all', 1, START - 1)  # 0부터 세면 Steam이 날짜 조건을 무시한다
        if old:
            excluded.append([appid, name, day, total, f'2026년 전에 쓴 리뷰 {old:,}건'])
            continue
        rows.append([appid, name, day, total, rate(total, positive), '예' if item.get('is_early_access') else '아니요',
                     korean_support(item), ', '.join(names.get(t, str(t)) for t in item['tagids'][:6]),
                     f'https://store.steampowered.com/app/{appid}/', None, None, None])
    rows.sort(key=lambda r: -r[3])

    OUT.mkdir(exist_ok=True)
    save('games_2026_excluded.csv', ['appid', '게임', '처음 나온 날', '한국어 리뷰', '이유'], excluded)
    write(rows)
    print(f'저장: data/{PATH.name} ({len(rows)}개, 한국어 리뷰 {sum(r[3] for r in rows):,}건)')


if __name__ == '__main__':
    main()
