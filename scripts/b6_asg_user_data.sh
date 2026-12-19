#!/bin/bash
set -euo pipefail

install -d -m 0755 /opt/cloud-wasm-b6

cat > /opt/cloud-wasm-b6/server.py <<'PY'
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import socket


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body = b"ok\n"
        else:
            body = (
                "Cloud Computing B6 demo\n"
                f"Instance: {socket.gethostname()}\n"
            ).encode()

        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
PY

cat > /etc/systemd/system/cloud-wasm-b6.service <<'UNIT'
[Unit]
Description=Cloud WASM B6 load-balancer demo
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 /opt/cloud-wasm-b6/server.py
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --now cloud-wasm-b6.service
