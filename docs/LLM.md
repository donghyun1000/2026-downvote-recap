# Qwen4로 불만 분류하기

`Qwen4-35B-A3B`를 내 컴퓨터에서 실행합니다. API 키와 비용이 없고, 리뷰 원문이 밖으로 나가지 않습니다.
RTX 5060 Ti 16GB, 메모리 32GB 기준입니다.

## 1. llama.cpp 받기 (처음 한 번)

1. https://github.com/ggml-org/llama.cpp/releases/tag/b13368 (v1.2.0)에서 파일 2개를 받습니다. RTX 50 시리즈는 `cuda-13.5`를 고릅니다.
   - `llama-b13368-bin-win-cuda-13.5-x64.zip`
   - `cudart-llama-bin-win-cuda-13.5-x64.zip`
2. 두 파일을 모두 `D:\huggingface_cache\llama.cpp` 폴더에 풉니다.

Qwen4는 2026년 12월 3일 이후 버전에서만 됩니다.

## 2. 서버 켜기

```bash
cd /d/huggingface_cache/llama.cpp
export HF_HOME='D:/huggingface_cache'
./llama-server.exe -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL \
  --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU \
  --n-cpu-moe 23 --no-mmproj -c 16384 -np 1 -fa on --reasoning off \
  --host 127.0.0.1 --port 8080
```

같은 내용을 `start_qwen4.bat`으로 만들어 두면 더블클릭으로 켤 수 있습니다.
처음에는 모델 약 36GB를 받습니다. http://127.0.0.1:8080 이 열리면 준비가 끝난 것입니다. 이 창은 켜 둡니다.

| 옵션 | 뜻 |
|---|---|
| `-ot per_layer_token_embd=CPU` 등 | 모델의 큰 표를 SSD에 두고 필요할 때만 읽음 |
| `--n-cpu-moe 23` | 모델 일부를 그래픽카드 대신 메모리에 둠 |
| `-c 16384` | 한 번에 다룰 글의 길이. 가장 긴 리뷰(약 6,000자)도 들어감 |
| `--reasoning off` | 생각하는 과정을 끔. 빠름 |

메모리가 부족하면 다른 프로그램을 끄고 `--n-cpu-moe`를 25, 27로 올립니다. 그래도 안 되면 `UD-Q4_K_XL`을 `UD-Q3_K_XL`로 바꿉니다.

## 3. 분류하기

다른 Git Bash 창을 열고 프로젝트 폴더에서 실행합니다.

```bash
venv/Scripts/python dev_labels.py                              # 연습용 정답 30건 만들기
venv/Scripts/python classify_llm.py --only data/dev_30.csv     # 30건 분류
venv/Scripts/python compare_labels.py data/llm_v2.csv data/dev_30.csv
```

프롬프트를 고치면 `classify_llm.py`의 `VERSION`도 바꿔서 결과가 섞이지 않게 합니다.

| 버전 | 바꾼 점 | 30건 중 완전히 일치 | 전체 F1 |
|---|---|---|---|
| v1 | 속성 기준과 기본 규칙 | 19건 | 87.5 |
| v2 | 논란의 배경, 칭찬·해결된 문제를 빼는 규칙 추가 | 19건 | 88.4 |

v2에서 점수가 거의 그대로라 더 고치지 않고 **v2로 확정**했습니다.

## 4. 평가하고 전체 분류하기

`data/gold_200.xlsx`에서 1~100번을 직접 적고, 프롬프트를 더 고치지 않기로 정한 뒤 평가했습니다.

```bash
venv/Scripts/python classify_llm.py                            # 전체 1,557건
venv/Scripts/python compare_labels.py data/llm_v2.csv data/gold_200.xlsx --save
venv/Scripts/python compare_labels.py data/llm_v2.csv data/gold_200_1차.xlsx --save
venv/Scripts/python compare_labels.py data/keyword_labels.csv data/gold_200.xlsx --save
venv/Scripts/python llm_trend.py                               # 기간별 분석
```

정답은 두 가지입니다.

| 파일 | 만든 방법 | 큐웬 전체 F1 |
|---|---|---|
| `gold_200_1차.xlsx` | 혼자 적은 것 | 62.9 |
| `gold_200.xlsx` | AI(Claude)의 2차 검토를 참고해 32건을 고친 것 | 77.4 |

2차 검토로 빠뜨린 불만을 채웠지만, AI끼리 비슷하게 판단해서 점수가 올랐을 수도 있습니다. 그래서 두 점수를 함께 씁니다.

DB에 넣기:

```bash
cd backend
../venv/Scripts/python manage.py import_labels ../data/gold_200.xlsx --kind human --name 정답-100 --skip-empty
../venv/Scripts/python manage.py import_labels ../data/llm_v2.csv --kind llm --name qwen4-v2 --model Qwen4-35B-A3B-UD-Q4_K_XL --prompt-version v2
```

## 5. 2026년 생존 게임 분류하기 (v3)

여러 게임에 쓰도록 범주를 11개로 바꿨습니다. 기준과 규칙은 `genre_attributes.json`에 있고, 라벨링 안내와 프롬프트가 같은 파일을 읽습니다. 모델이 자주 틀리는 부분을 막는 규칙만 `classify_genre.py`에 따로 있습니다.
리뷰마다 게임 이름과 짧은 설명을 함께 줍니다. 서브노티카 2에는 v2의 논란 배경을 줍니다.

```bash
venv/Scripts/python dev_genre.py                # 연습용 정답 52건 만들기
venv/Scripts/python classify_genre.py --dev     # 연습용 분류
venv/Scripts/python compare_labels.py data/llm_genre_{버전}.csv data/dev_genre.csv
venv/Scripts/python classify_genre.py           # 전체 분류. 멈추면 같은 명령으로 이어서 한다
```

| 버전 | 바꾼 점 | 52건 중 완전히 일치 | 정밀도 | 재현율 | 전체 F1 |
|---|---|---:|---:|---:|---:|
| v3 | 범주 11개와 규칙 7개, 게임 이름과 설명, 지어낸 예시 7개 | 27건 | 73.3 | 91.7 | 81.5 |
| v3.1 | 불만 하나는 가장 가까운 범주 하나에만 넣기. 많이 틀린 네 범주(전투·밸런스, 반복 작업, 가격·과금, 운영·소통)를 고르는 조건 추가. 예시 1개 추가 | 33건 | 80.0 | 90.5 | 84.9 |
| v3.2 | 전투·밸런스 조건을 더 좁힘. "아직 덜 만들어졌다"는 말은 콘텐츠·스토리로. 예시 1개 추가 | 36건 | 83.9 | 92.9 | 88.1 |

v3는 불만을 거의 다 찾았지만 관련 없는 범주까지 고르는 일이 많았습니다. 그래서 두 번 모두 덜 고르게 하는 쪽으로 고쳤고, **v3.2로 확정**했습니다.

| 범주 | 정답 건수 | v3 F1 | v3.1 F1 | v3.2 F1 | v3.2 정밀도 | v3.2 재현율 |
|---|---:|---:|---:|---:|---:|---:|
| 콘텐츠·스토리 | 18 | 97.1 | 94.1 | 100.0 | 100.0 | 100.0 |
| 전투·밸런스 | 14 | 68.6 | 72.7 | 81.2 | 72.2 | 92.9 |
| 반복 작업 | 5 | 62.5 | 76.9 | 76.9 | 62.5 | 100.0 |
| 편의성·조작 | 12 | 83.3 | 83.3 | 78.3 | 81.8 | 75.0 |
| 버그·오류 | 11 | 100.0 | 100.0 | 95.7 | 91.7 | 100.0 |
| 최적화 | 6 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| 서버·멀티플레이 | 6 | 71.4 | 71.4 | 76.9 | 71.4 | 83.3 |
| 가격·과금 | 5 | 76.9 | 90.9 | 90.9 | 83.3 | 100.0 |
| 한국어 지원 | 0 | - | - | - | - | - |
| 운영·소통 | 1 | 40.0 | 50.0 | 66.7 | 50.0 | 100.0 |
| 기타 | 6 | 76.9 | 83.3 | 90.9 | 100.0 | 83.3 |

- 연습용 점수입니다. 같은 52건을 보면서 고쳤으므로 실제보다 높게 나올 수 있고, 보고서에는 쓰지 않습니다.
- 연습용에 서브노티카 2 리뷰가 없습니다. 이 게임의 정확도는 `data/gold_genre.xlsx`로 평가할 때 처음 알 수 있습니다.
- 한국어 지원은 정답이 없고 운영·소통은 1건뿐이라 정확도를 알 수 없습니다.
- v3는 RTX 3080 10GB에서 돌렸습니다. 버전별로 1건에 평균 5~20초 걸렸습니다.

## 지켜야 할 것

- **30건으로 고치고, 100건으로 평가합니다.** 100건을 보면서 프롬프트를 고치면 정확도가 실제보다 높게 나옵니다.
- 30건은 비추천을 더 많이 뽑았고 확인 과정에서 도움을 받아 적었으므로, 이 점수는 보고서에 쓰지 않습니다.
- 모델 이름, 파일 종류(`UD-Q4_K_XL`), `VERSION`을 함께 기록합니다.
