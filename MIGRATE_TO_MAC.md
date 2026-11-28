# 在 macOS 上运行 MindAxis

从仓库克隆源码后，在根目录运行下面的命令。安装脚本使用 Python 3.12（优先）、虚拟环境和 npm 锁文件，在本机重新构建前端和初始化数据库。

```bash
brew install python@3.12 node
bash scripts/setup_mac.sh
bash scripts/run_mac.sh
```

打开 http://127.0.0.1:8000 。首页可注册来访者账号。如需体验医生申请审核，先在本机的 `src/.env` 设置 `ADMIN_ACCOUNT_EMAIL` 和自行生成的 `ADMIN_INITIAL_PASSWORD`，再启动服务。已有管理员密码保存在数据库中，修改初始口令不会重置已有账号。

源码分发使用 Git。数据库、会话签名密钥、环境文件、日志和导出的报告留在原部署。新安装从示例配置和空数据库启动。旧部署的业务数据迁移涉及患者资料，应由有授权的数据管理员另行处理。

运行回归测试可使用 `source .venv/bin/activate` 后执行 `python tests/test_case_flow.py`。生产服务的 HTTPS、数据库驱动和外部服务配置见 [部署说明](DEPLOYMENT.md)。
