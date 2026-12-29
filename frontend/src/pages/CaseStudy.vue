<script setup>
import '../case.css'
import { computed, ref } from 'vue'
import ChangeBar from '../ChangeBar.vue'
import CompareChart from '../CompareChart.vue'
import DailyChart from '../DailyChart.vue'
import { GITHUB, ci, num, pct, span, whole } from '../format'

const { data } = defineProps({ data: Object })

const REPORT = `${GITHUB}/blob/master/docs/REPORT.md`

const { periods, events } = data.game
const at = Object.fromEntries(periods.map((p, i) => [p.name, i]))
const [before, after] = [at[data.change.from], at[data.change.to]]
const language = Object.fromEntries(data.languages.map((l) => [l.language, l]))
const rate = (code, i) => whole(language[code].periods[i].rate)
const mentioned = (code, attribute, i = after) => whole(language[code].periods[i].attributes.find((a) => a.code === attribute).mentioned.rate)
const news = events.find((e) => e.kind === 'news')
const notice = events.find((e) => e.kind === 'notice')

const figures = [
  { label: '한국어 추천 비율', value: rate('koreana', after), note: `${data.change.from} ${rate('koreana', before)}` },
  { label: '영어 추천 비율', value: rate('english', after), note: `${data.change.from} ${rate('english', before)}`, english: true },
  { label: '전투 불가를 쓴 한국어 리뷰', value: mentioned('koreana', 'combat'), note: `영어 ${mentioned('english', 'combat')}` },
  { label: '개발자 태도를 쓴 한국어 리뷰', value: mentioned('koreana', 'developer'), note: `영어 ${mentioned('english', 'developer')}` },
]

const koreanDays = data.daily.find((d) => d.language === 'koreana').days
const onDay = (date) => whole(koreanDays.find((d) => d.date === date).rate)

const code = ref('combat')
const picked = computed(() => data.attributes.find((a) => a.code === code.value))
const compareTitle = computed(() => ({
  combat: `논란 때 전투 불가 불만은 한국어 ${mentioned('koreana', 'combat')}, 영어 ${mentioned('english', 'combat')}였다`,
  developer: `논란 때 개발자 태도 불만은 한국어 ${mentioned('koreana', 'developer')}, 영어 ${mentioned('english', 'developer')}였다`,
  content: '콘텐츠·스토리 불만은 논란 때 늘지 않았다',
  bug: '버그·오류 불만은 논란 때 늘지 않았다',
})[code.value])

/** 네 언어를 합친 하루 리뷰 수. 언어를 적으면 그 언어만 */
const counted = (list, only) => {
  const days = data.daily.filter((d) => !only || d.language === only).flatMap((d) => d.days).filter((d) => list.some((p) => d.date >= p.start && d.date <= p.end))
  return { count: days.reduce((n, d) => n + d.count, 0), total: days.reduce((n, d) => n + d.total, 0) }
}
const together = [before, after].map((i) => counted([periods[i]])).map((n) => whole((n.count / n.total) * 100))
const both = [periods[before], periods[after]]
const koreanShare = whole((counted(both, 'koreana').total / counted(both).total) * 100)

const drop = Math.abs(data.change.points).toFixed(1)
const [final, first] = data.accuracy
const attributeName = Object.fromEntries(data.attributes.map((a) => [a.code, a.name]))
const sample = num(language.english.total)
</script>

<template>
  <article class="case">
  <header class="top">
    <div class="page">
      <h1>Subnautica 2 한국어 리뷰는 왜 더 크게 떨어졌을까?</h1>
      <p class="answer">한국어 리뷰에서는 적을 죽일 수 없다는 불만과 개발자 태도에 대한 불만이 영어보다 훨씬 많이 나왔고, 추천 비율도 더 크게 떨어졌다.</p>
      <dl class="figures">
        <div v-for="f in figures" :key="f.label" :class="{ english: f.english }">
          <dt>{{ f.label }}</dt>
          <dd><strong>{{ f.value }}</strong>{{ f.note }}</dd>
        </div>
      </dl>
      <p class="note">큰 숫자는 논란 때({{ span(periods[after]) }}), 출시 직후는 {{ span(periods[before]) }}. 영어는 표본 {{ sample }}건으로 계산했다. 리뷰의 시기와 내용을 비교한 결과이며, 발언이 하락의 원인이라고 증명한 것은 아니다.</p>
    </div>
  </header>

  <div class="page">
    <section>
      <h2>한국어 추천 비율은 닷새 만에 {{ onDay('2026-05-15') }}에서 {{ onDay('2026-05-20') }}로 떨어졌다</h2>
      <p>
        5월 18일, 개발자가 공식 디스코드에서 “죽이고 싶으면 다른 게임을 하라”는 취지로 답한 일이 <a :href="news.source_url">보도됐다</a>.
        20일에는 개발사가 <a :href="notice.source_url">사과문</a>을 올렸다. 중국어와 일본어도 떨어졌지만 한국어의 폭이 가장 컸다.
      </p>
      <DailyChart :daily="data.daily" :events="events" />
      <p class="note">언어별 하루 추천 비율, 2026년 5월 15~25일, 한국 시간. 옅은 파란 띠는 한국어의 95% 신뢰구간이다. 26일부터는 한국어 리뷰가 하루 25건 이하라 크게 흔들려서 그래프에서 뺐다. 31일까지의 값은 표에 있고, 그 뒤 불만의 흐름은 아래 기간별 그래프로 본다.</p>
    </section>

    <section>
      <h2 aria-live="polite">{{ compareTitle }}</h2>
      <p>한국어는 모은 리뷰 전체, 영어는 기간마다 150건씩 뽑은 표본 {{ sample }}건을 LLM으로 분류했다.</p>
      <fieldset class="choices tabs">
        <legend class="hidden">불만 고르기</legend>
        <label v-for="a in data.attributes" :key="a.code"><input v-model="code" type="radio" name="attribute" :value="a.code" />{{ a.name }}</label>
      </fieldset>
      <p class="definition">{{ picked.name }}: {{ picked.definition }}</p>
      <CompareChart :languages="data.languages" :periods="periods" :code="code" />
    </section>

    <section>
      <h2>떨어진 {{ drop }}%p의 절반 이상은 두 불만을 쓴 리뷰가 늘어난 만큼이다</h2>
      <p>
        두 불만은 전투 불가와 개발자 태도다. 한국어 추천 비율은 {{ span(periods[before]) }} {{ pct(language.koreana.periods[before].rate) }}에서
        {{ span(periods[after]) }} {{ pct(language.koreana.periods[after].rate) }}로 떨어졌다.
      </p>
      <ChangeBar :change="data.change" :periods="periods" />
      <p class="note">차이를 계산으로 나눈 것이며 원인을 뜻하지 않는다. 반올림해서 더한 값이 {{ drop }}과 조금 다를 수 있다.</p>
    </section>

    <section>
      <h2>개발사라면 무엇을 할 수 있나</h2>
      <ul class="limits three">
        <li><b>언어별로 따로 본다.</b> 네 언어를 합친 추천 비율은 {{ together[0] }}에서 {{ together[1] }}로만 떨어져, 전체의 약 {{ koreanShare }}인 한국어의 큰 하락이 묻힌다.</li>
        <li><b>늘어나는 불만을 일찍 찾는다.</b> 전투 불가 불만은 첫 보도보다 이틀 먼저 늘기 시작했으므로, 불만별 비율을 매일 보면 논란이 커지기 전에 대응할 수 있다.</li>
        <li><b>게임에 대한 불만과 태도에 대한 불만을 나눠서 대응한다.</b> 사과와 패치 뒤 전투 불가를 쓴 리뷰의 평가는 나아졌지만, 태도를 문제 삼은 리뷰의 평가는 거의 바뀌지 않았다.</li>
      </ul>
    </section>

    <section>
      <h2>분류의 전체 F1은 정답에 따라 {{ Math.round(first.f1) }}과 {{ Math.round(final.f1) }}이었다</h2>
      <p>
        한국어 리뷰를 직접 라벨링한 뒤 AI의 2차 검토를 참고해 정답을 고쳤다. AI의 검토가 점수를 높였을 수 있어 두 값을 모두 적는다.
        F1은 찾아낸 비율과 맞은 비율을 함께 본 점수이고 100이 만점이다.
      </p>
      <table class="data accuracy">
        <caption>애매한 리뷰를 빼고 확정한 정답 {{ final.compared }}건, 고치기 전 정답 {{ first.compared }}건과 비교. 작은 글자는 95% 신뢰구간</caption>
        <thead>
          <tr>
            <th scope="col">속성</th><th scope="col">정답</th><th scope="col">찾아낸 비율</th><th scope="col">맞은 비율</th>
            <th scope="col">F1 확정한 정답</th><th scope="col">F1 고치기 전</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(a, i) in final.attributes" :key="a.attribute">
            <th scope="row">{{ attributeName[a.attribute] }}</th>
            <td>{{ a.recall.total }}건</td>
            <td>{{ whole(a.recall.rate) }}<small>{{ ci(a.recall) }}</small></td>
            <td>{{ whole(a.precision.rate) }}<small>{{ ci(a.precision) }}</small></td>
            <td><b>{{ Math.round(a.f1) }}</b></td>
            <td>{{ Math.round(first.attributes[i].f1) }}</td>
          </tr>
          <tr>
            <th scope="row">전체<small>속성 {{ final.f1_attributes }}개</small></th>
            <td></td><td></td><td></td>
            <td><b>{{ Math.round(final.f1) }}</b></td>
            <td>{{ Math.round(first.f1) }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section>
      <h2>이 분석으로 알 수 없는 것</h2>
      <ul class="limits">
        <li><b>원인을 증명하지 못한다.</b> 같은 시기에 이용약관 논란과 핫픽스도 있었다.</li>
        <li><b>왜 한국 유저에게 더 퍼졌는지는 알 수 없다.</b> 커뮤니티나 언론의 영향은 리뷰만으로 확인할 수 없다.</li>
        <li><b>한국어 리뷰는 원래 불만을 더 많이 쓴다.</b> 출시 첫 3일에 불만이 하나라도 있는 리뷰는 한국어 52%, 영어 23%였다.</li>
        <li><b>영어는 표본 {{ sample }}건이고, 분류 정확도를 따로 재지 않았다.</b> 불만을 쓴 영어 리뷰는 건수가 적어 방향만 참고한다.</li>
        <li><b>추천 여부는 모은 시점의 값이다.</b> 한국어 1,557건 중 348건은 작성한 뒤 수정됐다.</li>
        <li><b>중국어와 일본어는 불만을 분류하지 않았다.</b> 떨어진 폭만 비교했다.</li>
      </ul>
    </section>
  </div>

  <footer class="page">
    <h2>방법과 전체 결과</h2>
    <p class="links"><a :href="REPORT">분석 보고서 읽기</a><a :href="GITHUB">GitHub에서 코드 보기</a></p>
    <p class="note">
      Steam Web API로 모은 데이터를 쓴 개인 분석이다. Valve, Steam, 게임 개발사와 관련이 없고 승인받은 것도 아니다.
      데이터는 있는 그대로 제공하며 정확성을 보증하지 않는다. 화면의 숫자는 {{ data.created_on.replaceAll('-', '. ') }}.에 만들었다.
    </p>
    <p class="note">리뷰 원문과 작성자 정보는 싣지 않는다. 이 페이지가 방문자 정보를 따로 모으지도 않는다. Steam은 Valve Corporation의 상표다.</p>
  </footer>
  </article>
</template>
