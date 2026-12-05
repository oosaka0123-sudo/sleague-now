"""S.LEAGUE NOW: offline checks and read-only deployment preflight. No FTP writes."""
import argparse
import contextlib
import ftplib
import hashlib
import io
import os
import re
import ssl
import subprocess
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4

BASE = "72456620537a7f5924a66b44497dbc83b2375b7f"
MOTION = "642d35699e08331cb5f8462bb71b1ae29a780940"
ORIGIN = "https://sleague.rss7.net"
HOST = "ftp.lolipop.jp"
DEST = "/sleague"
PAGES = {f"public/{name}.php": count for name, count in (
    ("contact", 1), ("event", 2), ("index", 1), ("ranking", 2), ("schedule", 1)
)}
ASSETS = {"assets/css/scroll-motion.css", "assets/js/scroll-motion.js"}
CSS_ANCHOR = "assets/css/site.css"
PUBLIC_PAGES = {"/": 200, "/ranking.php": 200, "/schedule.php": 200, "/contact.php": 200,
                "/event.php?id=dot-motion-preflight-missing": 404}
CSS_LINE = b'<link rel="stylesheet" href="../assets/css/scroll-motion.css?v=20261203">\n'
JS_LINE = b'<script defer src="../assets/js/scroll-motion.js?v=20261203"></script>\n'
TARGETS = frozenset(PAGES) | ASSETS


def need(condition, why):
    if not condition:
        raise ValueError(why)


def git(*args):
    return subprocess.check_output(["git", *args])


def blob(rev, name):
    data = git("show", f"{rev}:{name}")
    need(0 < len(data) <= 256_000, "Unexpected repository file size: " + name)
    return data


def restored_php(new, old, count, name):
    for line in (CSS_LINE, JS_LINE):
        need(new.count(line) == count, "Unexpected number of added includes: " + name)
        new = new.replace(line, b"")
    if name in {"public/event.php", "public/ranking.php"}:
        anchor = b'<link rel="stylesheet" href="../assets/css/site.css">'
        new = new.replace(anchor + b"\n</head>", anchor + b"</head>", 1)
    need(new == old, "Must exactly round-trip to the pre-motion PHP: " + name)


def validate_source():
    changed = set(git("diff", "--name-only", BASE, MOTION, "--").decode().splitlines())
    need(changed == TARGETS, "Revision pair changed more than the seven motion files")
    need(not git("diff", "--name-only", MOTION, "HEAD", "--", *sorted(TARGETS)),
         "Current branch has unexpected edits to motion targets")
    for name, count in PAGES.items():
        restored_php(blob(MOTION, name), blob(BASE, name), count, name)
        subprocess.run(["php", "-l", name], check=True)
    subprocess.run(["node", "--check", "assets/js/scroll-motion.js"], check=True)
    print("OFFLINE OK: pinned two assets and five PHP files; PHP edits are exactly seven pairs of motion tags.")
    return {name: blob(BASE, name) for name in PAGES}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def public(path):
    sep = "&" if "?" in path else "?"
    request = Request(f"{ORIGIN}{path}{sep}dot-check={uuid4().hex}", headers={
        "Cache-Control": "no-cache", "Accept-Encoding": "identity", "User-Agent": "SLeagueMotionPreflight/1.0"
    })
    opener = build_opener(NoRedirect)
    try:
        response = opener.open(request, timeout=12)
    except HTTPError as err:
        response = err
    with response:
        raw = response.read(2_000_001)
        need(len(raw) <= 2_000_000, "HTTP response too large")
        return response.code, response.headers.get_content_type(), raw


def public_base(get=public):
    code, mime, css = get("/" + CSS_ANCHOR)
    need(code == 200 and mime == "text/css", "Known public stylesheet unavailable")
    for path, expected in PUBLIC_PAGES.items():
        code, mime, html = get(path)
        need(code == expected and mime == "text/html" and b"<html" in html.lower(), "Unexpected public page response: " + path)
        need(b"scroll-motion.css" not in html and b"scroll-motion.js" not in html, "Motion wiring already differs on " + path)
    for name in sorted(ASSETS):
        need(get("/" + name)[0] == 404, "Motion asset is no longer absent: " + name)
    return css


def read(ftp, name):
    need(name in PAGES or name == CSS_ANCHOR, "Remote path outside readonly scope")
    data = io.BytesIO()
    def append(chunk):
        need(data.tell() + len(chunk) <= 256_000, "Unexpected remote file size: " + name)
        data.write(chunk)
    ftp.retrbinary("RETR " + name, append)
    return data.getvalue()


def compare(ftp, public_css, originals):
    ftp.cwd(DEST)
    need(ftp.pwd().rstrip("/") == DEST, "FTPS did not confirm the exact project directory")
    need(read(ftp, CSS_ANCHOR) == public_css, "Cannot tie FTPS directory to this HTTPS site")
    for name, expected in originals.items():
        need(read(ftp, name) == expected, "Production PHP differs from pinned pre-motion source: " + name)


@contextlib.contextmanager
def connect():
    user = os.getenv("SLEAGUE_FTP_USER")
    password = os.getenv("SLEAGUE_FTP_PASSWORD")
    need(bool(user and password), "Dedicated S.LEAGUE FTPS credentials are not configured")
    ftp = ftplib.FTP_TLS(context=ssl.create_default_context(), timeout=18)
    try:
        ftp.connect(HOST, 21)
        ftp.login(user, password)
        ftp.prot_p()
        yield ftp
    finally:
        ftp.close()


def test(originals):
    # In-memory model: cannot pass on wrong docroot, anchor, drift or already-present public assets.
    stylesheet = b"public css"
    body = b"<!doctype html><html><title>Test</title>"
    def get(path):
        if path == "/" + CSS_ANCHOR:
            return 200, "text/css", stylesheet
        if path[1:] in ASSETS:
            return 404, "text/html", body
        return PUBLIC_PAGES[path], "text/html", body
    class Fake:
        files = dict(originals, **{CSS_ANCHOR: stylesheet})
        root = DEST
        def cwd(self, path):
            assert path == DEST
        def pwd(self):
            return self.root
        def retrbinary(self, method, callback):
            assert method.startswith("RETR ")
            callback(self.files[method[5:]])
    def rejected(action):
        try:
            action()
        except ValueError:
            return
        raise AssertionError("Preflight guard unexpectedly accepted drift")
    ftp = Fake()
    compare(ftp, public_base(get), originals)
    ftp.root = "/different"
    rejected(lambda: compare(ftp, stylesheet, originals))
    ftp.root = DEST
    rejected(lambda: compare(ftp, b"wrong css", originals))
    ftp.files["public/index.php"] = b"deployment drift"
    rejected(lambda: compare(ftp, stylesheet, originals))
    asset = "/" + sorted(ASSETS)[0]
    rejected(lambda: public_base(lambda p: (200, "text/css", b"existing") if p == asset else get(p)))
    print("READ-ONLY TEST OK: matched docroot, rejects drift in live data or template bytes.")


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("mode", choices=("offline", "public", "preflight"))
    mode = cli.parse_args().mode
    try:
        originals = validate_source()
        test(originals)
        if mode != "offline":
            css = public_base()
            print("PUBLIC BASELINE OK: four main routes, missing-event 404 fallback, and absent motion asset URLs.")
            print("Public CSS fingerprint:", hashlib.sha256(css).hexdigest())
            if mode == "preflight":
                with connect() as ftp:
                    compare(ftp, css, originals)
                print("FTPS PREFLIGHT OK: public stylesheet matches, and five live PHP templates match exact pre-motion bytes.")
    except Exception as exc:
        if isinstance(exc, ValueError):
            print("STOP:", exc)
        else:
            print("STOP:", type(exc).__name__)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
