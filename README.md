# 电子产品智能售后客服平台

前后端分离：FastAPI + Vue 3（Element Plus）+ MySQL 8 + Redis。智能客服调用阿里云通义千问（DashScope），支持关键词「转人工」转接、Redis 会话上下文、WebSocket 实时消息。管理端含 ECharts 数据可视化。

> 说明：需求中的「Spring WebSocket」与「FastAPI 后端」二选一即可；本项目统一使用 **FastAPI 原生 WebSocket**，避免维护两套后端。

## 功能概览

- **客户**：注册/登录（选身份）、选择产品与售后类型、智能对话、转人工、结束会话、评分评论、查看历史会话。
- **客服**：待接入队列、接入后查看完整历史（含 AI 对话）、实时回复、结束会话。
- **管理员**：用户/会话/评价列表、创建客服账号、看板统计（产品/问题分布、咨询量、响应耗时等）。

## 环境要求

- Python 3.12+、Node.js 20+、MySQL 8.0、Redis 7+（或使用 Docker Compose）。
- 通义千问：在 `backend/.env` 配置 `DASHSCOPE_API_KEY`；不配置则智能回复为演示占位文案。

## 一键准备数据库（本地 MySQL）

与提供的一致：

- 库名：`database_design`
- 用户：`root` / 密码：`11801`
- 时区：`Asia/Shanghai`

首次启动后端会自动建表并写入演示账号与知识库种子数据。

## 本地单机模拟运行（推荐开发）

### 1. MySQL & Redis

确保本机 `3306` / `6379` 可连；数据库已存在 `database_design`。

### 2. 后端

```powershell
cd e:\project\customer-service\backend
copy .env.example .env
# 按需编辑 .env，填写 DASHSCOPE_API_KEY
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. 前端

```powershell
cd E:\project\customer-service\frontend
npm.cmd install
npm.cmd run dev
```

浏览器访问 `http://localhost:5173`。API 经 Vite 代理到 `http://127.0.0.1:8000`，WebSocket 经 `/ws` 代理。

### 4. 演示账号（首次启动后端自动创建）

| 身份   | 用户名    | 密码        |
|--------|-----------|-------------|
| 管理员 | admin     | admin123    |
| 客服   | agent1    | agent123    |
| 客户   | customer1 | customer123 |

登录页**必须选择与账号一致的身份**。

## Docker Compose（含 Nginx 静态站）

先构建前端静态文件：

```powershell
cd e:\project\customer-service\frontend
npm.cmd install
npm.cmd run dev
```

再启动：

```powershell
cd e:\project\customer-service
docker compose up -d --build
```

- 站点：`http://localhost:8080`
- 后端直连（调试）：`http://localhost:8000`

向 Compose 注入通义 Key（可选）：

```powershell
$env:DASHSCOPE_API_KEY="你的Key"
docker compose up -d --build
```

## API 摘要

- `POST /api/auth/register` 客户注册
- `POST /api/auth/login` 登录（body 含 `role`）
- `GET /api/meta/enums` 产品/售后类型字典
- `POST /api/conversations` 创建会话
- `POST /api/conversations/{id}/messages` 发消息（客户触发 AI/转人工；客服在人工阶段回复）
- `POST /api/conversations/{id}/claim` 客服接入
- `POST /api/conversations/{id}/close` 结束
- `POST /api/conversations/{id}/rating` 评价
- WebSocket：`/ws/conversation/{id}?token=...`；客服事件：`/ws/agent/events?token=...`

## 产品与售后类型（代码常量）

产品：`smartwatch` 智能手表、`laptop` 笔记本、`smartphone` 手机、`earphone` 蓝牙耳机、`tablet` 平板。

售后：`warranty` 保修、`repair` 维修、`fault_qa` 故障提问、`tutorial` 使用教学、`other` 其它、`hardware` 硬件故障。

知识库种子已包含保修/维修电话与地址、购买时间等说明，可在表 `knowledge_entries` 中扩展。
