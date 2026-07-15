# Codex 小说工作台

面向中文长篇小说创作的本地工作台。它把文件系统作为长期记忆，把 Codex 作为写作引擎，支持多小说管理、设定与大纲编辑、逐章任务生成、工程校验、作品复盘和整书导出。

## 主要功能

- 新建小说工程，或导入 TXT / Markdown 旧稿。
- 管理多本小说及各自的设定、大纲、正文和追踪文件。
- 生成带输入范围、写入范围、停止条件和验收命令的 Codex 任务。
- 手动刷新并自动读取正文进度，保留未保存的编辑内容。
- 编辑书名下的一句话创意。
- 显示全部作品复盘历史，后续复盘使用连续编号，避免覆盖。
- 按项目启用写作指南，人工确认后再合并指南候选经验。
- 检查章节断号、待填写标记、状态同步和章节摘要等问题。
- 导出完整 Markdown 或纯文本稿件。

所有小说正文和创作资料默认只保存在本机。本地服务仅监听 `127.0.0.1`。

## 环境要求

- macOS 13 或更高版本（原生 App）
- Python 3
- Xcode Command Line Tools（仅构建原生 App 时需要）
- Codex CLI 或 Codex 桌面应用（可选，用于直接打开生成的任务）

## 快速开始

### 原生 macOS App

```bash
./构建小说工作台App.command /path/to/novel-workspace
```

构建完成后会生成并打开 `Codex 小说工作台.app`。应用使用本机临时签名，不包含预编译二进制。

### 浏览器工作台

```bash
python3 skills/novel-workflow/scripts/novel_project.py serve /path/to/novel-workspace --port 8765
```

然后打开 <http://127.0.0.1:8765/>。

## 测试

```bash
python3 -m unittest -v tests/test_novel_project.py
```

## 工程结构

- `skills/novel-workflow/`：Codex 小说工作流、模板、参考规则与工程脚本。
- `desktop/`：macOS App 的 Swift / WebKit 外壳。
- `tests/`：工程脚本回归测试。
- `构建小说工作台App.command`：构建并临时签名原生 App。
- `启动小说工作台.command`：启动浏览器版工作台。
- `使用说明.md`：完整中文使用说明。

小说工程不应提交到本仓库。每本小说由独立目录中的 `.novel/project.json`、`设定/`、`大纲/`、`正文/`、`追踪/` 和 `复盘/` 组成。
