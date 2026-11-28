# 本地启动

从仓库根目录安装依赖并构建前端，步骤见 [README](../README.md)。在同一目录启动 FastAPI。

```bash
python -m uvicorn src.main:app --reload
```

打开 http://127.0.0.1:8000 并注册来访者账号。若需要管理员，在本地配置中指定专属邮箱与随机初始密码后重启。医生通过申请与审核取得角色。
