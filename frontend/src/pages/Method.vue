<script setup>
import { ci, GITHUB, num, pct, soft, weakNames } from '../format'

const { genre } = defineProps({ genre: Object })

const RARE = 10 // 정답이 이보다 적으면 한두 건에 점수가 크게 바뀐다
const { accuracy } = genre // 예시일 때는 없다
const weak = weakNames(genre)
const scores = accuracy ? [
  { name: '전체', ...accuracy.final },
  { name: '전체, 1차 답 기준', ...accuracy.first },
  ...genre.categories.map((c) => ({ name: c.name, weak: c.weak, ...c.accuracy })),
] : []
const rare = scores.filter((s) => s.gold < RARE).map((s) => s.name)
</script>

<template>
  <h1>분석 방법</h1>
  

  <div class="stack">
    <details class="card fold">
      <summary><h2>데이터</h2></summary>
      <ul class="text">
        <li>2026년에 Steam에 처음 나온 생존 게임 {{ genre.games.length }}개예요. '생존' 태그가 다섯 번째 안에 있고, 전체 리뷰와 한국어 리뷰가 각각 30건 이상인 게임에서 골랐어요. 2026년보다 먼저 쓴 리뷰가 있는 게임은 뺐어요.</li>
        <li>Steam Web API로 한국어 리뷰 {{ num(genre.overall.recommended.total) }}건을 모았어요. 2026년에 쓴 리뷰이고, 가장 최근 리뷰는 {{ genre.last_review }}에 올라왔어요.</li>
        <li>게임 종류 {{ genre.kinds.length }}개는 게임 설명을 보고 직접 나눴어요.</li>
        <li>리뷰 원문과 작성자 정보는 이 사이트에 싣지 않아요.</li>
        <li v-if="genre.sample"><b>지금 보이는 불만 숫자는 난수로 만든 예시예요.</b> 게임 정보, 리뷰 수, 추천 비율은 실제 값이에요.</li>
      </ul>
    </details>

    <details class="card fold">
      <summary><h2>불만 범주 기준</h2></summary>
      <p class="note">한 리뷰에 불만이 여러 개면 하나씩 모두 셌어요. 그래서 범주별 비율을 더한 값은 비추천 비율과 같지 않아요.</p>
      <table class="data criteria">
        <thead><tr><th scope="col">범주</th><th scope="col" class="left">이런 불만이에요</th></tr></thead>
        <tbody>
          <tr v-for="c in genre.categories" :key="c.name"><th scope="row">{{ c.name }}</th><td>{{ c.definition }}</td></tr>
        </tbody>
      </table>
      <h3 style="margin-top: 2rem">헷갈릴 때의 규칙</h3>
      <ul class="text"><li v-for="r in genre.rules" :key="r">{{ r }}</li></ul>
    </details>

    <details class="card fold">
      <summary><h2>계산 방법</h2></summary>
      <ul class="text">
        <li>불만 비율은 모든 화면에서 전체 리뷰 가운데 그 불만을 쓰고 비추천한 리뷰의 비율이에요. 추천 리뷰에 적힌 불만은 넣지 않았어요.</li>
        <li>대시보드 맨 아래의 추천 비율만 다르게 계산했어요. 그 불만을 쓴 리뷰를 추천과 비추천 모두 모아서, 그중 추천한 비율을 구했어요.</li>
        <li>종류와 전체 비율은 게임별 비율의 평균이에요. 리뷰를 모두 합치면 리뷰가 많은 게임 하나에 끌려가요.</li>
        <li>95% 신뢰구간은 Wilson 방법으로 구했어요. 평균의 구간은 게임별 구간을 합쳐서 구했고, 다른 게임을 골랐을 때 달라질 폭은 들어 있지 않아요.</li>
        <li>리뷰가 {{ genre.min_reviews }}건보다 적거나 게임이 2개뿐인 종류에는 '참고만'이라고 적었어요.</li>
        <li v-if="weak.length">분류 정확도가 낮은 불만({{ weak.join(', ') }})에도 '참고만'을 붙였고, 메인 화면의 순위에서는 뺐어요.</li>
      </ul>
    </details>

    <details v-if="accuracy" class="card fold">
      <summary><h2>분류 정확도</h2></summary>
      <ul class="text">
        <li>불만은 제 컴퓨터에서 실행한 Qwen4-35B-A3B로 나눴어요. 정답은 이 모델을 평가할 때만 썼어요.</li>
        <li>정답은 리뷰 {{ accuracy.labels.total }}건이에요. 1차 라벨링은 본인, 2차 검토는 AI, 답이 갈린 {{ accuracy.labels.split }}건은 본인이 최종 결정했어요. 애매한 {{ accuracy.labels.total - accuracy.final.reviews }}건은 채점에서 뺐어요.</li>
        <li>2차 검토에 AI가 참여해서 점수가 높게 나왔을 수 있어요. 그래서 1차 답만으로 잰 점수({{ accuracy.first.reviews }}건)도 같이 적었어요.</li>
        <li>정밀도는 모델이 찾은 불만 중 맞은 비율, 재현율은 실제 불만 중 모델이 찾은 비율이에요. F1은 둘을 합친 점수이고, 100에 가까울수록 정확해요.</li>
        <li v-if="weak.length">정밀도나 재현율이 50%보다 낮은 범주에는 '참고만'을 붙였어요. 이 기준은 점수를 본 뒤에 정했어요.</li>
        <li v-if="rare.length">정답이 {{ RARE }}건보다 적은 범주({{ rare.join(', ') }})는 점수가 크게 흔들릴 수 있어요.</li>
      </ul>
      <table class="data scores">
        <caption>작은 글자는 F1의 95% 구간</caption>
        <thead><tr><th scope="col">범주</th><th scope="col">정답 건수</th><th scope="col">정밀도</th><th scope="col">재현율</th><th scope="col">F1</th></tr></thead>
        <tbody>
          <tr v-for="s in scores" :key="s.name">
            <th scope="row">{{ soft(s.name) }} <span v-if="s.weak" class="tag">참고만</span></th>
            <td>{{ num(s.gold) }}건</td><td>{{ pct(s.precision) }}</td><td>{{ pct(s.recall) }}</td>
            <td>{{ s.f1?.toFixed(1) ?? '없음' }}<small>{{ ci(s) }}</small></td>
          </tr>
        </tbody>
      </table>
    </details>

    <details class="card fold">
      <summary><h2>한계</h2></summary>
      <ul class="text">
        <li>불만과 비추천이 함께 나온다는 것만 보여 줘요. 그 불만 때문에 비추천했다고 증명하지는 못해요.</li>
        <li>리뷰를 쓴 사람의 의견이에요. 리뷰를 쓰지 않은 유저의 생각은 알 수 없어요.</li>
        <li>추천 여부는 모은 시점의 값이에요. 작성자가 나중에 바꿨을 수 있어요.</li>
        <li>게임 수가 적은 종류는 게임 한두 개에 따라 결과가 크게 달라져요.</li>
        <li>사례 분석은 먼저 만든 다른 기준으로 불만을 나눴고 모은 날도 달라서, 숫자를 바로 비교할 수 없어요.</li>
      </ul>
    </details>

    <details class="card fold">
      <summary><h2>Steam 안내문</h2></summary>
      <ul class="text">
        <li>Steam Web API로 모은 데이터를 써요. Valve, Steam, 게임 개발사와 관련이 없고 승인받은 것도 아니에요.</li>
        <li>데이터는 있는 그대로 제공하며 정확성을 보증하지 않아요.</li>
        <li>이 사이트가 방문자 정보를 따로 모으지 않아요.</li>
        <li>Steam은 Valve Corporation의 상표예요.</li>
      </ul>
      <p style="margin-top: 1rem"><a :href="GITHUB">GitHub에서 코드 보기</a></p>
    </details>
  </div>
</template>
