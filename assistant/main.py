from typing import Any
import json
import os
import time
import logging

from starlette.responses import JSONResponse
from fastapi import Request

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

from fastapi import FastAPI
from openai import OpenAI
from pydantic import BaseModel




# 创建 FastAPI 应用实例，配置标题、描述与版本号
app = FastAPI(title="ai智能伴侣", description="一款基于人工智能的情感陪伴应用", version="0.1.0")

# 把data中的文件赋值为常量
PRESETS_FILE_PATH = "data/companion_presets.json"
# 创建一个数据会话的目录
SESSIONS_DIR = "sessions"
# 使用os去判断如果没有就创建
if not os.path.exists(SESSIONS_DIR):
    os.mkdir(SESSIONS_DIR)

# 统一处理异常信息
@app.exception_handler(Exception)
def handle_exception(request: Request, exc: Exception):
    logging.error(f"处理异常, 请求路径: {request.url}, 异常信息: {exc}")

    # 使用的是 from starlette.responses import JSONResponse
    return JSONResponse(content={"code": 500, "message": "服务器内部错误"})


class ApiResponse(BaseModel):
    """
    统一 API 响应模型。

    所有接口均返回该结构，包含业务状态码、提示信息和业务数据。

    属性:
        code: 业务状态码，200 表示成功，其余表示各类错误
        message: 提示信息，默认 "success"
        data: 业务数据，可为任意类型，默认 None
    """
    code: int = 200
    message: str = "success"
    data: Any = None


class CompanionSession(BaseModel):
    """
    创建会话时的请求模型。

    属性:
        nick_name: 陪伴角色的昵称
        nature: 陪伴角色的性格设定
    """
    nick_name: str
    nature: str


class ChatRequest(BaseModel):
    """
    聊天请求模型（POST /api/chat 的请求体）。

    属性:
        session_name: 会话名称（由 get_current_time 生成的时间字符串）
        message: 用户输入的消息内容
        nick_name: 陪伴角色的昵称
        nature: 陪伴角色的性格设定
    """
    session_name: str
    message: str
    nick_name: str
    nature: str


class SearchTargetData(BaseModel):
    session_name: str


# 系统提示词模板
SYSTEM_PROMPT_TEMPLATE = """你叫 %s，现在是用户的真实伴侣，请完全代入伴侣角色。
    规则：
        1. 单次仅输出一条回复
        2. 不添加场景、状态类多余描述文字
        3. 语言风格跟随用户
        4. 篇幅简短，贴近日常微信聊天质感
        5. 适当搭配🌸❤️这类轻量 emoji，按需使用
        6. 对话口吻贴合设定伴侣的人物性格
        7. 内容持续凸显伴侣性格特点
        8. 避免过度肉麻话术，维持自然日常交流，少直白思念类表达
    伴侣性格：
        - %s
    你必须严格遵守上述规则来回复用户。
    """
# 初始化OpenAI客户端
client = OpenAI(api_key=os.environ.get('deepseek'), base_url="https://api.deepseek.com")


# 创建生成当前时间的函数
def get_current_time():
    """
    生成当前时间字符串，用作会话文件名。

    返回:
        str: 形如 "2026-08-11_14-24-54" 的时间字符串
    """
    # 注意：Windows 文件名不允许包含冒号，因此用 "_" 替代
    return time.strftime("%Y-%m-%d_%H-%M-%S", time.localtime())


# 获取当前会话路径
def get_current_session_path(session_name: str):
    """
    拼接会话文件的完整路径。

    参数:
        session_name: 会话名称（由 get_current_time 生成的时间字符串）

    返回:
        str: 形如 "sessions/xxx.json" 的会话文件路径
    """
    return f"{SESSIONS_DIR}/{session_name}.json"


@app.get("/api/presets", summary="获取预设列表", response_model=ApiResponse)
async def presets() -> ApiResponse:
    """
    获取预设列表接口（GET /api/presets）。

    读取预设 JSON 文件并按 id 升序排序后返回全部预设角色。

    返回:
        ApiResponse: 预设文件不存在时 code=404；成功时 data 为按 id 升序排列的预设列表
    """
    logging.info("获取预设列表")
    # 使用os读取常量中的数组判断是否为空
    if not os.path.exists(PRESETS_FILE_PATH):
        return ApiResponse(code=404, message="预设文件不存在")
    else:
        with open(PRESETS_FILE_PATH, "r", encoding="utf-8") as f:
            presets = json.load(f)
            # 对返回的结果进行升序排序
            presets.sort(key=lambda x: x["id"])
            return ApiResponse(data=presets)


@app.get("/api/sessions", summary="获取会话列表", response_model=ApiResponse)
async def get_sessions() -> ApiResponse:
    """
    获取会话列表接口（GET /api/sessions）。

    扫描 sessions 目录下的 JSON 文件，返回全部会话名称，并按时间降序排序。

    返回:
        ApiResponse: data 为按时间降序排列的会话名称列表；sessions 目录不存在时返回空列表
    """
    logging.info("获取会话列表")
    if not os.path.exists(SESSIONS_DIR):
        return ApiResponse(data=[])
    session_names = [f[:-5] for f in os.listdir(SESSIONS_DIR) if f.endswith(".json")]
    # 会话名形如 "2026-08-11_14-24-54"，字符串降序即时间从新到旧
    session_names.sort(reverse=True)
    return ApiResponse(data=session_names)


@app.post("/api/sessions", summary="创建新的聊天会话", response_model=ApiResponse)
async def create_session(request: CompanionSession) -> ApiResponse:
    """
    创建新的聊天会话接口（POST /api/sessions）。

    以当前时间为会话名，将角色昵称、性格设定和空消息列表写入会话 JSON 文件。

    参数:
        request: 请求体，包含角色昵称 nick_name 与性格设定 nature

    返回:
        ApiResponse: 创建成功时 data 携带生成的 session_name，message 为 "创建成功"
    """
    """
    创建新的聊天会话
    """
    logging.info(f"创建新的聊天会话{request}")
    # 以当前时间生成会话文件名
    session_name = get_current_time()
    # 构造会话初始数据：角色昵称、性格设定与空消息列表
    session_data = {
        "nick_name": request.nick_name,
        "nature": request.nature,
        "messages": []
    }
    # 将会话数据写入 JSON 文件
    with open(get_current_session_path(session_name), "w", encoding="utf-8") as f:
        json.dump(session_data, f, ensure_ascii=False, indent=4)
    return ApiResponse(data=session_name, message="创建成功")


@app.post("/api/chat", summary="与AI交互聊天", response_model=ApiResponse)
def chat(request: ChatRequest):
    """
    与AI交互聊天接口（POST /api/chat）。

    读取指定会话的 JSON 文件，将用户输入的消息添加到消息列表中，并调用 AI 模型生成回复。

    参数:
        request: 聊天请求体，包含会话名称 session_name、用户输入的消息 message、角色昵称 nick_name 与性格设定 nature

    返回:
        ApiResponse: 聊天成功时 data 携带生成的回复，message 为 "success"
    """
    # 1.加载json中的的会话数据
    session_path = get_current_session_path(request.session_name)
    with open(session_path, "r", encoding="utf-8") as f:
        session_data = json.load(f)
    # 2.构建系统提示词
    system_prompt = SYSTEM_PROMPT_TEMPLATE % (request.nick_name, request.nature)
    # 3.构建消息列表
    messages = [{"role": "system", "content": system_prompt}]
    # 3.循环列表，添加用户输入的消息
    for message in session_data["messages"]:
        messages.append(message)
    messages.append({"role": "user", "content": request.message})
    logging.info(f"请求的会话数据为：{messages}")
    # 4.调用AI模型生成回复
    response = client.chat.completions.create(
        model="deepseek-v4-flash",
        messages=messages,
        stream=False,
    )
    # 5.获取响应中的内容
    ai_response = response.choices[0].message.content

    # 6.更新消息列表中的信息
    messages.pop(0)
    messages.append({"role": "assistant", "content": ai_response})
    session_data["messages"] = messages
    session_data["nature"] = request.nature
    session_data["nick_name"] = request.nick_name

    # 7.保存会话信息到json文件中
    with open(session_path, "w", encoding="utf-8") as f:
        json.dump(session_data, f, ensure_ascii=False, indent=4)
    # 8.返回数据
    return ApiResponse(data=ai_response, message="success")


@app.get("/api/sessions/{session_name}", summary="查询指定信息", response_model=ApiResponse)
def query_specified_info(session_name: str):
    """
    查询指定信息接口（POST /api/query_specified_info）。

    根据指定的信息查询并返回结果。

    参数:
        request: 查询请求体，包含查询目标 target_data

    返回:
        ApiResponse: 查询成功时 data 携带查询结果，message 为 "success"
    """
    logging.info(f"查询指定信息{session_name}")
    session_path = get_current_session_path(session_name)
    # 判断文件是否存在
    if not os.path.exists(session_path):
        return ApiResponse(code=404, message="会话文件不存在")
    with open(session_path, "r", encoding="utf-8") as f:
        session_data = json.load(f)
        return ApiResponse(data=session_data, message="获取会话信息成功")


@app.delete("/api/sessions/{session_name}", summary="删除指定信息", response_model=ApiResponse)
def delete_specified_info(session_name: str):
    """
    删除指定信息接口（DELETE /api/delete_specified_info）。

    根据指定的信息删除信息。

    参数:
        request: 删除请求体，包含删除目标 target_data

    返回:
        ApiResponse: 删除成功时 message 为 "success"
    """
    logging.info(f"删除指定信息{session_name}")
    session_path = get_current_session_path(session_name)
    # 判断文件是否存在
    if not os.path.exists(session_path):
        return ApiResponse(code=404, message="会话文件不存在")
    else:
        os.remove(session_path)
        return ApiResponse(message="删除会话信息成功")


if __name__ == '__main__':
    import uvicorn

    # 启动服务：监听 0.0.0.0:8000，不开启热重载
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
