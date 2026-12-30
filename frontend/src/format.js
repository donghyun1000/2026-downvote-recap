export const GITHUB = 'https://github.com/donghyun1000/steam-patchnote'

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

/** 불만을 key의 비율이 높은 순으로. up이면 낮은 순. weak에 든 불만과 '기타'는 맨 뒤 */
export const ranked = (complaints, key, weak = [], up = false) => {
  const last = (c) => c.name === '기타' || weak.includes(c.name)
  return [...complaints].sort((a, b) => last(a) - last(b) || (up ? 1 : -1) * (a[key].rate - b[key].rate))
}

/** 게임이 적어서 평균이 크게 흔들리는 종류인지 */
export const fewGames = (kind) => kind.games < 5

/** '2026-05-18' → '5/18' */
export const day = (date) => date.split('-').slice(1).map(Number).join('/')

/** 기간 → '5/18~20', 끝이 없으면 '6/1 이후' */
export const span = (p) => (p.end ? `${day(p.start)}~${day(p.end).split('/')[1]}` : `${day(p.start)} 이후`)
