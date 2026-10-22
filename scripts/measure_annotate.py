import argparse
import io
import json
import mimetypes
import os
import sys
import urllib.parse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pipeline.qa.measure.annotation import (  # noqa: E402
    StaleAnnotation, file_sha256, load_annotation, load_region_labels, missing_landmarks, save_annotation,
)
from pipeline.qa.measure.manifest import load_manifest, measurement_units, nearest_view  # noqa: E402
from pipeline.qa.measure.overlay import render_overlay  # noqa: E402
from pipeline.qa.measure.plugins import load_aids  # noqa: E402
from pipeline.qa.measure.schema import validate  # noqa: E402
from pipeline.qa.measure.vocabulary import vocabulary_for  # noqa: E402

HOST = "127.0.0.1"
HOST_NAMES = (HOST, "localhost")
DEFAULT_PORT = 8765
WHO = ("claude", "user")
REVIEWER = "user"
PAGE = os.path.join(ROOT, "tools", "annotate", "index.html")
PNG = ".png"
REGIONS_SUFFIX = ".regions"
JSON_TYPE = "application/json"
PNG_TYPE = "image/png"
HTML_TYPE = "text/html; charset=utf-8"
REGIONS_ROUTE = "/api/regions/"


class Refused(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def unit_id(unit) -> str:
    stem = os.path.splitext(unit.image)[0]
    return stem if unit.panel is None else f"{stem}.{unit.panel}"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _pair(value, what: str) -> list:
    if not (isinstance(value, list) and len(value) == 2
            and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value)):
        raise Refused(400, f"{what} must be [x, y] numbers, not {value!r}")
    return [float(value[0]), float(value[1])]


def _png(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.save(buf, "PNG")
    return buf.getvalue()


class Annotator:
    def __init__(self, name: str, who: str, characters_dir: str, registry_dir: str):
        if who not in WHO:
            raise ValueError(f"who must be one of {list(WHO)}, not {who!r}")
        with open(os.path.join(registry_dir, "characters", f"{name}.json"), encoding="utf-8") as f:
            self.vocab = vocabulary_for(json.load(f), registry_dir)
        self.units = {unit_id(u): u for u in measurement_units(load_manifest(name, characters_dir, registry_dir))}
        self.aids = load_aids(registry_dir)
        self.who = who
        self.characters_dir = characters_dir
        self.registry_dir = registry_dir
        self.folder = os.path.join(characters_dir, name)

    def unit(self, uid):
        if uid not in self.units:
            raise Refused(404, f"no unit {uid!r}; units are {sorted(self.units)}")
        return self.units[uid]

    def image_file(self, uid: str) -> str:
        return os.path.join(self.folder, self.unit(uid).image)

    def annotation_file(self, uid: str) -> str:
        return os.path.join(self.folder, "annotations", f"{uid}.json")

    def annotation(self, uid: str) -> dict:
        unit, path = self.unit(uid), self.annotation_file(uid)
        if os.path.exists(path):
            try:
                return load_annotation(path, self.characters_dir, self.registry_dir)
            except StaleAnnotation as e:
                raise Refused(409, str(e))
        image = self.image_file(uid)
        with Image.open(image) as raw:
            size = list(raw.size)
        return {"image": unit.image, "panel": unit.panel, "sha256": file_sha256(image), "size": size,
                "vocabulary": {"name": self.vocab.name, "version": self.vocab.version}, "points": {},
                "not_visible": [], "regions": None, "user_reviewed": None}

    def units_doc(self) -> dict:
        blank = {"points": {}, "not_visible": []}
        return {"who": self.who, "units": [
            {"id": uid, "image": u.image, "panel": u.panel, "view": nearest_view(u.view), "kind": u.kind,
             "emotion": u.emotion, "align": u.align, "box": list(u.box) if u.box else None,
             "landmarks": missing_landmarks(blank, u, self.vocab)}
            for uid, u in self.units.items()]}

    def vocabulary_doc(self) -> dict:
        v = self.vocab
        return {"name": v.name, "version": v.version, "convention": v.convention, "unit": list(v.unit),
                "landmarks": v.landmarks, "regions": {r: v.label_of(r) for r in v.regions}}

    def _names(self, names, what: str) -> None:
        unknown = sorted(n for n in names if n not in self.vocab.landmarks)
        if unknown:
            raise Refused(400, f"{what} {unknown} are not landmarks of {self.vocab.name} {self.vocab.version}")

    def save(self, uid: str, body: dict) -> dict:
        ann, now = self.annotation(uid), _now()
        incoming = body.get("points", {})
        hidden = body.get("not_visible", [])
        if not (isinstance(incoming, dict) and all(isinstance(p, dict) for p in incoming.values())):
            raise Refused(400, "points must map landmark names to {xy, checked} objects")
        if not (isinstance(hidden, list) and all(isinstance(n, str) for n in hidden)):
            raise Refused(400, "not_visible must be a list of landmark names")
        self._names(incoming, "points")
        self._names(hidden, "not_visible")
        both = sorted(set(incoming) & set(hidden))
        if both:
            raise Refused(400, f"{both} are both placed and marked not visible")
        w, h = ann["size"]
        points, changed = {}, set(ann["points"]) != set(incoming) or sorted(hidden) != sorted(ann["not_visible"])
        for name, p in incoming.items():
            xy = _pair(p.get("xy"), f"{name}.xy")
            if not (0 <= xy[0] <= w and 0 <= xy[1] <= h):
                raise Refused(400, f"{name} at {xy} is outside the {w}x{h} image")
            old = ann["points"].get(name)
            if old is None or [float(v) for v in old["xy"]] != xy:
                rec, changed = {"xy": xy, "placed_by": self.who, "placed_at": now,
                                "checked_by": None, "checked_at": None}, True
            else:
                rec = dict(old)
            if p.get("checked") and rec["checked_by"] is None:
                rec["checked_by"], rec["checked_at"], changed = self.who, now, True
            elif not p.get("checked") and rec["checked_by"] is not None:
                rec["checked_by"], rec["checked_at"], changed = None, None, True
            points[name] = rec
        out = {**ann, "points": points, "not_visible": hidden,
               "user_reviewed": self._review(ann["user_reviewed"], bool(body.get("user_reviewed")), changed, now)}
        return self._write(uid, out)

    def _review(self, review, wanted: bool, changed: bool, now: str):
        if self.who == REVIEWER:
            if not wanted:
                return None
            return {"by": self.who, "at": now} if review is None or changed else review
        if wanted and review is None:
            raise Refused(400, f"only {REVIEWER!r} can mark an annotation reviewed")
        return None if changed else review

    def _write(self, uid: str, ann: dict) -> dict:
        path = self.annotation_file(uid)
        try:
            validate("annotation", ann, path, self.registry_dir)
        except ValueError as e:
            raise Refused(400, str(e))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        save_annotation(path, ann)
        return ann

    def save_regions(self, uid: str, data: bytes) -> dict:
        ann = self.annotation(uid)
        try:
            with Image.open(io.BytesIO(data)) as raw:
                raw.load()
                values = np.array(raw) if raw.mode in ("L", "P") else np.array(raw.convert("RGBA"))[..., 0]
        except OSError as e:
            raise Refused(400, f"the region body is not an image: {e}")
        w, h = ann["size"]
        if values.shape != (h, w):
            raise Refused(400, f"the region image is {values.shape[1]}x{values.shape[0]}, the image is {w}x{h}")
        names = {self.vocab.label_of(r): r for r in self.vocab.regions}
        present = sorted(int(v) for v in np.unique(values) if v)
        unknown = [v for v in present if v not in names]
        if unknown:
            raise Refused(400, f"region values {unknown} are not region labels; labels are {names}")
        old = self._labels(uid, ann)
        changed = (old is None and bool(present)) or (old is not None and not np.array_equal(old, values))
        file = f"{uid}{REGIONS_SUFFIX}{PNG}"
        target = os.path.join(os.path.dirname(self.annotation_file(uid)), file)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if present:
            Image.fromarray(values.astype(np.uint8)).save(target)
            ann["regions"] = {"file": file, "labels": {str(v): names[v] for v in present}}
        else:
            if os.path.exists(target):
                os.remove(target)
            ann["regions"] = None
        ann["user_reviewed"] = self._review(ann["user_reviewed"], ann["user_reviewed"] is not None, changed, _now())
        return {"regions": self._write(uid, ann)["regions"]}

    def _labels(self, uid: str, ann: dict):
        return load_region_labels(ann, self.annotation_file(uid), self.registry_dir) if ann["regions"] else None

    def regions_png(self, uid: str) -> bytes:
        labels = self._labels(uid, self.annotation(uid))
        if labels is None:
            raise Refused(404, f"{uid} has no regions")
        return _png(Image.fromarray(labels))

    def overlay_png(self, uid: str) -> bytes:
        ann = self.annotation(uid)
        image = render_overlay(self.image_file(uid), ann, self.vocab, self.unit(uid).box, self._labels(uid, ann))
        return _png(image)

    def aid(self, name: str, body: dict) -> dict:
        if name not in self.aids:
            raise Refused(404, f"no aid {name!r}; aids are {sorted(self.aids)}")
        xy, params = _pair(body.get("xy"), "xy"), body.get("params", {})
        if not isinstance(body.get("unit"), str) or not isinstance(params, dict):
            raise Refused(400, "an aid request is {unit: <unit id>, xy: [x, y], params: {...}}")
        with Image.open(self.image_file(body["unit"])) as image:
            image.load()
            try:
                return self.aids[name].apply(image, tuple(xy), params)
            except KeyError as e:
                raise Refused(400, f"aid {name!r} needs param {e}")
            except (TypeError, ValueError) as e:
                raise Refused(400, f"aid {name!r} got a bad param: {e}")

    def handle(self, method: str, path: str, body: bytes):
        if method == "GET" and path == "/":
            with open(PAGE, "rb") as f:
                return HTML_TYPE, f.read()
        if not path.startswith("/api/"):
            raise Refused(404, f"no route {path}")
        route, _, arg = path.removeprefix("/api/").partition("/")
        arg = urllib.parse.unquote(arg)
        if method == "GET":
            if route == "units":
                return JSON_TYPE, self.units_doc()
            if route == "vocabulary":
                return JSON_TYPE, self.vocabulary_doc()
            if route == "image":
                with open(self.image_file(arg), "rb") as f:
                    return mimetypes.guess_type(self.image_file(arg))[0], f.read()
            if route == "annotation":
                return JSON_TYPE, self.annotation(arg)
            if route == "regions":
                return PNG_TYPE, self.regions_png(arg)
            if route == "overlay":
                return PNG_TYPE, self.overlay_png(arg)
        if method == "POST":
            if route == "regions":
                return JSON_TYPE, self.save_regions(arg, body)
            try:
                doc = json.loads(body or b"{}")
            except ValueError as e:
                raise Refused(400, f"the body is not JSON: {e}")
            if not isinstance(doc, dict):
                raise Refused(400, "the body must be a JSON object")
            if route == "annotation":
                return JSON_TYPE, self.save(arg, doc)
            if route == "aid":
                return JSON_TYPE, self.aid(arg, doc)
        raise Refused(404, f"no route {method} {path}")


def _handler(app: Annotator):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def do_GET(self):
            self._serve("GET")

        def do_POST(self):
            self._serve("POST")

        # a page on another origin can POST to localhost or rebind a DNS name to it; both are refused here
        def _foreign(self, method: str, path: str):
            port = self.server.server_address[1]
            if self.headers.get("Host") not in [f"{name}:{port}" for name in HOST_NAMES]:
                return f"Host {self.headers.get('Host')!r} is not this server"
            if method == "POST":
                wanted = PNG_TYPE if path.startswith(REGIONS_ROUTE) else JSON_TYPE
                got = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                if got != wanted:
                    return f"POST {path} needs Content-Type {wanted}, not {got or 'none'}"
            return None

        def _serve(self, method: str):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if method == "POST" else b""
            path = urllib.parse.urlsplit(self.path).path
            try:
                foreign = self._foreign(method, path)
                if foreign:
                    raise Refused(403, foreign)
                ctype, payload = app.handle(method, path, body)
                status = 200
            except Refused as e:
                status, ctype, payload = e.status, JSON_TYPE, {"error": str(e)}
            except FileNotFoundError as e:
                status, ctype, payload = 404, JSON_TYPE, {"error": str(e)}
            except Exception as e:
                status, ctype, payload = 500, JSON_TYPE, {"error": f"{type(e).__name__}: {e}"}
            data = json.dumps(payload).encode() if ctype == JSON_TYPE else payload
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

    return Handler


def make_server(name: str, port: int = DEFAULT_PORT, who: str = "claude", characters_dir: str = "characters",
                registry_dir: str = "registry") -> ThreadingHTTPServer:
    return ThreadingHTTPServer((HOST, port), _handler(Annotator(name, who, characters_dir, registry_dir)))


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Serve the reference annotation page for one character.")
    parser.add_argument("name")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--who", choices=WHO, default="claude")
    parser.add_argument("--characters-dir", default="characters")
    parser.add_argument("--registry-dir", default="registry")
    return parser.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    server = make_server(args.name, args.port, args.who, args.characters_dir, args.registry_dir)
    print(f"annotating {args.name} as {args.who} at http://{HOST}:{server.server_address[1]}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
