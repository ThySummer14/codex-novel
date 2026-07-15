import importlib.util
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "skills/novel-workflow/scripts/novel_project.py"
SPEC = importlib.util.spec_from_file_location("novel_project", SCRIPT)
novel_project = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(novel_project)


class NovelProjectTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "测试小说"
        self.init_args = Namespace(
            project=str(self.root),
            title="雾港来信",
            genre="悬疑",
            premise="失踪记者每隔七天寄回一封来自未来的信。",
            target_words=120000,
            chapter_words=3000,
        )

    def tearDown(self):
        self.temp.cleanup()

    def initialize(self):
        return novel_project.command_init(self.init_args)

    def fill_planning_files(self):
        for relative in novel_project.PLANNING_FILES:
            path = self.root / relative
            content = path.read_text(encoding="utf-8").replace("[待填写]", "已完成内容")
            if relative == Path("大纲/章节大纲.md"):
                content = content.replace("## 第001章：已完成内容", "## 第001章：潮声里的名字")
            path.write_text(content, encoding="utf-8")

    def add_chapter(self, number, title="雾中来客", repeats=700):
        path = self.root / "正文" / f"第{number:03d}章_{title}.md"
        path.write_text(f"# 第{number:03d}章 {title}\n\n" + "雨落在码头。" * repeats, encoding="utf-8")
        return path

    def add_summary(self, number):
        summary = self.root / "追踪/章节摘要.md"
        summary.write_text(
            summary.read_text(encoding="utf-8") + f"\n## 第{number:03d}章\n记者收到新的线索。\n",
            encoding="utf-8",
        )

    def test_init_status_dashboard_and_next(self):
        result = self.initialize()
        self.assertTrue(result["ok"])
        self.assertTrue((self.root / "工作台.html").is_file())
        status = novel_project.status_payload(self.root)
        self.assertEqual(status["chapter_count"], 0)
        self.assertEqual(status["progress_percent"], 0)
        self.assertFalse(status["missing_files"])
        next_chapter = novel_project.command_next(Namespace(project=str(self.root)))
        self.assertFalse(next_chapter["ready"])
        self.assertEqual(next_chapter["chapter_number"], 1)
        self.assertEqual(next_chapter["suggested_path"], "正文/第001章_标题.md")

    def test_next_uses_outline_title_when_planning_is_complete(self):
        self.initialize()
        self.fill_planning_files()
        next_chapter = novel_project.command_next(Namespace(project=str(self.root)))
        self.assertTrue(next_chapter["ready"])
        self.assertEqual(next_chapter["chapter_title"], "潮声里的名字")
        self.assertEqual(next_chapter["suggested_path"], "正文/第001章_潮声里的名字.md")

    def test_refuses_to_overwrite_project(self):
        self.initialize()
        with self.assertRaises(novel_project.ProjectError):
            self.initialize()

    def test_workspace_discovers_projects_and_saves_editable_documents(self):
        self.initialize()
        workspace = Path(self.temp.name)
        projects = novel_project.discover_projects(workspace)
        self.assertEqual([item["title"] for item in projects], ["雾港来信"])

        result = novel_project.save_editable_document(
            self.root,
            "设定/故事圣经.md",
            "# 新故事圣经\n\n这是用户从工作台保存的内容。",
        )
        self.assertEqual(result["path"], "设定/故事圣经.md")
        self.assertIn("用户从工作台保存", (self.root / "设定/故事圣经.md").read_text(encoding="utf-8"))
        with self.assertRaises(novel_project.ProjectError):
            novel_project.save_editable_document(self.root, "正文/第001章.md", "不允许")

    def test_workspace_updates_premise_without_reopening_or_changing_complete_status(self):
        self.initialize()
        self.add_chapter(1)
        state = novel_project.sync_project(self.root)
        state["status"] = "complete"
        novel_project.write_state(self.root, state)

        updated = novel_project.update_project_premise(self.root, "一封来自未来的信改写了雾港的命运。")
        self.assertEqual(updated["premise"], "一封来自未来的信改写了雾港的命运。")
        self.assertEqual(updated["status"], "complete")

        novel_project.save_editable_document(self.root, "设定/故事圣经.md", "# 故事圣经\n\n已完结后的校订。")
        self.assertEqual(novel_project.load_state(self.root)["status"], "complete")

    def test_workspace_lists_review_history_and_creates_a_new_review_target(self):
        self.initialize()
        review = self.root / "复盘/作品复盘.md"
        review.write_text(
            "# 第一次作品复盘\n\n" + "本次复盘引用正文证据并记录结构、人物、节奏与一致性结论。" * 8,
            encoding="utf-8",
        )
        historical = self.root / "复盘/作品复盘_阶段二.md"
        historical.write_text("# 阶段二复盘\n\n具体证据与修改建议。\n", encoding="utf-8")

        documents = novel_project.editable_documents(self.root)
        paths = [item["path"] for item in documents]
        self.assertIn("复盘/作品复盘.md", paths)
        self.assertIn("复盘/作品复盘_阶段二.md", paths)

        task = novel_project.create_codex_task(self.root, Path(self.temp.name), "review")
        self.assertIn("复盘/作品复盘_第02次.md", task["prompt"])
        payload = novel_project.project_workspace_payload(Path(self.temp.name), self.root)
        self.assertEqual(payload["nextReviewPath"], "复盘/作品复盘_第02次.md")

    def test_guide_library_project_selection_and_codex_task(self):
        self.initialize()
        workspace = Path(self.temp.name)
        source = workspace / "写作指南.md"
        source.write_text("# 写作指南\n\n每章都要推动人物选择。\n", encoding="utf-8")
        guide = novel_project.import_guide(workspace, str(source), "通用写作指南", "通用")
        enabled = novel_project.write_project_guides(self.root, [guide["id"]], workspace)
        self.assertEqual(enabled, [guide["id"]])
        task = novel_project.create_codex_task(self.root, workspace, "next")
        self.assertIn("通用写作指南", task["prompt"])
        self.assertIn("## Goal", task["prompt"])
        self.assertIn("## Done When", task["prompt"])
        self.assertIn("## Stop Conditions", task["prompt"])
        self.assertIn("第 001 章", task["prompt"])
        self.assertEqual(task["protocolVersion"], "4.0")
        self.assertTrue((self.root / novel_project.CODEX_TASK_PATH).is_file())
        self.assertTrue(Path(task["historyPath"]).is_file())
        self.assertEqual(len(novel_project.task_history_payload(self.root)), 1)

    def test_validation_reports_placeholder_file_lines_and_actions(self):
        self.initialize()
        validation = novel_project.validation_payload(self.root)
        issue = next(
            item
            for item in validation["warnings"]
            if item["code"] == "placeholder" and item["path"] == "设定/故事圣经.md"
        )
        self.assertGreater(issue["line"], 0)
        self.assertGreater(len(issue["locations"]), 1)
        self.assertIn("第", issue["detail"])
        self.assertIn("打开文件", issue["action"])
        self.assertEqual(validation["summary"]["warnings"], len(validation["warnings"]))

    def test_review_files_and_guide_merge_require_completed_suggestion(self):
        self.initialize()
        workspace = Path(self.temp.name)
        source = workspace / "指南.md"
        source.write_text("# 原指南\n\n原有规则。\n", encoding="utf-8")
        guide = novel_project.import_guide(workspace, str(source), "指南", "通用")
        created = novel_project.ensure_review_files(self.root)
        self.assertEqual(created, [])  # 新工程模板已包含复盘文件。
        with self.assertRaises(novel_project.ProjectError):
            novel_project.merge_review_into_guide(workspace, self.root, guide["id"])

        suggestion = self.root / "复盘/指南更新建议.md"
        suggestion.write_text(
            "# 指南更新建议\n\n## 通用经验候选\n\n"
            "当章节连续两次只解释背景而没有人物选择时，读者推进感会下降。"
            "证据来自第001章与第002章；适用于剧情驱动型作品，不适用于纯散文实验。"
            "反例是以语言氛围为唯一阅读承诺的短篇。建议加入章节检查清单。\n",
            encoding="utf-8",
        )
        merged = novel_project.merge_review_into_guide(workspace, self.root, guide["id"])
        self.assertEqual(merged["version"], 2)
        guide_text = (workspace / merged["path"]).read_text(encoding="utf-8")
        self.assertIn("来自《雾港来信》的审核后经验", guide_text)

    def test_workspace_path_cannot_escape(self):
        with self.assertRaises(novel_project.ProjectError):
            novel_project.path_within(Path(self.temp.name), "../escape")

    def test_next_refuses_missing_required_file(self):
        self.initialize()
        (self.root / "大纲/总纲.md").unlink()
        with self.assertRaises(novel_project.ProjectError):
            novel_project.command_next(Namespace(project=str(self.root)))

        dashboard = novel_project.dashboard_payload(self.root)
        self.assertFalse(dashboard["next"]["ready"])
        self.assertIn("大纲/总纲.md", dashboard["next"]["blockers"])

    def test_sync_validate_and_statistics(self):
        self.initialize()
        self.add_chapter(1)
        self.add_summary(1)
        synced = novel_project.command_sync(Namespace(project=str(self.root)))
        self.assertEqual(synced["current_chapter"], 1)
        validation = novel_project.command_validate(Namespace(project=str(self.root)))
        self.assertTrue(validation["ok"])
        self.assertFalse(any(item["code"] == "state_stale" for item in validation["warnings"]))
        status = novel_project.status_payload(self.root)
        self.assertGreater(status["total_units"], 3000)
        self.assertEqual(status["average_chapter_units"], status["total_units"])

    def test_detects_chapter_gap_and_unrecognized_name(self):
        self.initialize()
        self.add_chapter(2, "跳章", repeats=1)
        (self.root / "正文/临时稿.md").write_text("内容", encoding="utf-8")
        validation = novel_project.command_validate(Namespace(project=str(self.root)))
        self.assertFalse(validation["ok"])
        self.assertTrue(any(item["code"] == "chapter_sequence" for item in validation["errors"]))
        self.assertTrue(any(item["code"] == "chapter_filename" for item in validation["warnings"]))

    def test_import_gb18030_manuscript_and_split_chapters(self):
        source = Path(self.temp.name) / "旧稿.txt"
        source.write_bytes("前言\n第1章 初见\n码头有雾。\n第2章 来信\n信从未来寄来。\n".encode("gb18030"))
        target = Path(self.temp.name) / "导入小说"
        args = Namespace(
            source=str(source),
            project=str(target),
            title="旧港",
            genre="悬疑",
            premise="一封信改变旧港。",
            target_words=80000,
            chapter_words=2500,
        )
        result = novel_project.command_import(args)
        self.assertEqual(result["encoding"], "gb18030")
        self.assertEqual(result["imported_chapters"], 2)
        self.assertFalse(result["needs_chapter_analysis"])
        self.assertTrue((target / "正文/第001章_初见.md").is_file())
        self.assertTrue((target / "正文/第002章_来信.md").is_file())
        self.assertEqual(novel_project.load_state(target)["current_chapter"], 2)
        self.assertTrue((target / "工作台.html").is_file())

    def test_import_without_headings_preserves_original_for_analysis(self):
        source = Path(self.temp.name) / "无章节稿.md"
        source.write_text("这是一段没有章节标题的旧稿。", encoding="utf-8")
        target = Path(self.temp.name) / "待分析小说"
        args = Namespace(
            source=str(source),
            project=str(target),
            title="无题",
            genre="现实",
            premise="等待分析。",
            target_words=50000,
            chapter_words=2000,
        )
        result = novel_project.command_import(args)
        self.assertEqual(result["imported_chapters"], 0)
        self.assertTrue(result["needs_chapter_analysis"])
        self.assertEqual((target / "导入/原稿.md").read_text(encoding="utf-8"), source.read_text(encoding="utf-8"))

    def test_export_markdown_and_refuse_overwrite(self):
        self.initialize()
        self.add_chapter(1, "初见", repeats=10)
        self.add_chapter(2, "来信", repeats=10)
        self.add_summary(2)
        novel_project.command_sync(Namespace(project=str(self.root)))
        args = Namespace(project=str(self.root), format="md", output=None, force=False)
        result = novel_project.command_export(args)
        output = Path(result["output"])
        self.assertTrue(output.is_file())
        manuscript = output.read_text(encoding="utf-8")
        self.assertLess(manuscript.index("第001章"), manuscript.index("第002章"))
        with self.assertRaises(novel_project.ProjectError):
            novel_project.command_export(args)

    def test_export_plain_text_removes_markdown_headings(self):
        self.initialize()
        self.add_chapter(1, "初见", repeats=10)
        novel_project.command_sync(Namespace(project=str(self.root)))
        result = novel_project.command_export(
            Namespace(project=str(self.root), format="txt", output=None, force=False)
        )
        self.assertNotIn("# 第001章", Path(result["output"]).read_text(encoding="utf-8"))

    def test_dashboard_has_embedded_data_and_no_placeholder(self):
        self.initialize()
        html = (self.root / "工作台.html").read_text(encoding="utf-8")
        self.assertIn("雾港来信", html)
        self.assertIn('role="tablist"', html)
        self.assertNotIn("__NOVEL_DATA__", html)


if __name__ == "__main__":
    unittest.main()
