"""OPS CENTER AI 排障代理服务（FastAPI）

设计目标：
1. 前端不直接请求 Dify，避免在浏览器源码中暴露 DIFY_API_KEY。
2. 当配置了 DIFY_API_KEY 时，自动将 /ai/chat 转发至 Dify Chatflow API。
3. 当未配置 DIFY_API_KEY 且启用 DEMO_MODE=true（默认开启）时，返回基于脱敏 SOP 的演示回答，
   方便访客在无需申请 Key 的情况下本地体验完整的故障分诊交互。
"""

import os
import uuid
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
import httpx

app = FastAPI(title='OPS CENTER AI Proxy', version='1.0.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*'],
)

DIFY_URL = os.getenv('DIFY_URL', 'https://api.dify.ai/v1/chat-messages')
DIFY_API_KEY = os.getenv('DIFY_API_KEY', '').strip()
DEMO_MODE = os.getenv('DEMO_MODE', 'true').lower() in ('1', 'true', 'yes', 'on')


def build_demo_answer(query: str) -> str:
    """未配置 DIFY_API_KEY 时的演示分诊引擎，模拟 Dify 6 类路由 + 兜底回复。"""
    q = (query or '').strip()

    # 1. 科达互联黑板最高优先级
    if any(k in q for k in ('科达', '互联黑板')):
        return (
            '[演示模式 · 命中分支：科达类]\n'
            '【用途】处理科达互联黑板板书同步、快捷键切换或本地模式问题。\n'
            '【步骤】\n'
            '1. 检查黑板底部电源与 USB 触控回传线是否松动。\n'
            '2. 确认当前信号源是否处于“互联黑板/本地模式”。\n'
            '3. 若板书未同步至大屏，请重新点击黑板侧边栏“同屏/同步”按钮。\n'
            '（提示：在 .env 中配置 DIFY_API_KEY 后将自动切换为真实 Dify RAG 知识库问答）'
        )

    # 2. 明确的使用指导/操作教程类（排除“没网怎么处理/黑屏怎么办”这类故障问法）
    fault_signals = ('断网', '没网', '无法上网', '没声音', '无声音', '杂音', '黑屏', '无信号', '花屏', '离线', '不同步', '开不起来', '解锁不了', '用不了')
    guide_signals = ('怎么使用', '怎么操作', '怎么设置', '如何设置', '如何使用', '怎么切换', '怎么同屏', '怎么传屏', '怎么上课', '怎么下课', '怎么录课', '怎么拷贝', '教程', '指南', '拓展屏', '扩展屏', '同屏', '研讨')
    if any(k in q for k in guide_signals) and not any(f in q for f in fault_signals):
        return (
            '[演示模式 · 命中分支：使用指导类]\n'
            '【用途】将教师机画面扩展或同步至投影/大屏/小组屏。\n'
            '【步骤】\n'
            '1. 扩展屏设置：在教师机按 Win + P，选择“扩展”即可分屏显示。\n'
            '2. 小组屏同屏：确认教师机“希沃品课”已上课 → 点击右侧工具栏“研讨” → 选择“同屏”。\n'
            '【注意】请确保大屏/小组屏已开机并接入同一教学网段。\n'
            '（提示：配置 DIFY_API_KEY 后将自动切换为真实 Dify 知识库）'
        )

    # 3. 故障专项分诊：无线麦优先归音频类，小组屏故障优先归显示类
    if any(k in q for k in ('无线麦', '无线麦克风', '声音', '麦克风', '声卡', '功放', '杂音', '音箱')):
        return (
            '[演示模式 · 命中分支：音频类]\n'
            '【判断】教室音频输出或无线麦克风异常。\n'
            '【处理】\n'
            '1. 确认功放电源已开启、音量旋钮未被调至静音。\n'
            '2. 检查 Windows 右下角默认播放设备是否误切为 HDMI/虚拟声卡。\n'
            '3. 若为无线麦无声，检查电量、接收机对频指示灯及 3.5mm/卡农音频线。\n'
            '（提示：配置 DIFY_API_KEY 后将自动切换为真实 Dify 知识库）'
        )

    if any(k in q for k in ('断网', '没网', '无法上网', 'IP', 'DNS', '网线', '交换机', '校园网', '网络')):
        return (
            '[演示模式 · 命中分支：网络类]\n'
            '【判断】教室终端网络连接异常。\n'
            '【处理】\n'
            '1. 检查教师机网口指示灯及墙面/讲台交换机网线是否松动。\n'
            '2. 运行 ipconfig 确认是否获取到校园网有效 IP（排除 169.254.x.x）。\n'
            '3. Ping 网关与 223.5.5.5，判断是内网故障还是 DNS 异常。\n'
            '4. 若确认单间教室交换机离线，检查机柜电源或联系网络中心核查上联端口。\n'
            '（提示：配置 DIFY_API_KEY 后将自动切换为真实 Dify 知识库）'
        )

    if any(k in q for k in ('黑屏', '无信号', '投影', '大屏', '花屏', 'HDMI', '小组屏', '触控', '不同步')):
        return (
            '[演示模式 · 命中分支：显示类]\n'
            '【判断】教室显示输出或信号切换异常。\n'
            '【处理】\n'
            '1. 确认中控面板当前已切换至“台式机/笔记本”正确信号通道。\n'
            '2. 检查 HDMI/DP 线缆两端接口及中控主机背板输出口是否松动。\n'
            '3. 按 Win + P 切换“复制/扩展”刷新显卡信号输出。\n'
            '（提示：配置 DIFY_API_KEY 后将自动切换为真实 Dify 知识库）'
        )

    if any(k in q for k in ('录播', '巡课', '录制', '摄像头', '全景')):
        return (
            '[演示模式 · 命中分支：录播类]\n'
            '【判断】录播主机或巡课画面异常。\n'
            '【处理】\n'
            '1. 检查机柜内录播主机电源指示灯及网口灯状态，必要时断电重启。\n'
            '2. 核对录播主机 IP 是否在线（可在 OPS CENTER IP 档案库查询）。\n'
            '3. 若巡课平台无电脑画面，检查 HDMI 环出线或重启教师机恢复采集信号。\n'
            '（提示：配置 DIFY_API_KEY 后将自动切换为真实 Dify 知识库）'
        )

    return (
        '[演示模式 · 命中分支：无法判断兜底]\n'
        '暂时无法判断具体故障类型，请补充以下信息：\n'
        '1. 教室号（例如：F211、G212）\n'
        '2. 设备类型（例如：电脑、网络、麦克风、投影、大屏、小组屏、录播主机）\n'
        '3. 具体现象（例如：没网、没声音、黑屏、无信号、不会同屏）\n'
        '你可以这样问：“F211电脑没网怎么处理？” 或 “怎么设置拓展屏？”'
    )


@app.get('/health')
async def health():
    return {
        'status': 'ok',
        'service': 'ops-ai-proxy',
        'mode': 'dify' if DIFY_API_KEY else ('demo' if DEMO_MODE else 'unconfigured'),
    }


@app.post('/ai/chat')
async def chat(request: Request):
    data = await request.json()
    query = (data.get('query') or '').strip()
    conversation_id = data.get('conversation_id') or ''

    if not query:
        raise HTTPException(status_code=400, detail='query 不能为空')

    if not DIFY_API_KEY:
        if DEMO_MODE:
            return {
                'answer': build_demo_answer(query),
                'conversation_id': conversation_id or f'demo-{uuid.uuid4().hex[:8]}',
                'mode': 'demo',
            }
        raise HTTPException(status_code=500, detail='DIFY_API_KEY is not configured')

    payload = {
        'inputs': {},
        'query': query,
        'response_mode': 'blocking',
        'conversation_id': conversation_id,
        'user': data.get('user', 'classroom-admin'),
    }
    headers = {'Authorization': f'Bearer {DIFY_API_KEY}'}

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(DIFY_URL, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=f'Dify API error: {e.response.text}')
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f'无法连接 Dify 服务: {str(e)}')
