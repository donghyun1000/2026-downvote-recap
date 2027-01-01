"""2026년에 나온 게임 전체의 비추천 리뷰를 초벌 분류하기 (연습용. 사이트와 보고서에는 쓰지 않는다)

지금 범주로 어떤 불만이 안 잡히는지 보고, 새 범주가 필요한지 정하려고 만든다.
먼저 scope_2026.py를 끝내고 llama-server를 켜 둔다. 켜는 방법은 docs/LLM.md
실행: python draft_all.py --test   게임 3개, 리뷰 6건만 (약 1분)
      python draft_all.py          전체 (약 7~8시간). 멈추면 같은 명령으로 이어서 한다
결과: data/games_all_2026.csv            고른 게임과 종류
      data/reviews_all_2026/{appid}.csv  한국어 리뷰
      data/llm_all_draft_{버전}.csv      초벌 분류

기준: 2026년 한국어 리뷰 30건 이상, 2026년 전 리뷰 없음, 성인 게임 제외.
게임마다 글이 있는 비추천 리뷰를 최대 10건 무작위로 뽑는다. 이미 분류한 생존 게임 19개는 뺀다.
"""
import argparse
import ctypes
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd

from classify_genre import NAMES, VERSION, messages
from classify_llm import request, run
from collect_reviews import MAX_GAP, chosen_games, collect, save
from count_reviews import OUT
from list_games import END, START, WORKERS

GAMES, REVIEWS, RESULT = OUT / 'games_all_2026.csv', OUT / 'reviews_all_2026', OUT / f'llm_all_draft_{VERSION}.csv'
MIN_KOREAN, PER_GAME, SEED = 30, 10, 42
ADULT = {'선정적 콘텐츠', '헨타이', '신체 노출'}
# 상위 태그를 앞에서부터 보고 가장 먼저 걸리는 종류로 정한다. 넓은 태그(BROAD)는 다른 데 안 걸릴 때만 본다
KINDS = {
    '공포': ['공포', '심리적 공포', '생존 공포', '러브크래프트'],
    '슈팅': ['1인칭 슈팅', '3인칭 슈팅', '슈팅', '약탈 슈팅', '익스트랙션 슈터', '탑다운 슈팅', '히어로 슈팅', '배틀 로얄'],
    '로그라이크·덱빌딩': ['로그라이크', '로그라이트', '액션 로그라이크', '로그라이크 덱빌딩', '덱빌딩', '카드 게임', '카드 배틀', '탄막 천국'],
    'RPG': ['RPG', '액션 RPG', 'JRPG', 'MMORPG', '전략 RPG', '전술 RPG', '파티 기반 RPG', 'CRPG', '소울라이크', '핵 앤 슬래시', '던전 크롤러'],
    '방치·인크리멘탈': ['인크리멘탈', '아이들러', '데스크톱 컴패니언'],
    '스토리·비주얼 노벨': ['비주얼 노벨', '풍부한 스토리', '쌍방향 소설', '선택의 중요성', '자신이 선택하는 모험', '연애 시뮬레이션', '추리', '수사', '미스터리', '포인트 앤드 클릭', 'FMV', '텍스트 기반'],
    '전략': ['전략', '턴제 전략', '턴제 전술', '실시간 전략', '대전략', '전술', '오토 배틀러', '타워 디펜스', '액션 RTS'],
    '시뮬레이션·경영': ['시뮬레이션', '경영', '생활 시뮬레이션', '가게 운영', '농장 시뮬레이션', '직업 시뮬레이션', '개척 시뮬레이션', '도시 건설', '기지 건설', '건설', '자동화', '요리', '낚시', '운전', '레이싱'],
}
BROAD = {
    '스포츠·리듬': ['스포츠', '축구', '야구', '농구', '배구', '리듬'],
    '액션·어드벤처': ['액션', '어드벤처', '액션 어드벤처', '메트로배니아', '플랫폼', '2D 플랫폼', '3D 플랫폼', '오픈 월드', '탐험', '생존', '잠입', '걷기 시뮬레이션'],
    '파티·협동': ['파티 게임', '온라인 협동', '협동', '멀티플레이어'],
    '퍼즐·캐주얼': ['퍼즐', '캐주얼', '아케이드', '릴랙싱', '아늑함', '정리', '숨은 그림 및 물체'],
}


def kind(tags):
    for groups in (KINDS, BROAD):
        for tag in tags:
            for name, words in groups.items():
                if tag in words:
                    return name
    return '기타'


def pick_games():
    df = pd.read_csv(OUT / 'scope_2026.csv', keep_default_na=False)
    tags = df['상위 태그 6개'].map(lambda t: t.split(', '))
    keep = (df['한국어 리뷰 수'] >= MIN_KOREAN) & (df['2026년 전 리뷰 여부'] == '아니요') & tags.map(lambda t: not ADULT & set(t))
    df = df[keep].assign(종류=tags[keep].map(kind))
    df['비추천 수'] = df['한국어 리뷰 수'] - df['추천 수']
    df.to_csv(GAMES, index=False, encoding='utf-8-sig')
    return df


def collect_one(appid):
    """모은 수가 Steam 표시 수와 크게 다르면 저장하지 않는다. 다음에 실행할 때 다시 모은다"""
    rows, total = collect(appid, 'koreana', (START, END), quiet=True)
    if not rows or abs(len(rows) - total) > max(MAX_GAP, total * 0.005):  # 리뷰가 많은 게임은 받는 동안에도 새 리뷰가 올라온다
        return f'모은 수 {len(rows):,}, Steam 표시 수 {total or 0:,}'
    part = REVIEWS / f'{appid}.part'
    save(part, rows)
    part.replace(REVIEWS / f'{appid}.csv')  # 저장하다 꺼져도 반쪽 파일이 남지 않는다


def collect_all(games):
    todo = [a for a in games['appid'] if not (REVIEWS / f'{a}.csv').exists()]
    print(f'리뷰 받을 게임 {len(todo):,}개 (이미 받은 것 {len(games) - len(todo):,}개)', flush=True)
    problems = []
    with ThreadPoolExecutor(WORKERS) as pool:
        futures = {pool.submit(collect_one, a): a for a in todo}
        for n, future in enumerate(as_completed(futures), 1):
            try:
                problem = future.result()
            except Exception as e:  # 한 게임이 안 되어도 나머지는 계속한다
                problem = f'{type(e).__name__}: {e}'
            if problem:
                problems.append(f'  {futures[future]}: {problem}')
            if n % 50 == 0 or n == len(todo):
                print(f'  {n:,} / {len(todo):,}', flush=True)
    if problems:
        print(f'못 받은 게임 {len(problems)}개 (다시 실행하면 이 게임만 받습니다)', *problems, sep='\n', flush=True)


def pick_reviews(games):
    parts = []
    for g in games.to_dict('records'):
        path = REVIEWS / f"{g['appid']}.csv"
        if not path.exists():
            continue
        df = pd.read_csv(path, keep_default_na=False, dtype={'text': str})
        df = df[(df['recommended'] == 0) & (df['text'].str.strip() != '')]
        df = df.sample(min(len(df), PER_GAME), random_state=SEED)
        parts.append(df.assign(game=g['이름'], description=f"Steam 태그: {g['상위 태그 6개']}", 종류=g['종류'], 순서=range(len(df))))
    df = pd.concat(parts)
    return df.sample(frac=1, random_state=SEED).sort_values('순서', kind='stable')  # 게임마다 1건씩 돌아간다. 중간에 멈춰도 고르게 남는다


def summarize(reviews):
    """리뷰 글은 보여 주지 않고 비율만 보여 준다"""
    done = reviews[['review_id', '종류']].merge(pd.read_csv(RESULT), on='review_id')
    table = done.groupby('종류')[NAMES].mean().mul(100).round(1)
    table.insert(0, '불만 못 찾음', done[NAMES].sum(axis=1).eq(0).groupby(done['종류']).mean().mul(100).round(1))
    table.insert(0, '리뷰', done.groupby('종류').size())
    with pd.option_context('display.width', 250, 'display.max_columns', None, 'display.unicode.east_asian_width', True):
        print(f'\n종류별로 그 불만이 적힌 비추천 리뷰의 비율(%), 리뷰 {len(done):,}건\n{table.sort_values("리뷰", ascending=False)}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--test', action='store_true', help='게임 3개, 리뷰 6건만')
    test = parser.parse_args().test
    if os.name == 'nt':  # 이 프로그램이 도는 동안에만 절전을 막는다. 화면은 꺼져도 된다
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    try:
        request('/health')  # 리뷰를 다 받은 뒤에야 서버가 꺼진 걸 알게 되지 않도록 먼저 확인한다
    except OSError as e:
        raise SystemExit(f'Qwen 서버에 연결할 수 없습니다. start_qwen4.bat을 켜고 모델을 다 불러온 뒤 다시 실행하세요. ({e})') from e

    REVIEWS.mkdir(exist_ok=True)
    games = pick_games()
    print(f"고른 게임 {len(games):,}개, 비추천 {games['비추천 수'].sum():,}건\n{games.groupby('종류').agg(게임=('appid', 'size'), 비추천=('비추천 수', 'sum'))}", flush=True)
    done = {int(appid) for appid, _ in chosen_games()}
    games = games[~games['appid'].isin(done)]
    if test:
        games = games[games['비추천 수'] >= 5].tail(3)
    collect_all(games)
    reviews = pick_reviews(games)
    if test:
        reviews = reviews.head(6)
    run(reviews, RESULT, NAMES, messages)
    if test:
        print('\n시험 성공. 이제 전체를 돌려도 됩니다.')
    else:
        summarize(reviews)


if __name__ == '__main__':
    main()
