# TestSprite MVP

AI 驱动的 Web 自动化测试平台。输入任意网址，自动爬取页面结构、生成 Playwright 测试用例并执行，实时展示结果。

## 功能

- 输入 URL，Playwright 自动爬取页面 DOM 结构
- 调用 AI 生成可执行的 Playwright 测试用例
- 子进程沙箱执行测试，WebSocket 实时推送进度
- 可视化展示通过/失败结果与截图

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.11+ / FastAPI / Playwright |
| AI | OpenAI 兼容接口（支持第三方中转） |
| 前端 | React 18 / TypeScript / Vite / Tailwind CSS / Recharts |
| 实时通信 | WebSocket |

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+

### 后端

```bash
cd backend

# 创建虚拟环境
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# 安装依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器
playwright install chromium

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入 API Key 和接口地址

# 启动服务器
python run.py
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

打开 http://localhost:5173

### 环境变量说明

编辑 `backend/.env`：

```
ANTHROPIC_API_KEY=你的 API Key
API_BASE_URL=https://api.openai.com/v1   # 或第三方中转地址
API_MODEL=gpt-4o                          # 或其他模型名称
```

## 项目结构

```
testsprite-mvp/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── run.py               # 启动脚本（Windows 需用此脚本）
│   ├── requirements.txt
│   ├── .env.example
│   ├── api/
│   │   ├── routes/tasks.py  # REST API + 流水线
│   │   └── websocket.py     # WebSocket 实时推送
│   ├── services/
│   │   ├── crawler.py       # Playwright 页面爬取
│   │   ├── ai_generator.py  # AI 生成测试用例
│   │   └── executor.py      # 沙箱执行测试
│   ├── models/              # Pydantic 数据模型
│   ├── store/               # 内存任务存储
│   └── sandbox/             # 测试脚本模板与截图
└── frontend/
    └── src/
        ├── pages/           # 首页 / 分析页 / 结果页
        ├── hooks/           # useWebSocket / useTestRun
        └── components/      # 进度条 / 日志流 / 结果图表
```

## 注意事项

- Windows 下必须使用 `python run.py` 启动，不能直接用 `uvicorn` 命令
- `.env` 文件包含 API Key，已加入 `.gitignore`，不会被提交
- 服务重启后内存中的任务记录会清空，需重新提交 URL
