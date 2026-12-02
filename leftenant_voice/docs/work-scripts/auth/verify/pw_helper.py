"""Serve the page-test password to the browser's own origin test, so it never enters a transcript."""
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PASSWORD = Path(sys.argv[2]).read_bytes().split(b"\n", 1)[0].removesuffix(b"\r")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(PASSWORD)))
        self.end_headers()
        self.wfile.write(PASSWORD)

    def log_message(self, *args):
        pass


HTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
