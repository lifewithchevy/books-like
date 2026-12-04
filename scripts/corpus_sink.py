#!/usr/bin/env python3
"""A throwaway local sink so a browser page can hand me a book corpus.

Why this exists: the reader corpora live on goodreads.com and can only be read from
inside a signed-in browser, but every scoring decision belongs in Python where it is
reproducible and reviewable. Returning 400KB of quotes through a tool result would
cost a fortune in context and would not survive the session. So the page POSTs the
text here and it lands in booky/research/corpus/<slug>.txt, once, and every later run
is offline.

Binds to 127.0.0.1 only, accepts text/plain POSTs, writes nothing outside
booky/research/corpus, and refuses a slug that is not plain lowercase and dashes.
Run it, do the browser pass, then stop it. It is not a service.

    python3 scripts/corpus_sink.py            # serves on 127.0.0.1:8765
"""

import http.server
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(REPO, "booky", "research", "corpus")
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")
MAX = 8 * 1024 * 1024


class Sink(http.server.BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "content-type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_POST(self):
        slug = self.path.lstrip("/")
        if not SLUG.match(slug):
            self.send_response(400)
            self._cors()
            self.end_headers()
            self.wfile.write(b"bad slug")
            return
        n = int(self.headers.get("content-length") or 0)
        if n <= 0 or n > MAX:
            self.send_response(413)
            self._cors()
            self.end_headers()
            return
        body = self.rfile.read(n)
        os.makedirs(DEST, exist_ok=True)
        path = os.path.join(DEST, slug + ".txt")
        with open(path, "wb") as f:
            f.write(body)
        print(f"  wrote {slug}.txt  {n:,} bytes", flush=True)
        self.send_response(200)
        self._cors()
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    os.makedirs(DEST, exist_ok=True)
    print(f"corpus sink on 127.0.0.1:{port} -> {DEST}", flush=True)
    http.server.HTTPServer(("127.0.0.1", port), Sink).serve_forever()
