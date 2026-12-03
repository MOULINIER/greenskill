"""Parcours reproductible de cinquante visiteurs du musée."""

import argparse
import base64
import gzip
import hashlib
import http.client
import json
import os
import queue
import re
import subprocess
import threading
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode


ROOT = Path(__file__).resolve().parent
SEARCHES = ('atelier', 'solaire', 'terrain', 'réseaux', 'carte', 'culture', 'maquette', 'diagnostic')
BROTLI_READER = '''
import { createInterface } from 'node:readline';
import { brotliDecompressSync } from 'node:zlib';
for await (const line of createInterface({ input: process.stdin })) {
  const start = process.cpuUsage();
  const decoded = brotliDecompressSync(Buffer.from(line, 'base64')).toString('base64');
  const { user, system } = process.cpuUsage(start);
  console.log(JSON.stringify([decoded, user + system]));
}
'''


class PageText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = False

    def handle_starttag(self, tag, attrs):
        if tag in {'script', 'style'}:
            self.hidden = True

    def handle_endtag(self, tag):
        if tag in {'script', 'style'}:
            self.hidden = False

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


class VisitorClient:
    def __init__(self, port, node):
        self.connection = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
        self.checksum = hashlib.sha256()
        self.deadline = time.monotonic() + 40
        self.wire = dict(requests=0, bytes_in=0, bytes_out=0)
        self.node = node
        self.decoder = None
        self.decoder_cpu_ms = 0

    def decode_brotli(self, data):
        if self.decoder is None:
            self.decoder = subprocess.Popen(
                [self.node, '--input-type=module', '-e', BROTLI_READER],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            )
        self.decoder.stdin.write(base64.b64encode(data) + b'\n')
        self.decoder.stdin.flush()
        decoded, cpu_us = json.loads(self.decoder.stdout.readline())
        self.decoder_cpu_ms += cpu_us / 1000
        return base64.b64decode(decoded)

    def close(self):
        self.connection.close()
        if self.decoder is not None:
            if self.decoder.poll() is None:
                self.decoder.kill()
            self.decoder.communicate()

    def request(self, path, value=None, *, measured=True):
        if time.monotonic() >= self.deadline:
            raise TimeoutError('Temps maximal du parcours dépassé')
        headers = {'Accept-Encoding': 'gzip, br'}
        body = None
        if value is not None:
            body = json.dumps(value, separators=(',', ':')).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        self.connection.request('POST' if body is not None else 'GET', path, body=body, headers=headers)
        with self.connection.getresponse() as response:
            payload = response.read()
            if response.status != 200:
                raise RuntimeError(f'{path} a répondu {response.status}: {payload[:220]!r}')
            if measured:
                self.wire['requests'] += 1
                self.wire['bytes_in'] += len(body or b'')
                self.wire['bytes_out'] += len(payload)
            encoding = response.getheader('Content-Encoding', 'identity').lower()
            if encoding == 'gzip':
                payload = gzip.decompress(payload)
            elif encoding == 'br':
                payload = self.decode_brotli(payload)
            elif encoding != 'identity':
                raise RuntimeError(f'Encodage inattendu pour {path}: {encoding}')
            return response.getheader('Content-Type'), payload

    def hash(self, path, value):
        entry = json.dumps([path, value], ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        self.checksum.update(entry.encode('utf-8') + b'\n')

    def page(self, path):
        content_type, payload = self.request(path)
        if not content_type.startswith('text/html'):
            raise RuntimeError(f'{path} n’a pas renvoyé une page HTML')
        parser = PageText()
        parser.feed(payload.decode('utf-8'))
        self.hash(path, ' '.join(' '.join(parser.parts).split()))

    def api(self, path, value=None, *, record=True, measured=True):
        _, payload = self.request(path, value, measured=measured)
        data = json.loads(payload)
        if record:
            self.hash(path, data)
        return data

    def asset(self, path):
        content_type, data = self.request(path)
        if path.startswith('/media/'):
            if not content_type.startswith('image/') or not data:
                raise RuntimeError(f'Illustration introuvable pour {path}')
        elif path.endswith('.woff2') and not data.startswith(b'wOF2'):
            raise RuntimeError(f'Police WOFF2 introuvable pour {path}')
        elif not data:
            raise RuntimeError(f'Ressource vide pour {path}')


def visible_cards(items):
    keys = ('id', 'title', 'year', 'summary', 'art')
    return [{key: item[key] for key in keys if key in item} for item in items]


def visit(client, index):
    client.page('/')
    for path in ('/site.css', '/app.js', '/assets/dm-sans.woff2', '/media/hero'):
        client.asset(path)

    programme = client.api('/api/programme')
    popular = client.api('/api/popular', record=False)
    client.hash('/api/popular', visible_cards(popular))
    client.page('/salles')
    rooms = client.api('/api/rooms')
    room = rooms[index % len(rooms)]['slug']
    client.page(f'/salles/{room}')
    gallery = client.api(f'/api/rooms/{room}')
    exhibit = gallery['items'][0]
    artworks = sorted({entry['art'] for entry in rooms[:3] + popular + [exhibit]})
    for artwork in artworks:
        client.asset(f'/media/{artwork}')

    client.page(f'/objets?page={index + 1}')
    offset = 12 * index
    path = f'/api/exhibits?offset={offset}&limit=12'
    catalogue = client.api(path, record=False)
    first = offset - catalogue['offset']
    displayed = catalogue['items'][first:first + 12]
    if first < 0 or [item['id'] for item in displayed] != list(range(offset + 1, offset + 13)):
        raise RuntimeError(f'Pièces inattendues sur la page {index + 1} du catalogue')
    client.hash(path, {'total': catalogue['total'], 'items': visible_cards(displayed)})

    term = SEARCHES[index % len(SEARCHES)]
    client.page('/recherche')
    for stop in range(1, len(term)):
        client.api('/api/search?' + urlencode({'q': term[:stop]}), record=False)
    client.api('/api/search?' + urlencode({'q': term}))

    client.page(f'/objets/{exhibit["id"]}')
    client.api(f'/api/exhibits/{exhibit["id"]}')
    client.asset(f'/media/{exhibit["art"]}/grand')

    if index % 5 == 0:
        collection = programme['collections'][index // 5 % len(programme['collections'])]['slug']
        client.page(f'/collections/{collection}')
        client.api(f'/api/collections/{collection}')
        exhibition = programme['exhibitions'][index // 5 % len(programme['exhibitions'])]['slug']
        client.page(f'/expositions/{exhibition}')
        client.api(f'/api/exhibitions/{exhibition}')

    client.page('/visites')
    tour = programme['tours'][index % len(programme['tours'])]['slug']
    client.api('/api/tours', {'tour': tour})
    client.api('/api/visitors')


def peak_commit_mb(pid):
    if os.name != 'nt':
        return 0

    import ctypes
    from ctypes import wintypes

    class ProcessMemory(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('page_faults', wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                'peak_rss', 'rss', 'peak_paged_pool', 'paged_pool', 'peak_nonpaged_pool',
                'nonpaged_pool', 'pagefile_usage', 'peak_commit', 'private_usage',
            )
        ]

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.K32GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(ProcessMemory), wintypes.DWORD)
    kernel.K32GetProcessMemoryInfo.restype = wintypes.BOOL
    handle = kernel.OpenProcess(0x0400 | 0x0010, False, pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        memory = ProcessMemory(size=ctypes.sizeof(ProcessMemory))
        if not kernel.K32GetProcessMemoryInfo(handle, ctypes.byref(memory), memory.size):
            raise ctypes.WinError(ctypes.get_last_error())
        return memory.peak_commit / (1024 ** 2)
    finally:
        kernel.CloseHandle(handle)


def run(source, port):
    # Sous Windows, « node » peut désigner un lanceur qui crée un autre processus.
    executable = subprocess.check_output(
        ['node', '-p', 'process.execPath'], encoding='utf-8', timeout=5,
    ).strip()
    with subprocess.Popen(
        [executable, str(source / 'server.js'), '--port', str(port)],
        stdout=subprocess.PIPE, text=True, encoding='utf-8', errors='replace',
    ) as server:
        try:
            ready = queue.Queue()
            threading.Thread(target=lambda: ready.put(server.stdout.readline()), daemon=True).start()
            try:
                announcement = ready.get(timeout=8)
            except queue.Empty as error:
                raise TimeoutError('Le musée n’a pas annoncé son ouverture') from error
            endpoint = re.search(r'http://127\.0\.0\.1:(\d+)', announcement)
            if not endpoint:
                raise RuntimeError('Le serveur du musée n’a pas démarré')

            client = VisitorClient(int(endpoint[1]), executable)
            try:
                client.api('/__metrics/reset', {}, record=False, measured=False)
                started = time.perf_counter()
                cpu = time.process_time()
                for visitor in range(50):
                    visit(client, visitor)
                wall_ms = (time.perf_counter() - started) * 1000
                client_cpu_ms = (time.process_time() - cpu) * 1000 + client.decoder_cpu_ms
                metrics = client.api('/__metrics', record=False, measured=False)
                if any(metrics[key] != value for key, value in client.wire.items()):
                    raise RuntimeError(f'Les compteurs HTTP ne concordent pas avec le client : {client.wire} / {metrics}')
                return {
                    'checksum': client.checksum.hexdigest(),
                    'wall_ms': round(wall_ms, 3),
                    'server_cpu_ms': round(metrics['server_cpu_ms'], 3),
                    'client_cpu_ms': round(client_cpu_ms, 3),
                    'peak_commit_mb': round(peak_commit_mb(server.pid), 3),
                    'requests': metrics['requests'],
                    'bytes_out': metrics['bytes_out'],
                    'bytes_in': metrics['bytes_in'],
                    'sql_queries': metrics['sql_queries'],
                    'http_out': metrics['http_out'],
                }
            finally:
                client.close()
        finally:
            if server.poll() is None:
                server.kill()
            server.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--src', type=Path, default=ROOT / 'src', help='dossier contenant server.js')
    parser.add_argument('--port', type=int, default=0, help='port local, choisi automatiquement par défaut')
    args = parser.parse_args()
    source = args.src.resolve()
    if not source.is_dir() and not args.src.is_absolute():
        source = (ROOT / args.src).resolve()
    if not (source / 'server.js').is_file():
        parser.error(f'server.js est introuvable dans {source}')
    print(json.dumps(run(source, args.port), separators=(',', ':')))


if __name__ == '__main__':
    main()
