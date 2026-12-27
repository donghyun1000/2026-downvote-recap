"""큐웬이 분류한 불만이 언제 늘었고, 추천 비율이 떨어진 폭의 어디에 해당하는지 보기

실행: python llm_trend.py
입력: data/llm_v2.csv, data/reviews_1962700_koreana.csv
결과: results/llm_period.csv   기간별 불만 비율과 그 리뷰의 추천 비율
      results/llm_daily.csv    5/15~5/31 일별. 수정 안 한 리뷰만
      results/llm_change.csv   추천 비율 변화를 세 부분으로 나눈 값
      results/figures/llm_period.png, llm_daily.png

정답 92건으로 확인했을 때 믿을 만했던 속성 4개만 쓴다(results/score_llm_v2_gold_200.csv).
분류가 틀린 리뷰가 섞여 있고, 시기가 겹친다고 해서 원인이라는 뜻은 아니다.
"""
import matplotlib.pyplot as plt
import pandas as pd

from backend.reviews.stats import decompose, rate
from count_daily import APOLOGY
from decompose import NAMES, groups
from eda_korean import BLUE, FIGURES, GRAY, GRID, MUTED, RESULTS, SOURCE

ATTRIBUTES = ['전투 불가', '개발자 태도', '콘텐츠·스토리', '버그·오류']
PERIODS = {'5/15~5/17': ('2026-05-15', '2026-05-17'), '5/18~5/20': ('2026-05-18', '2026-05-20'),
           '5/21~5/31': ('2026-05-21', '2026-05-31'), '6/1 이후': ('2026-06-01', '9999-12-31')}
NEITHER = NAMES[False, False]
NOTE = 'Qwen4-35B-A3B(v2)로 분류. 틀린 분류가 섞여 있고 원인을 뜻하지 않음'


def load():
    df = pd.read_csv(SOURCE, usecols=['review_id', 'recommended', 'created_at', 'updated_at'])
    labels = pd.read_csv(SOURCE.parent / 'llm_v2.csv')
    df = df.merge(labels, on='review_id', validate='1:1')
    assert len(df) == len(labels), '분류하지 않은 리뷰가 있음'
    df[ATTRIBUTES] = df[ATTRIBUTES].astype(bool)
    df['날짜'] = df['created_at'].str[:10]
    df['unedited'] = df['created_at'] == df['updated_at']
    return df


def columns(k, n, name):
    r = rate(int(k), int(n))
    return {f'{name}(%)': r['rate'], f'{name} 95% 하한(%)': r['low'], f'{name} 95% 상한(%)': r['high']}


def mentions(part):
    """속성별 언급 건수, 언급 비율, 언급한 리뷰의 추천 비율. 마지막 줄은 전체 리뷰"""
    for name, found in [*((a, part[part[a]]) for a in ATTRIBUTES), ('전체 리뷰', part)]:
        yield {'속성': name, '전체 리뷰 수': len(part), '언급 건수': len(found), **columns(len(found), len(part), '언급 비율'),
               **columns(found['recommended'].sum(), len(found), '추천 비율')}


def change(before, after):
    """추천 비율 변화 = 두 불만이 늘고 준 몫 + 두 불만이 없는 리뷰의 변화 + 두 불만이 있는 리뷰 안의 변화"""
    d = decompose(groups(before), groups(after))
    return {
        '추천 비율 변화(%p)': d['change'],
        '두 불만을 쓴 리뷰가 늘거나 준 몫(%p)': round(sum(g['by_share'] for g in d['groups']), 1),
        '두 불만이 없는 리뷰의 추천 비율이 바뀐 몫(%p)': round(sum(g['by_rate'] for g in d['groups'] if g['name'] == NEITHER), 1),
        '두 불만이 있는 리뷰의 추천 비율이 바뀐 몫(%p)': round(sum(g['by_rate'] for g in d['groups'] if g['name'] != NEITHER), 1),
    }


def style(ax):
    ax.grid(axis='y', color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def points(ax, x, t, name, color=BLUE, **kwargs):
    y = t[f'{name}(%)']
    ax.errorbar(x, y, yerr=[y - t[f'{name} 95% 하한(%)'], t[f'{name} 95% 상한(%)'] - y], fmt='o', color=color, ms=6, elinewidth=1.5, **kwargs)


def draw_period(table):
    fig, axes = plt.subplots(1, len(ATTRIBUTES), figsize=(14, 4.6), sharey=True, layout='constrained')
    for ax, name in zip(axes, ATTRIBUTES):
        t = table[table['속성'] == name].reset_index(drop=True)
        points(ax, t.index, t, '언급 비율', BLUE if name in ATTRIBUTES[:2] else GRAY)
        for i, row in t.iterrows():
            ax.annotate(f"{row['언급 비율(%)']:.0f}%", (i, row['언급 비율 95% 상한(%)']), xytext=(0, 5), textcoords='offset points', ha='center')
        ax.set_title(name, loc='left', fontsize=12)
        ax.set(xlim=(-0.5, len(t) - 0.5), ylim=(0, 48))
        ax.set_xticks(t.index, t['기간'], fontsize=9)
        style(ax)
    fig.suptitle('논란 때 늘어난 불만은 전투 불가와 개발자 태도였다', x=0.01, ha='left', fontsize=14, fontweight='bold')
    fig.supxlabel(f'그 불만을 쓴 리뷰의 비율(%). Subnautica 2 한국어 리뷰 {table.drop_duplicates("기간")["전체 리뷰 수"].sum():,}건, 작성일 기준. '
                  f'세로선 = 95% 신뢰구간(Wilson)\n{NOTE}', x=0.01, ha='left', fontsize=9, color=MUTED)
    fig.savefig(FIGURES / 'llm_period.png', dpi=150)
    plt.close(fig)


def draw_daily(table):
    rows = [('전체 리뷰', '추천 비율', '추천 비율(%)'), ('전투 불가', '언급 비율', '전투 불가를 쓴 리뷰(%)'), ('개발자 태도', '언급 비율', '개발자 태도를 쓴 리뷰(%)')]
    fig, axes = plt.subplots(len(rows), 1, figsize=(11, 8.5), sharex=True, layout='constrained')
    for ax, (name, value, title) in zip(axes, rows):
        t = table[table['속성'] == name]
        points(ax, pd.to_datetime(t['날짜']), t, value)
        ax.axvline(APOLOGY, color=MUTED, lw=1.5, ls=(0, (4, 3)), zorder=0)
        ax.set_title(title, loc='left', fontsize=11)
        ax.set_ylim(-3, 103 if value == '추천 비율' else 75)
        style(ax)
    axes[0].annotate('5/20 사과문(21시)', (APOLOGY, 1), xycoords=('data', 'axes fraction'), xytext=(5, -3), textcoords='offset points',
                     va='top', color=MUTED, bbox={'fc': 'white', 'ec': 'none', 'pad': 1})
    days = pd.to_datetime(table['날짜'].unique())
    axes[-1].set_xticks(days, [f'{d.month}/{d.day}' for d in days])
    fig.suptitle('전투 불가 불만이 먼저 늘고, 개발자 태도 불만이 뒤따랐다', x=0.01, ha='left', fontsize=14, fontweight='bold')
    fig.supxlabel(f'수정하지 않은 한국어 리뷰만. 5/26부터는 하루 7~22건이라 구간이 넓음. 세로선 = 95% 신뢰구간(Wilson)\n{NOTE}',
                  x=0.01, ha='left', fontsize=9, color=MUTED)
    fig.savefig(FIGURES / 'llm_daily.png', dpi=150)
    plt.close(fig)


def main():
    df, period, changes = load(), [], []
    for basis, base in (('전체', df), ('수정 안 한 리뷰만', df[df['unedited']])):
        parts = {name: base[base['날짜'].between(*days)] for name, days in PERIODS.items()}
        period += [{'기준': basis, '기간': name, **row} for name, part in parts.items() for row in mentions(part)]
        names = list(parts)
        changes += [{'기준': basis, '앞 기간': a, '뒤 기간': b, **change(parts[a], parts[b])} for a, b in zip(names, names[1:])]
    may = df[df['unedited'] & df['날짜'].between('2026-05-15', '2026-05-31')]
    daily = [{'날짜': day, **row} for day, part in may.groupby('날짜') for row in mentions(part)]

    tables = {'llm_period': pd.DataFrame(period), 'llm_daily': pd.DataFrame(daily), 'llm_change': pd.DataFrame(changes)}
    for name, table in tables.items():
        table.assign(비고=NOTE).to_csv(RESULTS / f'{name}.csv', index=False, encoding='utf-8-sig')
    draw_period(tables['llm_period'][tables['llm_period']['기준'] == '전체'])
    draw_daily(tables['llm_daily'])

    show = tables['llm_period'].query("기준 == '전체'").pivot(index='속성', columns='기간', values='언급 비율(%)')
    print('불만을 쓴 리뷰의 비율(%)\n' + show.loc[ATTRIBUTES].to_string())
    print('\n추천 비율 변화\n' + tables['llm_change'].set_index(['기준', '앞 기간', '뒤 기간']).T.to_string())
    print('\n저장: results/llm_period.csv, llm_daily.csv, llm_change.csv, figures/llm_period.png, llm_daily.png')


if __name__ == '__main__':
    main()
