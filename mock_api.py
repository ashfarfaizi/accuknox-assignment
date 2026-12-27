"""Local mock API so every task can run offline: python mock_api.py"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

DATA = Path(__file__).parent / "sample_data"
ROUTES = {"/books": DATA / "books.json", "/scores": DATA / "scores.json"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        source = ROUTES.get(urlsplit(self.path).path)
        body = source.read_bytes() if source else b'{"error": "not found"}'
        self.send_response(200 if source else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Mock API on http://127.0.0.1:8000 (/books, /scores)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
