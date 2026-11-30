"""Shared review room for one local MP4."""
import argparse
import json
import math
import re
import secrets
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Condition
from urllib.parse import parse_qs, urlsplit


def serve(video, port):
    page = Path(__file__).with_suffix(".html").read_bytes()
    notes_path = video.with_suffix(".review_notes.json")
    notes = json.loads(notes_path.read_text(encoding="utf-8"))["notes"] if notes_path.exists() else []
    messages = []
    sessions = {}
    changed = Condition()
    revision = 0
    playback = {"paused": True, "position": 0, "at": time.time()}

    class Handler(BaseHTTPRequestHandler):
        def respond(self, data, status=200, kind="application/json", cookie=None):
            if isinstance(data, dict):
                data = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            if cookie:
                self.send_header("Set-Cookie", cookie)
            self.end_headers()
            self.wfile.write(data)

        def name(self):
            jar = SimpleCookie(self.headers.get("Cookie", ""))
            token = jar.get("review_session")
            return sessions.get(token.value) if token else None

        def do_GET(self):
            try:
                self.get()
            except (ConnectionError, TimeoutError):
                pass

        def get(self):
            url = urlsplit(self.path)
            if url.path == "/":
                return self.respond(page, kind="text/html; charset=utf-8")
            if not self.name():
                return self.respond({"error": "Entre na sala primeiro."}, 401)
            if url.path == "/video":
                return self.stream_video()
            if url.path == "/api/state":
                since = parse_qs(url.query).get("since", [""])[0]
                with changed:
                    updated = changed.wait_for(lambda: since != str(revision), timeout=18)
                    state = {"now": time.time(), "revision": revision}
                    if updated:
                        state.update(playback=playback.copy(), notes=list(notes), messages=list(messages),
                                     video=video.name)
                return self.respond(state)
            self.send_error(404)

        def stream_video(self):
            size = video.stat().st_size
            start, end = 0, size - 1
            range_header = self.headers.get("Range")
            if range_header:
                match = re.fullmatch(r"bytes=([0-9]{0,20})-([0-9]{0,20})", range_header)
                if match:
                    first, last = match.groups()
                    if first:
                        start = int(first)
                        end = min(end, int(last)) if last else end
                    elif last:
                        start = max(0, size - int(last))
                if not match or not (first or last) or not 0 <= start <= end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
            self.send_response(206 if range_header else 200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "private, max-age=3600")
            if range_header:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            remaining = end - start + 1
            self.send_header("Content-Length", str(remaining))
            self.end_headers()
            with video.open("rb") as source:
                source.seek(start)
                while remaining and (chunk := source.read(min(remaining, 256 * 1024))):
                    self.wfile.write(chunk)
                    remaining -= len(chunk)

        def do_POST(self):
            try:
                if self.headers.get_content_type() != "application/json":
                    raise ValueError
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 350_000:
                    raise ValueError
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise ValueError
                self.post(data)
            except (ValueError, TypeError, OverflowError):
                self.respond({"error": "Dados inválidos."}, 400)
            except ConnectionError:
                pass

        def post(self, data):
            nonlocal revision, playback
            action = urlsplit(self.path).path
            if action == "/api/join":
                name = data.get("name")
                if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
                    raise ValueError
                token = secrets.token_urlsafe(24)
                sessions[token] = name.strip()
                secure = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
                return self.respond({"ok": True}, cookie=f"review_session={token}; Path=/; HttpOnly; SameSite=Strict{secure}")

            author = self.name()
            if not author:
                return self.respond({"error": "Entre na sala primeiro."}, 401)
            with changed:
                if action == "/api/playback":
                    position = float(data.get("position"))
                    paused = data.get("paused")
                    if not math.isfinite(position) or position < 0 or type(paused) is not bool:
                        raise ValueError
                    playback = {"position": position, "paused": paused, "at": time.time()}
                elif action == "/api/chat":
                    messages.append({"author": author, "text": self.message(data), "at": time.time()})
                    del messages[:-200]
                elif action in ("/api/note", "/api/note/delete"):
                    note_id = data.get("id")
                    updated_notes = list(notes)
                    if action == "/api/note/delete":
                        index = next((i for i, note in enumerate(notes) if note["id"] == note_id), None)
                        if index is None:
                            return self.respond({"error": "Comentário não encontrado."}, 404)
                        del updated_notes[index]
                    elif note_id is None:
                        comment = self.message(data)
                        position = float(data.get("position"))
                        if not math.isfinite(position) or position < 0:
                            raise ValueError
                        category = data.get("category")
                        snapshot = data.get("snapshot")
                        if not isinstance(category, str) or not 1 <= len(category) <= 60:
                            raise ValueError
                        if snapshot is not None and (not isinstance(snapshot, str) or not
                            re.fullmatch(r"data:image/jpeg;base64,[A-Za-z0-9+/=]+", snapshot)):
                            raise ValueError
                        minutes, seconds = divmod(round(position * 10), 600)
                        updated_notes.append({
                            "id": secrets.token_hex(12), "author": author, "comment": comment,
                            "time_s": position, "timecode": f"{minutes:02d}:{seconds / 10:04.1f}",
                            "category": category, "snapshot_b64": snapshot,
                        })
                        updated_notes.sort(key=lambda note: note["time_s"])
                    else:
                        index = next((i for i, note in enumerate(notes) if note["id"] == note_id), None)
                        if index is None:
                            return self.respond({"error": "Comentário não encontrado."}, 404)
                        updated_notes[index] = {**notes[index], "comment": self.message(data), "edited_by": author}
                    temp = notes_path.with_suffix(".tmp")
                    temp.write_text(json.dumps({"video": video.name, "notes": updated_notes},
                                               indent=2, ensure_ascii=False), encoding="utf-8")
                    temp.replace(notes_path)
                    notes[:] = updated_notes
                else:
                    return self.send_error(404)
                revision += 1
                changed.notify_all()
            self.respond({"ok": True})

        @staticmethod
        def message(data):
            value = data.get("text")
            if not isinstance(value, str) or not 1 <= len(value.strip()) <= 3000:
                raise ValueError
            return value.strip()

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Review Studio: http://127.0.0.1:{port}/", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--port", type=int, default=18765)
    parser.add_argument("--invite-file", type=Path)
    args = parser.parse_args()
    if not args.video.is_file() or args.video.suffix.lower() != ".mp4":
        parser.error("Informe um vídeo MP4 existente.")
    serve(args.video.resolve(), args.port)
