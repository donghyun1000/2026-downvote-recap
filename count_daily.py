"""Subnautica 2 언어별 일별 리뷰 수와 추천 비율 (2026-05-15 ~ 06-30, 한국 시간)

실행: python count_daily.py   (API를 188번 호출한다. 약 1분)
결과: results/daily_by_language.csv, results/figures/daily_by_language.png

리뷰 글은 받지 않고 개수만 센다. 추천 여부는 수집한 시점의 값이고, 날짜는 처음 작성한 날이다.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from count_reviews import GAMES, KST, count
from eda_korean import BLUE, FIGURES, GRAY, GRID, MUTED, RESULTS, wilson

APPID = GAMES['Subnautica 2']
LANGUAGES = {'koreana': '한국어', 'english': '영어', 'schinese': '중국어 간체', 'japanese': '일본어'}
DAYS = pd.date_range('2026-05-15', '2026-06-30', tz=KST)
APOLOGY = pd.Timestamp('2026-05-20')  # Steam 공지 게시 시각: 2026-05-20 21:00 (한국 시간)


def fetch(language):
    """한 언어의 날짜별 [언어, 날짜, 전체, 추천]"""
    rows = []
    for day in DAYS:
        start = int(day.timestamp())
        rows.append([LANGUAGES[language], day.strftime('%Y-%m-%d'), *count(APPID, language, start, start + 86400 - 1)])
    print(f'  {LANGUAGES[language]} 완료')
    return rows


def draw(table):
    fig, axes = plt.subplots(len(LANGUAGES), 2, figsize=(13, 11), sharex=True, layout='constrained')
    for (left, right), name in zip(axes, LANGUAGES.values()):
        t = table[table['언어'] == name]
        x, rate = pd.to_datetime(t['날짜']), t['추천 비율(%)']
        left.errorbar(x, rate, yerr=[rate - t['95% 하한(%)'], t['95% 상한(%)'] - rate],
                      fmt='o', color=BLUE, ms=4.5, elinewidth=1.2)
        left.set(ylim=(-5, 105), yticks=range(0, 101, 25))
        right.bar(x, t['리뷰 수'], width=0.7, color=GRAY)
        right.yaxis.set_major_formatter('{x:,.0f}')
        left.set_title(f'{name}: 추천 비율(%)', loc='left', fontsize=11)
        right.set_title(f"{name}: 리뷰 수(건), 합계 {t['리뷰 수'].sum():,}", loc='left', fontsize=11)
        for ax in (left, right):
            ax.axvline(APOLOGY, color=MUTED, lw=1.5, ls=(0, (4, 3)), zorder=0)
            ax.grid(axis='y', color=GRID, lw=0.8)
            ax.set_axisbelow(True)
            ax.tick_params(length=0)
            ax.set_xticks(x.iloc[::5])
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))
    for ax in axes[0]:
        ax.annotate('5/20 사과문', (APOLOGY, 1), xycoords=('data', 'axes fraction'), xytext=(5, -3),
                    textcoords='offset points', va='top', color=MUTED, bbox={'fc': 'white', 'ec': 'none', 'pad': 1})
    fig.suptitle('Subnautica 2 언어별 일별 추천 비율과 리뷰 수', x=0.01, ha='left', fontsize=14, fontweight='bold')
    fig.supxlabel('작성일 2026-05-15 ~ 06-30, 한국 시간. 파란 세로선 = 95% 신뢰구간(Wilson). '
                  '리뷰 수의 세로축 범위는 언어마다 다름. 사과문은 5/20 21시 게시', x=0.01, ha='left', fontsize=9, color=MUTED)
    fig.savefig(FIGURES / 'daily_by_language.png', dpi=150)
    plt.close(fig)


def main():
    with ThreadPoolExecutor(len(LANGUAGES)) as pool:  # 언어별로 동시에. 호출 간격과 재시도는 count()가 맡는다
        rows = [row for part in pool.map(fetch, LANGUAGES) for row in part]
    table = pd.DataFrame(rows, columns=['언어', '날짜', '리뷰 수', '추천 수'])
    n, k = table['리뷰 수'], table['추천 수']
    low, high = wilson(k, n)  # 리뷰가 0건인 날은 빈칸이 된다
    table['추천 비율(%)'], table['95% 하한(%)'], table['95% 상한(%)'] = k / n * 100, low * 100, high * 100
    table = table.round(1)
    table.insert(0, '수집일', datetime.now(KST).strftime('%Y-%m-%d'))

    FIGURES.mkdir(parents=True, exist_ok=True)
    table.to_csv(RESULTS / 'daily_by_language.csv', index=False, encoding='utf-8-sig')
    draw(table)
    print(f'저장: results/daily_by_language.csv ({len(table)}행), results/figures/daily_by_language.png')


if __name__ == '__main__':
    main()
