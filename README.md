Draco Multi Agent

Draco Multi Agent 是一个多智能体协作代码生成平台。前端提供登录、模板选择、需求输入、生成进度和结果下载界面；后端负责用户认证、模板读取、LLM 配置、任务规划、多智能体编排和项目文件打包。
项目结构

```text
backend/   Flask API、智能体编排、模板、工具和数据库访问
frontend/  Vite 前端页面
```

已从上传包中移除本地虚拟环境、`node_modules`、运行日志、生成工作区、数据库文件、真实 `.env` 配置、钉钉机器人脚本和本机快捷方式脚本。请复制 `backend/.env.example` 为 `backend/.env` 后再填写自己的数据库和模型配置。

运行方式

1. 后端

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python run.py
```

后端默认运行在 `http://127.0.0.1:8081`。

 2. 前端

```bash
cd frontend
npm install
npm run dev
```

前端默认运行在 `http://127.0.0.1:3000/login.html`。

 配置说明

- 数据库：项目默认使用 MySQL，需要在 `backend/.env` 中填写 `DB_HOST`、`DB_USER`、`DB_PASSWORD`、`DB_NAME`。
- 模型密钥：可以在 `backend/.env` 中预设，也可以进入网页后的配置页面单独填写。
- GitHub MCP：`backend/mcp_config.json` 使用 `GITHUB_PERSONAL_ACCESS_TOKEN` 环境变量占位，不包含真实 token。

