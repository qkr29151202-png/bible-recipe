# AI_GUIDE — 통성경(통독레시피) 유지보수·레시피 추가

> 앞으로 이 앱을 고치거나 다음 레시피(r02~r52)를 추가하는 AI/개발자를 위한 안내.

## 0. 절대 규칙
1. **책 본문·크롭 이미지는 이 저장소에 절대 커밋하지 않는다.** 공개 저장소에는 앱 껍데기 코드(index.html·아이콘·manifest·scripts)만 둔다. 콘텐츠는 Firestore `fitness-log-bf1c3`에만.
2. 잠금 구조 유지: 인증 통과 전에는 Firestore 요청 0건. PIN 해시(salt+sha256)만 코드에, `0523` 평문 금지.
3. 배포 후 `index.html`의 `<meta name="app-version" content="YYYYMMDD-HHMM">`을 반드시 올린다. 자동 최신화가 이 값을 비교해 `?v=<ver>`로 리로드한다.
4. `gh-pages` 브랜치가 실제 Pages 소스다. `main`과 `gh-pages`를 함께 푸시한다.

## 1. 파일
- `index.html` — 단일 파일 앱(CSS·JS 인라인). Firestore REST만 사용.
- `manifest.json`, `icon-*.png`, `apple-touch-icon.png`, `favicon-32.png`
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
{ "completed": { "r01": { "done": true, "at": "ISO" } },
  "memos": { "r01": "메모 텍스트" },
  "highlights": { "r01": [ { "id": "h…", "mode": "summary"|"full", "cardIdx": 1, "pIdx": 0,
      "start": 0, "end": 12, "quote": "선택한 구절", "note": "메모 텍스트(빈 문자열 가능)",
      "color": "yellow"|"green"|"blue"|"pink", "createdAt": "ISO", "updatedAt": "ISO(선택)" } ] },
  "updatedAt": "ISO" }
```
앱은 `:commit` + updateMask(`completed`/`memos`/`highlights`/`updatedAt`)로 최상위 맵을 통째로 쓴다.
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
               notes[{title,kind:'list',items[]}],
               glossary[{term,sub?,text} or {term,kind:'list',items[]}],
               margin[] } ],
  cross:{ label, badge, title, imageId, note,
          stages:[ {key:'to'|'the'|'from', label, title, summary, items:[{heading, paragraphs[]}]} ],
          crossSummary:[ {label, head, text} ] },
  images:[ {id, w, h, caption, alt, note, data:"data:image/webp;base64,…", bytes} ] }
```
- `images[].data`는 **WebP data URL** (가로 최대 960px, 품질 80, 장당 ~40~80KB). 로고 등 작은 그림 예외.
- 문서 전체 1MB 미만 확인(`recipe_quick.py upload`가 검사).

## 3. 새 레시피 추가 절차
1. 원본 PDF(`downloads/성경통독레시피_원본/성경통독레시피_1_통트랙1-4_p1-335.pdf`, p1~335 유효본)에서 해당 페이지를 PyMuPDF로 렌더 → `read_file`로 **직접 눈으로 판독**(PDF OCR 레이어는 깨져 있어 사용 불가).
2. 요약(2분 컷 5줄 + 핵심 포인트 3~5 + 십자가 요약)과 전체 본문(모든 소제목·본문·사이드바 용어·여백 필기)을 위 스키마로 작성.
3. 도식·삽화는 크롭 → PIL로 WebP(q80, ≤960px).
4. `python3 scripts/recipe_quick.py new <no> --out rNN.json` → 채우기 → `upload rNN.json`.
5. 앱 `index.html`의 `app-version`을 올려 커밋, `main`·`gh-pages` 푸시.
   - 낭독 오디오를 붙이는 레시피는 `index.html`의 `AUDIO_TRACKS[레시피id]`에 `{ summary: 'audio/rNN-summary.mp3', full: 'audio/rNN-full.mp3', chapters: { summary: [...], full: [...] } }` 형식으로 올린다. `chapters`는 `stepDefs()` 카드 순서대로 **그 카드 낭독이 시작하는 초(초 단위 숫자 배열, 첫 값은 0)**이며, 요약은 5장(한눈 핵심·2분 줄거리·핵심 포인트·도식 한눈에·십자가), 전체는 9장(overview·해설 1~7·십자가) 순이다. 낭독이 없는 카드(예: 요약의 도식)는 다음 낭독 카드의 시작 초를 쓴다. 앞으로 추가되는 레시피도 이 `chapters` 타임스탬프 매핑 규격을 따른다.
6. Playwright 390×844로 PIN→진입→요약/전체 전환→이미지 로드→완료 체크→목차 52개→다크/라이트 넘침 0→콘솔 0 확인.

## 4. 앱 내부 구조 빠른 지도
- 잠금: `hashPin`(salt `bible-recipe-v1`) ↔ `PIN_HASH`, 5회 실패 30초 잠금, Face ID(WebAuthn, `localStorage bible_recipe_webauthn_v1`).
- 데이터: `loadData()` → catalog+progress → `ensureItem(id)` → `state.items[id]`.
- 오늘/목차: `renderToday()`, `renderToc()`.
- 뷰어: `stepDefs()` (summary 5장 / full 9장) → `renderCard()` 종류 cover·story·points·diagrams·crossSummary·overview·section·cross. 스와이프는 `#v-scroll` touch 이벤트, 키보드 ←/→(선택 중·모달 열림 시 제외).
- 카드 넘김 UI: 하단 플로팅 캡슐 한 줄(`.v-bottom` — 읽어주기·메모 | ‹ n / N › | 완료 체크)만 쓴다. 구 `.peek-next`·`.step-nav`·`.sn-hint`는 삭제됨. `updateStepNav()`가 `#sn-count`와 이전/다음 버튼 상태를 갱신하고, 전체 펼치기에서는 화살표를 숨기고 `전체 N장`을 표시한다. 전체 펼치기 전환은 상단 `Aa` 시트의 보기 방식 버튼(`#fs-view-paged` / `#fs-view-expanded`)에서 한다.
- 도식 타임라인: `renderOverviewCard()`·`renderDiagramsCard()`는 스캔 이미지 `img_timeline` 대신 `nativeTimelineHtml()`의 네이티브 HTML 타임라인을 그린다. 레시피별 연대 데이터는 `TIMELINE_PRESETS`(현재 r01)에 있고, 없으면 `days`로 폴백한다. `overview.flow`의 지금 공간·주요 인물은 1px 메타 테이블, 통포인트는 인용구 블록으로 표시한다.
- 형광펜·메모: `selectionchange`/`mouseup`/`touchend` → `evalHlSelection()` → `#hl-bar`(🖍️ 하이라이트 · 메모) → `#hl-modal`(구절·4색·메모) → `commitHighlights()` → `applyHighlights()`가 `mark.hl`로 감싼다(메모 있으면 CSS `::after`로 📝, `textContent` 불변). `mark.hl` 탭 → 같은 모달에서 수정/삭제(삭제는 2탭 확인).
- 읽어주기: `collectTtsText()`가 `[data-tts]` 요소를 모아 `chunkText()` → SpeechSynthesis(ko-KR).
- 확대: `openImgModal()` (핀치·드래그·더블탭·휠).
- 진행 저장: `toggleDone()`, `saveMemo()` → `fsCommit(DOC_PROGRESS, …)`.
- 자동 최신화: `checkForUpdate()` (30s 쿨다운, sessionStorage 가드, `?v=<serverVer>` replace).
