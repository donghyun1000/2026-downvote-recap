"""2026년에 나온 게임 전체의 한국어 리뷰를 한 해가 끝난 뒤에 다시 모으기 (API 키 필요 없음)

draft_all.py는 12월 31일 새벽까지만 모았다. 사이트에는 2026년 전체가 필요해서, 게임마다 새로 받아 덮어쓴다.
실행: python collect_all.py   (약 20분, Qwen이 분류하는 중에 돌려도 된다)
      중간에 멈추면 같은 명령으로 이어서 한다. 2027년에 받은 파일은 건너뛴다
입력: data/games_all_2026.csv
결과: data/reviews_all_2026/{appid}.csv

새로 늘어난 비추천 리뷰는 classify_all.py --all을 한 번 더 실행하면 그것만 분류한다.
"""
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import pandas as pd

from collect_reviews import KST, MAX_GAP, OUT, collect, save
from list_games import START, WORKERS

REVIEWS = OUT / 'reviews_all_2026'
YEAR_END = int(datetime(2027, 1, 1, tzinfo=KST).timestamp())


def collect_one(appid):
    """새로 받은 리뷰 수. 모은 수가 Steam 표시 수와 크게 다르면 앞서 모은 파일을 덮어쓰지 않는다"""
    # Steam은 실패한 응답을 저장해 두고 똑같은 요청에 되풀이한다. 끝이 정해졌으니 시작을 몇 초 앞당겨 요청을 다르게 만든다
    start = START - int(time.time()) % 3600
    rows, total = collect(appid, 'koreana', (start, YEAR_END - 1), quiet=True)
    rows = [r for r in rows if r['created_at'].startswith('2026')]
    if not rows or abs(len(rows) - total) > max(MAX_GAP, total * 0.005):
        raise ValueError(f'모은 수 {len(rows):,}, Steam 표시 수 {total or 0:,}')
    part = REVIEWS / f'{appid}.part'
    save(part, rows)
    part.replace(REVIEWS / f'{appid}.csv')  # 저장하다 꺼져도 반쪽 파일이 남지 않는다
    return len(rows)


def fresh(appid):
    path = REVIEWS / f'{appid}.csv'
    return path.exists() and path.stat().st_mtime >= YEAR_END


def main():
    if time.time() < YEAR_END:
        raise SystemExit('2026년이 끝난 뒤에 실행하세요.')
    games = pd.read_csv(OUT / 'games_all_2026.csv', usecols=['appid', '이름', '한국어 리뷰 수'], keep_default_na=False)
    todo = [g for g in games.itertuples(index=False) if not fresh(g.appid)]
    print(f'다시 받을 게임 {len(todo):,}개 (이미 받은 것 {len(games) - len(todo):,}개)', flush=True)
    problems, got = [], 0
    with ThreadPoolExecutor(WORKERS) as pool:
        futures = {pool.submit(collect_one, g.appid): g for g in todo}
        for n, future in enumerate(as_completed(futures), 1):
            try:
                got += future.result()
            except Exception as e:  # 한 게임이 안 되어도 나머지는 계속한다
                problems.append(f'  {futures[future].이름}: {e}')
            if n % 20 == 0 or n == len(todo):
                print(f'  {n:,} / {len(todo):,}개, 리뷰 {got:,}건', flush=True)
    if problems:
        raise SystemExit('\n'.join([f'못 받은 게임 {len(problems)}개. 같은 명령을 한 번 더 실행하면 이 게임만 받습니다', *problems]))
    print('모두 받았습니다.')


if __name__ == '__main__':
    main()
