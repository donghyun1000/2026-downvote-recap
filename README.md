# Steam 리뷰 분석

> 2026년 5월 개발자 발언 논란에 왜 한국어 리뷰가 더 크게 떨어졌고, 이후 일부 회복됐을까?

Subnautica 2의 Steam 리뷰를 모아 불만을 분류하고, 추천 비율이 바뀐 이유를 찾아보는 개인 프로젝트입니다.

**[대시보드 보기](https://donghyun1000.github.io/steam-patchnote/)**

## 결과

한국어 리뷰에서는 **"적을 죽일 수 없다"는 불만과 개발자 태도에 대한 불만**이 영어보다 훨씬 많이 나왔고, 추천 비율도 더 크게 떨어졌습니다.

![한국어와 영어 비교](results/figures/language_compare.png)

- 추천 비율(5/15~17 → 5/18~20): 한국어 68% → 41%, 영어 94% → 93%
- 떨어진 27.2%p 중 56%는 두 불만을 쓴 리뷰가 늘어난 만큼입니다.
- 시기와 내용을 비교한 결과이며, 원인을 증명한 것은 아닙니다.

**[분석 보고서 전체 보기](docs/REPORT.md)**

## 실행

Python 3.12 이상이 필요합니다. 아래는 Windows Git Bash 기준입니다.

```bash
python -m venv venv
venv/Scripts/python -m pip install -r requirements.txt

# 1. 리뷰 모으고 분석하기
venv/Scripts/python collect_reviews.py      # 한국어 리뷰
venv/Scripts/python count_daily.py          # 언어별 일별 개수
venv/Scripts/python keyword_timeline.py     # 주제별 언급
venv/Scripts/python decompose.py            # 떨어진 폭 나누기

# 2. DB 만들고 서버 켜기
cd backend
../venv/Scripts/python manage.py migrate
../venv/Scripts/python manage.py loaddata base
../venv/Scripts/python manage.py import_reviews ../data/reviews_1962700_koreana.csv
../venv/Scripts/python manage.py import_daily ../results/daily_by_language.csv
../venv/Scripts/python manage.py import_labels ../data/keyword_labels.csv --kind keyword --name 단어-v2
../venv/Scripts/python manage.py runserver
```

서버를 켜고 http://127.0.0.1:8000/api/games/ 를 열면 됩니다. 테스트는 `../venv/Scripts/python manage.py test`로 실행합니다.

### 사이트

분석 결과를 여러 화면으로 보여 줍니다(Vue 3, vue-router, Vite). 계산이 끝난 `frontend/public/`의 두 파일만 읽어서 서버와 DB 없이 열립니다. Node.js 22.12 이상이 필요합니다.

| 화면 | 주소 | 읽는 파일 |
|---|---|---|
| 메인, 대시보드, 게임 목록, 게임 상세 | `#/`, `#/dashboard`, `#/games`, `#/games/{appid}` | `games.json` |
| 사례 분석(서브노티카 2) | `#/case` | `data.json` |
| 분석 방법 | `#/method` | `games.json` |
| 커뮤니티(미리보기) | `#/community` | `games.json` |
| 로그인(미리보기) | `#/login` | 없음 |

커뮤니티와 로그인은 서버 없이 도는 미리보기입니다. 쓴 글과 이름은 그 사람의 브라우저에만 저장되고, 비밀번호는 확인하거나 저장하지 않습니다. 처음부터 보이는 글은 지어낸 예시이며 화면에 '예시'라고 표시합니다.

사례 분석을 뺀 화면의 불만은 Qwen4가 분류한 결과입니다(v4.1). 최종 정답 300건과 비교한 전체 F1은 74.2이고, 혼자 적은 1차 정답 기준으로는 63.0입니다. 정확도가 낮은 범주(기타)에는 '참고만'을 붙였습니다. 자세한 내용은 [2026년 게임 전체 (v4.1)](docs/LLM.md#6-2026년-게임-전체-v41)에 있습니다.

```bash
cd frontend
npm install
npm run dev      # 개발용으로 열기
npm run build    # 배포할 파일을 dist/에 만들기
```

`games.json`은 프로젝트 폴더에서 아래 순서로 만듭니다. `data/`의 `games_all_2026.csv`와 정답 파일이 필요하고, 분류할 때는 [Qwen4 서버](docs/LLM.md#2-서버-켜기)를 켜 둡니다.

```bash
venv/Scripts/python collect_all.py             # 2026년 한국어 리뷰 다시 모으기
venv/Scripts/python classify_all.py --all      # 비추천 리뷰 분류
venv/Scripts/python evaluate_genre.py --all    # 분류 정확도
venv/Scripts/python export_all.py              # games.json
```

사례 분석의 숫자가 바뀌면 `backend/`에서 `data.json`을 다시 만듭니다. 먼저 `import_reviews`로 한국어와 영어 표본을, `import_labels`로 `qwen4-v2`, `qwen4-v2-영어`, `정답-100`, `정답-100-1차`를 DB에 넣어야 합니다.

```bash
../venv/Scripts/python manage.py export_dashboard
```

### 문서

- [ERD와 설계 이유](docs/ERD.md)
- [Qwen4로 불만 분류하기](docs/LLM.md)
- [API 주소](docs/API.md)

## 데이터 원칙

- Steam Web API로 모은 데이터를 씁니다. Valve, Steam, 게임 개발사와 관련이 없고 승인받은 것도 아닙니다.
- 데이터는 있는 그대로 제공하며 정확성을 보증하지 않습니다.
- 리뷰 원문은 대한민국에 있는 제 컴퓨터에만 보관합니다. 원문과 DB는 `data/`에만 두고 저장소에 올리지 않습니다.
- 작성자의 Steam ID와 프로필은 저장하지 않습니다.
- 사이트에는 리뷰 원문과 작성자 정보를 싣지 않고, 방문자 정보를 따로 모으지도 않습니다.
- 추천 여부는 모은 시점의 값입니다(사례 분석은 2026-12-26). 작성자가 나중에 바꿨을 수 있습니다.
- Steam은 Valve Corporation의 상표입니다.

## 가설 기록

| 날짜 | 바뀐 점 | 이유 |
|---|---|---|
| 2026-12-26 | 번역 문제 → 개발자 발언 논란 | 추천 비율이 출시 첫 주에 급락했고, 번역을 언급한 리뷰는 기간마다 0.5% 안팎이었음 |
| 2026-12-26 | 단어로 센 두 주제만으로는 설명이 부족함 | 5/15~17에서 5/18~20으로 떨어진 27.2%p 중 16.8%p가 '전투 불가'와 '개발자 태도' 단어가 없는 리뷰에서 나옴. 단어로 못 찾은 불만이 있는지 직접 분류해 확인할 예정 |
| 2026-12-28 | 5/18~20에 늘어난 불만은 '전투 불가'와 '개발자 태도'였음 | 큐웬으로 1,557건을 분류하니 두 불만은 16% → 37%, 9% → 28%로 늘었고, 콘텐츠와 버그 불만은 늘지 않음. 전투 불가 불만은 발언이 리뷰에 인용되기 전부터 늘고 있었음 |
| 2026-12-28 | '전투 불가'와 '개발자 태도' 불만은 영어보다 한국어에서 훨씬 많이 나옴 | 5/18~20에 전투 불가를 쓴 리뷰는 한국어 37.0%, 영어 4.7%였고, 개발자 태도는 27.8%와 2.7%였음. 전투 불가를 쓴 리뷰의 추천 비율은 전체 기간에 한국어 32.0%(387건), 영어 57.7%(26건). 영어는 표본 600건이고 분류 정확도를 따로 확인하지 않음. 두 불만이 추천 비율 차이의 원인인지는 아직 모름 |
