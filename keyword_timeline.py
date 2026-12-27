"""한국어 리뷰에서 주제별 단어 언급을 날짜별로 세기

실행: python keyword_timeline.py
결과: results/keyword_daily.csv        5/15~5/31 일별
      results/keyword_period.csv       세 기간 비교
      results/keyword_first_date.csv   주제별로 처음 언급된 날짜
      results/figures/keyword_daily.png, keyword_period.png
      data/keyword_check.csv           직접 확인할 표본. 이미 있으면 새로 만들지 않는다
      data/keyword_labels.csv          리뷰별 결과. 백엔드의 import_labels로 DB에 넣는다

단어가 들어 있는지만 본다. 뜻이 다른 경우가 섞이고, 목록에 없는 표현은 빠진다.
한 리뷰가 여러 주제에 들어갈 수 있다.
작성 뒤 수정된 리뷰는 작성일과 내용이 안 맞을 수 있어서, 수정하지 않은 리뷰만으로도 따로 계산한다.
"""
import re

import matplotlib.pyplot as plt
import pandas as pd

from count_daily import APOLOGY
from eda_korean import BLUE, FIGURES, GRAY, GRID, MUTED, RESULTS, SOURCE, wilson

TOPICS = {
    '전투 불가': ['죽이', '죽일', '죽여', '살생', '살상', '무기', '공격 수단', '반격'],
    '개발자 태도': ['선즈', '포레스트', 'sons', '개발자', '개발진', '철학', '기싸움'],
    '약관': ['약관', 'EULA', '개인정보'],
    '번역': ['번역', '한글', '한국어', '현지화'],
    '최적화': ['최적화', '프레임', '렉', '튕김', '튕겨'],
}
# 글자는 같지만 뜻이 다른 말은 뺀다: 무기력 / 디렉터, 다이렉트, 트렉 / 죽여줍니다(칭찬)
EXCEPT = {'무기': '무기(?!력)', '렉': '(?<![디이트])렉', '죽여': '죽여(?!줍|주는|준다)'}
PATTERNS = {topic: '|'.join(EXCEPT.get(w, re.escape(w.casefold())) for w in words) for topic, words in TOPICS.items()}
LABELS = {'전투 불가': '전투 불가', '개발자 태도': '개발자 태도', '최적화': '최적화', '한국어 지원': '번역'}  # 분류 속성: 주제
ALL = '전체 리뷰(비교용)'
DAYS = pd.date_range('2026-05-15', '2026-05-31')
PERIODS = {'5/15~5/17': 3, '5/18~5/20': 3, '5/21~5/31': 11}  # 기간 이름: 날짜 수
NOTE = '단어로 센 결과라 뜻이 다른 경우가 섞여 있음'
CHECK = SOURCE.parent / 'keyword_check.csv'
SEED = 42


def rates(k, n, name):
    low, high = wilson(k, n)  # 0건이면 빈칸이 된다
    return {f'{name}(%)': k / n * 100, f'{name} 95% 하한(%)': low * 100, f'{name} 95% 상한(%)': high * 100}


def summarize(df, key, order):
    """key(날짜 또는 기간)와 주제별 언급 건수, 언급 비율, 언급한 리뷰의 추천 비율"""
    total = df.groupby(key).size().reindex(order, fill_value=0)
    parts = []
    for topic in [*TOPICS, ALL]:
        g = df[df[topic]].groupby(key)['recommended'].agg(['size', 'sum']).reindex(order, fill_value=0)
        parts.append(pd.DataFrame({
            '주제': topic, '전체 리뷰 수': total, '언급 건수': g['size'], **rates(g['size'], total, '언급 비율'),
            '언급 리뷰 추천 수': g['sum'], **rates(g['sum'], g['size'], '추천 비율'),
        }))
    return pd.concat(parts).round(1).rename_axis(key).reset_index()


def points(ax, x, t, name, color, **kwargs):
    rate = t[f'{name}(%)']
    ax.errorbar(x, rate, yerr=[rate - t[f'{name} 95% 하한(%)'], t[f'{name} 95% 상한(%)'] - rate],
                fmt='o', color=color, ms=5, elinewidth=1.4, **kwargs)


def finish(fig, axes, title, note, filename):
    for ax in axes.flat:
        ax.grid(axis='y', color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(length=0, labelleft=True)
    fig.suptitle(title, x=0.01, ha='left', fontsize=14, fontweight='bold')
    fig.supxlabel(f'Subnautica 2 한국어 리뷰, 작성일 기준(한국 시간). 세로선 = 95% 신뢰구간(Wilson). {note}\n'
                  f'{NOTE}. 한 리뷰가 여러 주제에 들어갈 수 있음', x=0.01, ha='left', fontsize=9, color=MUTED)
    fig.savefig(FIGURES / filename, dpi=150)
    plt.close(fig)


def draw_daily(table):
    fig, axes = plt.subplots(len(TOPICS), 3, figsize=(14, 13), sharex=True, sharey='col', layout='constrained')
    for (count, share, positive), topic in zip(axes, TOPICS):
        t = table[table['주제'] == topic]
        x = pd.to_datetime(t['날짜'])
        count.bar(x, t['언급 건수'], width=0.6, color=GRAY)
        points(share, x, t, '언급 비율', BLUE)
        points(positive, x, t, '추천 비율', BLUE)
        for ax, name in ((count, '언급 건수'), (share, '언급 비율(%)'), (positive, '언급한 리뷰의 추천 비율(%)')):
            ax.set_title(f'{topic}: {name}', loc='left', fontsize=11)
            ax.axvline(APOLOGY, color=MUTED, lw=1.5, ls=(0, (4, 3)), zorder=0)
            ax.set_xticks(DAYS[::5], [f'{d.month}/{d.day}' for d in DAYS[::5]])
        share.set_ylim(bottom=-3)
        positive.set(ylim=(-5, 105), yticks=range(0, 101, 25))
    finish(fig, axes, '주제별 일별 언급 (5/15~5/31)', '점선 = 5/20 사과문(21시 게시). 언급이 0건인 날은 추천 비율 없음', 'keyword_daily.png')


def draw_period(table):
    fig, axes = plt.subplots(2, len(TOPICS), figsize=(16, 8), sharex=True, sharey='row', layout='constrained')
    x = pd.Series(range(len(PERIODS)))
    overall = table[table['주제'] == ALL].reset_index(drop=True)
    for (share, positive), topic in zip(axes.T, TOPICS):
        t = table[table['주제'] == topic].reset_index(drop=True)
        points(share, x, t, '언급 비율', BLUE)
        points(positive, x - 0.12, t, '추천 비율', BLUE, label='언급한 리뷰')
        points(positive, x + 0.12, overall, '추천 비율', GRAY, label='전체 리뷰')
        for i, row in t.iterrows():
            share.annotate(f"{row['언급 비율(%)']:.1f}%\n({row['언급 건수']}건)", (i, row['언급 비율 95% 상한(%)']),
                           xytext=(0, 5), textcoords='offset points', ha='center', fontsize=9)
            if row['언급 건수']:
                positive.annotate(f"{row['추천 비율(%)']:.1f}%", (i - 0.12, row['추천 비율 95% 상한(%)']),
                                  xytext=(0, 5), textcoords='offset points', ha='center', fontsize=9)
        share.set_title(f'{topic}: 언급 비율(%)', loc='left', fontsize=11)
        positive.set_title(f'{topic}: 추천 비율(%)', loc='left', fontsize=11)
        positive.set(ylim=(-5, 112), yticks=range(0, 101, 25), xlim=(-0.5, len(PERIODS) - 0.5))
        positive.set_xticks(x, list(PERIODS))
    axes[0, 0].set_ylim(-1.5, table.loc[table['주제'] != ALL, '언급 비율 95% 상한(%)'].max() * 1.2)
    fig.legend(*axes[1, 0].get_legend_handles_labels(), loc='upper right', ncols=2, frameon=False)
    finish(fig, axes, '세 기간의 주제별 언급', '아래 줄은 그 주제를 언급한 리뷰의 추천 비율', 'keyword_period.png')


def save_check(df):
    if CHECK.exists():
        print(f'data/{CHECK.name}: 이미 있어서 그대로 둠')
        return
    parts = []
    for topic, pattern in PATTERNS.items():
        found = df[df[topic]]
        s = found.sample(min(10, len(found)), random_state=SEED)
        parts.append(pd.DataFrame({
            '주제': topic, 'review_id': s['review_id'], '추천': s['recommended'], '작성일': s['날짜'],
            '수정됨': (~s['unedited']).astype(int),
            '걸린 단어': s['match_text'].str.findall(pattern).map(lambda w: ', '.join(dict.fromkeys(w))),
            '리뷰': s['text'], '맞음(직접 적기)': '',
        }))
    check = pd.concat(parts)
    check.to_csv(CHECK, index=False, encoding='utf-8-sig', mode='x')  # x = 파일이 있으면 실패
    print(f"저장: data/{CHECK.name} ({', '.join(f'{t} {n}건' for t, n in check['주제'].value_counts(sort=False).items())})")


def save_labels(df):
    labels = pd.DataFrame({'review_id': df['review_id'], **{name: df[topic].astype(int) for name, topic in LABELS.items()}})
    labels.to_csv(SOURCE.parent / 'keyword_labels.csv', index=False, encoding='utf-8-sig')


def load():
    df = pd.read_csv(SOURCE, usecols=['review_id', 'text', 'recommended', 'created_at', 'updated_at'], keep_default_na=False)
    df['날짜'] = df['created_at'].str[:10]
    df['unedited'] = df['created_at'] == df['updated_at']
    df['match_text'] = df['text'].str.normalize('NFC').str.casefold()
    for topic, pattern in PATTERNS.items():
        df[topic] = df['match_text'].str.contains(pattern)
    df[ALL] = True
    return df


def main():
    df = load()
    days = [f'{d:%Y-%m-%d}' for d in DAYS]
    names = [name for name, n in PERIODS.items() for _ in range(n)]
    may = df[df['날짜'].isin(days)].copy()
    may['기간'] = may['날짜'].map(dict(zip(days, names, strict=True)))

    daily, period, first = [], [], []
    for basis, mask in (('전체', df['unedited'] | True), ('수정 안 한 리뷰만', df['unedited'])):
        part = may[mask.loc[may.index]]
        daily.append(summarize(part, '날짜', days).assign(기준=basis))
        period.append(summarize(part, '기간', list(PERIODS)).assign(기준=basis))
        for topic in TOPICS:
            found = df[mask & df[topic]]
            first.append({'기준': basis, '주제': topic, '처음 언급된 날짜': found['날짜'].min(), '그날 언급 건수': (found['날짜'] == found['날짜'].min()).sum(),
                          '전체 기간 언급 건수': len(found)})

    FIGURES.mkdir(parents=True, exist_ok=True)
    for name, table in (('daily', pd.concat(daily)), ('period', pd.concat(period)), ('first_date', pd.DataFrame(first))):
        table.insert(0, '기준', table.pop('기준'))
        table.assign(비고=NOTE).to_csv(RESULTS / f'keyword_{name}.csv', index=False, encoding='utf-8-sig')
    draw_daily(daily[0])
    draw_period(period[0])
    save_check(may)
    save_labels(df)


if __name__ == '__main__':
    main()
