import json
import posixpath
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
# 與 ruff 排除範圍一致
EXCLUDED_DIRS = (".agents/", "archived-skills/", "dist/")

INLINE_LINK = re.compile(r"\]\(([^)\s]+)")
REFERENCE_DEFINITION = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(\S+)", re.MULTILINE)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
CODE_SPAN = re.compile(r"(`+).+?\1")
# 任何 URI scheme（http:、https:、mailto:、file: 等）都不是相對路徑
URI_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def tracked_markdown_files():
    """回傳受版控且不在排除目錄內的 Markdown 檔。"""
    output = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.md"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [
        REPO_ROOT / name
        for name in output.split("\0")
        if name and not name.startswith(EXCLUDED_DIRS)
    ]


def find_broken_links(markdown_path, repo_root=None):
    """回傳 Markdown 檔中目標不存在的相對連結。

    給定 repo_root 時，自建技能與 Skill Addendum 內的連結依部署後的技能目錄佈局解析。
    """
    text = _strip_code(markdown_path.read_text(encoding="utf-8"))
    targets = INLINE_LINK.findall(text) + REFERENCE_DEFINITION.findall(text)
    return [
        target
        for target in targets
        if _is_relative(target)
        and not _target_exists(markdown_path, target.split("#", 1)[0], repo_root)
    ]


def _strip_code(text):
    """移除圍欄程式碼區塊與行內程式碼，其中的連結只是範例。"""
    kept_lines = []
    open_fence = None
    for line in text.splitlines():
        fence = FENCE.match(line)
        if open_fence is None and fence:
            open_fence = fence.group(1)
        elif open_fence is not None:
            if fence and fence.group(1).startswith(open_fence):
                open_fence = None
        else:
            kept_lines.append(CODE_SPAN.sub("", line))
    return "\n".join(kept_lines)


def _is_relative(target):
    return not (target.startswith("#") or URI_SCHEME.match(target))


def _target_exists(markdown_path, file_part, repo_root):
    if repo_root is not None:
        deployed = _deployed_skill_path(markdown_path, repo_root)
        if deployed is not None:
            resolved = posixpath.normpath(
                posixpath.join(posixpath.dirname(deployed), file_part)
            )
            skill, _, rest = resolved.partition("/")
            if resolved != ".." and not resolved.startswith("../"):
                return _skill_file_exists(repo_root, skill, rest)
    return (markdown_path.parent / file_part).exists()


def _deployed_skill_path(markdown_path, repo_root):
    """回傳檔案部署後相對於技能根目錄的路徑；非技能檔案回傳 None。"""
    parts = markdown_path.relative_to(repo_root).parts
    if len(parts) >= 3 and parts[0] == "custom-skills":
        return posixpath.join(*parts[1:])
    if len(parts) == 2 and parts[0] == "skill-addenda":
        return posixpath.join(Path(parts[1]).stem, "SKILL.md")
    return None


def _skill_file_exists(repo_root, skill, rest):
    custom_skill = repo_root / "custom-skills" / skill
    if custom_skill.is_dir():
        return (custom_skill / rest).exists()
    # 第三方技能不納入版控，只能確認它列在 lock 檔中
    return skill in _third_party_skills(repo_root)


def _third_party_skills(repo_root):
    lock = json.loads((repo_root / "skills-lock.json").read_text(encoding="utf-8"))
    return lock["skills"].keys()


class FindBrokenLinksTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, relative_path, content):
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def test_reports_relative_link_to_missing_file(self):
        doc = self.write("doc.md", "See [guide](missing.md).\n")

        self.assertEqual(find_broken_links(doc), ["missing.md"])

    def test_ignores_external_links_and_pure_anchors(self):
        doc = self.write(
            "doc.md",
            "[a](https://example.com/x.md) [b](http://example.com) "
            "[c](mailto:me@example.com) [d](#section)\n",
        )

        self.assertEqual(find_broken_links(doc), [])

    def test_checks_file_part_of_link_with_anchor(self):
        self.write("docs/guide.md", "# Guide\n")
        doc = self.write(
            "docs/index.md",
            "[ok](guide.md#guide) [bad](gone.md#top)\n",
        )

        self.assertEqual(find_broken_links(doc), ["gone.md#top"])

    def test_ignores_links_inside_code(self):
        doc = self.write(
            "doc.md",
            "Use `[x](inline.md)` like this.\n"
            "\n"
            "```markdown\n"
            "[example](fenced.md)\n"
            "```\n"
            "\n"
            "~~~\n"
            "[example](tilde.md)\n"
            "~~~\n",
        )

        self.assertEqual(find_broken_links(doc), [])

    def test_reports_reference_definition_to_missing_file(self):
        doc = self.write(
            "doc.md",
            "See [guide][g] and [site][s].\n\n[g]: missing.md\n[s]: https://example.com\n",
        )

        self.assertEqual(find_broken_links(doc), ["missing.md"])


class SkillLinksTest(unittest.TestCase):
    """技能間的連結依部署後的技能目錄佈局解析（第三方技能不納入版控）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.write("skills-lock.json", '{"skills": {"third-party": {}}}')
        self.write("custom-skills/sibling/SKILL.md", "# Sibling\n")

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, relative_path, content):
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def test_custom_skill_may_link_to_sibling_and_third_party_skills(self):
        doc = self.write(
            "custom-skills/mine/SKILL.md",
            "[a](../sibling/SKILL.md) [b](../third-party/SKILL.md)\n",
        )

        self.assertEqual(find_broken_links(doc, self.root), [])

    def test_custom_skill_link_to_unknown_skill_or_missing_file_is_broken(self):
        doc = self.write(
            "custom-skills/mine/SKILL.md",
            "[a](../unknown/SKILL.md) [b](../sibling/missing.md)\n",
        )

        self.assertEqual(
            find_broken_links(doc, self.root),
            ["../unknown/SKILL.md", "../sibling/missing.md"],
        )

    def test_addendum_links_resolve_inside_its_third_party_skill(self):
        doc = self.write("skill-addenda/third-party.md", "[f](./FORMAT.md)\n")

        self.assertEqual(find_broken_links(doc, self.root), [])


class RepositoryMarkdownLinksTest(unittest.TestCase):
    def test_tracked_markdown_has_no_broken_relative_links(self):
        broken = {
            str(path.relative_to(REPO_ROOT)): links
            for path in tracked_markdown_files()
            if (links := find_broken_links(path, REPO_ROOT))
        }

        self.assertEqual(broken, {})


if __name__ == "__main__":
    unittest.main()
