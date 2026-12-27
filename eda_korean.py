"""Subnautica 2 한국어 리뷰 기초 집계

실행: python eda_korean.py
결과: results/*.csv (숫자 표), results/figures/*.png (그래프)

비율에는 건수와 95% 신뢰구간(Wilson)을 같이 넣는다. 리뷰 원문은 저장하지 않는다.
추천 여부는 수집한 시점의 값이고, 날짜는 처음 작성한 날(한국 시간)이다.
"""
from pathlib import Path
from statistics import NormalDist

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'data' / 'reviews_1962700_koreana.csv'
RESULTS = ROOT / 'results'
FIGURES = RESULTS / 'figures'

INF = float('inf')
# 구간은 시작 값을 포함하고 끝 값은 포함하지 않는다
PLAYTIME = [0, 2, 10, 30, INF], ['2시간 미만', '2~10시간', '10~30시간', '30시간 이상']
LENGTH = [0, 10, 20, 50, 100, 300, INF], ['10자 미만', '10~19자', '20~49자', '50~99자', '100~299자', '300자 이상']

Z = NormalDist().inv_cdf(0.975)
BLUE, GRAY, TEXT, MUTED, GRID = '#257de0', '#b5b5b5', '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({
    'font.family': 'Malgun Gothic', 'axes.unicode_minus': False, 'font.size': 10,
    'text.color': TEXT, 'axes.labelcolor': MUTED, 'xtick.color': MUTED, 'ytick.color': MUTED,
    'axes.edgecolor': GRID, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False,
})


def wilson(k, n):
    """추천 k건 / 전체 n건의 95% 신뢰구간 (하한, 상한)"""
    p, d = k / n, 1 + Z**2 / n
    center = (p + Z**2 / (2 * n)) / d
    half = Z * (p * (1 - p) / n + Z**2 / (4 * n**2)) ** 0.5 / d
    return center - half, center + half


def summarize(df, key, name):
    g = df.groupby(key, observed=False)['recommended'].agg(['size', 'sum'])
    low, high = wilson(g['sum'], g['size'])
    return pd.DataFrame({
        '리뷰 수': g['size'], '추천 수': g['sum'],
        '추천 비율(%)': g['sum'] / g['size'] * 100, '95% 하한(%)': low * 100, '95% 상한(%)': high * 100,
    }).round(1).rename_axis(name)


def draw(table, overall, title, note, filename):
    x = range(len(table))
    rate, low, high = table['추천 비율(%)'], table['95% 하한(%)'], table['95% 상한(%)']
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(8.5, 6), sharex=True, height_ratios=[3, 1.4], layout='constrained')

    top.axhline(overall['추천 비율(%)'], color=MUTED, lw=1.5, ls=(0, (4, 3)), zorder=1)
    top.annotate(f"전체\n{overall['추천 비율(%)']:.1f}%", (1, overall['추천 비율(%)']), xycoords=('axes fraction', 'data'),
                 xytext=(6, 0), textcoords='offset points', va='center', color=MUTED)
    top.errorbar(x, rate, yerr=[rate - low, high - rate], fmt='o', color=BLUE, ms=8, elinewidth=2, capsize=4, zorder=2)
    for i in x:
        top.annotate(f'{rate.iloc[i]:.1f}%', (i, high.iloc[i]), xytext=(0, 6), textcoords='offset points', ha='center',
                     bbox={'fc': 'white', 'ec': 'none', 'pad': 1})  # 점선과 겹쳐도 읽히게
    top.set(ylim=(0, 105), yticks=range(0, 101, 20), ylabel='추천 비율(%)')
    top.tick_params(axis='x', length=0)

    bars = bottom.bar(x, table['리뷰 수'], width=0.3, color=GRAY, zorder=2)
    bottom.bar_label(bars, fmt='{:,.0f}', padding=2, color=TEXT)
    bottom.margins(y=0.2)
    bottom.yaxis.set_major_formatter('{x:,.0f}')
    bottom.set_ylabel('리뷰 수(건)')
    bottom.set_xticks(x, table.index)
    bottom.tick_params(length=0)
    for ax in (top, bottom):
        ax.grid(axis='y', color=GRID, lw=0.8)
        ax.set_axisbelow(True)

    fig.suptitle(title, x=0.01, ha='left', fontsize=13, fontweight='bold')
    fig.supxlabel(note, x=0.01, ha='left', fontsize=8.5, color=MUTED)
    fig.savefig(FIGURES / filename, dpi=150)
    plt.close(fig)


def main():
    df = pd.read_csv(SOURCE, usecols=['text', 'recommended', 'created_at', 'playtime_hours'],
                     parse_dates=['created_at'], keep_default_na=False)
    df['length'] = df.pop('text').str.strip().str.len()  # 원문은 글자 수만 남기고 버린다
    day = df['created_at'].dt.normalize()
    first = day.min()  # 데이터의 첫 리뷰 날짜 = 출시일(한국 시간)
    week = df[day < first + pd.Timedelta(days=7)]

    FIGURES.mkdir(parents=True, exist_ok=True)
    total = summarize(df, lambda _: '전체', '구분')
    tables = {
        'overall': (total, None),
        'by_month': (summarize(df, df['created_at'].dt.strftime('%Y-%m'), '월'), '월별 추천 비율과 리뷰 수'),
        'by_day_first7': (summarize(week, week['created_at'].dt.strftime('%m-%d'), '날짜'), '출시 첫 7일의 일별 추천 비율과 리뷰 수'),
        'by_playtime': (summarize(df, pd.cut(df['playtime_hours'], PLAYTIME[0], right=False, labels=PLAYTIME[1]), '플레이 시간'),
                        '리뷰 작성 시점 플레이 시간별 추천 비율과 리뷰 수'),
        'by_length': (summarize(df, pd.cut(df['length'], LENGTH[0], right=False, labels=LENGTH[1]), '글자 수'),
                      '리뷰 글자 수별 추천 비율과 리뷰 수'),
    }
    note = (f'Subnautica 2 한국어 리뷰. 점선 = {first:%Y-%m-%d} ~ {day.max():%Y-%m-%d} 전체({len(df):,}건). '
            '파란 세로선 = 95% 신뢰구간(Wilson). 날짜는 작성일, 한국 시간')
    for name, (table, title) in tables.items():
        assert table['리뷰 수'].sum() == (len(week) if name == 'by_day_first7' else len(df)), f'{name}: 빠진 리뷰가 있음'
        table.to_csv(RESULTS / f'{name}.csv', encoding='utf-8-sig')
        if title:
            draw(table, total.iloc[0], title, note, f'{name}.png')
        print(f'\n[{name}]\n{table.to_string()}')


if __name__ == '__main__':
    low, high = wilson(5, 10)  # 알려진 값으로 계산식 확인
    assert abs(low - 0.2366) < 1e-4 and abs(high - 0.7634) < 1e-4
    main()
