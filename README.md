# Research Atlas Lite

个人本地版 · Python 3.11+ · 一个 FastAPI 进程提供页面、检索、研究草案和 SQLite 历史。

## 启动
下载并解压此分支，在项目目录用终端运行 `bash start.command`。首次需联网安装依赖。打开 http://127.0.0.1:8765 ，按 Ctrl+C 停止。没有登录保护，只在本机使用，不要公开部署。
Windows 可在虚拟环境中运行 `python -m pip install -r requirements.txt`，再运行 `python -m uvicorn app:app --host 127.0.0.1 --port 8765`。

## 试用
输入研究问题，检索词填 urban mobility。本地按英文题名词汇交集排序，最多显示 12 篇。七日周报按快照日期或在线查询日期向前覆盖七个自然日，需手动运行。无模型时只显示题录。
papers.json 来自 Workbench 763a191 的 OpenAlex 公开快照（2026-12-21，240 条），无全文，不能用于确认科研结论。

可在启动前通过环境变量配置 OPENALEX_API_KEY、DEEPSEEK_API_KEY 及 DEEPSEEK_MODEL。每次在界面明确选择外部调用。检索词（留空则用问题）交给 OpenAlex，问题、字段名与题录可交给 DeepSeek，每次至多两次模型请求。仅输入允许外发的内容。密钥不写入代码。任务结果保存在用户主目录 .atlas-lite.sqlite3，未加密，页面展示最近 30 条。

## 整合边界
沿用 Workbench 的 method_transfer Skill，提取 Hu-py/research-agent-lab 94845f3 的 Snapshot 和 check_candidate。检查引用 ID、字段映射、基线与验证方案，错误时允许一次重提。字段声明不代表数据授权，所有建议均为草案。没有运行实证实验或验证创新性。
单人版不迁移旧账号和数据库，不含团队聊天、定时推送、多 Agent 竞赛和云任务。旧版本见 Workbench 763a191 与原 Lab 仓库。切勿直接替换旧 Vercel/Render 服务。测试运行 python -m unittest -v。
