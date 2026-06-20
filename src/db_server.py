import json
import threading
import os
import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

# ==================== 日志配置 ====================
import logging

LOG_DIR = os.environ.get('OPS_LOG_DIR', '/data/04-Docs')
LOG_FILE = os.path.join(LOG_DIR, 'api_server.log')

logger = logging.getLogger('db-server')
logger.setLevel(logging.INFO)

try:
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR, exist_ok=True)
    _fh = logging.FileHandler(LOG_FILE, encoding='utf-8')
    _fh.setLevel(logging.INFO)
    logger.addHandler(_fh)
except Exception as e:
    print(f"日志文件创建失败: {e}")

_ch = logging.StreamHandler()
_ch.setLevel(logging.INFO)
_fmt = logging.Formatter('[%(asctime)s] %(levelname)s %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
for _h in logger.handlers + [_ch]:
    _h.setFormatter(_fmt)
logger.addHandler(_ch)
# ==================== 日志配置结束 ====================

lock = threading.Lock()

class DBRequestHandler(BaseHTTPRequestHandler):
    def _send_cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def do_OPTIONS(self):
        self.send_response(200, "ok")
        self._send_cors_headers()
        self.end_headers()

    def do_POST(self):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            custom_file = '/data/03-Scripts/custom_rooms.json'

            if self.path == '/add_room':
                with lock:
                    rooms = []
                    if os.path.exists(custom_file):
                        try:
                            with open(custom_file, 'r', encoding='utf-8') as f:
                                rooms = json.load(f)
                        except Exception as e:
                            logger.warning(f"读取 custom_rooms.json 失败，将使用空列表: {e}")
                            rooms = []
                    rooms = [r for r in rooms if r.get('id') != data.get('id')]
                    rooms.append(data)
                    with open(custom_file, 'w', encoding='utf-8') as f:
                        json.dump(rooms, f, ensure_ascii=False, indent=2)
                
                logger.info(f"add_room 成功: id={data.get('id')}")
                self.send_response(200)
                self._send_cors_headers()
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"status":"success"}')

            elif self.path == '/delete_room':
                with lock:
                    if os.path.exists(custom_file):
                        try:
                            with open(custom_file, 'r', encoding='utf-8') as f:
                                rooms = json.load(f)
                            rooms = [r for r in rooms if r.get('id') != data.get('id')]
                            with open(custom_file, 'w', encoding='utf-8') as f:
                                json.dump(rooms, f, ensure_ascii=False, indent=2)
                            logger.info(f"delete_room 成功: id={data.get('id')}")
                        except Exception as e:
                            logger.error(f"delete_room 操作失败: {e}")
                
                self.send_response(200)
                self._send_cors_headers()
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"status":"success"}')
            else:
                self.send_response(404)
                self.end_headers()
        except Exception as e:
            logger.error(f"处理请求时发生错误: {e}")
            self.send_response(500)
            self._send_cors_headers()
            self.end_headers()

if __name__ == '__main__':
    # 🌟 改为 8088 端口，完美避开 8082 和 8083
    server = HTTPServer(('0.0.0.0', 8088), DBRequestHandler)
    logger.info("Database Server started on port 8088...")
    print("Database Server started on port 8088...")
    server.serve_forever()
