#!/usr/bin/env python3
"""Build and deployment script for agent configurations.

Compiles shared markdown guidelines into agent-specific configs,
and copies/deploys them to target environments.
"""

import argparse
import json
import os
import re
import shutil
import stat
import tempfile
import zipfile
from collections.abc import Iterable
from enum import Enum
from pathlib import Path
from typing import NamedTuple

INCLUDE_PATTERN = re.compile(r"<!--\s*INCLUDE:([^\s>]+)\s*-->")

# Claude Code 保留給 claude.ai 同步技能的目錄名稱，使用者技能以此命名時不會被載入
CLAUDE_RESERVED_SKILL_NAME = "synced"
CLAUDE_RESERVED_SKILL_PREFIX = "anthropic-skills"


# 依序掃描，任兩個來源同名即中止編譯
class SkillSource(Enum):
    CUSTOM = "custom-skills"
    THIRD_PARTY = ".agents/skills"
    PRIVATE = "private-skills"


# 第三方技能由 skills-lock.json 還原，完整性另由 validate_locked_skills_restored 把關
SKILL_MD_REQUIRED_SOURCES = {SkillSource.CUSTOM, SkillSource.PRIVATE}


class DiscoveredSkill(NamedTuple):
    source: SkillSource
    directory: Path


SKILL_ADDENDA_DIR = "skill-addenda"
SKILLS_LOCK_FILE = "skills-lock.json"
# 第三方技能不納入版控，新 clone 須先依 skills-lock.json 還原
SKILLS_RESTORE_HINT = (
    "Run 'make skills-restore' to restore third-party skills from skills-lock.json."
)
# 超過這個數量時只報數量；整份名單會把還原指令淹沒
MISSING_SKILL_NAME_LIMIT = 8

# claude.ai 依 plugin 名稱判斷覆蓋或新增，改名會在 web 端多出一份
CLAUDE_PLUGIN_NAME = "shiro-agent"
CLAUDE_PLUGIN_DESCRIPTION = "shiro-agent 編譯的個人 Agent Skills（自建與第三方）"
# Private Skill 不打包進 Claude Plugin，避免私密內容隨上傳離開本機
CLAUDE_PLUGIN_SKILL_SOURCES = (SkillSource.CUSTOM, SkillSource.THIRD_PARTY)
# zip 時間戳下限；固定後相同來源產出相同 bytes，可比對 hash 判斷是否需重新上傳
ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
# claude.ai 上傳時拒絕 description 含 XML 標籤的技能，整個 plugin 都會被退回
FRONTMATTER_PATTERN = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
FRONTMATTER_DESCRIPTION_PATTERN = re.compile(
    r"^description:(.*?)(?=^\S|\Z)", re.MULTILINE | re.DOTALL
)
XML_TAG_PATTERN = re.compile(r"</?[A-Za-z][^<>]*>")

DEFAULT_DEPLOY_PATHS: dict[str, Path] = {
    "agents": Path.home() / ".agents",
    "antigravity": Path.home() / ".gemini" / "config",
    "cursor": Path.home() / ".cursor",
    "claude": Path.home() / ".claude",
    "codex": Path.home() / ".codex",
}

TARGET_OUTPUT_DIRS = {
    "skills": ".agents",
    "antigravity": "antigravity",
    "cursor": "cursor",
    "claude": "claude",
    "codex": "codex",
    "claude-plugin": "claude-plugin",
}

DEPLOY_MANIFEST_NAME = ".shiro-agent-deploy.json"
# 標記輸出目錄由本腳本建立；整個目錄重建前以此確認不會刪到使用者自選 --out-dir 下的其他檔案
BUILD_MARKER_NAME = ".shiro-agent-build"
# 隱藏檔（.DS_Store、.gitkeep 等）與 Python 快取屬於本機環境產物，不應隨技能散佈
SKIPPED_SKILL_DIR_NAMES = {"__pycache__"}
TARGET_DEPLOY_RULES = {
    "skills": {
        "agents": ["skills/", "skills-lock.json"],
        "antigravity": ["skills/"],
        "claude": ["skills/"],
    },
    "antigravity": {"antigravity": ["rules/", "mcp_config.json", "hooks.json"]},
    "cursor": {"cursor": ["rules/", "settings.json"]},
    "claude": {"claude": ["CLAUDE.md"]},
    "codex": {"codex": ["AGENTS.md"]},
    # claude.ai 僅接受手動上傳，只編譯不部署
    "claude-plugin": {},
}


def expand_includes(content: str, root_dir: Path) -> str:
    """展開模板中的 <!-- INCLUDE:path --> 標籤。

    為實現單一真實來源 (Single Source of Truth)，將共用規範動態注入目標設定。
    """

    def _replacer(match: re.Match) -> str:
        rel_path = match.group(1).strip()
        target_path = (root_dir / rel_path).resolve()

        if not target_path.exists() or not target_path.is_file():
            raise FileNotFoundError(
                f"Included file not found: {rel_path} (resolved: {target_path})"
            )

        included_content = target_path.read_text(encoding="utf-8").rstrip("\r\n")
        # 遞迴展開巢狀 include
        return expand_includes(included_content, root_dir)

    return INCLUDE_PATTERN.sub(_replacer, content)


def process_file(src_path: Path, dest_path: Path, root_dir: Path) -> None:
    """處理單一檔案，若為 markdown 則展開 include，其餘直接複製。"""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    if src_path.suffix.lower() in [".md", ".mdc"]:
        raw_text = src_path.read_text(encoding="utf-8")
        compiled_text = expand_includes(raw_text, root_dir)
        dest_path.write_text(compiled_text, encoding="utf-8")
    else:
        shutil.copy2(src_path, dest_path)


def validate_skill_name(skill_name: str) -> None:
    """拒絕 Claude Code 保留的技能名稱，避免部署後靜默不載入。"""
    lowered = skill_name.lower()
    if lowered == CLAUDE_RESERVED_SKILL_NAME or lowered.startswith(
        CLAUDE_RESERVED_SKILL_PREFIX
    ):
        raise ValueError(
            f"Skill name '{skill_name}' is reserved by Claude Code and would not be loaded."
        )


def load_skill_addenda(repo_root: Path) -> dict[str, Path]:
    """收集 skill-addenda/<技能名稱>.md，作為第三方技能的本地補充段落。"""
    addenda_root = repo_root / SKILL_ADDENDA_DIR
    if not addenda_root.exists():
        return {}
    return {path.stem: path for path in addenda_root.glob("*.md")}


def validate_skill_addenda(
    addenda: dict[str, Path], discovered_skills: dict[str, DiscoveredSkill]
) -> None:
    """補充段落只服務第三方技能；對不到時中斷，避免上游移除或名稱打錯後靜默失效。"""
    for skill_name in addenda:
        if not is_third_party_skill(discovered_skills, skill_name):
            raise ValueError(
                f"Skill addendum '{skill_name}' has no matching third-party skill "
                f"in '{SkillSource.THIRD_PARTY.value}/'; "
                f"custom and private skills are edited directly. {SKILLS_RESTORE_HINT}"
            )


def is_third_party_skill(
    discovered_skills: dict[str, DiscoveredSkill], skill_name: str
) -> bool:
    skill = discovered_skills.get(skill_name)
    return skill is not None and skill.source is SkillSource.THIRD_PARTY


def validate_locked_skills_restored(
    repo_root: Path, discovered_skills: dict[str, DiscoveredSkill]
) -> None:
    """skills-lock.json 列出的第三方技能皆須已還原，避免靜默編譯出缺漏的 dist/。"""
    lock_file = repo_root / SKILLS_LOCK_FILE
    if not lock_file.exists():
        return
    locked = json.loads(lock_file.read_text(encoding="utf-8")).get("skills", {})
    missing = sorted(
        name for name in locked if not is_third_party_skill(discovered_skills, name)
    )
    if missing:
        if len(missing) <= MISSING_SKILL_NAME_LIMIT:
            detail = f"Missing from '.agents/skills/': {', '.join(missing)}."
        else:
            detail = (
                f"{len(missing)} skills listed in {SKILLS_LOCK_FILE} "
                f"are missing from '.agents/skills/'."
            )
        raise FileNotFoundError(f"{SKILLS_RESTORE_HINT} {detail}")


def append_skill_addendum(skill_md: Path, addendum_path: Path, repo_root: Path) -> None:
    """僅附加至編譯輸出；上游原檔不動，以維持 skills-lock.json 雜湊與 `npx skills update` 可用。"""
    addendum = expand_includes(addendum_path.read_text(encoding="utf-8"), repo_root)
    base = skill_md.read_text(encoding="utf-8").rstrip("\r\n")
    skill_md.write_text(f"{base}\n\n{addendum}", encoding="utf-8")


def discover_skills(repo_root: Path) -> dict[str, DiscoveredSkill]:
    """依 SkillSource 順序收集含 SKILL.md 的技能目錄，回傳 {技能名稱: DiscoveredSkill}。

    custom-skills/ 與 private-skills/ 下缺少 SKILL.md 的目錄視為錯誤，避免技能靜默消失。
    """
    discovered_skills: dict[str, DiscoveredSkill] = {}
    for source in SkillSource:
        add_source_skills(discovered_skills, repo_root, source)
    return discovered_skills


def add_source_skills(
    discovered_skills: dict[str, DiscoveredSkill], repo_root: Path, source: SkillSource
) -> None:
    source_root = repo_root / source.value
    if not source_root.exists():
        return
    for skill_dir in source_root.glob("*"):
        if not skill_dir.is_dir():
            continue
        if not has_skill_md(skill_dir):
            reject_required_skill_without_skill_md(skill_dir, source)
            continue
        existing = discovered_skills.get(skill_dir.name)
        if existing is not None:
            raise ValueError(
                f"Skill name collision detected for '{skill_dir.name}': exists in both "
                f"'{existing.source.value}/' and '{source.value}/'."
            )
        discovered_skills[skill_dir.name] = DiscoveredSkill(source, skill_dir)


def has_skill_md(skill_dir: Path) -> bool:
    # 比對實際檔名：大小寫不敏感的檔案系統（macOS、Windows）上 exists() 會把 skill.md 當成 SKILL.md
    return any(item.name == "SKILL.md" for item in skill_dir.iterdir())


def reject_required_skill_without_skill_md(
    skill_dir: Path, source: SkillSource
) -> None:
    if source not in SKILL_MD_REQUIRED_SOURCES:
        return
    if is_skipped_skill_file(Path(skill_dir.name)):
        return
    raise FileNotFoundError(
        f"Skill directory '{source.value}/{skill_dir.name}' has no "
        "SKILL.md: add SKILL.md or delete the directory."
    )


def write_skills(
    repo_root: Path,
    skills_out: Path,
    sources: Iterable[SkillSource] = tuple(SkillSource),
) -> list[tuple[str, Path]]:
    """編譯 sources 指定來源的 Skills 至 skills_out/<技能名稱>/。

    同名、Skill Addendum 與 skills-lock.json 檢查涵蓋全部來源，不受 sources 影響。
    回傳 (技能名稱, 技能內相對路徑) 清單，供呼叫端決定部署去向。
    """
    written: list[tuple[str, Path]] = []
    included_sources = set(sources)
    discovered_skills = discover_skills(repo_root)

    validate_locked_skills_restored(repo_root, discovered_skills)
    addenda = load_skill_addenda(repo_root)
    validate_skill_addenda(addenda, discovered_skills)
    for skill_name, (source, skill_dir) in discovered_skills.items():
        if source not in included_sources:
            continue
        validate_skill_name(skill_name)
        dest_skill_dir = skills_out / skill_name
        dest_skill_dir.mkdir(parents=True, exist_ok=True)
        for item in skill_dir.glob("**/*"):
            rel_to_skill = item.relative_to(skill_dir)
            if item.is_file() and not is_skipped_skill_file(rel_to_skill):
                process_file(item, dest_skill_dir / rel_to_skill, repo_root)
                written.append((skill_name, rel_to_skill))
        addendum_path = addenda.get(skill_name)
        if addendum_path is not None:
            append_skill_addendum(dest_skill_dir / "SKILL.md", addendum_path, repo_root)

    return written


def is_skipped_skill_file(rel_to_skill: Path) -> bool:
    return any(
        part.startswith(".") or part in SKIPPED_SKILL_DIR_NAMES
        for part in rel_to_skill.parts
    )


def compile_skills(repo_root: Path, out_dir: Path) -> list[tuple[Path, Path]]:
    """編譯 Skills 至 dist/.agents/skills/，並派發至各 Target Agent 的全域技能目錄。"""
    pairs: list[tuple[Path, Path]] = []
    target_out = out_dir / ".agents" / "skills"

    for skill_name, rel_to_skill in write_skills(repo_root, target_out):
        dest_item = target_out / skill_name / rel_to_skill
        for agent_key in ["agents", "antigravity", "claude"]:
            deploy_path = (
                DEFAULT_DEPLOY_PATHS[agent_key] / "skills" / skill_name / rel_to_skill
            )
            pairs.append((dest_item, deploy_path))

    # 同步 skills-lock.json 至全域 .agents 目錄
    lock_file = repo_root / SKILLS_LOCK_FILE
    if lock_file.exists():
        dest_lock = out_dir / ".agents" / "skills-lock.json"
        process_file(lock_file, dest_lock, repo_root)
        pairs.append((dest_lock, DEFAULT_DEPLOY_PATHS["agents"] / "skills-lock.json"))

    return pairs


def compile_claude_plugin(repo_root: Path, out_dir: Path) -> list[tuple[Path, Path]]:
    """將 Custom Skill 與 Third-party Skill 打包為可上傳至 claude.ai 的 Claude Plugin（目錄與 zip）。

    claude.ai 只接受手動上傳，故不回傳部署配對。
    """
    target_out = out_dir / "claude-plugin"
    plugin_dir = target_out / CLAUDE_PLUGIN_NAME
    write_skills(repo_root, plugin_dir / "skills", sources=CLAUDE_PLUGIN_SKILL_SOURCES)
    validate_claude_ai_skill_descriptions(plugin_dir / "skills")

    manifest = plugin_dir / ".claude-plugin" / "plugin.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(
        json.dumps(
            {"name": CLAUDE_PLUGIN_NAME, "description": CLAUDE_PLUGIN_DESCRIPTION},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    write_reproducible_zip(plugin_dir, target_out / f"{CLAUDE_PLUGIN_NAME}.zip")
    return []


def validate_claude_ai_skill_descriptions(skills_dir: Path) -> None:
    """在打包前攔下 claude.ai 會拒收的 description，錯誤訊息指出技能名稱與標籤。"""
    for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
        frontmatter = FRONTMATTER_PATTERN.match(skill_md.read_text(encoding="utf-8"))
        description = frontmatter and FRONTMATTER_DESCRIPTION_PATTERN.search(
            frontmatter.group(1)
        )
        tags = XML_TAG_PATTERN.findall(description.group(1)) if description else []
        if tags:
            raise ValueError(
                f"Skill '{skill_md.parent.name}': SKILL.md description contains XML tags ({', '.join(tags)}), "
                "which claude.ai rejects on upload."
            )


def write_reproducible_zip(src_dir: Path, zip_path: Path) -> None:
    """將 src_dir 內容置於 zip 根目錄；固定時間戳、排序與權限，使相同來源產出相同 bytes。"""
    files = sorted(
        (path for path in src_dir.rglob("*") if path.is_file()),
        key=lambda path: path.relative_to(src_dir).as_posix(),
    )
    with zipfile.ZipFile(zip_path, "w") as archive:
        for path in files:
            info = zipfile.ZipInfo(
                path.relative_to(src_dir).as_posix(), date_time=ZIP_TIMESTAMP
            )
            info.compress_type = zipfile.ZIP_DEFLATED
            # 權限只保留可執行與否，避免不同 umask 造成 bytes 差異
            mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            archive.writestr(info, path.read_bytes())


def compile_antigravity(repo_root: Path, out_dir: Path) -> list[tuple[Path, Path]]:
    """編譯 Antigravity 設定檔與規則。"""
    pairs: list[tuple[Path, Path]] = []
    config_dir = repo_root / "configs" / "antigravity"
    target_out = out_dir / "antigravity"

    # 編譯 rules
    rules_src = config_dir / "rules"
    if rules_src.exists():
        for rule_file in rules_src.glob("*"):
            if rule_file.is_file():
                dest_file = target_out / "rules" / rule_file.name
                process_file(rule_file, dest_file, repo_root)
                pairs.append(
                    (
                        dest_file,
                        DEFAULT_DEPLOY_PATHS["antigravity"] / "rules" / rule_file.name,
                    )
                )

    # 複製 mcp_config.json 與 hooks.json
    for json_name in ["mcp_config.json", "hooks.json"]:
        json_src = config_dir / json_name
        if json_src.exists():
            dest_file = target_out / json_name
            process_file(json_src, dest_file, repo_root)
            pairs.append((dest_file, DEFAULT_DEPLOY_PATHS["antigravity"] / json_name))

    return pairs


def compile_cursor(repo_root: Path, out_dir: Path) -> list[tuple[Path, Path]]:
    """編譯 Cursor 設定檔與規則。"""
    pairs: list[tuple[Path, Path]] = []
    config_dir = repo_root / "configs" / "cursor"
    target_out = out_dir / "cursor"

    # 編譯 rules
    rules_src = config_dir / "rules"
    if rules_src.exists():
        for rule_file in rules_src.glob("*"):
            if rule_file.is_file():
                dest_file = target_out / "rules" / rule_file.name
                process_file(rule_file, dest_file, repo_root)
                pairs.append(
                    (
                        dest_file,
                        DEFAULT_DEPLOY_PATHS["cursor"] / "rules" / rule_file.name,
                    )
                )

    # 複製 settings.json
    settings_src = config_dir / "settings.json"
    if settings_src.exists():
        dest_file = target_out / "settings.json"
        process_file(settings_src, dest_file, repo_root)
        pairs.append((dest_file, DEFAULT_DEPLOY_PATHS["cursor"] / "settings.json"))

    return pairs


def compile_claude(repo_root: Path, out_dir: Path) -> list[tuple[Path, Path]]:
    """編譯 Claude 全域指示。

    MCP 不在此部署：Claude Code 使用者層 MCP 存於 ~/.claude.json（含 OAuth 與狀態資料），
    須以 `claude mcp add-json --scope user` 寫入，不可由部署整檔覆寫。
    """
    pairs: list[tuple[Path, Path]] = []
    config_dir = repo_root / "configs" / "claude"
    target_out = out_dir / "claude"

    # 編譯 CLAUDE.md
    claude_md = config_dir / "CLAUDE.md"
    if claude_md.exists():
        dest_file = target_out / "CLAUDE.md"
        process_file(claude_md, dest_file, repo_root)
        pairs.append((dest_file, DEFAULT_DEPLOY_PATHS["claude"] / "CLAUDE.md"))

    return pairs


def compile_codex(repo_root: Path, out_dir: Path) -> list[tuple[Path, Path]]:
    """編譯 Codex 全域指示。"""
    config_dir = repo_root / "configs" / "codex"
    codex_instruction = config_dir / "AGENTS.md"

    if not codex_instruction.exists():
        return []

    dest_file = out_dir / "codex" / "AGENTS.md"
    process_file(codex_instruction, dest_file, repo_root)
    return [(dest_file, DEFAULT_DEPLOY_PATHS["codex"] / "AGENTS.md")]


def compile_targets(
    targets: list[str], repo_root: Path, out_dir: Path
) -> list[tuple[Path, Path]]:
    """依指定目標列表編譯所有設定檔。"""
    validate_output_dir(repo_root, out_dir)
    out_dir = out_dir.resolve()
    selected = selected_targets(targets)
    reset_output_dir(out_dir)
    all_pairs: list[tuple[Path, Path]] = []

    target_map = {
        "skills": compile_skills,
        "antigravity": compile_antigravity,
        "cursor": compile_cursor,
        "claude": compile_claude,
        "codex": compile_codex,
        "claude-plugin": compile_claude_plugin,
    }

    for target in selected:
        all_pairs.extend(target_map[target](repo_root, out_dir))

    return all_pairs


def reset_output_dir(out_dir: Path) -> None:
    """清空整個輸出目錄，使其只含本次編譯產物。"""
    if out_dir.exists():
        validate_clearable_output_dir(out_dir)
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    (out_dir / BUILD_MARKER_NAME).write_text(
        "Generated by scripts/build.py; rebuilt on every build.\n", encoding="utf-8"
    )


def validate_clearable_output_dir(out_dir: Path) -> None:
    entries = list(out_dir.iterdir())
    for entry in entries:
        validate_managed_path(entry, out_dir)
    names = {entry.name for entry in entries}
    if BUILD_MARKER_NAME in names:
        return
    # 標記檔出現前建立的舊輸出只含目標子目錄，視為可清除
    unexpected = sorted(names - set(TARGET_OUTPUT_DIRS.values()))
    if unexpected:
        raise ValueError(
            f"Output directory is not a build output, refusing to clear: {out_dir} "
            f"(unexpected entries: {', '.join(unexpected)})"
        )


def validate_output_dir(repo_root: Path, out_dir: Path) -> None:
    repo_root = repo_root.resolve()
    out_dir = out_dir.resolve()
    if repo_root.is_relative_to(out_dir):
        raise ValueError(f"Output directory overlaps repository: {out_dir}")
    for source_name in [
        *(source.value for source in SkillSource),
        ".agents",
        "configs",
        "shared",
        SKILL_ADDENDA_DIR,
        ".git",
    ]:
        source_dir = (repo_root / source_name).resolve()
        if out_dir.is_relative_to(source_dir) or source_dir.is_relative_to(out_dir):
            raise ValueError(f"Output directory overlaps source directory: {out_dir}")


def selected_targets(targets: list[str]) -> list[str]:
    selected = (
        list(TARGET_OUTPUT_DIRS) if "all" in targets else list(dict.fromkeys(targets))
    )
    for target in selected:
        if target not in TARGET_OUTPUT_DIRS:
            raise ValueError(f"Unknown deployment target: {target}")
    return selected


def deploy(
    file_pairs: list[tuple[Path, Path]],
    dry_run: bool = False,
    backup: bool = True,
    *,
    targets: list[str] | None = None,
) -> list[str]:
    """部署現有檔案並清理上次部署後失去來源的檔案。"""
    manifest_path = DEFAULT_DEPLOY_PATHS["agents"] / DEPLOY_MANIFEST_NAME
    validate_managed_path(manifest_path, DEFAULT_DEPLOY_PATHS["agents"])
    previous = load_deploy_manifest(manifest_path)
    selected = selected_targets(targets if targets is not None else ["all"])
    current = collect_deployment_files(file_pairs, selected)
    stale_files = stale_deployment_files(previous, current)
    destinations = [dest_file for _, dest_file in file_pairs] + stale_files
    validate_deployment_paths(destinations, backup)

    actions: list[str] = []
    for file_pair in file_pairs:
        actions.extend(copy_deployed_file(file_pair, dry_run, backup))
    for dest_file in stale_files:
        actions.extend(remove_deployed_file(dest_file, dry_run, backup))
    if not dry_run:
        save_deploy_manifest(manifest_path, {**previous, **current})
    return actions


def collect_deployment_files(
    file_pairs: list[tuple[Path, Path]], selected: list[str]
) -> dict[str, list[str]]:
    # 只編譯目標不列入清單，revert 後舊版程式仍能讀取
    current: dict[str, list[str]] = {
        target: [] for target in selected if TARGET_DEPLOY_RULES[target]
    }
    for src_file, dest_file in file_pairs:
        if not src_file.is_file():
            raise FileNotFoundError(f"Deployment source not found: {src_file}")
        target, _, _ = deployment_scope(dest_file)
        if target not in current:
            raise ValueError(
                f"Deployment file does not belong to selected targets: {dest_file}"
            )
        current[target].append(str(dest_file))
    return {target: sorted(set(filenames)) for target, filenames in current.items()}


def stale_deployment_files(
    previous: dict[str, list[str]], current: dict[str, list[str]]
) -> list[Path]:
    return [
        Path(filename)
        for target, filenames in current.items()
        for filename in sorted(set(previous.get(target, [])) - set(filenames))
    ]


def validate_deployment_paths(destinations: list[Path], backup: bool) -> None:
    for dest_file in destinations:
        _, agent, _ = deployment_scope(dest_file)
        validate_managed_path(dest_file, DEFAULT_DEPLOY_PATHS[agent])
        if dest_file.exists() and not dest_file.is_file():
            raise ValueError(f"Expected a deployment file: {dest_file}")
        if backup:
            validate_managed_path(
                deployment_backup_path(dest_file), DEFAULT_DEPLOY_PATHS["agents"]
            )


def copy_deployed_file(
    file_pair: tuple[Path, Path], dry_run: bool, backup: bool
) -> list[str]:
    src_file, dest_file = file_pair
    if (
        dest_file.is_file()
        and stat.S_IMODE(src_file.stat().st_mode)
        == stat.S_IMODE(dest_file.stat().st_mode)
        and src_file.read_bytes() == dest_file.read_bytes()
    ):
        return []

    actions: list[str] = []
    if backup and dest_file.exists():
        actions.append(backup_deployed_file(dest_file, dry_run))
    if dry_run:
        return actions + [f"[DRY-RUN] Copy {src_file} -> {dest_file}"]

    dest_file.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_file, dest_file)
    return actions + [f"[DEPLOY] {src_file} -> {dest_file}"]


def remove_deployed_file(dest_file: Path, dry_run: bool, backup: bool) -> list[str]:
    actions: list[str] = []
    if backup and dest_file.exists():
        actions.append(backup_deployed_file(dest_file, dry_run))
    if dry_run:
        return actions + [f"[DRY-RUN] Remove {dest_file}"]

    if dest_file.exists():
        dest_file.unlink()
        actions.append(f"[REMOVE] {dest_file}")
    _, _, boundary = deployment_scope(dest_file)
    remove_empty_parents(dest_file.parent, boundary)
    return actions


def backup_deployed_file(dest_file: Path, dry_run: bool = False) -> str:
    backup_file = deployment_backup_path(dest_file)
    if dry_run:
        return f"[DRY-RUN] Backup {dest_file} -> {backup_file}"
    backup_file.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dest_file, backup_file)
    return f"[BACKUP] {dest_file} -> {backup_file}"


def deployment_backup_path(dest_file: Path) -> Path:
    _, agent, _ = deployment_scope(dest_file)
    relative_path = dest_file.relative_to(DEFAULT_DEPLOY_PATHS[agent])
    backup_file = (
        DEFAULT_DEPLOY_PATHS["agents"] / ".shiro-agent-backups" / agent / relative_path
    )
    return backup_file.with_suffix(backup_file.suffix + ".bak")


def validate_managed_path(path: Path, root: Path) -> None:
    for candidate in [path, *path.parents]:
        if candidate.is_symlink():
            raise ValueError(f"Symlink in managed path: {candidate}")
        if candidate == root:
            return
    raise ValueError(f"Path is outside managed root '{root}': {path}")


def deployment_scope(dest_file: Path) -> tuple[str, str, Path]:
    if not dest_file.is_absolute() or ".." in dest_file.parts:
        raise ValueError(f"Invalid deployment path: {dest_file}")
    for target, agent_rules in TARGET_DEPLOY_RULES.items():
        for agent, rules in agent_rules.items():
            root = DEFAULT_DEPLOY_PATHS[agent]
            for rule in rules:
                path = root / rule
                if (
                    rule.endswith("/")
                    and dest_file != path
                    and dest_file.is_relative_to(path)
                ):
                    return target, agent, path
                if not rule.endswith("/") and dest_file == path:
                    return target, agent, root
    raise ValueError(f"Deployment path is outside managed locations: {dest_file}")


def load_deploy_manifest(manifest_path: Path) -> dict[str, list[str]]:
    if not manifest_path.exists():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid deployment manifest: {manifest_path}: {error}"
        ) from error
    if (
        not isinstance(data, dict)
        or data.get("version") != 1
        or not isinstance(data.get("targets"), dict)
    ):
        raise ValueError(f"Invalid deployment manifest format: {manifest_path}")
    for target, filenames in data["targets"].items():
        if target not in TARGET_DEPLOY_RULES or not isinstance(filenames, list):
            raise ValueError(f"Invalid deployment manifest target: {target}")
        for filename in filenames:
            if (
                not isinstance(filename, str)
                or not Path(filename).is_absolute()
                or ".." in Path(filename).parts
            ):
                raise ValueError(f"Invalid deployment manifest path: {filename!r}")
            scope, _, _ = deployment_scope(Path(filename))
            if scope != target:
                raise ValueError(
                    f"Deployment manifest path does not match target '{target}': {filename}"
                )
    return data["targets"]


def remove_empty_parents(directory: Path, boundary: Path) -> None:
    while directory != boundary and directory.is_relative_to(boundary):
        if not directory.exists() or any(directory.iterdir()):
            return
        directory.rmdir()
        directory = directory.parent


def save_deploy_manifest(manifest_path: Path, targets: dict[str, list[str]]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=manifest_path.parent,
            prefix=manifest_path.name + ".",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(
                json.dumps({"version": 1, "targets": targets}, indent=2) + "\n"
            )
        os.replace(temporary_path, manifest_path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compile and deploy agent configurations."
    )
    parser.add_argument(
        "--target",
        nargs="+",
        choices=["all", *TARGET_OUTPUT_DIRS],
        default=["all"],
        help="Target configurations to compile/deploy (default: all)",
    )
    parser.add_argument(
        "--deploy",
        action="store_true",
        help="Deploy compiled files and remove obsolete managed files",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compile output and preview deployment without modifying target files",
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Disable centralized .bak backups when overwriting or removing files",
    )
    parser.add_argument(
        "--out-dir",
        type=str,
        default="dist",
        help="Directory to store compiled output (default: dist/)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    repo_root = Path(__file__).resolve().parent.parent
    out_dir = (repo_root / args.out_dir).resolve()

    print(f"Compiling targets: {', '.join(args.target)}")
    pairs = compile_targets(args.target, repo_root, out_dir)
    print(f"Successfully compiled {len(pairs)} file(s) into {out_dir}")

    if args.deploy or args.dry_run:
        print("\nDeploying configurations...")
        actions = deploy(
            pairs, dry_run=args.dry_run, backup=not args.no_backup, targets=args.target
        )
        for action in actions:
            print(f"  {action}")
        print(f"\nCompleted {len(actions)} deployment operation(s).")


if __name__ == "__main__":
    main()
