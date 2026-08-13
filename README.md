# 🤖 AI 智能伴侣

一款基于人工智能的情感陪伴应用。你可以为 AI 伴侣设置昵称与性格，她会以对应的人设与你进行自然、温馨的对话——分享日常、倾诉心事、闲聊解压，她都能给你温暖的回应。

- 后端：**Python + FastAPI**，调用 **DeepSeek 大模型** 生成回复
- 前端：原生 **HTML / CSS / JavaScript** 单页应用，由 **Nginx** 托管与反向代理

## ✨ 功能特性

- **个性定制**：自由设定伴侣昵称与性格，或从 10 个内置预设中一键选择
- **智能对话**：基于 DeepSeek 大模型，对话自然流畅、情感细腻
- **会话记忆**：自动保存聊天记录，随时回顾过去的温馨时刻
- **多会话管理**：支持创建、切换、删除多个会话，体验不同风格的陪伴
- **主题切换**：白色 / 暗黑两套界面主题

## 🗂️ 项目结构

```
├── assistant/                  # 后端服务（FastAPI）
│   ├── main.py                 # 应用主入口，全部 API 接口
│   ├── pyproject.toml          # 项目依赖（uv 管理）
│   ├── uv.lock                 # 依赖锁定文件
│   ├── data/
│   │   └── companion_presets.json  # 伴侣预设数据
│   ├── sessions/               # 会话记录（运行时生成，已 gitignore）
│   └── test_main.http          # 接口测试文件
└── nginx-ai-partner/           # Nginx + 前端页面
    ├── conf/nginx.conf         # Nginx 配置（反向代理 /api → 后端 8000）
    ├── html/                   # 前端页面
    │   ├── index.html
    │   └── style.css
    └── logs/                   # 运行日志（已 gitignore）
```

## 🔧 环境要求

| 依赖 | 版本要求 | 说明 |
| --- | --- | --- |
| Python | >= 3.14 | 运行后端 |
| [uv](https://docs.astral.sh/uv/) | 最新版 | Python 包管理器 |
| Nginx | 任意稳定版 | 托管前端页面（可选） |
| DeepSeek API Key | - | 用于调用大模型，需自行申请 |

## 🚀 启动步骤

### 1. 配置 API Key

后端通过环境变量 `deepseek` 读取 DeepSeek API Key，请先将其配置到环境中。

```bash
# Windows PowerShell
$env:deepseek = "sk-你的-DeepSeek-API-Key"

# macOS / Linux / Git Bash
export deepseek="sk-你的-DeepSeek-API-Key"
```

### 2. 安装依赖并启动后端

```bash
cd assistant

# 安装依赖
uv sync

# 启动服务（监听 8000 端口）
uv run uvicorn main:app --host 0.0.0.0 --port 8000
```

服务启动后：
- 接口文档（Swagger UI）：<http://127.0.0.1:8000/docs>
- 接口文档（ReDoc）：<http://127.0.0.1:8000/redoc>

> 提示：也可以直接用 `uv run main.py` 启动（默认监听 `0.0.0.0:8000`）。

### 3. 启动前端（可选）

```bash
cd nginx-ai-partner
nginx.exe          # Windows 启动 Nginx
```

浏览器访问 <http://localhost:88> 即可使用 AI 智能伴侣界面。

## 📡 接口说明

所有接口均返回统一响应结构：

```json
{
  "code": 200,        // 业务状态码，200 表示成功
  "message": "success", // 提示信息
  "data": null        // 业务数据
}
```

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/presets` | 获取伴侣预设列表 |
| GET | `/api/sessions` | 获取会话列表（按时间倒序） |
| POST | `/api/sessions` | 创建新的聊天会话 |
| POST | `/api/chat` | 与 AI 交互聊天 |
| GET | `/api/sessions/{session_name}` | 查询指定会话的详细信息 |
| DELETE | `/api/sessions/{session_name}` | 删除指定会话 |

### 1. 获取预设列表

```
GET /api/presets
```

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": [
    {
      "id": 1,
      "name": "元气热恋女友",
      "nick_name": "欣欣",
      "nature": "热恋感满满的元气女友，黏人爱笑……",
      "sort_order": 1
    }
  ]
}
```

### 2. 创建会话

```
POST /api/sessions
Content-Type: application/json
```

**请求体：**

```json
{
  "nick_name": "小甜甜",
  "nature": "活泼开朗的东北姑娘"
}
```

**响应：** `data` 为生成的会话名称（时间字符串），例如 `2026-08-13_10-10-24`。

### 3. 与 AI 聊天

```
POST /api/chat
Content-Type: application/json
```

**请求体：**

```json
{
  "session_name": "2026-08-13_10-10-24",
  "message": "今天工作好累呀",
  "nick_name": "小甜甜",
  "nature": "活泼开朗的东北姑娘"
}
```

**响应：** `data` 为 AI 生成的回复内容。后端会自动将本轮对话写入该会话的记录中。

### 4. 查询 / 删除会话

```
GET    /api/sessions/{session_name}
DELETE /api/sessions/{session_name}
```

- `GET` 返回该会话完整信息（昵称、性格、历史消息）
- `DELETE` 删除该会话文件，成功时返回 `message: "删除会话信息成功"`

## 🛠️ 部署方式

### 方式一：Nginx + Uvicorn（本地/内网）

1. 按「启动步骤」启动后端（Uvicorn，端口 8000）
2. 修改 `nginx-ai-partner/conf/nginx.conf`，按需调整端口与域名：

```nginx
server {
    listen       88;          # 前端访问端口
    server_name  localhost;

    location / {
        root   html;          # 托管前端页面
        index  index.html;
    }

    location /api {
        proxy_pass http://localhost:8000;   # 反向代理到后端
    }
}
```

3. 启动 Nginx 后，访问 `http://localhost:88`

### 方式二：Docker 部署

可参照以下 `Dockerfile` 构建后端镜像：

```dockerfile
FROM python:3.14-slim
WORKDIR /app
COPY assistant/ /app/
RUN pip install "uvicorn[standard]" fastapi "openai>=2.53.0"
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
docker build -t ai-assistant .
docker run -d --name ai-assistant -p 8000:8000 -e deepseek=sk-你的-API-Key ai-assistant
```

> 生产环境建议使用 Gunicorn + Uvicorn workers 或 `uvicorn --workers N` 提升并发能力，并在 Nginx 层开启 HTTPS 与日志。

## 📝 补充说明

- 后端需要联网访问 DeepSeek API；请妥善保管 API Key，勿将其提交到代码仓库
- 会话数据以 JSON 文件形式存储在 `assistant/sessions/` 下，删除后不可恢复
- 前端页面在未配置 Nginx 时，也可直接用浏览器打开 `nginx-ai-partner/html/index.html`（但 `/api` 请求需 Nginx 代理或后端开启 CORS 才可正常使用）
