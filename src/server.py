import json
import csv
import threading
import os
import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

lock = threading.Lock()

# ==================== 日志配置 ====================
import logging

LOG_DIR = '/data/04-Docs'
LOG_FILE = os.path.join(LOG_DIR, 'api_server.log')
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
EXAMPLE_STATUS_REPORT = os.path.join(PROJECT_ROOT, 'examples', 'software_status_report.example.csv')

def setup_logger():
    logger = logging.getLogger('data-receiver')
    logger.setLevel(logging.INFO)

    # 文件日志（不自动删除，手动管理）
    try:
        if not os.path.exists(LOG_DIR):
            os.makedirs(LOG_DIR, exist_ok=True)
        file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        logger.addHandler(file_handler)
    except Exception as e:
        print(f"日志文件创建失败: {e}")

    # 控制台日志（docker logs 能看到）
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    # 统一格式
    formatter = logging.Formatter('[%(asctime)s] %(levelname)s %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
    for handler in logger.handlers + [console_handler]:
        handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger

logger = setup_logger()
# ==================== 日志配置结束 ====================

def get_standard_versions():
    config_path = '/data/03-Scripts/学校软件版本基准配置.txt'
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

# 智能版本号数学对比引擎
def compare_version(current, standard):
    try:
        curr_parts = [int(i) for i in current.split('.') if i.isdigit()]
        std_parts = [int(i) for i in standard.split('.') if i.isdigit()]
        
        max_len = max(len(curr_parts), len(std_parts))
        curr_parts.extend([0] * (max_len - len(curr_parts)))
        std_parts.extend([0] * (max_len - len(std_parts)))
        
        for c, s in zip(curr_parts, std_parts):
            if c > s:
                return 1  # 领先
            elif c < s:
                return -1 # 落后
        return 0 # 一模一样
    except:
        if current == standard:
            return 0
        return -1

# ==================== 下发回执日志 ====================
RECEIPT_LOG = os.path.join(LOG_DIR, 'deploy_receipts.log')

def log_receipt(pc_name, action, detail, success=True):
    """记录软件下发回执"""
    try:
        timestamp = datetime.datetime.utcnow() + datetime.timedelta(hours=8)
        time_str = timestamp.strftime('%Y-%m-%d %H:%M:%S')
        status = "成功" if success else "失败"
        line = f"[{time_str}] {status} | 电脑: {pc_name} | 操作: {action} | 详情: {detail}\n"
        with open(RECEIPT_LOG, 'a', encoding='utf-8') as f:
            f.write(line)
        logger.info(f"回执已记录: {pc_name} - {action} - {status}")
    except Exception as e:
        logger.error(f"写入回执日志失败: {e}")
# ==================== 下发回执日志结束 ====================

class SimpleHTTPRequestHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors_headers()
        self.end_headers()

    def do_GET(self):
        if self.path.split('?', 1)[0] == '/api/software-status':
            self.handle_software_status()
            return
        self.send_json(404, {"error": "not found"})

    def do_POST(self):
        # ========== 路由：下发回执接口 ==========
        if self.path == '/receipt':
            self.handle_receipt()
            return
        # ========== 路由：软件数据上报 ==========
        self.handle_software_report()

    def handle_software_status(self):
        """返回脱敏示例软件验收数据，供 OPS CENTER 前端联调展示。"""
        try:
            source_path = self.find_latest_status_report() or EXAMPLE_STATUS_REPORT
            rows = self.read_status_report(source_path)
            rooms = {}

            for row in rows:
                pc_name = row.get('电脑名称') or 'Unknown'
                software_name = row.get('软件名称') or ''
                if pc_name not in rooms:
                    rooms[pc_name] = {
                        "name": pc_name,
                        "software": {},
                        "shadowStatus": row.get('影子卫士状态') or '未上报',
                        "shadowDetail": row.get('影子卫士详情') or ''
                    }
                rooms[pc_name]["software"][software_name] = row

            self.send_json(200, {
                "status": "success",
                "source": os.path.basename(source_path),
                "rooms": list(rooms.values())
            })
        except Exception as e:
            logger.exception("读取软件验收数据失败")
            self.send_json(500, {"error": f"读取软件验收数据失败: {str(e)}"})

    def find_latest_status_report(self):
        log_dir = os.path.join(LOG_DIR, 'InstallLogs')
        if not os.path.isdir(log_dir):
            return None
        files = [
            os.path.join(log_dir, name)
            for name in os.listdir(log_dir)
            if name.startswith('软件状态总表_') and name.endswith('.csv')
        ]
        return max(files, key=os.path.getmtime) if files else None

    def read_status_report(self, path):
        with open(path, 'r', encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))

    def handle_receipt(self):
        """处理软件下发回执"""
        try:
            # 检查Content-Length
            if 'Content-Length' not in self.headers:
                self.send_json(400, {"error": "缺少Content-Length头"})
                return

            content_length = int(self.headers['Content-Length'])
            if content_length > 10240:
                self.send_json(413, {"error": "请求体过大，限制10KB"})
                return

            post_data = self.rfile.read(content_length)

            try:
                data = json.loads(post_data.decode('utf-8'))
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                self.send_json(400, {"error": f"JSON解析失败: {str(e)}"})
                return

            pc_name = data.get('ComputerName', 'Unknown')
            action = data.get('Action', 'unknown')
            detail = data.get('Detail', '')
            success = data.get('Success', True)

            log_receipt(pc_name, action, detail, success)
            self.send_json(200, {"status": "ok"})

        except Exception as e:
            logger.exception("处理回执时发生未知错误")
            self.send_json(500, {"error": f"服务器内部错误: {str(e)}"})

    def handle_software_report(self):
        """处理软件数据上报（原有逻辑，加了异常处理和日志）"""
        try:
            # 1. 检查Content-Length
            if 'Content-Length' not in self.headers:
                self.send_json(400, {"error": "缺少Content-Length头"})
                logger.warn("请求缺少Content-Length头")
                return

            content_length = int(self.headers['Content-Length'])
            if content_length > 10240:  # 限制10KB
                self.send_json(413, {"error": "请求体过大，限制10KB"})
                logger.warn(f"请求体过大: {content_length} bytes")
                return

            post_data = self.rfile.read(content_length)

            # 2. 解析JSON
            try:
                data = json.loads(post_data.decode('utf-8'))
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                self.send_json(400, {"error": f"JSON解析失败: {str(e)}"})
                logger.error(f"JSON解析失败: {str(e)}, 原始数据: {post_data[:200]}")
                return

            # 3. 验证必要字段
            if 'ComputerName' not in data:
                self.send_json(400, {"error": "缺少ComputerName字段"})
                logger.warn("请求缺少ComputerName字段")
                return

            if 'Software' not in data or not isinstance(data['Software'], dict):
                self.send_json(400, {"error": "缺少或无效的Software字段"})
                logger.warn("请求缺少或无效的Software字段")
                return

            pc_name = data.get('ComputerName', 'Unknown')
            software_data = data.get('Software', {})
            shadow_status = data.get('ShadowDefenderStatus', '未上报')
            shadow_detail = data.get('ShadowDefenderDetail', '')

            logger.info(f"收到来自 {pc_name} 的数据，软件 {len(software_data)} 项")

            # 4. 业务处理（原有的CSV写入逻辑）
            utc_now = datetime.datetime.utcnow()
            bj_time = utc_now + datetime.timedelta(hours=8)
            time_str = bj_time.strftime('%Y%m%d_%H%M')
            
            log_dir = '/data/04-Docs/InstallLogs'
            if not os.path.exists(log_dir):
                os.makedirs(log_dir, exist_ok=True)
                
            csv_path = os.path.join(log_dir, f'软件状态总表_{time_str}.csv')
            standard_versions = get_standard_versions()
            
            with lock:
                file_exists = os.path.isfile(csv_path)
                with open(csv_path, 'a', newline='', encoding='utf-8-sig') as f:
                    writer = csv.writer(f)
                    if not file_exists:
                        writer.writerow(['电脑名称', '状态', '软件名称', '当前版本', '安装日期', '💡 智能评估', '影子卫士状态', '影子卫士详情'])
                    
                    for sw_name in standard_versions.keys():
                        raw_value = software_data.get(sw_name, "未找到安装记录")
                        
                        # 解析版本和安装日期（格式：版本号|日期）
                        if isinstance(raw_value, str) and "|" in raw_value:
                            parts = raw_value.split("|", 1)
                            sw_ver = parts[0]
                            sw_date = parts[1]
                        else:
                            sw_ver = raw_value
                            sw_date = ""
                        
                        if sw_ver in ["未安装", "未找到安装记录", "", None]:
                            status = "❌"
                            eval_str = "⚫ 缺失 (需下发安装)"
                            sw_ver_str = "未找到安装记录"
                        else:
                            cmp_result = compare_version(sw_ver, standard_versions[sw_name])
                            
                            if cmp_result == 1:
                                status = "✅"
                                eval_str = "🌟 版本领先"
                                sw_ver_str = sw_ver
                            elif cmp_result == 0:
                                status = "✅"
                                eval_str = "⚪ 版本达标"
                                sw_ver_str = sw_ver
                            else:
                                status = "⚠️"
                                eval_str = f"🔴 版本落后 (需更新至 {standard_versions[sw_name]})"
                                sw_ver_str = sw_ver
                            
                        writer.writerow([pc_name, status, sw_name, sw_ver_str, sw_date, eval_str, shadow_status, shadow_detail])

            logger.info(f"写入CSV成功: {pc_name}，软件 {len(software_data)} 项")
            
            self.send_json(200, {"status": "success"})

        except Exception as e:
            logger.exception("处理请求时发生未知错误")
            self.send_json(500, {"error": f"服务器内部错误: {str(e)}"})

    def send_json(self, code, obj):
        """发送JSON响应的辅助方法"""
        self.send_response(code)
        self.send_cors_headers()
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(obj, ensure_ascii=False).encode('utf-8'))

    def send_cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    # 隐藏默认的控制台日志（我们用自己的logger）
    def log_message(self, format, *args):
        logger.info(f"{self.client_address[0]} - {format % args}")

if __name__ == '__main__':
    server = ThreadingHTTPServer(('0.0.0.0', 8081), SimpleHTTPRequestHandler)
    logger.info("Receiver started on port 8081...")
    print("Receiver started on port 8081...")
    server.serve_forever()
