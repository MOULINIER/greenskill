import sys
from statistics import median
from time import perf_counter_ns
from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from socket import IPPROTO_TCP, TCP_NODELAY
from threading import Thread
from time import sleep


class ServiceHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self):
        super().setup()
        self.connection.setsockopt(IPPROTO_TCP, TCP_NODELAY, 1)

    def do_POST(self):
        if self.path != "/water-quality":
            self.send_error(404)
            return
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        sleep(0.002)
        self.send_payload({spot: (17 * spot) % 123 for spot in request["spots"]})

    def send_payload(self, payload):
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format, *args):
        pass


@contextmanager
def local_service():
    with ThreadingHTTPServer(("127.0.0.1", 0), ServiceHandler) as server:
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        worker.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            worker.join()


def kernel(port, spots):
    reports = {}
    connection = HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        for spot in spots:
            connection.request("POST", "/water-quality", json.dumps({"spots": [spot]}))
            reports.update(json.load(connection.getresponse()))
    finally:
        connection.close()
    return reports


def checksum(result):
    return sum(int(spot) * score for spot, score in result.items())


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    with local_service() as port:
        inputs = (port, list(range(100, 100 + size)))
        samples = []
        for iteration in range(10):
            start = perf_counter_ns()
            result = kernel(*inputs)
            elapsed = perf_counter_ns() - start
            if iteration >= 3:
                samples.append(elapsed)
            if iteration < 9:
                del result

        print(f"checksum={checksum(result):x}")
        print(f"kernel_ns={median(samples)}")


if __name__ == "__main__":
    main()
