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

const code = ref('combat')
const picked = computed(() => data.attributes.find((a) => a.code === code.value))
const compareTitle = computed(() => ({
  combat: `전투 불가 불만은 한국어 ${mentioned('koreana', 'combat')}, 영어 ${mentioned('english', 'combat')}였어요`,
  developer: `개발자 태도 불만은 한국어 ${mentioned('koreana', 'developer')}, 영어 ${mentioned('english', 'developer')}였어요`,
  content: '콘텐츠·스토리 불만은 논란 때 늘지 않았어요',
  bug: '버그·오류 불만은 논란 때 늘지 않았어요',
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
    <h1>서브노티카 2 한국어 리뷰는 왜 더 크게 떨어졌을까?</h1>

    <section class="card">
      <div>
        <p class="answer">“적을 죽일 수 없다”, “개발자 태도가 나쁘다”는 불만이 한국어 리뷰에서 크게 늘었어요. 그동안 추천 비율은 {{ rate('koreana', before) }}에서 {{ rate('koreana', after) }}&#8288;로 떨어졌고, 영어는 {{ rate('english', before) }}에서 {{ rate('english', after) }}&#8288;로 거의 그대로였어요.</p>
        <p>
          5월 18일, “죽이고 싶으면 다른 게임을 하라”는 취지의 개발자 발언이 <a :href="news.source_url">보도됐어요</a>.
          20일에는 개발사가 <a :href="notice.source_url">사과문</a>을 올렸어요.
        </p>
        <p class="note">출시 직후는 {{ span(periods[before]) }}, 논란은 {{ span(periods[after]) }}. 시기와 내용을 비교한 결과라, 발언이 원인이라고 증명하지는 못해요.</p>
      </div>
      <div>
        <DailyChart :daily="data.daily" :events="events" />
        <p class="note">하루 추천 비율. 옅은 띠는 한국어의 95% 구간이에요. 5월 26일부터는 리뷰가 적어서 그래프에서 뺐어요.</p>
      </div>
    </section>

    <section class="card">
      <div>
        <h2 aria-live="polite">{{ compareTitle }}</h2>
        <p>{{ picked.name }}: {{ picked.definition }}</p>
        <p class="note">제목은 논란 때의 비율이에요. 한국어는 리뷰 전체, 영어는 기간마다 150건을 뽑아 LLM으로 분류했어요.</p>
      </div>
      <div>
        <fieldset class="choices tabs">
          <legend class="hidden">불만 고르기</legend>
          <label v-for="a in data.attributes" :key="a.code"><input v-model="code" type="radio" name="attribute" :value="a.code" />{{ a.name }}</label>
        </fieldset>
        <CompareChart :languages="data.languages" :periods="periods" :code="code" />
      </div>
    </section>

    <section class="card">
      <div>
        <h2>떨어진 {{ drop }}%p의 절반 이상은 두 불만이 늘어난 만큼이에요</h2>
        <p>두 불만은 전투 불가와 개발자 태도예요.</p>
        <p class="note">차이를 계산으로 나눈 값이라 원인을 뜻하지는 않아요.</p>
      </div>
      <div><ChangeBar :change="data.change" :periods="periods" /></div>
    </section>

    <section class="card">
      <h2>개발사라면 이렇게 할 수 있어요</h2>
      <ol class="advice">
        <li><b>언어별로 따로 보기</b>네 언어를 합치면 {{ together[0] }}에서 {{ together[1] }}로만 떨어져요. 전체의 {{ koreanShare }}뿐인 한국어의 하락은 보이지 않아요.</li>
        <li><b>늘어나는 불만을 일찍 찾기</b>전투 불가 불만은 첫 보도 이틀 전부터 늘었어요. 불만을 매일 보면 논란이 커지기 전에 알 수 있어요.</li>
        <li><b>게임 불만과 태도 불만을 나눠 대응하기</b>사과와 패치 뒤, 전투 불가를 쓴 리뷰의 평가는 나아졌어요. 태도를 비판한 리뷰는 거의 그대로였어요.</li>
      </ol>
    </section>

    <div class="stack">
      <details class="card fold">
        <summary><h2>분류 정확도</h2></summary>
        <p>제가 정답을 적고, AI의 검토를 참고해 고쳤어요. AI 때문에 점수가 높아졌을 수 있어서 고치기 전 점수도 같이 적었어요. F1은 100에 가까울수록 정확해요.</p>
        <table class="data accuracy">
          <caption>확정한 정답 {{ final.compared }}건, 고치기 전 정답 {{ first.compared }}건과 비교. 작은 글자는 95% 구간</caption>
          <thead>
            <tr>
              <th scope="col">불만</th><th scope="col">정답 건수</th><th scope="col">정밀도</th><th scope="col">재현율</th>
              <th scope="col">F1</th><th scope="col">고치기 전 F1</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(a, i) in final.attributes" :key="a.attribute">
              <th scope="row">{{ attributeName[a.attribute] }}</th>
              <td>{{ a.recall.total }}건</td>
              <td>{{ whole(a.precision.rate) }}<small>{{ ci(a.precision) }}</small></td>
              <td>{{ whole(a.recall.rate) }}<small>{{ ci(a.recall) }}</small></td>
              <td><b>{{ Math.round(a.f1) }}</b></td>
              <td>{{ Math.round(first.attributes[i].f1) }}</td>
            </tr>
            <tr>
              <th scope="row">전체<small>불만 {{ final.f1_attributes }}개</small></th>
              <td></td><td></td><td></td>
              <td><b>{{ Math.round(final.f1) }}</b></td>
              <td>{{ Math.round(first.f1) }}</td>
            </tr>
          </tbody>
        </table>
      </details>

      <details class="card fold">
        <summary><h2>한계</h2></summary>
        <ul class="text">
          <li>같은 시기에 이용약관 논란과 핫픽스도 있어서, 무엇이 원인인지는 알 수 없어요.</li>
          <li>왜 한국 유저에게 더 퍼졌는지는 리뷰만으로 확인할 수 없어요.</li>
          <li>한국어 리뷰는 원래 불만을 더 많이 써요. 출시 첫 3일에 불만이 있는 리뷰는 한국어 52%, 영어 23%였어요.</li>
          <li>영어는 표본 {{ sample }}건이고 분류 정확도를 따로 재지 않아서, 방향만 참고해 주세요.</li>
          <li>추천 여부는 모은 시점의 값이에요. 한국어 1,557건 중 348건은 쓴 뒤에 수정됐어요.</li>
          <li>중국어와 일본어는 떨어진 폭만 비교하고, 불만은 나누지 않았어요.</li>
          <li>다른 화면과 불만 기준, 모은 날이 달라서 숫자를 바로 비교할 수 없어요.</li>
        </ul>
      </details>
    </div>

    <p class="links"><a class="button" :href="REPORT">분석 보고서 읽기</a><RouterLink class="button" :to="`/games/${data.game.appid}`">서브노티카 2의 다른 불만 보기</RouterLink></p>
  </article>
</template>
