"""한국어와 영어 리뷰의 불만 비교

실행: python compare_language.py
입력: data/llm_v2.csv(한국어 전체), data/llm_v2_english.csv(영어, 기간마다 150건)
결과: results/language_compare.csv, results/figures/language_compare.png

큐웬의 정확도는 한국어로만 확인했다. 영어는 정답과 비교하지 않았다.
"""
import matplotlib.pyplot as plt
import pandas as pd

from eda_korean import BLUE, FIGURES, GRAY, MUTED, RESULTS, SOURCE
from llm_trend import ATTRIBUTES, PERIODS, columns, load, mentions, points, style
from sample_gold import attributes

DATA = SOURCE.parent
LANGUAGES = {'한국어': BLUE, '영어': GRAY}
NOTE = 'Qwen4-35B-A3B(v2)로 분류. 영어는 기간마다 150건 표본이고 정확도를 따로 확인하지 않음'


def english():
    sample = pd.read_csv(DATA / 'sample_english.csv', usecols=['review_id', 'recommended', 'created_at'])
    df = sample.merge(pd.read_csv(DATA / 'llm_v2_english.csv'), on='review_id', validate='1:1')
    assert len(df) == len(sample), '분류하지 않은 리뷰가 있음'
    df[ATTRIBUTES] = df[ATTRIBUTES].astype(bool)
    return df.assign(날짜=df['created_at'].str[:10])


def any_complaint(part):
    """속성 9개 중 불만이 하나라도 있는 리뷰"""
    found = part[part[[name for name, _ in attributes()]].astype(bool).any(axis=1)]
    return {'속성': '불만이 하나라도 있음', '전체 리뷰 수': len(part), '언급 건수': len(found), **columns(len(found), len(part), '언급 비율'),
            **columns(found['recommended'].sum(), len(found), '추천 비율')}


def draw(table):
    panels = [('전체 리뷰', '추천 비율', '추천 비율(%)', 108), ('전투 불가', '언급 비율', '전투 불가를 쓴 리뷰(%)', 50),
              ('개발자 태도', '언급 비율', '개발자 태도를 쓴 리뷰(%)', 50)]
    fig, axes = plt.subplots(1, len(panels), figsize=(14, 5), layout='constrained')
    for ax, (name, value, title, top) in zip(axes, panels):
        for shift, (language, color) in zip((-0.13, 0.13), LANGUAGES.items()):
            t = table[(table['언어'] == language) & (table['속성'] == name)].reset_index(drop=True)
            points(ax, t.index + shift, t, value, color, label=language)
            for i, row in t.iterrows():
                ax.annotate(f"{row[f'{value}(%)']:.0f}%", (i + shift, row[f'{value} 95% 상한(%)']), xytext=(0, 5),
                            textcoords='offset points', ha='center', fontsize=9)
        ax.set_title(title, loc='left', fontsize=12)
        ax.set(xlim=(-0.5, len(PERIODS) - 0.5), ylim=(-2, top))
        ax.set_xticks(range(len(PERIODS)), list(PERIODS), fontsize=9)
        style(ax)
    fig.legend(*axes[0].get_legend_handles_labels(), loc='upper right', ncols=2, frameon=False)
    fig.suptitle('같은 시기에 한국어 리뷰에서만 두 불만이 크게 늘었다', x=0.01, ha='left', fontsize=14, fontweight='bold')
    fig.supxlabel(f'Subnautica 2, 작성일 기준(한국 시간). 세로선 = 95% 신뢰구간(Wilson)\n{NOTE}. 원인을 뜻하지 않음',
                  x=0.01, ha='left', fontsize=9, color=MUTED)
    fig.savefig(FIGURES / 'language_compare.png', dpi=150)
    plt.close(fig)


def main():
    rows = []
    for language, df in (('한국어', load()), ('영어', english())):
        for name, days in [*PERIODS.items(), ('전체 기간', ('2026-05-15', '9999-12-31'))]:
            part = df[df['날짜'].between(*days)]
            rows += [{'언어': language, '기간': name, **row} for row in [*mentions(part), any_complaint(part)]]
    table = pd.DataFrame(rows)
    # 영어는 기간마다 같은 수를 뽑아서, 전체 기간의 언급 비율은 실제와 다르다. 불만별 추천 비율을 비교할 때만 쓴다
    table.loc[(table['언어'] == '영어') & (table['기간'] == '전체 기간'), [c for c in table if c.startswith('언급 비율')]] = None
    table.assign(비고=NOTE).to_csv(RESULTS / 'language_compare.csv', index=False, encoding='utf-8-sig')
    draw(table)
    for name in ATTRIBUTES[:2]:
        t = table[table['속성'] == name]
        print(f"\n{name}를 쓴 리뷰의 비율(%)\n{t.pivot(index='언어', columns='기간', values='언급 비율(%)')[list(PERIODS)].to_string()}")
        for r in t[t['기간'] == '전체 기간'].to_dict('records'):
            print(f"  {r['언어']}: 이 불만을 쓴 {r['언급 건수']}건의 추천 비율 {r['추천 비율(%)']}% ({r['추천 비율 95% 하한(%)']}~{r['추천 비율 95% 상한(%)']})")
    print('\n저장: results/language_compare.csv, results/figures/language_compare.png')


if __name__ == '__main__':
    main()
