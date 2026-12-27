# API

모두 읽기 전용(GET)입니다. 주소 앞에 `http://127.0.0.1:8000/api/`를 붙입니다.
날짜는 한국 시간이고, 비율은 `count`(해당 건수), `total`(전체), `rate`(%), `low`~`high`(95% 신뢰구간, Wilson)로 줍니다.

| 주소 | 내용 | 조건 (`*`는 필수) |
|---|---|---|
| `games/` | 게임, 비교할 기간, 사건 | |
| `attributes/` | 불만 속성 9개와 기준 | |
| `runs/` | 저장된 분류 결과 목록 | |
| `games/1962700/daily/` | 언어별 일별 추천 비율 | `language` (쉼표로 여러 개) |
| `games/1962700/periods/` | 기간별 추천 비율 | `language`(기본 koreana), `unedited` |
| `games/1962700/attributes/` | 기간별 불만 언급 비율과 그 리뷰의 추천 비율 | `run`*, `unedited` |
| `games/1962700/change/` | 두 기간의 차이를 네 묶음으로 나눈 몫 | `run`*, `a`*, `b`*, `from`*, `to`*, `unedited` |
| `games/1962700/reviews/` | 조건에 맞는 리뷰 목록 (20건씩, `page`) | `language`, `period`, `recommended`, `run`+`attribute` |
| `runs/1/score/` | 정답과 비교한 속성별 정확도 | `gold`* |

- `run`, `gold`: `runs/`에 나오는 번호. `gold`는 사람이 분류한 결과만 됩니다.
- `from`, `to`, `period`: `games/`의 `periods`에 나오는 번호
- `a`, `b`, `attribute`: 속성 코드 (`combat`, `developer` 등)
- `unedited=1`: 쓴 뒤에 고치지 않은 리뷰만. 고친 리뷰는 작성일과 내용이 안 맞을 수 있습니다.
- 애매함으로 표시한 리뷰는 계산에서 뺍니다.
- 조건이 틀리면 400, 없는 게임이면 404를 줍니다.

## 리뷰 원문

원문은 응답에 넣지 않고 글자 수(`text_length`)만 줍니다. 내 컴퓨터에서 확인할 때만 켭니다.

```
SHOW_REVIEW_TEXT=1 ../venv/Scripts/python manage.py runserver
```

## 예시

`games/1962700/change/?run=1&a=combat&b=developer&from=1&to=2`

```json
{
  "change": -27.24,
  "groups": [
    {
      "name": "전투 불가만",
      "before": {"count": 12, "total": 40, "rate": 30.0, "low": 18.1, "high": 45.4},
      "after": {"count": 16, "total": 52, "rate": 30.8, "low": 19.9, "high": 44.3},
      "share_before": 7.9, "share_after": 16.0,
      "by_rate": 0.09, "by_share": -1.95, "change": -1.86
    },
    "... 개발자 태도만, 둘 다, 둘 다 아님"
  ]
}
```

`change`는 %p입니다. 묶음의 `change`를 모두 더하면 전체 `change`가 됩니다. 계산을 나눈 것이며 원인을 뜻하지 않습니다.
