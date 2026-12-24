# AI_GUIDE — 통독레시피 유지보수·레시피 추가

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
  "memos": { "r01": "메모 텍스트" }, "updatedAt": "ISO" }
```
앱은 `:commit` + updateMask(`completed`/`memos`/`updatedAt`)로 최상위 맵을 통째로 쓴다.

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
6. Playwright 390×844로 PIN→진입→요약/전체 전환→이미지 로드→완료 체크→목차 52개→다크/라이트 넘침 0→콘솔 0 확인.

## 4. 앱 내부 구조 빠른 지도
- 잠금: `hashPin`(salt `bible-recipe-v1`) ↔ `PIN_HASH`, 5회 실패 30초 잠금, Face ID(WebAuthn, `localStorage bible_recipe_webauthn_v1`).
- 데이터: `loadData()` → catalog+progress → `ensureItem(id)` → `state.items[id]`.
- 오늘/목차: `renderToday()`, `renderToc()`.
- 뷰어: `stepDefs()` (summary 5장 / full 9장) → `renderCard()` 종류 cover·story·points·diagrams·crossSummary·overview·section·cross. 스와이프는 `#v-scroll` touch 이벤트, 키보드 ←/→.
- 읽어주기: `collectTtsText()`가 `[data-tts]` 요소를 모아 `chunkText()` → SpeechSynthesis(ko-KR).
- 확대: `openImgModal()` (핀치·드래그·더블탭·휠).
- 진행 저장: `toggleDone()`, `saveMemo()` → `fsCommit(DOC_PROGRESS, …)`.
- 자동 최신화: `checkForUpdate()` (30s 쿨다운, sessionStorage 가드, `?v=<serverVer>` replace).
