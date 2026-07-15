---
name: novel-workflow
description: 在 Codex 中创建、导入、规划、生成、续写、修订、检查、复盘、管理写作指南、可视化或导出中文小说工程。用户提出开书、写长篇/网文、整理已有 txt/md 稿件、生成设定或大纲、写下一章、日更、续写、打开或使用多小说工作台、补充创作资料、作品复盘、更新写作指南、合并整书、检查人物/伏笔/时间线一致性，或当前目录含 `.novel/project.json` 时使用。
---

# 小说工作流

把 Codex 作为写作引擎，把文件系统作为长期记忆。先读取工程状态，再执行单一阶段；每章完成后更新追踪文件并运行结构校验。

脚本路径固定为本 Skill 下的 `scripts/novel_project.py`。运行时使用当前 Skill 的绝对路径，不假设用户工程内复制了脚本。

## 路由

- 开书、从创意开始：执行“新建工程”。
- 导入旧稿、整理已有小说、接着已发布章节续写：执行“导入工程”。
- 写下一章、日更、继续写：执行“逐章写作”。
- 改文、查漏洞、去 AI 味：执行“审查与修订”。
- 看进度、打开可编辑工作台、切换多本小说：执行 `serve`；只刷新某本书的离线快照时执行 `dashboard`。
- 从工作台创建、打开或执行 Codex 任务：读取 [codex-task-protocol.md](references/codex-task-protocol.md)。
- 导入、选择或迭代写作指南：读取 [guide-workflow.md](references/guide-workflow.md)。
- 合并全文、交稿、生成 txt/md：执行“导出整书”。
- 意图不清：先运行 `status`，按最早未完成阶段继续。

## 新建工程

1. 提取书名、题材和一句话创意。信息不足时只问缺失项；目标字数默认 `100000`，单章目标默认 `3000`。
2. 运行：

```bash
python3 <skill>/scripts/novel_project.py init <工程目录> \
  --title "书名" --genre "题材" --premise "一句话创意" \
  --target-words 100000 --chapter-words 3000
```

3. 读取 [workflow.md](references/workflow.md) 和 [project-contract.md](references/project-contract.md)。依次完成故事圣经、人物档案、总纲和章节大纲。
4. 默认在核心设定和总纲完成后让用户确认；用户明确要求一次生成时可连续执行，但仍需先完成四份规划文件。
5. 若工作区有指南库，读取 `.novel/guides.json` 中为本书启用的指南；没有该文件时，把工作区现有指南视为候选，结合题材选择，不机械套用所有规则。

## 导入工程

1. 先读取 [data-operations.md](references/data-operations.md)。从稿件或用户输入确定书名、题材和一句话概括。
2. 运行：

```bash
python3 <skill>/scripts/novel_project.py import <原稿.txt或.md> <工程目录> \
  --title "书名" --genre "题材" --premise "一句话概括" \
  --target-words 100000 --chapter-words 3000
```

3. 若 `needs_chapter_analysis=true`，保留 `导入/原稿.*` 不变，由 Codex 分析章节边界后按 `第NNN章_标题.md` 写入 `正文/`。
4. 不论是否自动拆章，都要从已有正文反向完成故事圣经、人物档案、总纲、章节大纲及三份追踪文件；自动拆章只代表文件导入成功，不代表可以直接续写。
5. 完成重建后运行 `sync` 与 `validate`，处理与当前章节有关的警告。

## 逐章写作

1. 运行 `status` 和 `next`。当 `ready=false` 时先处理 `planning_blockers`，不要写正文。
2. 只加载本章所需上下文：故事圣经、相关人物、总纲、本章章纲、上一章、章节摘要、角色状态、伏笔，以及启用指南中与当前阶段有关的部分。不要一次加载全部正文或整份超长指南。
3. 按 `suggested_path` 创建正文，禁止覆盖已有章节。正文只写可直接阅读的小说内容，不写分析、提示词或质量说明。
4. 更新章节摘要、角色状态和伏笔，再运行 `sync`。同步会自动刷新 `工作台.html`。
5. 运行 `validate`，修复错误和与本章相关的警告。

## 审查与修订

1. 运行 `validate` 做机械检查，再读 [quality-rubric.md](references/quality-rubric.md)。
2. 按 `阻断`、`重要`、`一般` 输出发现。每条引用文件和可定位原文证据。
3. 依次检查设定冲突、人物动机断裂、时间/空间错误、伏笔失踪、章纲偏移、节奏重复、空泛总结和模板化 AI 表达。
4. 用户只要求审查时不要改文；用户要求修订时，只改有证据的问题并同步受影响的追踪文件。

## 作品复盘与指南迭代

1. 读取 [guide-workflow.md](references/guide-workflow.md)，确保 `复盘/作品复盘.md` 和 `复盘/指南更新建议.md` 存在。
2. 复盘必须引用具体章节证据，并区分“本书特有问题”“品类经验候选”“通用经验候选”。
3. 每条指南建议写明适用边界、可能反例和建议插入位置。样本分析或市场观察只能标为品类经验，不能升级为普遍定律。
4. 只生成候选建议。未经用户明确确认，不修改工作区指南；确认后才可通过工作台追加为新版本，并保留来源作品与变更记录。

## 可编辑工作区

macOS 用户可直接双击插件根目录的 `Codex 小说工作台.app`。应用在内部启动同一套本地服务，保留浏览器版的全部功能；可从“文件”菜单切换小说工作区、在 Finder 中显示工作区或改用浏览器打开。

也可启动浏览器版工作台：

```bash
python3 <skill>/scripts/novel_project.py serve <小说工作区> --port 8765
```

两个入口使用同一套功能和文件。工作区会自动发现其中含 `.novel/project.json` 的小说。页面可新建/导入和切换小说、编辑资料、选择指南、创建版本化 Codex 任务、在 Codex 打开当前工程与执行复盘。服务器仅监听 `127.0.0.1`；不要把包含未公开稿件的工作区暴露到公网。

导入指南：

```bash
python3 <skill>/scripts/novel_project.py guide-import <小说工作区> <指南.md> \
  --name "指南名称" --category "通用或品类"
```

## 导出整书

1. 先运行 `validate`。存在章节断号或结构错误时停止导出并修复。
2. 运行以下任一命令；已有同名导出时不要擅自加 `--force`：

```bash
python3 <skill>/scripts/novel_project.py export <工程目录> --format md
python3 <skill>/scripts/novel_project.py export <工程目录> --format txt
```

3. 报告导出路径、章节数和有效字数。不要把整书内容粘贴到聊天中。

## 输出纪律

- 文件写入优先于在聊天中粘贴长内容。聊天只报告完成阶段、文件路径、校验结果和需要用户决定的分歧。
- 不虚构已读取的章节或设定。信息缺失时标记缺口或询问，不用常识替代工程事实。
- 不删除用户已有内容，不覆盖已有章节，不修改插件模板来完成某一本书。
- 所有文本使用 UTF-8。章节文件命名为 `第NNN章_标题.md`，编号连续且三位补零。
- `工作台.html`、网页状态、Codex 任务和导出稿件都是派生产物；Markdown 设定、正文、追踪和复盘文件才是事实来源。
- 每次结束前运行 `validate`；无法运行时明确说明原因。

## 命令速查

```bash
python3 <skill>/scripts/novel_project.py status <工程目录>
python3 <skill>/scripts/novel_project.py next <工程目录>
python3 <skill>/scripts/novel_project.py sync <工程目录>
python3 <skill>/scripts/novel_project.py validate <工程目录>
python3 <skill>/scripts/novel_project.py dashboard <工程目录>
python3 <skill>/scripts/novel_project.py serve <小说工作区> --port 8765
python3 <skill>/scripts/novel_project.py guide-import <小说工作区> <指南.md>
```
