#!/usr/bin/env python3
"""
정건희 개인 경험 아카이브 로컬 관리 프로그램 서버
- Python 표준 라이브러리만 사용 (외부 패키지 불필요)
- 공개 기록: content/experiences/<id>.md + public/media/<id>/
- 비공개/초안 기록: private/records/<id>.md (.gitignore 제외, 배포 차단)
"""

from __future__ import annotations

import csv
import io
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
import zipfile
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANAGER_DIR = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
PUBLIC_EXP_DIR = CONTENT_DIR / "experiences"
PUBLIC_MEDIA_DIR = ROOT / "public" / "media"
PRIVATE_DIR = ROOT / "private"
PRIVATE_EXP_DIR = PRIVATE_DIR / "records"
PRIVATE_MEDIA_DIR = PRIVATE_DIR / "media"
BACKUP_DIR = PRIVATE_DIR / "backups"
PROFILE_PATH = CONTENT_DIR / "profile.json"
CATEGORIES_PATH = CONTENT_DIR / "categories.json"
LOCAL_MEDIA_INDEX = PRIVATE_MEDIA_DIR / "index.json"

NODE_BIN_DIR = Path(r"C:\Program Files\nodejs")
PREVIEW_PROC: subprocess.Popen | None = None
PORT = int(os.environ.get("ARCHIVE_MANAGER_PORT", "4876"))


def ensure_dirs() -> None:
    for d in [CONTENT_DIR, PUBLIC_EXP_DIR, PUBLIC_MEDIA_DIR, PRIVATE_DIR, PRIVATE_EXP_DIR, PRIVATE_MEDIA_DIR, BACKUP_DIR]:
        d.mkdir(parents=True, exist_ok=True)


def env_with_node() -> dict[str, str]:
    env = os.environ.copy()
    if NODE_BIN_DIR.exists():
        env["PATH"] = f"{NODE_BIN_DIR};{env.get('PATH', '')}"
    return env


def run_cmd(cmd: list[str], cwd: Path = ROOT, timeout: int = 120) -> dict:
    try:
        res = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env_with_node(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return {"ok": res.returncode == 0, "code": res.returncode, "stdout": res.stdout, "stderr": res.stderr}
    except Exception as exc:
        return {"ok": False, "code": -1, "stdout": "", "stderr": str(exc)}


def find_node_exe() -> str:
    candidate = NODE_BIN_DIR / "node.exe"
    if candidate.exists():
        return str(candidate)
    return shutil.which("node") or "node"


def find_npm_cmd() -> str:
    candidate = NODE_BIN_DIR / "npm.cmd"
    if candidate.exists():
        return str(candidate)
    return shutil.which("npm.cmd") or shutil.which("npm") or "npm.cmd"


def regenerate_ai_data() -> dict:
    return run_cmd([find_node_exe(), str(ROOT / "scripts" / "generate-ai-data.mjs")])


def slugify_id(text: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9\-_]+", "-", text.strip().lower()).strip("-")
    if not clean:
        clean = f"exp-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    return clean[:64]


def parse_frontmatter(raw: str) -> tuple[dict, str]:
    """Minimal reliable YAML frontmatter parser supporting JSON-compatible YAML values."""
    if not raw.startswith("---"):
        return {}, raw.strip()
    parts = re.split(r"^---\s*$", raw, maxsplit=2, flags=re.MULTILINE)
    if len(parts) < 3:
        return {}, raw.strip()
    fm_block, body = parts[1], parts[2].strip()
    data: dict = {}
    for line in fm_block.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val == "":
            data[key] = ""
        elif val in ("true", "True"):
            data[key] = True
        elif val in ("false", "False"):
            data[key] = False
        elif val in ("null", "None", "~"):
            data[key] = None
        else:
            try:
                data[key] = json.loads(val)
            except Exception:
                data[key] = val.strip('"').strip("'")
    return data, body


def serialize_record_md(record: dict) -> str:
    keys_order = [
        "id", "title", "category", "subcategory", "date", "endDate",
        "organization", "role", "result", "summary", "tags", "featured",
        "visibility", "coverImage", "images", "links", "metrics", "location", "book",
    ]
    lines = ["---"]
    for k in keys_order:
        v = record.get(k)
        if k in ("tags", "images", "links", "metrics"):
            v = v if isinstance(v, list) else []
        elif k == "featured":
            v = bool(v)
        elif k in ("location", "book"):
            v = v if isinstance(v, dict) and v else None
        elif v is None:
            v = ""
        if isinstance(v, bool):
            lines.append(f"{k}: {'true' if v else 'false'}")
        elif v is None:
            lines.append(f"{k}: null")
        else:
            lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    lines.append("---")
    lines.append("")
    body = str(record.get("body") or "").strip()
    if body:
        lines.append(body)
        lines.append("")
    return "\n".join(lines)


def load_local_media_index() -> dict:
    if LOCAL_MEDIA_INDEX.exists():
        try:
            return json.loads(LOCAL_MEDIA_INDEX.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_local_media_index(idx: dict) -> None:
    LOCAL_MEDIA_INDEX.write_text(json.dumps(idx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def list_all_records() -> list[dict]:
    records: list[dict] = []
    media_idx = load_local_media_index()

    for scope, directory in [("public", PUBLIC_EXP_DIR), ("private", PRIVATE_EXP_DIR)]:
        if not directory.exists():
            continue
        for md_file in sorted(directory.glob("*.md")):
            raw = md_file.read_text(encoding="utf-8")
            fm, body = parse_frontmatter(raw)
            rec_id = str(fm.get("id") or md_file.stem)
            vis = str(fm.get("visibility") or scope).lower()
            if scope == "private" and vis == "public":
                vis = "private"
            records.append({
                "id": rec_id,
                "title": fm.get("title", rec_id),
                "category": fm.get("category", "etc"),
                "subcategory": fm.get("subcategory", ""),
                "date": fm.get("date", ""),
                "endDate": fm.get("endDate", ""),
                "organization": fm.get("organization", ""),
                "role": fm.get("role", ""),
                "result": fm.get("result", ""),
                "summary": fm.get("summary", ""),
                "tags": fm.get("tags") if isinstance(fm.get("tags"), list) else [],
                "featured": bool(fm.get("featured", False)),
                "visibility": vis,
                "coverImage": fm.get("coverImage", ""),
                "images": fm.get("images") if isinstance(fm.get("images"), list) else [],
                "localImages": media_idx.get(rec_id, []),
                "links": fm.get("links") if isinstance(fm.get("links"), list) else [],
                "metrics": fm.get("metrics") if isinstance(fm.get("metrics"), list) else [],
                "location": fm.get("location"),
                "book": fm.get("book"),
                "body": body,
                "storage": scope,
            })

    records.sort(key=lambda r: (r.get("date") or "0000", r.get("title") or ""), reverse=True)
    return records


def sync_record_media(rec_id: str, visibility: str, local_images: list[dict]) -> tuple[str, list[dict]]:
    """
    Copies ONLY photos explicitly marked public=True into public/media/<rec_id>/
    when record visibility is 'public'. Removes public/media/<rec_id>/ otherwise.
    Original files on PC are never moved or deleted.
    """
    target_dir = PUBLIC_MEDIA_DIR / rec_id
    media_idx = load_local_media_index()
    media_idx[rec_id] = local_images
    save_local_media_index(media_idx)

    if visibility != "public":
        if target_dir.exists():
            shutil.rmtree(target_dir, ignore_errors=True)
        return "", []

    public_entries: list[dict] = []
    kept_files: set[str] = set()

    for idx_i, item in enumerate(local_images):
        if not item.get("public"):
            continue
        orig = item.get("originalPath", "").strip()
        existing_src = item.get("src", "").strip()
        alt = str(item.get("alt") or "")
        caption = str(item.get("caption") or "")

        if orig and Path(orig).is_file():
            target_dir.mkdir(parents=True, exist_ok=True)
            src_path = Path(orig)
            safe_name = re.sub(r"[^a-zA-Z0-9._\-]", "_", src_path.name)
            dest = target_dir / f"{idx_i+1:02d}_{safe_name}"
            if not dest.exists() or dest.stat().st_size != src_path.stat().st_size:
                shutil.copy2(src_path, dest)
            kept_files.add(dest.name)
            public_entries.append({
                "src": f"/media/{rec_id}/{dest.name}",
                "alt": alt,
                "caption": caption,
            })
        elif existing_src.startswith(f"/media/{rec_id}/"):
            kept_files.add(Path(existing_src).name)
            public_entries.append({
                "src": existing_src,
                "alt": alt,
                "caption": caption,
            })

    if target_dir.exists():
        for existing in list(target_dir.iterdir()):
            if existing.name not in kept_files:
                existing.unlink(missing_ok=True)
        if not any(target_dir.iterdir()):
            target_dir.rmdir()

    cover = public_entries[0]["src"] if public_entries else ""
    return cover, public_entries


def save_record(payload: dict) -> dict:
    ensure_dirs()
    rec_id = slugify_id(str(payload.get("id") or payload.get("title") or ""))
    visibility = str(payload.get("visibility") or "private").lower()
    if visibility not in ("public", "private", "draft"):
        visibility = "private"

    local_images = payload.get("localImages")
    if isinstance(local_images, list):
        cover, pub_images = sync_record_media(rec_id, visibility, local_images)
    else:
        cover = str(payload.get("coverImage") or "") if visibility == "public" else ""
        pub_images = payload.get("images", []) if visibility == "public" else []
        if visibility != "public" and (PUBLIC_MEDIA_DIR / rec_id).exists():
            shutil.rmtree(PUBLIC_MEDIA_DIR / rec_id, ignore_errors=True)

    record = {
        "id": rec_id,
        "title": str(payload.get("title") or rec_id).strip(),
        "category": str(payload.get("category") or "etc").strip(),
        "subcategory": str(payload.get("subcategory") or "").strip(),
        "date": str(payload.get("date") or "").strip(),
        "endDate": str(payload.get("endDate") or "").strip(),
        "organization": str(payload.get("organization") or "").strip(),
        "role": str(payload.get("role") or "").strip(),
        "result": str(payload.get("result") or "").strip(),
        "summary": str(payload.get("summary") or "").strip(),
        "tags": [str(t).strip() for t in (payload.get("tags") or []) if str(t).strip()],
        "featured": bool(payload.get("featured", False)),
        "visibility": visibility,
        "coverImage": str(payload.get("coverImage") or cover) if visibility == "public" else "",
        "images": pub_images,
        "links": payload.get("links") if isinstance(payload.get("links"), list) else [],
        "metrics": [str(m).strip() for m in (payload.get("metrics") or []) if str(m).strip()],
        "location": payload.get("location") or None,
        "book": payload.get("book") or None,
        "body": str(payload.get("body") or "").strip(),
    }

    pub_file = PUBLIC_EXP_DIR / f"{rec_id}.md"
    priv_file = PRIVATE_EXP_DIR / f"{rec_id}.md"

    md_text = serialize_record_md(record)
    if visibility == "public":
        pub_file.write_text(md_text, encoding="utf-8")
        priv_file.unlink(missing_ok=True)
    else:
        priv_file.write_text(md_text, encoding="utf-8")
        pub_file.unlink(missing_ok=True)

    regenerate_ai_data()
    return record


def delete_record(rec_id: str) -> None:
    (PUBLIC_EXP_DIR / f"{rec_id}.md").unlink(missing_ok=True)
    (PRIVATE_EXP_DIR / f"{rec_id}.md").unlink(missing_ok=True)
    if (PUBLIC_MEDIA_DIR / rec_id).exists():
        shutil.rmtree(PUBLIC_MEDIA_DIR / rec_id, ignore_errors=True)
    idx = load_local_media_index()
    if rec_id in idx:
        del idx[rec_id]
        save_local_media_index(idx)
    regenerate_ai_data()


def import_notion_payload(filename: str, content_text: str, default_visibility: str = "private", default_category: str = "etc") -> list[dict]:
    created: list[dict] = []
    lower = filename.lower()

    if lower.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(content_text))
        for row in reader:
            title = (row.get("Name") or row.get("제목") or row.get("Title") or row.get("title") or "").strip()
            if not title:
                continue
            date_val = (row.get("Date") or row.get("날짜") or row.get("기간") or row.get("date") or "").strip()
            cat_val = (row.get("Category") or row.get("카테고리") or row.get("category") or default_category).strip() or default_category
            sub_val = (row.get("Subcategory") or row.get("분류") or row.get("유형") or "").strip()
            org_val = (row.get("Organization") or row.get("기관") or row.get("주관") or "").strip()
            role_val = (row.get("Role") or row.get("역할") or "").strip()
            res_val = (row.get("Result") or row.get("결과") or row.get("성과") or "").strip()
            sum_val = (row.get("Summary") or row.get("요약") or title).strip()
            raw_tags = (row.get("Tags") or row.get("태그") or "").strip()
            tags = [t.strip() for t in re.split(r"[,;/]", raw_tags) if t.strip()]
            body = (row.get("Body") or row.get("내용") or f"## 개요\n{sum_val}").strip()

            rec = save_record({
                "id": slugify_id(f"notion-{title}-{int(time.time() * 1000) % 100000}"),
                "title": title,
                "category": cat_val,
                "subcategory": sub_val,
                "date": date_val,
                "organization": org_val,
                "role": role_val,
                "result": res_val,
                "summary": sum_val,
                "tags": tags,
                "featured": False,
                "visibility": default_visibility,
                "body": body,
            })
            created.append(rec)
    else:
        # Notion Markdown export (strip Notion 32-hex hash suffix from filename)
        clean_stem = re.sub(r"\s+[0-9a-f]{32}$", "", Path(filename).stem, flags=re.I).strip()
        fm, body = parse_frontmatter(content_text)
        lines = body.splitlines()
        title = fm.get("title") or clean_stem
        if not fm.get("title") and lines and lines[0].startswith("# "):
            title = lines[0][2:].strip()
            body = "\n".join(lines[1:]).strip()
        rec = save_record({
            "id": slugify_id(fm.get("id") or f"notion-{title}"),
            "title": title,
            "category": fm.get("category") or default_category,
            "subcategory": fm.get("subcategory") or "Notion 가져오기",
            "date": fm.get("date") or "",
            "organization": fm.get("organization") or "",
            "role": fm.get("role") or "",
            "result": fm.get("result") or "",
            "summary": fm.get("summary") or title,
            "tags": fm.get("tags") if isinstance(fm.get("tags"), list) else ["Notion"],
            "featured": False,
            "visibility": default_visibility,
            "body": body or f"## 개요\n{title}",
        })
        created.append(rec)

    return created


def create_backup() -> dict:
    ensure_dirs()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_path = BACKUP_DIR / f"archive_backup_{stamp}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for base_dir, rel_prefix in [
            (CONTENT_DIR, "content"),
            (PRIVATE_EXP_DIR, "private/records"),
            (PUBLIC_MEDIA_DIR, "public/media"),
        ]:
            if not base_dir.exists():
                continue
            for fp in base_dir.rglob("*"):
                if fp.is_file():
                    arcname = f"{rel_prefix}/{fp.relative_to(base_dir).as_posix()}"
                    zf.write(fp, arcname)
        if LOCAL_MEDIA_INDEX.exists():
            zf.write(LOCAL_MEDIA_INDEX, "private/media/index.json")
    return {"filename": zip_path.name, "path": str(zip_path), "size": zip_path.stat().st_size}


def restore_backup(filename: str) -> dict:
    zip_path = (BACKUP_DIR / Path(filename).name).resolve()
    if not zip_path.exists() or zip_path.parent != BACKUP_DIR.resolve():
        return {"ok": False, "error": "백업 파일 없음"}
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.namelist():
            if member.startswith("/") or ".." in Path(member).parts:
                continue
            dest = (ROOT / member).resolve()
            if not str(dest).startswith(str(ROOT.resolve())):
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
    regenerate_ai_data()
    return {"ok": True, "restored": zip_path.name}


def pick_files_native(mode: str = "images") -> list[str]:
    """Open native Windows file/folder dialog via tkinter on main/helper subprocess."""
    script = ""
    if mode == "folder":
        script = (
            "import tkinter as tk, json; from tkinter import filedialog; "
            "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
            "d = filedialog.askdirectory(title='사진 폴더 선택'); "
            "print(json.dumps([d] if d else []))"
        )
    elif mode == "notion":
        script = (
            "import tkinter as tk, json; from tkinter import filedialog; "
            "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
            "fs = filedialog.askopenfilenames(title='Notion Markdown / CSV 선택', "
            "filetypes=[('Notion Export', '*.md *.csv'), ('All', '*.*')]); "
            "print(json.dumps(list(fs)))"
        )
    else:
        script = (
            "import tkinter as tk, json; from tkinter import filedialog; "
            "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
            "fs = filedialog.askopenfilenames(title='컴퓨터 사진 선택', "
            "filetypes=[('Images', '*.png *.jpg *.jpeg *.webp *.gif *.avif'), ('All', '*.*')]); "
            "print(json.dumps(list(fs)))"
        )
    res = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, encoding="utf-8")
    try:
        return json.loads(res.stdout.strip() or "[]")
    except Exception:
        return []


def start_local_preview() -> dict:
    global PREVIEW_PROC
    if PREVIEW_PROC and PREVIEW_PROC.poll() is None:
        webbrowser.open("http://localhost:4321/-/")
        return {"ok": True, "url": "http://localhost:4321/-/", "status": "already_running"}

    regenerate_ai_data()
    PREVIEW_PROC = subprocess.Popen(
        [find_npm_cmd(), "run", "dev", "--", "--port", "4321"],
        cwd=str(ROOT),
        env=env_with_node(),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    threading.Timer(2.5, lambda: webbrowser.open("http://localhost:4321/-/")).start()
    return {"ok": True, "url": "http://localhost:4321/-/", "status": "started"}


def deploy_to_github(commit_message: str) -> dict:
    gen = regenerate_ai_data()
    if not gen["ok"]:
        return {"ok": False, "step": "generate", "detail": gen["stderr"]}

    # Safety check: verify private/ is ignored
    chk = run_cmd(["git", "check-ignore", "private/"])
    if not chk["ok"]:
        return {"ok": False, "step": "privacy-check", "detail": "private/ 폴더가 .gitignore에 등록되지 않음"}

    add = run_cmd(["git", "add", "-A"])
    if not add["ok"]:
        return {"ok": False, "step": "git-add", "detail": add["stderr"]}

    # Double-check nothing inside private/ is staged
    staged = run_cmd(["git", "diff", "--cached", "--name-only"])
    for line in staged["stdout"].splitlines():
        if line.strip().startswith("private/"):
            run_cmd(["git", "reset", "HEAD", "private/"])
            return {"ok": False, "step": "privacy-guard", "detail": "private/ 파일 스테이징 차단"}

    msg = commit_message.strip() or f"Archive update {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    commit = run_cmd(["git", "commit", "-m", msg])
    if not commit["ok"] and "nothing to commit" not in (commit["stdout"] + commit["stderr"]).lower():
        return {"ok": False, "step": "git-commit", "detail": commit["stderr"] or commit["stdout"]}

    push = run_cmd(["git", "push", "origin", "main"])
    return {
        "ok": push["ok"],
        "step": "git-push",
        "stdout": push["stdout"],
        "stderr": push["stderr"],
    }


class ManagerHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        pass

    def send_json(self, data: object, status: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            html = (MANAGER_DIR / "index.html").read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if path == "/api/records":
            self.send_json({"items": list_all_records()})
            return

        if path == "/api/profile":
            data = json.loads(PROFILE_PATH.read_text(encoding="utf-8")) if PROFILE_PATH.exists() else {}
            self.send_json(data)
            return

        if path == "/api/categories":
            data = json.loads(CATEGORIES_PATH.read_text(encoding="utf-8")) if CATEGORIES_PATH.exists() else []
            self.send_json({"items": data})
            return

        if path == "/api/backups":
            files = sorted(BACKUP_DIR.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
            self.send_json({
                "items": [
                    {
                        "filename": f.name,
                        "size": f.stat().st_size,
                        "modified": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                    }
                    for f in files
                ]
            })
            return

        if path == "/api/git/status":
            st = run_cmd(["git", "status", "--short"])
            br = run_cmd(["git", "branch", "--show-current"])
            self.send_json({"ok": st["ok"], "branch": br["stdout"].strip(), "changes": st["stdout"].splitlines()})
            return

        if path == "/api/folder-photos":
            folder = (qs.get("dir") or [""])[0]
            if not folder or not Path(folder).is_dir():
                self.send_json({"items": []})
                return
            exts = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"}
            imgs = [str(p) for p in sorted(Path(folder).iterdir()) if p.is_file() and p.suffix.lower() in exts][:120]
            self.send_json({"items": imgs})
            return

        if path == "/api/local-image":
            fp_str = (qs.get("path") or [""])[0]
            fp = Path(fp_str)
            if not fp.is_file():
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            mime, _ = mimetypes.guess_type(str(fp))
            data = fp.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mime or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        if path == "/api/export/markdown":
            scope = (qs.get("scope") or ["public"])[0]
            if scope == "public":
                regenerate_ai_data()
                md = (ROOT / "archive.md").read_text(encoding="utf-8")
            else:
                recs = list_all_records()
                md = "\n\n---\n\n".join(
                    f"# {r['title']}\n- ID: `{r['id']}`\n- 공개범위: `{r['visibility']}`\n- 기간: {r.get('date') or '시기 미입력'}\n\n{r.get('body') or r.get('summary')}"
                    for r in recs
                )
            raw = md.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/markdown; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="archive_{scope}.md"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path == "/api/export/json":
            scope = (qs.get("scope") or ["public"])[0]
            if scope == "public":
                regenerate_ai_data()
                raw = (ROOT / "experiences.json").read_bytes()
            else:
                raw = json.dumps({"scope": "all-local", "items": list_all_records()}, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="experiences_{scope}.json"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/records":
            payload = self.read_json_body()
            saved = save_record(payload)
            self.send_json({"ok": True, "item": saved})
            return

        if path == "/api/profile":
            payload = self.read_json_body()
            PROFILE_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            regenerate_ai_data()
            self.send_json({"ok": True})
            return

        if path == "/api/categories":
            payload = self.read_json_body()
            items = payload.get("items")
            if not isinstance(items, list):
                self.send_json({"ok": False, "error": "invalid categories"}, 400)
                return
            CATEGORIES_PATH.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            regenerate_ai_data()
            self.send_json({"ok": True})
            return

        if path == "/api/pick-files":
            payload = self.read_json_body()
            mode = payload.get("mode", "images")
            selected = pick_files_native(mode)
            self.send_json({"files": selected})
            return

        if path == "/api/import/notion":
            payload = self.read_json_body()
            files = payload.get("files") or []
            vis = payload.get("visibility", "private")
            cat = payload.get("category", "etc")
            imported: list[dict] = []
            for item in files:
                if isinstance(item, str) and Path(item).is_file():
                    text = Path(item).read_text(encoding="utf-8", errors="replace")
                    imported.extend(import_notion_payload(Path(item).name, text, vis, cat))
                elif isinstance(item, dict) and item.get("filename"):
                    imported.extend(import_notion_payload(item["filename"], item.get("content", ""), vis, cat))
            self.send_json({"ok": True, "count": len(imported), "items": imported})
            return

        if path == "/api/preview/start":
            self.send_json(start_local_preview())
            return

        if path == "/api/build":
            res = run_cmd([find_npm_cmd(), "run", "build"])
            self.send_json(res)
            return

        if path == "/api/git/deploy":
            payload = self.read_json_body()
            res = deploy_to_github(payload.get("message", ""))
            self.send_json(res)
            return

        if path == "/api/backups/create":
            self.send_json({"ok": True, "backup": create_backup()})
            return

        if path == "/api/backups/restore":
            payload = self.read_json_body()
            self.send_json(restore_backup(payload.get("filename", "")))
            return

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/api/records/"):
            rec_id = urllib.parse.unquote(parsed.path.split("/api/records/", 1)[1])
            delete_record(rec_id)
            self.send_json({"ok": True})
            return
        self.send_error(HTTPStatus.NOT_FOUND)


def main() -> None:
    ensure_dirs()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), ManagerHandler)
    url = f"http://127.0.0.1:{PORT}/"
    print(f"[Archive Manager] 실행 주소: {url}")
    print("[Archive Manager] 종료: Ctrl+C")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Archive Manager] 종료")
    finally:
        if PREVIEW_PROC and PREVIEW_PROC.poll() is None:
            PREVIEW_PROC.terminate()


if __name__ == "__main__":
    main()
