"""추천이 낮은 게임과 높은 게임은 비추천 이유가 어떻게 다를까 (2026년 게임 전체)

실행: python export_all.py      먼저 games.json을 만든다
      python compare_rating.py
입력: frontend/public/games.json
결과: results/compare_rating.csv, results/figures/compare_rating.png

- 비추천 리뷰를 30건 이상 분류한 게임만 쓴다
- 값은 분류한 비추천 리뷰 중 그 불만이 적힌 비율. 게임마다 구해서 평균을 낸다. 추천 비율이 낮다고 저절로 커지지 않는다
- 95% 구간은 게임을 2,000번 다시 뽑아서(부트스트랩) 구한다
- 50%와 80%는 임의로 정한 기준이라, 나누지 않고 모든 게임으로 구한 순위상관도 함께 적는다
- 보정한 순위상관: 게임 종류와 리뷰 수의 차이를 뺀 값
함께 나타나는지만 본다. 원인을 뜻하지 않는다.
"""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from eda_korean import BLUE, FIGURES, GRID, MUTED, RESULTS, ROOT, TEXT

LOW, HIGH, REPEATS, SEED = 50, 80, 2000, 42
ORANGE = '#d9622b'


def load():
    """게임마다 한 줄: 추천 비율, 종류, 리뷰 수, 불만별 비율"""
    data = json.loads((ROOT / 'frontend' / 'public' / 'games.json').read_text(encoding='utf-8'))
    games = pd.DataFrame([{'추천': g['recommended']['rate'], '종류': g['kind'], '리뷰 수': g['recommended']['total'],
                           **{c['name']: c['against']['found'] / g['read'] * 100 for c in g['complaints']}}
                          for g in data['games'] if not g['few']])
    return games, [c['name'] for c in data['categories'] if not c['weak']]  # 분류 정확도가 낮은 범주는 뺀다


def mean(values, rng):
    """평균과 95% 구간"""
    values = values.to_numpy()
    low, high = np.percentile(rng.choice(values, (REPEATS, len(values))).mean(axis=1), [2.5, 97.5])
    return values.mean(), low, high


def without(ranks, games):
    """순위에서 종류별 평균과 리뷰 수로 설명되는 만큼을 뺀다"""
    known = np.column_stack([pd.get_dummies(games['종류']).to_numpy(float), games['리뷰 수'].rank()])
    return ranks - known @ np.linalg.lstsq(known, ranks, rcond=None)[0]


def compare(games, names):
    rng = np.random.default_rng(SEED)
    groups = {f'추천 {LOW}% 미만': games[games['추천'] < LOW], f'추천 {HIGH}% 이상': games[games['추천'] >= HIGH]}
    rating, rows = games['추천'].rank().to_numpy(), []
    for name in names:
        row, ranks = {'불만': name}, games[name].rank().to_numpy()
        for label, part in groups.items():
            row[f'{label}(%)'], row[f'{label} 95% 하한(%)'], row[f'{label} 95% 상한(%)'] = mean(part[name], rng)
        real = np.corrcoef(ranks, rating)[0, 1]
        chance = np.mean([abs(np.corrcoef(ranks, rng.permutation(rating))[0, 1]) >= abs(real) for _ in range(REPEATS)])
        row |= {'순위상관': real, 'p값(불만 수만큼 곱함)': min(1, max(chance, 1 / REPEATS) * len(names)),
                '보정한 순위상관': np.corrcoef(without(ranks, games), without(rating, games))[0, 1]}
        rows.append(row)
    table = pd.DataFrame(rows)
    low, high = (f'{label}(%)' for label in groups)
    return table.sort_values(low, key=lambda s: table[low] - table[high], ascending=False), {k: len(v) for k, v in groups.items()}


def draw(table, sizes, total):
    fig, ax = plt.subplots(figsize=(10, 7), layout='constrained')
    y = np.arange(len(table))[::-1]
    for (label, size), color, shift in zip(sizes.items(), (ORANGE, BLUE), (0.13, -0.13)):
        x, low, high = (table[f'{label}{end}'] for end in ('(%)', ' 95% 하한(%)', ' 95% 상한(%)'))
        ax.errorbar(x, y + shift, xerr=[x - low, high - x], fmt='o', color=color, ms=8, elinewidth=1.5, label=f'{label} ({size}개)')
        for value, end, at in zip(x, high, y + shift):
            ax.annotate(f'{value:.0f}%', (end, at), xytext=(5, 0), textcoords='offset points', va='center', fontsize=9, color=TEXT)
    ax.set_yticks(y, table['불만'], fontsize=11, color=TEXT)
    ax.set(xlim=(0, None), ylim=(-0.6, len(table) - 0.4))
    ax.xaxis.set_major_formatter('{x:.0f}%')
    ax.grid(axis='x', color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.legend(loc='lower right', frameon=False, fontsize=11)
    fig.suptitle('추천이 낮은 게임에는 서버, 운영, 가격 불만이 더 많다', x=0.01, ha='left', fontsize=15, fontweight='bold')
    fig.supxlabel(f'비추천 리뷰 중 그 불만이 적힌 비율(게임별 평균). 가로선 = 95% 구간(부트스트랩)\n'
                  f'2026년에 나온 게임 중 비추천 리뷰를 30건 이상 분류한 {total}개. 원인을 뜻하지 않음', x=0.01, ha='left', fontsize=9, color=MUTED)
    fig.savefig(FIGURES / 'compare_rating.png', dpi=150)
    plt.close(fig)


def main():
    games, names = load()
    table, sizes = compare(games, names)
    table.round(3).to_csv(RESULTS / 'compare_rating.csv', index=False, encoding='utf-8-sig')
    draw(table, sizes, len(games))
    print(f'게임 {len(games)}개 ({", ".join(f"{k} {v}개" for k, v in sizes.items())})')
    print(table[[c for c in table if '95%' not in c]].round(2).to_string(index=False))
    print('\n저장: results/compare_rating.csv, results/figures/compare_rating.png')


if __name__ == '__main__':
    main()
