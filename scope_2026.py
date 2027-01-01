"""2026년에 나온 Steam 게임 전체의 규모 조사 (API 키 필요 없음)

실행: python scope_2026.py   멈추면 같은 명령으로 이어서 한다
결과: data/scope_2026.csv              게임별 한국어 리뷰 수. 요약은 터미널에 표시
      data/scope_2026_progress.jsonl   중간 저장. 처음부터 다시 세려면 이 파일을 지운다

기준: 게임만, 처음 나온 날이 2026년(한국 시간), 전체 리뷰 30건 이상. 생존 태그 조건은 없다.
2026년 한국어 리뷰의 수만 세고 본문은 받지 않는다. 2026년 전에 쓴 리뷰가 있는 게임은 빼지 않고 표시만 한다.
"""
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from http.client import HTTPException
from threading import Lock

from count_reviews import KST, OUT, count, save
from list_games import CONTEXT, END, MIN_REVIEWS, QUERY, START, TAGS, WORKERS, get, released

PROGRESS = OUT / 'scope_2026_progress.jsonl'
PAGE, CAP, LEVELS, TOP_TAGS = 500, 200, (10, 30, 50, 100), 15
LOCK = Lock()


def load():
    done = {}
    for line in PROGRESS.read_text(encoding='utf-8').splitlines() if PROGRESS.exists() else []:
        try:
            done.update([json.loads(line)])
        except ValueError:  # 저장하다 꺼져서 잘린 줄. 그 게임은 다시 센다
            pass
    return done


def keep(done, key, value):
    with LOCK, open(PROGRESS, 'a', encoding='utf-8') as f:
        f.write('\n' + json.dumps([key, value], ensure_ascii=False))  # 앞에서 줄을 바꿔야 잘린 줄에 이어 붙지 않는다
        done[key] = value


def page(start):
    """이미 나온 게임 500개의 (전체 수, appid, 기준에 맞는 게임). 게임 정보를 함께 받아서 요청을 줄인다"""
    data = get(QUERY, {
        'context': CONTEXT,
        'query': {'start': start, 'count': PAGE, 'sort': 2, 'filters': {'released_only': True, 'type_filters': {'include_games': True}}},
        'data_request': {'include_release': True, 'include_reviews': True, 'include_tag_count': 20},
    })['response']
    fit = [{'appid': i['appid'], 'name': i['name'], 'tags': i.get('tagids', [])[:6],
            'day': datetime.fromtimestamp(released(i), KST).strftime('%Y-%m-%d')} for i in data['store_items']
           if START <= released(i) <= END and i.get('reviews', {}).get('summary_filtered', {}).get('review_count', 0) >= MIN_REVIEWS]
    return data['metadata']['total_matching_records'], [i['appid'] for i in data['ids']], fit


def find_games(pool):
    first = page(0)
    pages = [first, *pool.map(page, range(PAGE, first[0], PAGE))]
    ids = {i for _, part, _ in pages for i in part}
    print(f'이미 나온 게임 {len(ids):,}개 (Steam 표시 {first[0]:,}개)', flush=True)
    if len(ids) != first[0]:
        raise SystemExit('Steam이 표시한 수와 달라서 멈춥니다. 다시 실행하세요.')
    return [game for _, _, fit in pages for game in fit]


def run(pool, done, name, work, games):
    """아직 안 센 게임만 세고, 한 건마다 바로 저장한다"""
    todo = [g['appid'] for g in games if f"{name}:{g['appid']}" not in done]
    print(f'{name}: {len(games) - len(todo):,}개는 끝남, {len(todo):,}개 남음', flush=True)
    futures, failed = [pool.submit(lambda a: keep(done, f'{name}:{a}', work(a)), a) for a in todo], 0
    try:
        for n, future in enumerate(as_completed(futures), 1):
            try:
                future.result()
            except (KeyError, ValueError, HTTPException):  # 응답이 비었거나 깨짐. 다음에 실행할 때 다시 센다
                failed += 1
            if n % 500 == 0:
                print(f'  {n:,} / {len(todo):,}', flush=True)
    except BaseException:  # 429가 계속되면 count()가 멈춘다. 남은 요청도 보내지 않는다
        pool.shutdown(cancel_futures=True)
        raise
    return failed


def summarize(rows):
    """rows = [(appid, 이름, 나온 날, 한국어 리뷰, 추천, 태그, 전 리뷰 여부)]"""
    print(f'\n2026년에 나온 게임 {len(rows):,}개, 한국어 리뷰 {sum(r[3] for r in rows):,}건 (추천 {sum(r[4] for r in rows):,}건), '
          f"2026년 전 리뷰가 있는 게임 {sum(r[6] == '예' for r in rows):,}개")
    print(f'\n| 한국어 리뷰 | 게임 수 | 리뷰 합계 | 게임당 {CAP}건까지 | 2026년 전 리뷰가 있는 게임 |\n|---|---:|---:|---:|---:|')
    for level in LEVELS:
        part = [r for r in rows if r[3] >= level]
        print(f"| {level}건 이상 | {len(part):,} | {sum(r[3] for r in part):,} | {sum(min(r[3], CAP) for r in part):,} | {sum(r[6] == '예' for r in part):,} |")
    tags, korean = (Counter(t for r in part for t in r[5].split(', ') if t) for part in (rows, [r for r in rows if r[3] >= 30]))
    print('\n| 상위 태그 | 게임 수 | 한국어 리뷰 30건 이상 |\n|---|---:|---:|')
    for tag, n in tags.most_common(TOP_TAGS):
        print(f'| {tag} | {n:,} | {korean[tag]:,} |')


def main():
    done = load()
    with ThreadPoolExecutor(WORKERS) as pool:
        if 'games' not in done:
            keep(done, 'games', find_games(pool))
        if 'names' not in done:
            keep(done, 'names', {str(t['tagid']): t['name'] for t in get(TAGS)})
        games, names = done['games'], done['names']
        failed = run(pool, done, 'korean', lambda a: count(a, 'koreana', START, END), games)
        # 0부터 세면 Steam이 날짜 조건을 무시한다. 실패한 응답이 되풀이되지 않게 시작 시각을 실행마다 바꾼다
        failed += run(pool, done, 'old', lambda a: count(a, 'all', 1 + END % 86400, START - 1)[0], games)
    if failed:
        raise SystemExit(f'응답이 이상한 요청이 {failed}번 있었습니다. 다시 실행하면 그 게임만 셉니다.')
    rows = [(g['appid'], g['name'], g['day'], *done[f"korean:{g['appid']}"], ', '.join(names.get(str(t), str(t)) for t in g['tags']),
             '예' if done[f"old:{g['appid']}"] else '아니요') for g in games]
    rows.sort(key=lambda r: -r[3])
    save('scope_2026.csv', ['appid', '이름', '처음 나온 날', '한국어 리뷰 수', '추천 수', '상위 태그 6개', '2026년 전 리뷰 여부'], rows)
    summarize(rows)


if __name__ == '__main__':
    main()
