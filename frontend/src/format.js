export const GITHUB = 'https://github.com/donghyun1000/2026-downvote-recap'

export const LANGUAGES = {
  koreana: { name: '한국어', color: 'var(--ko)' },
  english: { name: '영어', color: 'var(--en)' },
  schinese: { name: '중국어 간체', color: 'var(--other)' },
  japanese: { name: '일본어', color: 'var(--other)', dash: '1 5' }, // 중국어와 색이 같아서 점선으로 구분
}

export const whole = (v) => `${Math.round(v)}%`
export const pct = (v) => (v === null ? '없음' : `${v.toFixed(1)}%`)
export const ci = (s) => (s.low === null ? '없음' : `${s.low.toFixed(1)}~${s.high.toFixed(1)}`)
export const num = (v) => v.toLocaleString('ko-KR')

/** 좁은 칸에서 가운뎃점 뒤로 줄을 바꿀 수 있게 한다 */
export const soft = (s) => s.replaceAll('·', '·\u200b')

/** 분류 정확도가 낮은 불만의 이름. 순위에 넣지 않고 '참고만'을 붙인다 */
export const weakNames = (genre) => genre.categories.filter((c) => c.weak).map((c) => c.name)

/** 불만을 비율이 높은 순으로. weak에 든 불만은 맨 뒤 */
export const ranked = (complaints, weak) => [...complaints].sort((a, b) => weak.includes(a.name) - weak.includes(b.name) || b.against.rate - a.against.rate)

/** 불만을 많은 순으로 적고, 같은 종류 평균(average)을 붙인다. 평균보다 가장 크게 높은 불만 하나에는 odd를 표시한다
    95% 구간이 모두 평균보다 높을 때만 표시한다. 비추천이 적은 게임과 게임이 적은 종류에는 표시하지 않는다 */
export function compared(game, kind, weak) {
  const list = ranked(game.complaints, weak).map((c) => ({ ...c, average: kind.complaints.find((k) => k.name === c.name).against.rate }))
  const high = game.few || kind.small ? [] : list.filter((c) => !weak.includes(c.name) && c.against.low > c.average)
  const [odd] = high.sort((a, b) => (b.against.rate - b.average) - (a.against.rate - a.average))
  return list.map((c) => ({ ...c, odd: c === odd }))
}

/** 평균의 몇 배인지. 평균이 1%보다 작거나 10배가 넘으면 소수점이 부정확해서 어림한다 */
export function times(rate, average) {
  const v = rate / average
  return average < 1 || v >= 10 ? `약 ${Math.round(v)}배` : `${Number(v.toFixed(1))}배`
}

/** 비추천한 리뷰 수 */
export const negatives = (game) => game.recommended.total - game.recommended.count


/** '2026-05-18' → '5/18' */
export const day = (date) => date.split('-').slice(1).map(Number).join('/')

/** 기간 → '5/18~20', 끝이 없으면 '6/1 이후' */
export const span = (p) => (p.end ? `${day(p.start)}~${day(p.end).split('/')[1]}` : `${day(p.start)} 이후`)
