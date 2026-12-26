"""Steam 리뷰 모으기 (API 키 필요 없음, 설치할 패키지 없음)

실행: python collect_reviews.py                      Subnautica 2 한국어
      python collect_reviews.py --language english   다른 언어
결과: data/reviews_{appid}_{언어}.csv

작성자의 Steam ID와 프로필 정보는 저장하지 않는다.
data/ 는 .gitignore 로 제외한다. 리뷰 원문을 저장소에 올리지 않는다.
"""
import argparse
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

URL = 'https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/'
KST = timezone(timedelta(hours=9))
OUT = Path(__file__).resolve().parent / 'data'
FIELDS = ['review_id', 'language', 'text', 'recommended', 'created_at', 'updated_at', 'playtime_hours',
          'early_access', 'steam_purchase', 'received_free', 'refunded', 'votes_up']


def request(params):
    url = URL + '?' + urllib.parse.urlencode({'input_json': json.dumps(params)})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=30) as res:
                data = json.load(res)['response']
            time.sleep(1)
            return data
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(10 * (attempt + 1))  # 호출이 많거나 연결이 끊기면 쉬었다가 다시
    raise RuntimeError('5번 시도했지만 응답이 없습니다. 조금 뒤에 다시 실행하세요.')


def kst(timestamp):
    return datetime.fromtimestamp(timestamp, KST).strftime('%Y-%m-%d %H:%M:%S')


def to_row(r):
    return {
        'review_id': r['recommendationid'],
        'language': r['language'],
        'text': r.get('review', ''),
        'recommended': int(r['voted_up']),
        'created_at': kst(r['timestamp_created']),
        'updated_at': kst(r['timestamp_updated']),
        'playtime_hours': round(r.get('author', {}).get('playtime_at_review', 0) / 60, 1),  # 리뷰를 쓸 때까지
        'early_access': int(r.get('written_during_early_access', False)),
        'steam_purchase': int(r.get('steam_purchase', False)),
        'received_free': int(r.get('received_for_free', False)),
        'refunded': int(r.get('refunded', False)),
        'votes_up': r.get('votes_up', 0),
    }


def collect(appid, language):
    rows, total, cursor, used = {}, None, '*', set()
    while cursor and cursor not in used:
        used.add(cursor)
        data = request({
            'appid': appid, 'languages': [language], 'cursor': cursor,
            'filter': 1,         # 1 = 최신순. 끝까지 모으려면 최신순이나 수정순이어야 한다
            'purchase_type': 1,  # 1 = Steam 구매 + 그 외 모두
            'num_per_page': 100,
        })
        if total is None:
            total = data.get('query_summary', {}).get('total_reviews', 0)
        reviews = data.get('reviews', [])
        if not reviews:
            break
        rows.update((r['recommendationid'], to_row(r)) for r in reviews)  # 같은 리뷰는 한 번만
        cursor = data.get('cursor')
        print(f'  {len(rows):,} / {total:,}건')
    return list(rows.values()), total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--appid', type=int, default=1962700, help='기본값: Subnautica 2')
    parser.add_argument('--language', default='koreana')
    args = parser.parse_args()

    rows, total = collect(args.appid, args.language)
    if not rows:
        raise SystemExit('모은 리뷰가 없습니다. appid와 언어를 확인하세요.')
    OUT.mkdir(exist_ok=True)
    path = OUT / f'reviews_{args.appid}_{args.language}.csv'
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    length = [len(r['text'].strip()) for r in rows]
    print(f'\n저장: data/{path.name}')
    print(f'모은 리뷰   {len(rows):,}건 (Steam 표시 {total:,}건)')
    print(f"추천 비율   {sum(r['recommended'] for r in rows) / len(rows) * 100:.1f}%")
    print(f"기간        {min(r['created_at'] for r in rows)[:10]} ~ {max(r['created_at'] for r in rows)[:10]}")
    print(f'빈 글       {sum(n == 0 for n in length):,}건')
    print(f'10자 미만   {sum(0 < n < 10 for n in length):,}건')
    print(f'글자 수     중앙값 {sorted(length)[len(length) // 2]:,}자')


if __name__ == '__main__':
    main()
