import json
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ==================== 路径与日志配置 ====================
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DEFAULT_DATA_DIR = '/data' if os.path.isdir('/data') else os.path.join(PROJECT_ROOT, 'data')
DATA_DIR = os.getenv('OPS_DATA_DIR', DEFAULT_DATA_DIR)
LOG_DIR = os.getenv('OPS_LOG_DIR', os.path.join(DATA_DIR, '04-Docs'))
LOG_FILE = os.path.join(LOG_DIR, 'db_server.log')
CUSTOM_ROOMS_FILE = os.getenv(
    'OPS_CUSTOM_ROOMS_FILE',
    os.path.join(DATA_DIR, '03-Scripts', 'custom_rooms.json'),
)
DB_PORT = int(os.getenv('OPS_DB_PORT', '8088'))

logger = logging.getLogger('db-server')
logger.setLevel(logging.INFO)

if not logger.handlers:
    _fmt = logging.Formatter('[%(asctime)s] %(levelname)s %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        _fh = logging.FileHandler(LOG_FILE, encoding='utf-8')
        _fh.setLevel(logging.INFO)
        _fh.setFormatter(_fmt)
        logger.addHandler(_fh)
    except Exception as e:
        print(f'日志文件创建失败: {e}')

    _ch = logging.StreamHandler()
    _ch.setLevel(logging.INFO)
    _ch.setFormatter(_fmt)
    logger.addHandler(_ch)

lock = threading.Lock()


def read_rooms():
    if not os.path.exists(CUSTOM_ROOMS_FILE):
        return []
    try:
        with open(CUSTOM_ROOMS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception as e:
        logger.warning(f'读取 custom_rooms.json 失败，将返回空列表: {e}')
        return []


def write_rooms(rooms):
    os.makedirs(os.path.dirname(CUSTOM_ROOMS_FILE), exist_ok=True)
    with open(CUSTOM_ROOMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(rooms, f, ensure_ascii=False, indent=2)


class DBRequestHandler(BaseHTTPRequestHandler):
    def _send_cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def _send_json(self, code, payload):
        self.send_response(code)
        self._send_cors_headers()
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(payload, ensure_ascii=False).encode('utf-8'))

    def do_OPTIONS(self):
        self.send_response(200, 'ok')
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self):
        path = self.path.split('?', 1)[0]
        if path == '/health':
            self._send_json(200, {'status': 'ok', 'service': 'ops-ip-database'})
            return
        if path in ('/rooms', '/custom_rooms.json'):
            with lock:
                rooms = read_rooms()
            self._send_json(200, rooms)
            return
        self._send_json(404, {'error': 'not found'})

    def do_POST(self):
        path = self.path.split('?', 1)[0]
        try:
            content_length = int(self.headers.get('Content-Length', '0'))
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            if path == '/add_room':
                if not data.get('id'):
                    self._send_json(400, {'error': '缺少 id 字段'})
                    return
                with lock:
                    rooms = [r for r in read_rooms() if r.get('id') != data.get('id')]
                    rooms.append(data)
                    write_rooms(rooms)
                logger.info(f"add_room 成功: id={data.get('id')}")
                self._send_json(200, {'status': 'success'})

            elif path == '/delete_room':
                with lock:
                    rooms = [r for r in read_rooms() if r.get('id') != data.get('id')]
                    write_rooms(rooms)
                logger.info(f"delete_room 成功: id={data.get('id')}")
                self._send_json(200, {'status': 'success'})
            else:
                self._send_json(404, {'error': 'not found'})
        except Exception as e:
            logger.error(f'处理请求时发生错误: {e}')
            self._send_json(500, {'error': f'服务器内部错误: {str(e)}'})

    def log_message(self, format, *args):
        logger.info(f'{self.client_address[0]} - {format % args}')


if __name__ == '__main__':
    server = ThreadingHTTPServer(('0.0.0.0', DB_PORT), DBRequestHandler)
    logger.info(f'Database Server started on port {DB_PORT} (FILE={CUSTOM_ROOMS_FILE})...')
    server.serve_forever()
