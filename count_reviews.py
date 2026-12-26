"""Steam 게임의 언어별·월별 리뷰 수 세기 (API 키 필요 없음, 설치할 패키지 없음)

실행: python count_reviews.py
결과: data/review_counts_language.csv, data/review_counts_month.csv
리뷰 글과 작성자 정보는 저장하지 않고 개수만 저장한다.
"""
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

URL = 'https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/'
GAMES = {'Enshrouded': 1203620, 'Palworld': 1623730, 'Subnautica 2': 1962700}
LANGUAGES = ['all', 'koreana', 'english', 'schinese', 'japanese', 'german', 'french', 'russian']
MONTH_LANGUAGES = ['koreana', 'english']
START = (2026, 1)  # 월별 집계를 시작할 연, 월
KST = timezone(timedelta(hours=9))
OUT = Path(__file__).resolve().parent / 'data'


def count(appid, language, start=None, end=None):
    """조건에 맞는 (전체, 추천) 리뷰 수"""
    params = {
        'appid': appid, 'languages': [language],
        'filter': 1,         # 1 = 최신순
        'purchase_type': 1,  # 1 = Steam 구매 + 그 외 모두
        'num_per_page': 1,   # 개수만 필요해서 1건만 받는다
    }
    if start is not None:
        params['date_range_start'], params['date_range_end'] = start, end
    url = URL + '?' + urllib.parse.urlencode({'input_json': json.dumps(params)})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=20) as res:
                summary = json.load(res)['response'].get('query_summary', {})
            time.sleep(0.5)
            return summary.get('total_reviews', 0), summary.get('total_positive', 0)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(5 * (attempt + 1))  # 호출이 많거나 연결이 끊기면 쉬었다가 다시
    raise RuntimeError(f'5번 시도했지만 응답이 없습니다: appid={appid}, {language}')


def months(start, now):
    """(표시 이름, 시작 시각, 끝 시각) 목록. 한국 시간 기준"""
    y, m = start
    while (y, m) <= (now.year, now.month):
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        first, last = datetime(y, m, 1, tzinfo=KST), datetime(ny, nm, 1, tzinfo=KST)
        yield f'{y}-{m:02d}', int(first.timestamp()), int(last.timestamp()) - 1
        y, m = ny, nm


def rate(total, positive):
    return round(positive / total * 100, 1) if total else ''


def save(name, header, rows):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, 'w', newline='', encoding='utf-8-sig') as f:
        csv.writer(f).writerows([header, *rows])
    print(f'저장: data/{name} ({len(rows)}행)')


def main():
    now = datetime.now(KST)
    today = now.strftime('%Y-%m-%d')
    by_language, by_month = [], []
    for game, appid in GAMES.items():
        print(f'\n[{game}]')
        for language in LANGUAGES:
            total, positive = count(appid, language)
            by_language.append([today, game, language, total, positive, rate(total, positive)])
            print(f'  {language:<9} {total:>8,}건  추천 {rate(total, positive)}%')
        for language in MONTH_LANGUAGES:
            for label, start, end in months(START, now):
                total, positive = count(appid, language, start, end)
                by_month.append([today, game, language, label, total, positive, rate(total, positive)])
    print()
    save('review_counts_language.csv', ['수집일', '게임', '언어', '리뷰 수', '추천 수', '추천 비율(%)'], by_language)
    save('review_counts_month.csv', ['수집일', '게임', '언어', '월', '리뷰 수', '추천 수', '추천 비율(%)'], by_month)


if __name__ == '__main__':
    main()
