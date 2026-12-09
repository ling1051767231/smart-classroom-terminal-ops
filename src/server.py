import csv
import datetime
import json
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

lock = threading.Lock()

# ==================== 路径与日志配置 ====================
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DEFAULT_DATA_DIR = '/data' if os.path.isdir('/data') else os.path.join(PROJECT_ROOT, 'data')
DATA_DIR = os.getenv('OPS_DATA_DIR', DEFAULT_DATA_DIR)
LOG_DIR = os.getenv('OPS_LOG_DIR', os.path.join(DATA_DIR, '04-Docs'))
LOG_FILE = os.path.join(LOG_DIR, 'api_server.log')
BASELINE_FILE = os.getenv(
    'OPS_BASELINE_FILE',
    os.path.join(DATA_DIR, '03-Scripts', '学校软件版本基准配置.txt'),
)
EXAMPLE_BASELINE_FILE = os.path.join(PROJECT_ROOT, 'examples', 'software_baseline.example.txt')
EXAMPLE_STATUS_REPORT = os.path.join(PROJECT_ROOT, 'examples', 'software_status_report.example.csv')
RECEIVER_PORT = int(os.getenv('OPS_RECEIVER_PORT', '8081'))


def now_beijing():
    tz_bj = datetime.timezone(datetime.timedelta(hours=8))
    return datetime.datetime.now(tz_bj)


def setup_logger():
    logger = logging.getLogger('data-receiver')
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return logger

    formatter = logging.Formatter('[%(asctime)s] %(levelname)s %(message)s', datefmt='%Y-%m-%d %H:%M:%S')

    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception as e:
        print(f"日志文件创建失败: {e}")

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger


logger = setup_logger()
# ==================== 日志配置结束 ====================


def get_standard_versions():
    config_path = BASELINE_FILE if os.path.isfile(BASELINE_FILE) else EXAMPLE_BASELINE_FILE
    versions = {}
    if not os.path.isfile(config_path):
        return versions
    try:
        with open(config_path, 'r', encoding='utf-8-sig') as f:
            lines = f.readlines()
    except UnicodeDecodeError:
        with open(config_path, 'r', encoding='gbk') as f:
            lines = f.readlines()

    for line in lines:
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if '=' in line:
            key, val = line.split('=', 1)
            versions[key.strip()] = val.strip()
    return versions


def compare_version(current, standard):
    """智能版本号数学对比引擎：返回 1(领先) / 0(达标) / -1(落后)。"""
    try:
        curr_parts = [int(i) for i in current.split('.') if i.isdigit()]
        std_parts = [int(i) for i in standard.split('.') if i.isdigit()]

        max_len = max(len(curr_parts), len(std_parts))
        curr_parts.extend([0] * (max_len - len(curr_parts)))
        std_parts.extend([0] * (max_len - len(std_parts)))

        for c, s in zip(curr_parts, std_parts):
            if c > s:
                return 1
            if c < s:
                return -1
        return 0
    except Exception:
        return 0 if current == standard else -1


# ==================== 下发回执日志 ====================
RECEIPT_LOG = os.path.join(LOG_DIR, 'deploy_receipts.log')


def log_receipt(pc_name, action, detail, success=True):
    """记录软件下发回执"""
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        time_str = now_beijing().strftime('%Y-%m-%d %H:%M:%S')
        status = '成功' if success else '失败'
        line = f"[{time_str}] {status} | 电脑: {pc_name} | 操作: {action} | 详情: {detail}\n"
        with open(RECEIPT_LOG, 'a', encoding='utf-8') as f:
            f.write(line)
        logger.info(f"回执已记录: {pc_name} - {action} - {status}")
    except Exception as e:
        logger.error(f"写入回执日志失败: {e}")


# ==================== HTTP 服务 ====================
class SimpleHTTPRequestHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors_headers()
        self.end_headers()

    def do_GET(self):
        path = self.path.split('?', 1)[0]
        if path == '/health':
            self.send_json(200, {'status': 'ok', 'service': 'ops-data-receiver'})
            return
        if path == '/api/software-status':
            self.handle_software_status()
            return
        self.send_json(404, {'error': 'not found'})

    def do_POST(self):
        path = self.path.split('?', 1)[0]
        if path == '/receipt':
            self.handle_receipt()
            return
        self.handle_software_report()

    def handle_software_status(self):
        """返回软件验收数据，优先读取最新上报 CSV，否则回退到脱敏示例报表。"""
        try:
            source_path = self.find_latest_status_report() or EXAMPLE_STATUS_REPORT
            rows = self.read_status_report(source_path)
            rooms = {}

            for row in rows:
                pc_name = row.get('电脑名称') or 'Unknown'
                software_name = row.get('软件名称') or ''
                if pc_name not in rooms:
                    rooms[pc_name] = {
                        'name': pc_name,
                        'software': {},
                        'shadowStatus': row.get('影子卫士状态') or '未上报',
                        'shadowDetail': row.get('影子卫士详情') or '',
                    }
                rooms[pc_name]['software'][software_name] = row

            self.send_json(
                200,
                {
                    'status': 'success',
                    'source': os.path.basename(source_path),
                    'rooms': list(rooms.values()),
                },
            )
        except Exception as e:
            logger.exception('读取软件验收数据失败')
            self.send_json(500, {'error': f'读取软件验收数据失败: {str(e)}'})

    def find_latest_status_report(self):
        install_log_dir = os.path.join(LOG_DIR, 'InstallLogs')
        if not os.path.isdir(install_log_dir):
            return None
        files = [
            os.path.join(install_log_dir, name)
            for name in os.listdir(install_log_dir)
            if name.startswith('软件状态总表_') and name.endswith('.csv')
        ]
        return max(files, key=os.path.getmtime) if files else None

    def read_status_report(self, path):
        with open(path, 'r', encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))

    def handle_receipt(self):
        """处理软件下发回执"""
        try:
            if 'Content-Length' not in self.headers:
                self.send_json(400, {'error': '缺少Content-Length头'})
                return

            content_length = int(self.headers['Content-Length'])
            if content_length > 10240:
                self.send_json(413, {'error': '请求体过大，限制10KB'})
                return

            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode('utf-8'))
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                self.send_json(400, {'error': f'JSON解析失败: {str(e)}'})
                return

            pc_name = data.get('ComputerName', 'Unknown')
            action = data.get('Action', 'unknown')
            detail = data.get('Detail', '')
            success = data.get('Success', True)

            log_receipt(pc_name, action, detail, success)
            self.send_json(200, {'status': 'ok'})
        except Exception as e:
            logger.exception('处理回执时发生未知错误')
            self.send_json(500, {'error': f'服务器内部错误: {str(e)}'})

    def handle_software_report(self):
        """处理 Scout 客户端上报的软件版本与影子卫士状态"""
        try:
            if 'Content-Length' not in self.headers:
                self.send_json(400, {'error': '缺少Content-Length头'})
                logger.warning('请求缺少Content-Length头')
                return

            content_length = int(self.headers['Content-Length'])
            if content_length > 10240:
                self.send_json(413, {'error': '请求体过大，限制10KB'})
                logger.warning(f'请求体过大: {content_length} bytes')
                return

            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode('utf-8'))
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                self.send_json(400, {'error': f'JSON解析失败: {str(e)}'})
                logger.error(f'JSON解析失败: {str(e)}, 原始数据: {post_data[:200]}')
                return

            if 'ComputerName' not in data:
                self.send_json(400, {'error': '缺少ComputerName字段'})
                logger.warning('请求缺少ComputerName字段')
                return

            if 'Software' not in data or not isinstance(data['Software'], dict):
                self.send_json(400, {'error': '缺少或无效的Software字段'})
                logger.warning('请求缺少或无效的Software字段')
                return

            pc_name = data.get('ComputerName', 'Unknown')
            software_data = data.get('Software', {})
            shadow_status = data.get('ShadowDefenderStatus', '未上报')
            shadow_detail = data.get('ShadowDefenderDetail', '')

            logger.info(f'收到来自 {pc_name} 的数据，软件 {len(software_data)} 项')

            time_str = now_beijing().strftime('%Y%m%d_%H%M')
            install_log_dir = os.path.join(LOG_DIR, 'InstallLogs')
            os.makedirs(install_log_dir, exist_ok=True)

            csv_path = os.path.join(install_log_dir, f'软件状态总表_{time_str}.csv')
            standard_versions = get_standard_versions()

            with lock:
                file_exists = os.path.isfile(csv_path)
                with open(csv_path, 'a', newline='', encoding='utf-8-sig') as f:
                    writer = csv.writer(f)
                    if not file_exists:
                        writer.writerow(
                            ['电脑名称', '状态', '软件名称', '当前版本', '安装日期', '💡 智能评估', '影子卫士状态', '影子卫士详情']
                        )

                    for sw_name, std_ver in standard_versions.items():
                        raw_value = software_data.get(sw_name, '未找到安装记录')

                        if isinstance(raw_value, str) and '|' in raw_value:
                            sw_ver, sw_date = raw_value.split('|', 1)
                        else:
                            sw_ver, sw_date = raw_value, ''

                        if sw_ver in ['未安装', '未找到安装记录', '', None]:
                            status = '❌'
                            eval_str = '⚫ 缺失 (需下发安装)'
                            sw_ver_str = '未找到安装记录'
                        else:
                            cmp_result = compare_version(sw_ver, std_ver)
                            if cmp_result == 1:
                                status = '✅'
                                eval_str = '🌟 版本领先'
                                sw_ver_str = sw_ver
                            elif cmp_result == 0:
                                status = '✅'
                                eval_str = '⚪ 版本达标'
                                sw_ver_str = sw_ver
                            else:
                                status = '⚠️'
                                eval_str = f'🔴 版本落后 (需更新至 {std_ver})'
                                sw_ver_str = sw_ver

                        writer.writerow(
                            [pc_name, status, sw_name, sw_ver_str, sw_date, eval_str, shadow_status, shadow_detail]
                        )

            logger.info(f'写入CSV成功: {pc_name}，软件 {len(software_data)} 项')
            self.send_json(200, {'status': 'success'})
        except Exception as e:
            logger.exception('处理请求时发生未知错误')
            self.send_json(500, {'error': f'服务器内部错误: {str(e)}'})

    def send_json(self, code, obj):
        self.send_response(code)
        self.send_cors_headers()
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(obj, ensure_ascii=False).encode('utf-8'))

    def send_cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def log_message(self, format, *args):
        logger.info(f'{self.client_address[0]} - {format % args}')


if __name__ == '__main__':
    server = ThreadingHTTPServer(('0.0.0.0', RECEIVER_PORT), SimpleHTTPRequestHandler)
    logger.info(f'Receiver started on port {RECEIVER_PORT} (DATA_DIR={DATA_DIR})...')
    server.serve_forever()
