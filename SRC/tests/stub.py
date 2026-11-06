"""Every upstream the gateway routes to, as one stub that says who it is.

Run by run.sh inside a throwaway container on a throwaway network, aliased
os-api, web-static, broker, snmp and scan-api, with the relay's socket folder
mounted at /run/apk-frames. Each listener answers with `X-Stub-Upstream: <name>`
and a JSON body `{"upstream", "method", "path"}` so check.py can say which
backend a request reached and with what path. Stdlib only.

os-api answers 404 for any path containing `/unsaved` (a project never saved on
this node), so the read-back fallback to web-static is exercised.
"""
import json
import os
import socket
import socketserver
import struct
import threading
from http.server import BaseHTTPRequestHandler

TCP = {'os-api': 8080, 'web-static': 80, 'broker': 9001, 'snmp': 8140,
       # Storage-Portal is :80 in production; the test re-points it here
       # (APK_FILES_UPSTREAM) so it is told apart from web-static.
       'storage-portal': 8081, 'bim': 8150,
       # the BIM library app's own port (DATABASE.server.BIM :8160), same container
       'bim-library': 8160}
SOCKETS = {'frames': 'frames.sock', 'node': 'node.sock', 'aes67': 'aes67.sock'}
SOCKET_DIR = '/run/apk-frames'
FASTCGI_PORT = 9000


def handler_for(name):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def answer(self):
            length = int(self.headers.get('Content-Length') or 0)
            if length:
                self.rfile.read(length)
            status = 404 if name == 'os-api' and '/unsaved' in self.path else 200
            body = json.dumps({'upstream': name, 'method': self.command,
                               'path': self.path}).encode()
            self.send_response(status)
            self.send_header('X-Stub-Upstream', name)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(body)

        do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = do_OPTIONS = answer

        def address_string(self):
            return name

        def log_message(self, *args):
            pass
    return Handler


class TCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


class UnixServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


def fastcgi_params(data):
    params, i = {}, 0
    while i < len(data):
        lengths = []
        for _ in range(2):
            if data[i] < 128:
                lengths.append(data[i]); i += 1
            else:
                lengths.append(struct.unpack('>I', data[i:i + 4])[0] & 0x7fffffff); i += 4
        k, v = lengths
        params[data[i:i + k].decode()] = data[i + k:i + k + v].decode(errors='replace')
        i += k + v
    return params


def fastcgi_record(kind, request_id, content):
    return struct.pack('>BBHHBB', 1, kind, request_id, len(content), 0, 0) + content


class FastCGI(socketserver.BaseRequestHandler):
    """Just enough of a FastCGI responder: read PARAMS and STDIN, answer once."""

    def handle(self):
        stream = self.request.makefile('rb')
        raw_params, request_id = b'', 1
        while True:
            header = stream.read(8)
            if len(header) < 8:
                return
            _, kind, request_id, length, padding, _ = struct.unpack('>BBHHBB', header)
            content = stream.read(length)
            stream.read(padding)
            if kind == 4:
                raw_params += content
            elif kind == 5 and length == 0:
                break
        params = fastcgi_params(raw_params)
        body = json.dumps({'upstream': 'scan-api',
                           'method': params.get('REQUEST_METHOD'),
                           'path': params.get('SCRIPT_NAME'),
                           'script': params.get('SCRIPT_FILENAME')}).encode()
        out = (b'Status: 200 OK\r\nContent-Type: application/json\r\n'
               b'X-Stub-Upstream: scan-api\r\n\r\n' + body)
        self.request.sendall(fastcgi_record(6, request_id, out)
                             + fastcgi_record(6, request_id, b'')
                             + fastcgi_record(3, request_id, b'\0' * 8))


class FastCGIServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def serve(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()


def main():
    for name, port in TCP.items():
        serve(TCPServer(('0.0.0.0', port), handler_for(name)))
    os.makedirs(SOCKET_DIR, exist_ok=True)
    for name, filename in SOCKETS.items():
        path = os.path.join(SOCKET_DIR, filename)
        if os.path.exists(path):
            os.unlink(path)
        serve(UnixServer(path, handler_for(name)))
        os.chmod(path, 0o666)
    serve(FastCGIServer(('0.0.0.0', FASTCGI_PORT), FastCGI))
    print('stub: ready', flush=True)
    threading.Event().wait()


if __name__ == '__main__':
    main()
