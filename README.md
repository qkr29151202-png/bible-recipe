# 📖 통성경 (Bible Tongdok Recipe)

도협님 개인 전용 성경통독 웹앱 **통성경** — — 《성경통독 레시피》(조병호 지음)의 52개 레시피를 아이폰 세로 화면에 맞춰 단계별 카드로 읽는 앱입니다.

- **라이브**: https://qkr29151202-png.github.io/bible-recipe/
- **홈 화면 추가**: iPhone Safari → 공유 → 홈 화면에 추가 (PWA, 전체화면)
- **잠금**: PIN 4자리 + Face ID(WebAuthn). 인증 전 Firestore 요청 0건. PIN 은 프로필별로 완전 분리 — 도협 `0523`(기본 URL) / 아내 `0926`(`?user=wife`). 서로의 PIN 은 통하지 않는다.
- **프로필**: 도협(기본, `bible_recipe_meta/progress`) / 아내(`?user=wife`, `bible_recipe_meta/progress_wife`). URL 로만 결정되며 앱 안에 전환 버튼은 없다. 아내 전용 URL: https://qkr29151202-png.github.io/bible-recipe/?user=wife

## 보안·아키텍처 원칙

- 이 저장소(public)에는 **껍데기 앱 코드만** 올립니다: `index.html`, 아이콘, `manifest.json`, CLI.
- 책 본문 텍스트·크롭한 도식·삽화 이미지·낭독 오디오(MP3)는 **절대 이 저장소에 커밋하지 않습니다**. 모두 기존 Firebase 프로젝트 `fitness-log-bf1c3`의 Firestore에만 저장합니다.
- 예외: `assets/geo/`의 01·02강 지도·현장 사진 15장(`r01-map/eden/ararat/babel.webp`, `r02-map/canaan/ur/haran/shechem/moriah/hebron/beersheba/bethel/yabbok/egypt.webp`)은 책 본문이 아닌 공개 라이선스 자료(Wikimedia Commons, CC BY-SA 4.0 · CC BY · PD)라 저장소에 두며, 지도·사진 캡션에 출처를 표기합니다.
- PIN은 평문 없이 salt+SHA-256 해시만 앱 코드에 두고, 통과 전에는 Firestore를 전혀 호출하지 않습니다.
- `<meta name="app-version">` + `?v=<version>` 캐시 우회 자동 최신화(로드·포그라운드 복귀·30초 쿨다운).

## Firestore 구조 (`fitness-log-bf1c3`)

| 문서 | 내용 |
|---|---|
| `bible_recipe_meta/catalog` | 7개 통트랙 · 52개 레시피 목록 (`no, id, title, scripture, startPage, pages, uploaded, hook`) |
| `bible_recipe_meta/progress` | `completed: { r01: {done:true, count:1, lastDoneAt} }`(N회차), `bookmarks: { r01: {mode, page, total, audioSec, updatedAt} }`(자동 책갈피·이어읽기/이어듣기), `memos: { r01: "…" }`, `highlights: { r01: [{id, mode, cardIdx, pIdx, start, end, quote, note, color, createdAt}] }`, `updatedAt` |
| `bible_recipe_meta/progress_wife` | 아내 프로필(`?user=wife`) 전용 진도·메모·형광펜. 구조는 `progress`와 동일(도협 기록과 완전 분리) |
| `bible_recipe_audio/r01_summary_meta`, `r01_summary_0..4` | 01 요약 낭독 MP3(2.13MB) base64 650KB 청크 5개 + meta(`count, mime, totalBytes, sha256`). 🔈 재생 시에만 병렬 GET → Blob URL |
| `bible_recipe_audio/r01_full_meta`, `r01_full_0..19` | 01 전체 낭독 MP3(9.72MB) base64 650KB 청크 20개 + meta |
| `bible_recipe_items/r01` | 레시피 1(원역사 · 창 1~11 · p32~39): `summary`, `overview`, `sections[1..7]`, `cross.stages[To/The/From]`, `images[]`(WebP data URL + 캡션·설명) |
| `bible_recipe_meta/appendix` | 부록 — `orientation`(성경통독 오리엔테이션 p14~31: 4개 장 `chapters[].blocks[]` — p·h·quote·list·kv·books(66권) ) + `maps[]`(성경 지도 9장 목록: `id, no, page, title, era, region, scripture, track, lead`). 서랍을 처음 열 때만 읽는다(PIN/Face ID 해제 후). |
| `bible_recipe_maps/map01..map09` | 부록 성경 지도 9장(p614~622) 상세: `title, lead, meta[], blocks[]`(p·h·list·figure·route), `images[]`(WebP data URL, 가로 1400px · 85~230KB — map06은 두 장). |

- 1문서 1MB 제한 → 현재 r01은 본문 포함 약 364KB. 이미지는 WebP·가로 최대 960px·품질 80·장당 ~40~80KB.
- 이미지 위치: `sections[i].images[].afterParagraph`, `overview.imageId`, `cross.imageId`.

## 앱 구성

- **📖 오늘**: 전체 통독 진도 바(N / 52 완료 · %), 최신 업로드 레시피 카드(제목·성경 범위·한 줄·Before→After 2열 카드·바로 읽기), 다음 레시피, Face ID 잠금 토글, 잠그기.
- **부록 바(홈·목차 공통 상단)**: 1px 테두리 버튼 `오리엔테이션` · `성경 지도` → 전체 화면 서랍 뷰어. 오리엔테이션은 차례·4개 장(성경통독이란? / 10분에 성경 전체 이야기 / 66권 권별 시작과 끝 / 7개 통트랙 개요), 성경 지도는 9장 목록 → 상세(메타·설명·지도 이미지·바울 전도여행 경로). 지도는 탭하면 기존 확대 모달(핀치·드래그·휠)로 열린다. 다크모드 `.img-scan` 반전은 밝은 흰 종이 흑백 선화에만 적용되고, 채도 있는 컬러 지도·삽화는 반전하지 않는다. 잠그면 서랍이 닫히고 부록 캐시를 비운다.
- **🗂️ 목차**: 7개 통트랙 52개 레시피. 업로드된 것만 열리고 나머지는 `업로드 예정`. 우측 배지에 N회차·읽는 중 페이지(`1독 · 읽는 중 4/9`, `✓ 1독 완료`, `읽는 중 4/9`, `읽기`).
- **뷰어**: `⚡ 핵심 요약`(5장) ↔ `📖 전체 본문`(9장: ① 시작과 끝 도식 + ② 해설 1~7 + ③ 십자가 레시피) · 한 장씩(스와이프/키보드) 또는 `전체 펼치기` · 도트 진행바 `2 / 9` · 모드 변경·페이지 이동·오디오 재생마다 자동 책갈피 저장(다음에 저장된 mode·page부터 바로 열림, [🔊]는 저장된 지점부터 이어 재생) · 도식 탭 → 확대(핀치·더블탭·휠) · 🔊 성우 오디오(1.0/1.25/1.5x, 오디오 없는 레시피는 버튼 비활성) · ✓ 읽기 완료(N회차 카운트, 누르면 다음 회차 준비) · 📝 메모 · **🖍️ 본문 드래그 → 형광펜·메모 저장(4색) → 형광펜 탭 → 메모 팝업(수정/삭제)**.
- 상단 글자 크기 `작게/보통/크게`, 다크(기본)/라이트 토글.

## 매일 레시피 추가 CLI

```bash
python3 scripts/recipe_quick.py list               # 52개 목록·진행 상태
python3 scripts/recipe_quick.py new 2 --out r02.json  # 템플릿 생성
python3 scripts/recipe_quick.py upload r02.json    # 항목 저장 + 목차 uploaded 갱신 (이미지 file→data URL 자동)
python3 scripts/recipe_quick.py show r02
python3 scripts/recipe_quick.py progress
```

자세한 작업 규칙은 [AI_GUIDE.md](AI_GUIDE.md) 참고.
