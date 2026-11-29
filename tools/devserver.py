"""Static file server for visual checks: like `python3 -m http.server`, but with
caching disabled so WebKit snapshots always see the latest CSS and JS.

    python3 tools/devserver.py [port] [directory]   # defaults: 8766, extension/
"""
import functools
import http.server
import os
import sys

port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
root = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "extension")


class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()

    def log_message(self, format, *args):  # noqa: A002 (matches the base signature)
        pass


handler = functools.partial(NoCache, directory=os.path.abspath(root))
http.server.ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()
