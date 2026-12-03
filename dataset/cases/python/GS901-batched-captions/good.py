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
from zlib import crc32


class ServiceHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self):
        super().setup()
        self.connection.setsockopt(IPPROTO_TCP, TCP_NODELAY, 1)

    def do_POST(self):
        if self.path != "/v1/completions":
            self.send_error(404)
            return
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        sleep(0.002)
        choices = [
            {"text": " ".join(prompt.split()[:request["max_tokens"]])}
            for prompt in request["prompt"]
        ]
        self.send_payload({"choices": choices})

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


def complete(connection, prompts):
    payload = {"prompt": prompts, "max_tokens": 6}
    connection.request("POST", "/v1/completions", json.dumps(payload))
    response = json.load(connection.getresponse())
    return [choice["text"] for choice in response["choices"]]


def caption_prompt(exhibit):
    return f"{exhibit[0]} opened in {exhibit[1]} in the {exhibit[2]} gallery"


def kernel(port, exhibits):
    prompts = [caption_prompt(exhibit) for exhibit in exhibits]
    missing = list(dict.fromkeys(prompts))
    caption_cache = {}
    if missing:
        connection = HTTPConnection("127.0.0.1", port, timeout=3)
        try:
            captions = complete(connection, missing)
        finally:
            connection.close()
        caption_cache.update(zip(missing, captions, strict=True))
    return [caption_cache[prompt] for prompt in prompts]


def checksum(result):
    return sum(crc32(caption.encode("utf-8")) for caption in result)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    with local_service() as port:
        collection = (
            ("Ocean observatory", 2038, "Exploration"),
            ("Tidal turbine", 2024, "Energy"),
            ("Dune rover", 2032, "Robotics"),
            ("Coral nursery", 2044, "Ocean"),
        )
        exhibits = [collection[i % len(collection)] for i in range(size)]
        inputs = (port, exhibits)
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
