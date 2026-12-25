# AI_GUIDE — 통성경(통독레시피) 유지보수·레시피 추가

> 앞으로 이 앱을 고치거나 다음 레시피(r02~r52)를 추가하는 AI/개발자를 위한 안내.

## 0. 절대 규칙
1. **책 본문·크롭 이미지·낭독 오디오(MP3)는 이 저장소에 절대 커밋하지 않는다.** 공개 저장소에는 앱 껍데기 코드(index.html·아이콘·manifest·scripts)만 둔다. 콘텐츠는 Firestore `fitness-log-bf1c3`에만. (2026-12-25 공개 `audio/` 제거·히스토리 정리 — 오디오도 `bible_recipe_audio` 컬렉션에서만 읽는다.) 부록 오리엔테이션(p14~31)과 성경 지도 9장(p614~622)도 마찬가지로 `bible_recipe_meta/appendix`·`bible_recipe_maps/mapNN` 문서뿐이다.
2. 잠금 구조 유지: 인증 통과 전에는 Firestore 요청 0건. PIN 해시(salt+sha256)만 코드에, `0523` 평문 금지.
3. 배포 후 `index.html`의 `<meta name="app-version" content="YYYYMMDD-HHMM">`을 반드시 올린다. 자동 최신화가 이 값을 비교해 `?v=<ver>`로 리로드한다.
4. `gh-pages` 브랜치가 실제 Pages 소스다. `main`과 `gh-pages`를 함께 푸시한다.

## 1. 파일
- `index.html` — 단일 파일 앱(CSS·JS 인라인). Firestore REST만 사용.
- `manifest.json`, `icon-*.png`, `apple-touch-icon.png`, `favicon-32.png`
- `assets/geo/` — 01강 `지도` 팝업용 공개 출처 지도·현장 사진 WebP(책 본문 크롭이 아니므로 저장소에 둔다 — `.gitignore`의 `*.webp` 예외). `r01-map.webp`(900×1818, Sémhur `Near East topographic map-blank.svg` 크롭·저채도 보정), `r01-eden.webp`(이라크 남부 메소포타미아 습지, Taisir Mahdi), `r01-ararat.webp`(튀르키예 아그리산, Mdegirmenci38), `r01-babel.webp`(바빌론 유적, Osama Shukir Muhammed Amin) — 모두 Wikimedia Commons CC BY-SA 4.0, 캡션에 출처 표기. 02강 `족장사` 지도 팝업용으로 `r02-map.webp`(1200×598, 우르~하란~가나안~나일 삼각주 개요 크롭), `r02-canaan.webp`(1200×1254, 가나안 확대 크롭 — 지중해 연안·요단강·사해), 현장 사진 9장 `r02-{ur,haran,shechem,moriah,hebron,beersheba,bethel,yabbok,egypt}.webp`(각 800×533) 추가 — 같은 Sémhur 지도·Wikimedia Commons CC/CC BY-SA/PD 사진, 캡션에 출처 표기.
- `scripts/recipe_quick.py` — 목록/템플릿/업로드/조회 CLI
- (개발 검증 스크립트는 저장소 밖 워크스페이스에 둔다)

## 2. Firestore 스키마 (fitness-log-bf1c3)
### `bible_recipe_meta/catalog`
```json
{ "totalRecipes": 52,
  "tracks": [ { "id": 1, "name": "모세5경", "range": "1~11",
      "recipes": [ { "no": 1, "id": "r01", "title": "원역사", "scripture": "창1~11장",
                     "startPage": 32, "pages": "32~39", "uploaded": true, "hook": "한 줄" } ] } ] }
```
- `uploaded: true` 인 레시피만 목차에서 열리고 오늘 탭의 "최신 업로드" 후보가 된다(번호가 가장 큰 것).

### `bible_recipe_meta/progress`
```json
{ "completed": { "r01": { "done": true, "count": 1, "lastDoneAt": "ISO" } },
  "bookmarks": { "r01": { "mode": "full"|"summary", "page": 3, "total": 9, "audioSec": 120, "updatedAt": "ISO" } },
  "memos": { "r01": "메모 텍스트" },
  "highlights": { "r01": [ { "id": "h…", "mode": "summary"|"full", "cardIdx": 1, "pIdx": 0,
      "start": 0, "end": 12, "quote": "선택한 구절", "note": "메모 텍스트(빈 문자열 가능)",
      "color": "yellow"|"green"|"blue"|"pink", "createdAt": "ISO", "updatedAt": "ISO(선택)" } ] },
  "updatedAt": "ISO" }
```
- **프로필 분리**: 도협(기본, `?user=` 없음)은 `bible_recipe_meta/progress`, 아내는 `bible_recipe_meta/progress_wife`를 쓴다. **URL 로만 결정된다** — `?user=wife` 일 때만 아내, 그 외는 도협(localStorage 저장 없음). 앱 안에 프로필 전환 UI(잠금 화면 토글·홈 배지)는 없다. PIN 도 프로필별로 분리: 도협 `PIN_HASH`(0523) 만, 아내 `PIN_HASH_WIFE`(0926) 만 통과한다 — 반대 PIN 은 실패. PIN 실패 카운트도 프로필별(`bible_recipe_pin_fail_v1` / `_wife`). Face ID 저장 키는 프로필별(`bible_recipe_webauthn_v1` / `bible_recipe_webauthn_v1_wife`), WebAuthn `user.name` 도 `dohyeob`/`wife` 로 분리. 모두 salt+sha256 해시만 코드에 둔다.
- **N회차**: `completed[id].count`(1독·2독…). 기존 `{ done: true }` 는 `count: 1` 로 자동 호환. 완료 버튼을 누르면 `count = (기존 count || 0) + 1`, `done: true`, `lastDoneAt`, 그리고 `bookmarks[id].page = 0` 으로 초기화(다음 회차 준비). `highlights`·`memos` 는 그대로 유지된다.
- **자동 책갈피**: 뷰어의 모드 변경·페이지 이동·오디오 재생(5초 간격 / 일시정지 / 뷰어 닫기)마다 `bookmarks[id] = { mode, page, total, audioSec, updatedAt }` 을 800ms 디바운스로 저장. 레시피를 다시 열면 저장된 `mode`·`page` 에서 바로 열리고, [🔊] 는 저장된 `audioSec` 지점부터 이어 재생(0 이거나 끝까지 들었으면 그 페이지 챕터 시작 시각부터).
- 목차 배지(`tocBadge`): count>0 && page>0 → `1독 · 읽는 중 4/9` / count>0 && page===0 → `✓ 1독 완료` / count===0 && page>0 → `읽는 중 4/9` / 그 외 → `읽기`.
앱은 `:commit` + updateMask(`completed`/`bookmarks`/`memos`/`highlights`/`updatedAt`)로 최상위 맵을 통째로 쓴다.
- `highlights[recipeId][]`의 `mode`+`cardIdx`(그 모드의 스텝 인덱스)+`pIdx`(카드 안 형광펜 가능 문단 순번)가 앵커, `start`/`end`는 그 문단 `textContent` 안의 문자 오프셋, `quote`가 원문과 다르면 `indexOf(quote)`로 재탐색하고 없으면 조용히 건너뛴다.
- 형광펜 가능 문단 = `HL_SELECTOR`(`.para`, `.ckv-txt`, `.cover-oneliner [data-tts]`, `.keyline [data-tts]`, `.story-k`, `.story-text`, `.pt-txt`, `.point-text`, `.csum-head`, `.csum-text`, `.flow-v`, `.stage-sum`, `.cross-title`, `.cross-note`, `.cross-item h4`). 새 카드 종류를 추가하면 렌더 시 `[data-hl-p]` 앵커가 자동 부여된다.

### `bible_recipe_items/rNN`
```
{ schemaVersion, id, no, track, trackName, kicker, title, subtitle, scripture, pages, era,
  oneLiner, keyVerse:{text,ref}, themeWords[], days[{d,text}],
  beforeAfter:{from:{tag,title,text}, to:{tag,title,text}},
  overview:{label,title,lead,imageId,imageCaption,flow[{k,v}],tongPointTitle,tongPoint[]},
  summary:{label, storyline[{k,text}], points[{no,icon,title,text}]},
  sections:[ { id, no, title, scripture, badge, keyLine, paragraphs[],
               images[{id, afterParagraph, caption}],
               tables[{id, afterParagraph, title, kicker?, quote?{text,ref}, cols[], rows[][], widths[], mergeCol?, footnote?}],
               flows[{id, afterParagraph, kicker?, title?, caption?, steps[{label, sub?, text?, ref?}]}],
               notes[{title,kind:'list',items[]}],
               glossary[{term,sub?,text} or {term,kind:'list',items[]}],
               margin[] } ],
  quiz:[ { q, options:[4개], answer:0..3, explain } ],   // 읽기 확인 퀴즈 7~8문제 (강의 핵심 흐름만)
  cross:{ label, badge, title, imageId, note,
          stages:[ {key:'to'|'the'|'from', label, title, summary, items:[{heading, paragraphs[]}]} ],
          crossSummary:[ {label, head, text} ] },
  images:[ {id, w, h, caption, alt, note, data:"data:image/webp;base64,…", bytes} ] }
```
- `images[].data`는 **WebP data URL** (가로 최대 960px, 품질 80, 장당 ~40~80KB). 로고 등 작은 그림 예외.
- 문서 전체 1MB 미만 확인(`recipe_quick.py upload`가 검사).
- **`quiz` (읽기 확인 퀴즈)**: 레시피마다 `{ q, options[4], answer(0~3), explain }` 7~8문제를 `bible_recipe_items/rNN` 문서에만 둔다(공개 `index.html`에 문제를 하드코딩하지 않는다 — 저작권·껍데기 원칙). 지엽적/억지 문제 금지, 그 강의의 핵심 흐름·인물·사건·언약·교훈 위주로 본문 팩트에서만 낸다. 앱은 마지막 페이지에서 `✓`를 누르면 그 `quiz`에서 **랜덤 5문제**(문제·선지 순서 섞음, 5문제 전부 답해야 채점)를 내고 **5/5(100%)를 맞혀야만** `completed[id].count + 1`·`bookmarks[id].page = 0` 으로 N독 완료한다. 하나라도 틀리면 틀린 문제 표시·정답·`explain` 힌트를 보여 주고 `본문 다시 읽으러 가기`로 모달만 닫는다(다시 마지막 페이지에서 `✓` → 새 랜덤 5문제). `quiz`가 없는 레시피는 완료 확인 모달만 뜬다.
- **`sections[].flows` (네이티브 세로 스텝 카드)**: 책 속 스캔 흐름 도식(예: r05 `img_sinai_camp` 애굽 → 출애굽 → 시내산)은 이미지로 넣지 않고 `flows`로 데이터화한다. `nativeFlowHtml(fl)`가 1px 테두리 세로 스텝 카드(`.n-flow-wrap`·`.n-flow-step`·`.n-flow-node` 01·02·03 → 1px 세로선·아래 화살촉 → `.n-flow-card`)로 그리며, 문단 `afterParagraph` 뒤에 삽입된다(범위 밖이면 맨 끝). `steps[].label`은 큰 제목, `sub`는 기간·장소, `text`는 설명, `ref`는 작은 각주. 화이트/스페이스 그레이 토큰(`--card`·`--line`·`--line-strong`·`--ground`)만 써서 라이트·다크 모두 1px 미니멀 톤을 유지한다.
- **`sections[].trees` (네이티브 계층 구조 카드)**: 책 속 스캔 구조 도식(예: r03 `img_joseph` 요셉 이야기 — 창세기 → 족장(원역사 창 1~11장 · 요셉 이야기 연결 다리 창세기의 약 30%) → 출애굽(민족))은 이미지로 넣지 않고 `trees`로 데이터화한다. `nativeTreeHtml(tn)`가 1px 레일 트리(`.n-tree-wrap`·`.nt-root`·`.nt-children`·`.nt-item`)로 그리며 문단 `afterParagraph` 뒤에 삽입된다(범위 밖이면 맨 끝). 스키마: `{ id, afterParagraph, kicker?, title?, lead?, root:{ label, text?, children?:[{ label, text?, children?:[…] }] }, caption? }`. `root.children`은 재귀적으로 중첩(깊이 제한 없음).
- **스캔 타임라인(`img_timeline`)**: 네이티브 타임라인 전환 이후 `images[]`에서 제거했다(2026-12-25). `renderDiagramsCard`는 `img_timeline` 이미지 존재 여부와 무관하게 `nativeTimelineHtml(it)`를 그린다.
### `bible_recipe_audio/{key}_meta`, `{key}_0..{count-1}`
```
{key}_meta      : { key, count, mime: "audio/mpeg", totalBytes, chunkChars: 650000, b64Chars, sha256, source, updatedAt }
{key}_{i}       : { key, idx, data: "<base64 문자열 650,000자 이하 청크>", chars }
```
- 낭독 MP3는 base64 인코딩 후 650,000자(4의 배수 → 각 청크가 독립적으로 유효한 base64) 단위로 쪼개 저장한다. `index.html` `AUDIO_TRACKS[id].summaryKey/fullKey`가 `key`를 가리키고, 🔈를 누르면(PIN/Face ID 잠금 해제 후에만 도달) `{key}_meta` → `{key}_0..N` 병렬 GET → base64 → `Uint8Array` → `Blob('audio/mpeg')` → `URL.createObjectURL`로 `<audio>`에 연결한다(세션 내 Blob URL 캐시, 로딩 중 오디오 바에 `불러오는 중...`). **기계음(speechSynthesis) 폴백은 없다** — `AUDIO_TRACKS[id]` 가 없는 레시피·모드에서는 `[🔊]` 버튼이 `disabled` + `opacity: .35` 이고 누르면 `"성우 오디오 준비 중입니다"` 토스트만 뜬다.

### `bible_recipe_meta/appendix` — 부록(오리엔테이션 · 성경 지도 목록)
```
{ schemaVersion, source, updatedAt,
  orientation: { id, title, lede, chapters: [ { id:'ch1'.., no:'01'.., kicker:'p14~17', title, blocks:[…] } ] },
  maps: [ { id:'map01'..'map09', no, page, title, era, region, scripture, track, lead } ] }
```
- `blocks[]` 종류(부록 서랍 공용 렌더러 `blockHtml`): `p{text}` · `h{text}` · `quote{text,ref}` · `list{ordered?,items[]}` · `kv{rows[{k,v}]}` · `books{items[{book,s,m,e}]}`(66권 시작·중간·끝) · `figure{id}` · `route{items[{place,ref,note}]}`(전도여행 경로).
- 서랍을 처음 열 때(`openDrawer`)만 `ensureAppendix()`가 이 문서를 읽는다 — 인증 전 Firestore 요청 0건 유지. 잠그기(`lockNow`)·프로필 전환 때 `closeDrawer()` + `clearAppendixCache()`로 내용과 캐시를 비운다.

### `bible_recipe_maps/map01..map09` — 부록 성경 지도 9장 (p614~622)
```
{ id, no, page, title, lead, meta:[{k,v}], blocks:[…],
  images:[ { id:'map01_img', w, h, caption, alt, note, data:'data:image/webp;base64,…', bytes, sha256 } ] }
```
- 각 페이지의 지도만 크롭해 WebP(가로 1400px, 품질 82, 장당 85~230KB)로 담는다. map06(p619)은 지도가 두 개라 `map06_img1`(요나의 사역)·`map06_img2`(성경 속 일곱 번의 무대) 두 장이고, map07~09(p620~622)는 본문에서 옮긴 여정이 `route` 블록으로 들어간다.
- 지도 figure도 레시피와 같은 `.figure-frame` + `data-zoom` 구조라 `markScanImgs('#d-content')`가 `.img-scan` 여부를 자동 판별하고, 탭하면 `openImgModal(id, doc)`로 기존 확대 모달(핀치·드래그·더블탭·휠)이 열린다. 판별 규칙: 24×24 다운샘플에서 **채도(max−min > 28)가 있는 컬러 픽셀 비율 > 12% 이거나 옅은 색기(chroma>12) 비율 > 30% 이면 컬러 지도·삽화 → `.img-scan` 금지**. 밝은 픽셀(lum>205) 비율 > 35% 이면서 위 조건에 걸리지 않는 흰 종이 흑백 선화만 반전한다. (부록 지도 9장·r02 지도는 2026-12-25 AI 리마스터본으로, 흰 테두리·스캔 얼룩을 제거하고 지명·해안선·경로는 그대로 보존.)
- 1문서 1MB 제한 → 지도는 문서 하나에 한 장(또는 map06만 두 장, 약 240KB)씩 나눠 둔다.

## 3. 새 레시피 추가 절차
1. 원본 PDF(`downloads/성경통독레시피_원본/성경통독레시피_1_통트랙1-4_p1-335.pdf`, p1~335 유효본)에서 해당 페이지를 PyMuPDF로 렌더 → `read_file`로 **직접 눈으로 판독**(PDF OCR 레이어는 깨져 있어 사용 불가).
2. 요약(2분 컷 5줄 + 핵심 포인트 3~5 + 십자가 요약)과 전체 본문(모든 소제목·본문·사이드바 용어·여백 필기)을 위 스키마로 작성.
3. 도식·삽화는 크롭 → PIL로 WebP(q80, ≤960px).
4. `python3 scripts/recipe_quick.py new <no> --out rNN.json` → 채우기 → `upload rNN.json`.
5. 앱 `index.html`의 `app-version`을 올려 커밋, `main`·`gh-pages` 푸시.
   - 낭독 오디오를 붙이는 레시피는 MP3를 (저장소에 커밋하지 말고) Firestore `bible_recipe_audio`에 `rNN_summary`/`rNN_full` 키로 base64 청크 업로드한 뒤, `index.html`의 `AUDIO_TRACKS[레시피id]`에 `{ summaryKey: 'rNN_summary', fullKey: 'rNN_full', chapters: { summary: [...], full: [...] } }` 형식으로 올린다. `chapters`는 `stepDefs()` 카드 순서대로 **그 카드 낭독이 시작하는 초(초 단위 숫자 배열, 첫 값은 0)**이며, 요약은 5장(한눈 핵심·2분 줄거리·핵심 포인트·도식 한눈에·십자가), 전체는 9장(overview·해설 1~7·십자가) 순이다. 낭독이 없는 카드(예: 요약의 도식)는 다음 낭독 카드의 시작 초를 쓴다. 앞으로 추가되는 레시피도 이 `chapters` 타임스탬프 매핑 규격을 따른다.
6. Playwright 390×844로 PIN→진입→요약/전체 전환→이미지 로드→마지막 페이지 전 완료 차단(1/9 토스트)→마지막 페이지 퀴즈 모달(랜덤 5문제 오답 시 다시 읽기 / 5/5 통과 시 N독 완료)→`−1독 되돌리기`→`flows` 세로 스텝 카드→목차 52개→다크/라이트 넘침 0→콘솔 0 확인.

## 4. 앱 내부 구조 빠른 지도
- 잠금: `hashPin`(salt `bible-recipe-v1`) ↔ `PIN_HASH`(도협) / `PIN_HASH_WIFE`(아내) — `pinHashFor()`, 5회 실패 30초 잠금(프로필별), Face ID(WebAuthn, `localStorage bible_recipe_webauthn_v1` / `_wife`).
- 프로필: `state.user`(`dohyeob`|`wife`) ← `readUserPref()`(쿼리 `?user=wife` 만; 저장·전환 없음) · `progressDocPath()` · `updateProfileUI()`. `#profile-chip`·`#lock-user`·`switchProfile()` 는 삭제됨.
- 데이터: `loadData()` → catalog+progress → `ensureItem(id)` → `state.items[id]`.
- 오늘/목차: `renderToday()`, `renderToc()`.
- 뷰어: `stepDefs()` (summary 5장 / full 9장) → `renderCard()` 종류 cover·story·points·diagrams·crossSummary·overview·section·cross. 스와이프는 `#v-scroll` touch 이벤트, 키보드 ←/→(선택 중·모달 열림 시 제외).
- 카드 넘김 UI: 하단 플로팅 캡슐 한 줄(`.v-bottom` — 읽어주기·메모 | ‹ n / N › | 완료 체크)만 쓴다. 구 `.peek-next`·`.step-nav`·`.sn-hint`는 삭제됨. `updateStepNav()`가 `#sn-count`와 이전/다음 버튼 상태를 갱신하고, 전체 펼치기에서는 화살표를 숨기고 `전체 N장`을 표시한다. 전체 펼치기 전환은 상단 `Aa` 시트의 보기 방식 버튼(`#fs-view-paged` / `#fs-view-expanded`)에서 한다.
- 도식 타임라인: `renderOverviewCard()`·`renderDiagramsCard()`는 스캔 이미지 `img_timeline` 대신 `nativeTimelineHtml()`의 네이티브 HTML 타임라인을 그린다. 레시피별 연대 데이터는 `TIMELINE_PRESETS`(현재 r01~r05)에 있고, 없으면 `days`로 폴백한다. `eras[].dir`는 `left`|`right`|`both`(한 시대가 양방향 화살표로 폭을 다 채울 때). `overview.flow`의 지금 공간·주요 인물은 1px 메타 테이블, 통포인트는 인용구 블록으로 표시한다.
- 네이티브 표: 책 속 저화질 스캔 표·비교표는 이미지로 넣지 않고 `sections[].tables`로 데이터화해 `nativeTableHtml(tb)`가 1px 테두리 HTML 표(`.n-tbl`)로 그린다(문단 `afterParagraph` 뒤에 삽입). `quote{text,ref}`는 표 위 말씀, `kicker`는 제목 옆 배지, `widths[]`는 열 폭 %, `mergeCol:0`은 첫 열의 연속 같은 값을 rowspan으로 병합(예: r05 설계와 시공). `footnote`는 표 아래 작은 주석 한 줄(예: r02 야곱의 가족 — 므낫세·에브라임 각주). 낭독 스크립트에는 `docent_for(tb.id)`로 표 설명(도슨트 톤)을 넣는다.
- 형광펜·메모: `selectionchange`/`mouseup`/`touchend` → `evalHlSelection()` → `#hl-bar`(🖍️ 하이라이트 · 메모) → `#hl-modal`(구절·4색·메모) → `commitHighlights()` → `applyHighlights()`가 `mark.hl`로 감싼다(메모 있으면 CSS `::after`로 📝, `textContent` 불변). `mark.hl` 탭 → 같은 모달에서 수정/삭제(삭제는 2탭 확인).
- 읽어주기: 성우 오디오(MP3)만. `AUDIO_TRACKS[id]` 없는 레시피는 `updateTtsBtnState()`가 `[🔊]` 를 disabled(opacity .35)로 두고 클릭 시 토스트. speechSynthesis(기계음) 코드는 없음.
- 확대: `openImgModal()` (핀치·드래그·더블탭·휠).
- 진행 저장: `✓`(`#done-btn`) → `toggleDone()` 이 **마지막 페이지**(`state.step >= stepDefs().length - 1`, 전체 펼치기 예외)인지 먼저 확인하고 아니면 `"마지막 페이지까지 읽고 완료할 수 있어요"` 토스트로 막는다 → 마지막 페이지면 `openDoneModal()`(`#done-modal`). `state.quiz = { open, mode:'quiz'|'confirm', items[], answered{}, graded, passed, busy, lastSig }`. 퀴즈는 `buildQuizSet()`(랜덤 5문제·선지 셔플) → `chooseQuizOption()` → `gradeQuiz()` → 5/5일 때만 `completeRecipe()`(N회차 count++, bookmarks 페이지 0 초기화, `lastDoneAt`). 오답이면 `.is-wrong`·`.is-correct`·`.dm-explain` 표시 후 `본문 다시 읽으러 가기`(`#dm-reread`)로 닫힘. `count >= 1`이면 모달 하단 `−1독 되돌리기`(`#dm-downgrade`) → `downgradeDone()`이 1회 차감, 0이 되면 `completed[id]` 삭제(bookmarks·highlights·memos는 건드리지 않는다). `saveMemo()`, `commitHighlights()`, 자동 책갈피 `currentBookmarkSnapshot()`·`scheduleBookmarkSave()`(800ms)·`flushBookmark()` → `fsCommit(progressDocPath(), …)`.
- **오디오 문단 싱크(`audioSegs`)**: `bible_recipe_items/rNN.audioSegs = { summary: [[초,...per card]×5], full: [[...]×9] }` — 카드(stepDefs 순서)별로 그 카드의 읽기 블록(`data-seg` 순서: cover `.cover-title,.cover-oneliner,.ba-card.from,.ba-card.to,.cover-keyverse` / story `.story-item` / points `.point-card` / crossSummary `.sec-title,.csum-body` / overview `.meta-row,.ov-quote,.ba-card.from,.ba-card.to,.tq-label,.para` / section `.sec-title,.keyline,p.para` / cross `.cross-title,.stage-head,.stage-sum,.cross-item h4,.cross-item p.para`)의 낭독 시작 초. 없으면 `AUDIO_TRACKS[id].segs` 정적 폴백. 값은 RMS VAD+문장 DP 정렬의 문장 시작 시각(0.1초). 앱은 재생/시크 중 `currentTime`에 해당하는 블록에 `.seg-reading-active`(라이트 `rgba(255,224,102,.36)` / 다크 `rgba(245,196,81,.18)` inset)를 붙이고, 블록 탭 시 그 초로 시크·재생한다.
- **마지막 오디오 위치**: `bookmarks[id] = { mode, page, total, audioSec, audioDur, updatedAt }` (2초마다 + pause/seeked/pagehide/visibilitychange 즉시) + `localStorage bible_recipe_audio_pos_v1`(`_wife`) `{ recipeId, mode, page, audioSec, duration, updatedAt }`. 레시피를 다시 열면 저장 페이지·문단 하이라이트·플레이어 시간이 바로 세팅되고, ▶ 를 누르면 청크 로드 후 저장 초부터 이어 재생한다. `setMode` 시에는 기존처럼 page 0·audioSec 0 으로 초기화.

- 부록 서랍: 홈·목차 상단 `.ref-bar`(`#ref-orient` / `#ref-maps`) → `openDrawer(tab)` → `#drawer`(전체 화면, z 70). 상태 `state.appendix`·`state.maps{}`·`state.drawer{open,tab,mapId,err,mapErr}`. `renderDrawer()` → 오리엔테이션 `orientationHtml()` 또는 지도 목록 `mapsListHtml()` → 지도 상세 `renderMapDetail(id)`(`ensureMap`로 `bible_recipe_maps/mapNN` 지연 로드). `d-back`은 상세→목록→닫기, 탭 `.d-tab[data-dtab]` 전환, Esc도 같은 우선순위. `openImgModal(imgId, doc)`의 둘째 인자로 지도 문서를 넘긴다(없으면 `state.current`).
- 자동 최신화: `checkForUpdate()` (30s 쿨다운, sessionStorage 가드, `?v=<serverVer>` replace).
- **지도 팝업(`#map-modal`)**: 뷰어 하단 바 `[🔊] [✏️] [지도]` 의 `#v-map-btn`(1.2px 선 지도 아이콘) → `openMapModal()`. `EVENT_MAPS`에 `r01`(01 · 원역사 사건 지도, 베이스 `assets/geo/r01-map.webp`, `viewBox="0 0 1010 2040"`, 핀 ①에덴 ②아라랏산 ③시날 평지)과 `r02`(02 · 족장사 사건 지도, `compact` 작은 핀, 패널 2개: 개요 `r02-map.webp` `1200×598`에 ①우르 ②하란 ⑨애굽 + 가나안 확대 박스, 확대 `r02-canaan.webp` `1200×1254`에 ③세겜 ④모리아산 ⑤헤브론 ⑥그랄·브엘세바 ⑦벧엘 ⑧얍복, 오렌지 점선=아브라함·이삭의 길 / 회색 점선(`mm-route-gray`)=야곱의 귀향)을 둔다 — 패널 동적 렌더(`#mm-panels`, `.mm-pins[data-panel]`), 핀/하단 스텝 칩(`.mm-chip`, 가로 스크롤) 탭 → `mmSelect(i)`가 카드(사건 요약·현재 지명·현장 사진 `r02-*.webp`, 사진 탭 시 `openImgModalSrc`)를 갱신하고 핀으로 스크롤. `r01`은 사건 지도만, `r02`는 사건 지도 첫 페이지 + `mm-more` 버튼/`mmPageGo(±1)`(좌우 버튼·스와이프·←/→ 키)로 강의 지도(`img_map`·`img_jacob_map`) + 부록 `bible_recipe_maps/map01~09`(`ensureMap` 지연 로드)를 페이지로 넘긴다(`mmUpdatePager`는 events 첫 페이지를 보정). 다른 레시피(r03~r05)는 기존처럼 강의 지도 + 부록 지도 페이지. `Esc`·`mm-close`·`mm-back` → `closeMapModal()`(뷰어 닫기·잠그기에서도 함께 닫힘).
