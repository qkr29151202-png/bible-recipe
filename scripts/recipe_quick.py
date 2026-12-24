#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""통독레시피 — 매일 새 레시피를 Firestore에 올리는 빠른 CLI.

    python3 scripts/recipe_quick.py list
    python3 scripts/recipe_quick.py new 2 --out r02.json      # 빈 템플릿 생성
    python3 scripts/recipe_quick.py upload r02.json            # 항목 저장 + 목차 업로드 표시
    python3 scripts/recipe_quick.py show r02
    python3 scripts/recipe_quick.py export r02 r02_export.json
    python3 scripts/recipe_quick.py progress

원칙
- 책 본문·크롭 이미지는 절대 이 저장소에 커밋하지 않는다. Firestore에만 둔다.
- upload 하는 JSON의 images[] 는 {id, caption, alt, note, data} 또는 {id, ..., file:'로컬.webp'}.
  file 이 있으면 data URL(data:image/webp;base64,...)로 바꿔 넣는다. WebP·가로 960px 이하·80KB 안팎 권장.
- r01 문서 형식(content_r01.py 로 만든 구조)을 그대로 따른다. 1문서 1MB 제한 → 이미지 포함 body < 1,000,000 bytes 확인.
"""
import argparse
import base64
import json
import os
import sys

import requests

PROJECT = "fitness-log-bf1c3"
API_KEY = "AIzaSyAVvDRCQcVwuEeR61Nwb_sHtRiHk9pBIqU"
BASE = f"https://firestore.googleapis.com/v1/projects/{PROJECT}/databases/(default)/documents"
DOC_CATALOG = "bible_recipe_meta/catalog"
DOC_PROGRESS = "bible_recipe_meta/progress"
ITEM_PREFIX = "bible_recipe_items/"


# ---------------------------------------------------------------- Firestore JSON
def to_fs(v):
    if v is None:
        return {"nullValue": None}
    if isinstance(v, bool):
        return {"booleanValue": v}
    if isinstance(v, int):
        return {"integerValue": str(v)}
    if isinstance(v, float):
        return {"doubleValue": v}
    if isinstance(v, str):
        return {"stringValue": v}
    if isinstance(v, list):
        return {"arrayValue": {"values": [to_fs(x) for x in v]}}
    if isinstance(v, dict):
        return {"mapValue": {"fields": {k: to_fs(x) for k, x in v.items()}}}
    raise TypeError(type(v))


def from_fs(v):
    if not isinstance(v, dict):
        return v
    if "stringValue" in v:
        return v["stringValue"]
    if "integerValue" in v:
        return int(v["integerValue"])
    if "doubleValue" in v:
        return float(v["doubleValue"])
    if "booleanValue" in v:
        return bool(v["booleanValue"])
    if "nullValue" in v:
        return None
    if "mapValue" in v:
        return {k: from_fs(x) for k, x in (v["mapValue"].get("fields") or {}).items()}
    if "arrayValue" in v:
        return [from_fs(x) for x in (v["arrayValue"].get("values") or [])]
    return None


def fs_get(path):
    r = requests.get(f"{BASE}/{path}?key={API_KEY}", timeout=30)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    doc = r.json()
    return {k: from_fs(v) for k, v in (doc.get("fields") or {}).items()}


def fs_put(path, obj):
    body = {"fields": {k: to_fs(v) for k, v in obj.items()}}
    r = requests.patch(f"{BASE}/{path}?key={API_KEY}", json=body, timeout=90)
    if not r.ok:
        raise SystemExit(f"PATCH {path} 실패 {r.status_code}: {r.text[:400]}")
    return r.json()


def flat_recipes(catalog):
    out = []
    for t in catalog.get("tracks", []):
        for rec in t.get("recipes", []):
            rec = dict(rec)
            rec["_track"] = t.get("id")
            rec["_trackName"] = t.get("name")
            out.append(rec)
    return out


# ---------------------------------------------------------------- 명령들
def cmd_list(_args):
    cat = fs_get(DOC_CATALOG)
    if not cat:
        raise SystemExit("catalog 문서가 없습니다.")
    prog = fs_get(DOC_PROGRESS) or {}
    done = prog.get("completed") or {}
    for t in cat.get("tracks", []):
        print(f"\n[통트랙 {t['id']}] {t['name']} ({t.get('range','')})")
        for r in t.get("recipes", []):
            mark = "✓완료" if (done.get(r["id"]) or {}).get("done") else ("  읽기" if r.get("uploaded") else "  예정")
            up = "업로드" if r.get("uploaded") else "      "
            print(f"  {r['no']:>2}. {r['title']:<34} {r.get('scripture',''):<26} p{r['pages']:<7} {up} {mark}")
    print(f"\n총 {len(flat_recipes(cat))}개 · 완료 {sum(1 for v in done.values() if (v or {}).get('done'))}개")


def cmd_new(args):
    cat = fs_get(DOC_CATALOG) or {"tracks": []}
    rec = next((r for r in flat_recipes(cat) if r["no"] == args.no), None)
    if not rec:
        raise SystemExit(f"catalog 에 {args.no}번 레시피가 없습니다.")
    skel = {
        "schemaVersion": 1, "id": rec["id"], "no": rec["no"], "track": rec["_track"], "trackName": rec["_trackName"],
        "kicker": f"{rec['no']}과 · 통트랙 {rec['_track']} {rec['_trackName']}",
        "title": rec["title"], "subtitle": rec.get("scripture", ""), "scripture": rec.get("scripture", ""),
        "pages": rec["pages"], "era": "", "oneLiner": "",
        "keyVerse": {"text": "", "ref": ""}, "themeWords": [], "days": [],
        "beforeAfter": {"from": {"tag": "처음 Before", "title": "", "text": ""}, "to": {"tag": "그 후 After", "title": "", "text": ""}},
        "overview": {"label": "① 시작과 끝 도식", "title": "", "lead": "", "imageId": "", "imageCaption": "",
                     "flow": [{"k": "지금 공간", "v": ""}, {"k": "주요 인물", "v": ""}, {"k": "통포인트", "v": ""}],
                     "tongPointTitle": "", "tongPoint": []},
        "summary": {"label": "⚡ 핵심 요약 · 2분 컷", "storyline": [], "points": []},
        "sections": [],
        "cross": {"label": "③ 십자가 레시피", "badge": "", "title": "", "imageId": "", "note": "",
                  "stages": [{"key": "to", "label": "To the Cross", "title": "십자가로 향하여", "summary": "", "items": []},
                             {"key": "the", "label": "The Cross", "title": "십자가에서", "summary": "", "items": []},
                             {"key": "from", "label": "From the Cross", "title": "십자가로부터", "summary": "", "items": []}],
                  "crossSummary": []},
        "images": [],
    }
    out = args.out or f"{rec['id']}.json"
    open(out, "w", encoding="utf-8").write(json.dumps(skel, ensure_ascii=False, indent=2))
    print(f"템플릿 작성: {out}  (id={rec['id']}, {rec['title']})")
    print("sections[], summary, cross, images[] 를 채운 뒤:  python3 scripts/recipe_quick.py upload " + out)


def cmd_upload(args):
    path = args.file
    doc = json.load(open(path, encoding="utf-8"))
    rid = doc.get("id")
    if not rid:
        raise SystemExit("json 에 id(예: r02) 가 필요합니다.")
    for im in doc.get("images", []):
        if "data" not in im and im.get("file"):
            fpath = im["file"]
            if not os.path.isabs(fpath):
                fpath = os.path.join(os.path.dirname(os.path.abspath(path)), fpath)
            raw = open(fpath, "rb").read()
            im["data"] = "data:image/webp;base64," + base64.b64encode(raw).decode("ascii")
            im["bytes"] = len(raw)
            del im["file"]
        if "data" in im and "bytes" not in im:
            try:
                im["bytes"] = len(base64.b64decode(im["data"].split(",", 1)[1]))
            except Exception:
                pass
    body = json.dumps({"fields": {k: to_fs(v) for k, v in doc.items()}})
    size = len(body.encode("utf-8"))
    print(f"{rid}: Firestore body {size:,} bytes")
    if size > 1000000:
        raise SystemExit("1문서 1MB 제한을 넘습니다. 이미지를 줄이세요(WebP 960px·품질 80·~80KB).")
    fs_put(ITEM_PREFIX + rid, doc)
    print(f"저장: bible_recipe_items/{rid}")

    # 목차(catalog)에 업로드 표시
    cat = fs_get(DOC_CATALOG)
    if cat:
        changed = False
        for t in cat.get("tracks", []):
            for rec in t.get("recipes", []):
                if rec.get("id") == rid:
                    rec["uploaded"] = True
                    if doc.get("oneLiner"):
                        rec["hook"] = doc["oneLiner"]
                    if doc.get("title"):
                        rec["title"] = doc["title"]
                    if doc.get("scripture"):
                        rec["scripture"] = doc["scripture"]
                    if doc.get("pages"):
                        rec["pages"] = doc["pages"]
                    changed = True
        if changed:
            fs_put(DOC_CATALOG, cat)
            print("목차 catalog: uploaded ✓ 로 갱신")


def cmd_show(args):
    doc = fs_get(ITEM_PREFIX + args.id)
    if not doc:
        raise SystemExit("문서가 없습니다: " + args.id)
    print(f"{doc.get('id')} · {doc.get('title')} ({doc.get('scripture')}, p{doc.get('pages')})")
    print("한 줄:", doc.get("oneLiner"))
    print("섹션:", len(doc.get("sections", [])), "개 →", ", ".join(f"{s.get('no')}.{s.get('title')}" for s in doc.get("sections", [])))
    print("이미지:", ", ".join(f"{im.get('id')}({im.get('w')}x{im.get('h')}, {im.get('bytes',0)//1024}KB)" for im in doc.get("images", [])))
    print("십자가 단계:", ", ".join(f"{s.get('label')}·{len(s.get('items', []))}항목" for s in (doc.get("cross") or {}).get("stages", [])))


def cmd_export(args):
    doc = fs_get(ITEM_PREFIX + args.id)
    if not doc:
        raise SystemExit("문서가 없습니다: " + args.id)
    open(args.out, "w", encoding="utf-8").write(json.dumps(doc, ensure_ascii=False))
    print("저장:", args.out)


def cmd_progress(_args):
    prog = fs_get(DOC_PROGRESS) or {}
    done = prog.get("completed") or {}
    memos = prog.get("memos") or {}
    print(f"완료 {sum(1 for v in done.values() if (v or {}).get('done'))} / 52")
    for k, v in done.items():
        print("  ✓", k, (v or {}).get("at", ""))
    if memos:
        print("메모:")
        for k, m in memos.items():
            print(f"  📝 {k}: {str(m)[:80]}")


def main():
    ap = argparse.ArgumentParser(description="통독레시피 Firestore CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(func=cmd_list)
    p = sub.add_parser("new"); p.add_argument("no", type=int); p.add_argument("--out"); p.set_defaults(func=cmd_new)
    p = sub.add_parser("upload"); p.add_argument("file"); p.set_defaults(func=cmd_upload)
    p = sub.add_parser("show"); p.add_argument("id"); p.set_defaults(func=cmd_show)
    p = sub.add_parser("export"); p.add_argument("id"); p.add_argument("out"); p.set_defaults(func=cmd_export)
    sub.add_parser("progress").set_defaults(func=cmd_progress)
    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
