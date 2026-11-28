# MindAxis 智能心理测评与咨询工作台

MindAxis 把来访者测评、报告共享与咨询师的个案管理接在同一个工作台中。来访者可以填写筛查问卷或录入外部结果；咨询师在获得授权后查看报告，把测评归入个案，并结合会谈、目标、知识库及复测趋势做人工复核。管理员负责咨询师资格和书院内容审核。量表输出用于筛查、分流和跟踪，诊断与高风险处置需要专业人员参与。

[权利声明与量表来源](RIGHTS.md)

## 从空目录启动

从仓库根目录运行以下 PowerShell 命令。使用 Python 3.12、Node.js 与 npm。macOS 用户可使用[安装脚本说明](MIGRATE_TO_MAC.md)。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
Copy-Item src/.env.example src/.env
cd frontend
npm.cmd ci
npm.cmd run build
cd ..
.\.venv\Scripts\python.exe -m uvicorn src.main:app --reload
```

浏览器打开 http://127.0.0.1:8000 注册来访者账号。要体验身份审批，在首次启动前于本机 `src/.env` 设置专属的 `ADMIN_ACCOUNT_EMAIL` 和随机的 `ADMIN_INITIAL_PASSWORD`。本地未配置引导密码时仍可注册和测评。默认 SQLite 文件位于启动目录。

开发前端时，在另一终端进入 `frontend` 并执行 `npm.cmd run dev`，开发服务器默认监听 http://127.0.0.1:5173 。可在仓库根目录执行 `.\.venv\Scripts\python.exe tests/test_case_flow.py` 运行独立 SQLite 回归测试。生产环境的会话密钥、HTTPS、PostgreSQL 驱动及引导密码设置见[部署说明](DEPLOYMENT.md)。

## 测评、模型与数据

- 主站共登记 33 个工具。逐题筛查与结果录入均使用同一注册表，后端生成分数、分级、提醒和报告。ASRS、ISI 及其他受限工具通过外部结果录入衔接既有流程。
- 主站测评推荐和报告生成可离线运行。Copilot 和内容审核可以使用 DashScope；启用模型可能将选定的报告、问题和知识片段传出本机。单独启用论文搜索时会向搜索服务发送检索词。
- 仓库分发源码与示例配置。数据库、会话密钥、日志、工作笔记与导出的报告应存放在私有环境。原创材料当前保留全部权利。第三方内容来源和使用条件见[权利声明](RIGHTS.md)。
