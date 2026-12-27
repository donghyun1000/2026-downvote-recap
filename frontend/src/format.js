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

/** '2026-05-18' → '5/18' */
export const day = (date) => date.split('-').slice(1).map(Number).join('/')

/** 기간 → '5/18~20', 끝이 없으면 '6/1 이후' */
export const span = (p) => (p.end ? `${day(p.start)}~${day(p.end).split('/')[1]}` : `${day(p.start)} 이후`)
