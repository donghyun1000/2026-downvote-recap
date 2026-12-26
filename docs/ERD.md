# ERD

Steam 리뷰를 모으고, 분류하고, 분류가 얼마나 정확한지 확인하기 위한 구조입니다.

```mermaid
erDiagram
    GAME ||--o{ PERIOD : "비교할 기간"
    GAME ||--o{ EVENT : "사건"
    GAME ||--o{ DAILY_COUNT : "언어별 하루 개수"
    GAME ||--o{ REVIEW : "리뷰"
    REVIEW ||--o{ LABEL : "분류 결과"
    LABEL_RUN ||--o{ LABEL : "한 번 실행"
    LABEL }o--o{ ATTRIBUTE : "나온 불만"
    LABEL_RUN }o--o{ ATTRIBUTE : "살펴본 속성"

    GAME {
        int appid PK "Steam 게임 번호"
        string name
        date released_on
    }
    PERIOD {
        int id PK
        int game_id FK
        string name "출시 직후, 논란, 사과 후, 6월 이후"
        date start
        date end "비어 있으면 계속"
    }
    EVENT {
        int id PK
        int game_id FK
        date date
        string kind "출시, 보도, 공지, 업데이트"
        string title
        string note
        string source_url
    }
    DAILY_COUNT {
        int id PK
        int game_id FK
        string language
        date date
        int total
        int positive
        date collected_on
    }
    REVIEW {
        bigint review_id PK "Steam 리뷰 번호"
        int game_id FK
        string language
        text text "API로 내보내지 않음"
        bool recommended
        datetime created_at
        datetime updated_at
        float playtime_hours
        bool early_access
        bool steam_purchase
        bool received_free
        bool refunded
        int votes_up
    }
    LABEL_RUN {
        int id PK
        string name UK
        string kind "사람, 단어, LLM"
        string model
        string prompt_version
        string note
        datetime created_at
    }
    LABEL {
        int id PK
        int run_id FK
        bigint review_id FK
        bool unsure
    }
    ATTRIBUTE {
        string code PK
        string name UK
        string definition
        int order
    }
```

`LABEL`–`ATTRIBUTE`, `LABEL_RUN`–`ATTRIBUTE`는 다대다 관계라서 실제 DB에는 연결 테이블이 하나씩 더 있습니다.

## 이렇게 만든 이유

**1. 사람, 단어, LLM의 분류를 같은 테이블에 저장합니다.**
`LABEL_RUN` 한 줄이 분류를 한 번 실행한 기록입니다. 모양이 같아서 어떤 방법이든 사람이 적은 정답과 바로 비교할 수 있고, 프롬프트를 바꿔 다시 실행해도 예전 결과가 남습니다.

**2. '불만 없음'과 '아직 안 봄'을 구분합니다.**
- `LABEL` 행이 있고 속성이 없으면 → 읽었는데 불만이 없음
- `LABEL` 행이 없으면 → 아직 읽지 않음

섞이면 안 읽은 리뷰가 '불만 없음'으로 계산돼 비율이 틀어집니다.

**3. 살펴본 속성을 따로 기록합니다.**
단어로는 9개 속성 중 4개만 셉니다. 나머지 5개를 '없음'으로 보면 정확도가 틀리므로, 양쪽에서 살펴본 속성만 비교합니다.

**4. 리뷰와 하루 개수를 나눕니다.**
원문은 한국어만 모았고, 영어·중국어·일본어는 개수만 셌습니다. 원문이 없어도 언어를 비교할 수 있습니다.

**5. 리뷰 하나에 속성을 여러 개 붙일 수 있습니다.**
"못 싸우고 버그도 많다"처럼 불만이 여러 개인 리뷰가 많아서 다대다로 연결했습니다.

**6. 작성자 정보와 사용자 테이블이 없습니다.**
Steam ID와 프로필은 분석에 필요 없어서 저장하지 않습니다. 로그인이 없는 읽기 전용 서비스라 사용자 테이블도 두지 않았습니다.

## DB가 막아 주는 실수

| 규칙 | 막는 것 |
|---|---|
| `REVIEW.review_id`가 기본키 | 같은 리뷰가 두 번 들어감 |
| `LABEL`의 (run, review)가 유일 | 한 번의 분류에서 같은 리뷰를 두 번 셈 |
| `DAILY_COUNT`의 (game, language, date)가 유일 | 같은 날짜가 두 번 들어감 |
| `DAILY_COUNT.positive <= total` | 추천 수가 전체보다 많음 |
| `PERIOD.end >= start` | 끝나는 날이 시작보다 빠름 |
