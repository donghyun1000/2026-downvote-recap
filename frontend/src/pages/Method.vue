<script setup>
import { GITHUB, num } from '../format'

const { genre } = defineProps({ genre: Object })
</script>

<template>
  <h1>분석 방법</h1>
  <p class="lead">어떤 리뷰를 모았고, 불만을 어떻게 나누고 계산했는지 적었어요.</p>

  <div class="stack">
    <section class="card">
      <h2>데이터</h2>
      <ul class="text">
        <li>2026년에 Steam에 처음 나온 생존 게임 {{ genre.games.length }}개예요. '생존' 태그가 다섯 번째 안에 있고, 전체 리뷰와 한국어 리뷰가 각각 30건 이상인 게임에서 골랐어요. 2026년보다 먼저 쓴 리뷰가 있는 게임은 뺐어요.</li>
        <li>Steam Web API로 한국어 리뷰 {{ num(genre.overall.recommended.total) }}건을 모았어요. 2026년에 쓴 리뷰이고, 가장 최근 리뷰는 {{ genre.last_review }}에 올라왔어요.</li>
        <li>게임 종류 {{ genre.kinds.length }}개는 게임 설명을 보고 직접 나눴어요.</li>
        <li>리뷰 원문과 작성자 정보는 이 사이트에 싣지 않아요.</li>
        <li v-if="genre.sample"><b>지금 보이는 불만 숫자는 난수로 만든 예시예요.</b> 게임 정보, 리뷰 수, 추천 비율은 실제 값이에요.</li>
      </ul>
    </section>

    <section class="card">
      <h2>불만 범주 기준</h2>
      <p class="note">한 리뷰에 불만이 여러 개면 하나씩 모두 셌어요. 그래서 범주별 비율을 더하면 100%가 넘을 수 있어요.</p>
      <table class="data criteria">
        <thead><tr><th scope="col">범주</th><th scope="col" class="left">이런 불만이에요</th></tr></thead>
        <tbody>
          <tr v-for="c in genre.categories" :key="c.name"><th scope="row">{{ c.name }}</th><td>{{ c.definition }}</td></tr>
        </tbody>
      </table>
      <h3 style="margin-top: 24px">헷갈릴 때의 규칙</h3>
      <ul class="text"><li v-for="r in genre.rules" :key="r">{{ r }}</li></ul>
    </section>

    <section class="card">
      <h2>계산 방법</h2>
      <ul class="text">
        <li>종류와 전체 비율은 게임별 비율의 평균이에요. 리뷰를 모두 합치면 리뷰가 많은 게임 하나에 끌려가요.</li>
        <li>95% 신뢰구간은 Wilson 방법으로 구했어요. 평균의 구간은 게임별 구간을 합쳐서 구했고, 다른 게임을 골랐을 때 달라질 폭은 들어 있지 않아요.</li>
        <li>리뷰가 {{ genre.min_reviews }}건보다 적거나 게임이 2개뿐인 종류에는 '참고만'이라고 적었어요.</li>
        <li>'먼저 고칠 불만'은 전체 리뷰 가운데 그 불만을 쓰고 비추천한 리뷰의 비율이 높은 순서예요.</li>
      </ul>
    </section>

    <section class="empty">
      <h2>분류 정확도</h2>
      <p>아직 비어 있어요. 직접 라벨링한 정답과 비교한 뒤 범주별 정확도를 적을게요.</p>
    </section>

    <section class="card">
      <h2>한계</h2>
      <ul class="text">
        <li>불만과 비추천이 함께 나온다는 것만 보여 줘요. 그 불만 때문에 비추천했다고 증명하지는 못해요.</li>
        <li>리뷰를 쓴 사람의 의견이에요. 리뷰를 쓰지 않은 유저의 생각은 알 수 없어요.</li>
        <li>추천 여부는 모은 시점의 값이에요. 작성자가 나중에 바꿨을 수 있어요.</li>
        <li>게임 수가 적은 종류는 게임 한두 개에 따라 결과가 크게 달라져요.</li>
        <li>사례 분석은 먼저 만든 다른 기준으로 불만을 나눴고 모은 날도 달라서, 숫자를 바로 비교할 수 없어요.</li>
      </ul>
    </section>

    <section class="card">
      <h2>Steam 안내문</h2>
      <ul class="text">
        <li>Steam Web API로 모은 데이터를 써요. Valve, Steam, 게임 개발사와 관련이 없고 승인받은 것도 아니에요.</li>
        <li>데이터는 있는 그대로 제공하며 정확성을 보증하지 않아요.</li>
        <li>이 사이트가 방문자 정보를 따로 모으지 않아요.</li>
        <li>Steam은 Valve Corporation의 상표예요.</li>
      </ul>
      <p style="margin-top: 16px"><a :href="GITHUB">GitHub에서 코드 보기</a></p>
    </section>
  </div>
</template>
