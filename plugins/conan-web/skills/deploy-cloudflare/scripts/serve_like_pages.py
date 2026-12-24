#!/usr/bin/env python3
"""Serve a static build folder roughly the way Cloudflare Pages does, for checks before deploying.

- /about serves about.html (Pages drops .html), /dir serves dir/index.html
- a missing path answers 404 with the root 404.html (404 status, not 200)
- .mjs and .wasm get correct content types (python -m http.server may not)
Not emulated: _headers, _redirects, the SPA fallback when 404.html is missing, the 308 from /x.html to /x.

Usage: python3 serve_like_pages.py <dist-or-out> [--port 8799]
Then curl the pages and open them in a browser: build-only problems (a library's worker or wasm file
missing from the output, for example) show up only here, not in the dev server.
"""
import argparse
import http.server
import io
import mimetypes
import os
import urllib.parse

mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("application/wasm", ".wasm")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--port", type=int, default=8799)
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=root, **k)

        def send_head(self):
            path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
            fs = os.path.join(root, path.lstrip("/"))
            if os.path.isfile(fs) or os.path.isfile(os.path.join(fs, "index.html")):
                return super().send_head()
            if os.path.isfile(fs.rstrip("/") + ".html"):
                self.path = urllib.parse.quote(path.rstrip("/") + ".html")
                return super().send_head()
            page = os.path.join(root, "404.html")
            body = open(page, "rb").read() if os.path.isfile(page) else b"404"
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return io.BytesIO(body)

    print(f"serving {root} at http://127.0.0.1:{args.port}")
    http.server.ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
