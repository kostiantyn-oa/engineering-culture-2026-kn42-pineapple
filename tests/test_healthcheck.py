import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from tools.healthcheck import EXIT_OK, EXIT_UNHEALTHY, EXIT_USAGE, check, main


def make_handler(code: int):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(code)
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *args):
            pass

    return Handler


@pytest.fixture
def serve():
    servers = []

    def start(code: int) -> str:
        server = HTTPServer(("127.0.0.1", 0), make_handler(code))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_port}"

    yield start

    for server in servers:
        server.shutdown()
        server.server_close()


def dead_url() -> str:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return f"http://127.0.0.1:{sock.getsockname()[1]}"


def test_live_service_gives_zero(serve):
    assert main([serve(200)]) == EXIT_OK


def test_service_answering_500_gives_nonzero(serve):
    assert main([serve(500)]) == EXIT_UNHEALTHY


def test_dead_port_gives_nonzero_without_traceback(capsys):
    assert main([dead_url(), "--timeout", "1"]) == EXIT_UNHEALTHY
    assert "не відповідає" in capsys.readouterr().err


def test_health_path_is_appended_by_the_script(serve):
    alive, message = check(serve(200) + "/")

    assert alive
    assert message.endswith("/health: 200")


def test_non_http_address_is_refused():
    assert main(["file:///etc/passwd"]) == EXIT_USAGE
