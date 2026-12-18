# Agent 指南：shiro-agent

> 建立日期：2026-08-24
> 最後更新：2026-12-18

本專案為跨平台 AI 開發環境（Antigravity, Cursor, Claude 等）之設定檔、共用行為規範與 Agent Skills 集中管理庫。

---

## 核心架構與單一真實來源 (Single Source of Truth)

- **共用規範**：[shared/](shared) 為規範唯一修改點，包含 [identity.md](shared/identity.md)、[coding-style.md](shared/coding-style.md) 與 [writing-style.md](shared/writing-style.md)。主標題採用 `##`（H2）以適配入口模板 `# Rules` 的單一 H1 結構。嚴禁直接在 `configs/` 或 `dist/` 硬編碼修改共用規則。
- **自建技能**：[custom-skills/](custom-skills)，每個技能必須包含 `SKILL.md`。支援以 `<!-- INCLUDE:shared/... -->` 標籤動態注入共用規範。
- **第三方技能**：[skills-lock.json](skills-lock.json) 為唯一來源紀錄，檔案不納入版控；新 clone 後執行 `make skills-restore` 還原至本機 `.agents/skills/`，再以社群標準 CLI（`npx skills`）管理。完整技能功能與架構請參閱 [docs/third-party-skills.md](docs/third-party-skills.md)。
- **Private Skill**：內容不可公開（內部流程、主機名稱、客戶資訊）的技能放於 `private-skills/<技能名稱>/SKILL.md`。整個目錄不納入版控；編譯與部署比照自建技能，但不打包進 Claude Plugin，換機器也不會隨 repo 帶走；依據見 [ADR-0006](docs/adr/0006-add-untracked-private-skills-excluded-from-claude-plugin.md)。
- **Skill Addendum**：需調整第三方技能時，於 [skill-addenda/](skill-addenda) 新增 `<技能名稱>.md`，編譯時附加至輸出的 `SKILL.md`，不修改 `.agents/skills/` 原檔；依據見 [ADR-0004](docs/adr/0004-append-local-addenda-to-third-party-skills.md)。
- **目標設定**：[configs/](configs) 存放針對各 Agent 的入口設定與特定設定檔（`antigravity/`、`codex/`、`cursor/`、`claude/`）。
- **架構決策與術語**：術語遵循 [GLOSSARY.md](GLOSSARY.md)，重大架構決策記錄於 [docs/adr/](docs/adr)，格式以 `domain-modeling` 的 ADR-FORMAT 為基準，並依 [adr-writing](custom-skills/adr-writing/SKILL.md) 的本地延伸規則撰寫。

---

## 開發工作流程與常用指令

專案使用 `uv` 與 `make` 作為指令入口：

| 動作 | 指令 | 說明 |
| :--- | :--- | :--- |
| **執行測試** | `make test` | 執行單元測試套件（`uv run python -m unittest discover -s tests -p "test_*.py" -v`） |
| **程式碼檢查** | `make lint`, `make format` | 以 ruff 執行靜態與格式檢查；`format` 自動修正（設定見 `pyproject.toml`，排除 `.agents/`、`archived-skills/`、`dist/` 與 Markdown） |
| **Markdown 檢查** | `make lint-md` | 以 markdownlint-cli2 檢查 Markdown 格式（設定見 `.markdownlint-cli2.jsonc`）；相對連結檢查位於 `tests/test_markdown_links.py`，隨 `make test` 執行 |
| **編譯設定** | `make build` | 展開模板並聚合技能至 `dist/`，並產出可上傳 claude.ai 的 Claude Plugin（`dist/claude-plugin/shiro-agent.zip`） |
| **預覽部署** | `make dry-run` | 模擬編譯與部署流程 |
| **部署發布** | `make deploy` | 編譯並同步至全域系統路徑（`~/.agents`, `~/.gemini/config`, `~/.cursor`, `~/.claude`, `~/.codex`），自動產生 `.bak` |
| **技能管理** | `make skills-restore`, `make skills-list`, `make skills-add PKG=<source>`, `make skills-update` | 依 lock 檔還原、管理與更新第三方 Agent Skills；新 clone 須先 `make skills-restore` 才能 `make build` |
| **版本發布** | `make release TAG=vX.Y.Z` | 執行測試後建立註解 Git Tag；需另行 `git push origin <tag>` |

---

## Agent 開發與協作規範

1. **技能撰寫原則**：
   - 新增自建技能、調整觸發範圍或驗證技能行為時，參閱 [技能撰寫與驗證指南](docs/skill-authoring-guide.md)。
   - 技能描述（`description`）為觸發路徑之 Context Pointer，語句首字前置關鍵動詞或領域名詞，精確定義適用情境。
   - 遵守漸進式揭露（Progressive Disclosure）：高頻或共通指引留在本體，邊界與深入參考拆分至獨立文件。
   - 自建技能（`custom-skills/`）、第三方技能（`.agents/skills/`）與 Private Skill（`private-skills/`）三種來源的目錄名稱不得互相衝突。
2. **架構決策紀錄 (ADR)**：
   - 提議或新增 ADR 須滿足「難以逆轉、無脈絡下令人意外、源自真實取捨」三大門檻，並依循 [adr-writing](custom-skills/adr-writing/SKILL.md)；依據見 [ADR-0005](docs/adr/0005-keep-only-current-decisions-in-adrs.md)。
3. **測試與品質把關**：
   - 修改 [scripts/build.py](scripts/build.py) 或核心編譯邏輯時，須遵循 TDD 流程並同步於 [tests/test_build.py](tests/test_build.py) 新增/維護測試案例。
   - 提交任何變更前，一律執行 `make lint`、`make lint-md` 與 `make test` 確保檢查與測試通過。
4. **溝通與行為原則**（詳見 [shared/identity.md](shared/identity.md)）：
   - 預設使用正體中文回覆。
   - 保持客觀、簡潔、直接切入重點；不使用表情符號。
   - 遇架構決策或技術選型時，主動列出各方案的取捨（優點、成本、風險、適用情境）。

---

## Agent skills

### Issue tracker

Issues and specs for this repo live as GitHub issues (`shiroki9979/shiro-agent`). See `docs/agents/issue-tracker.md`.

### Triage labels

The default 5 canonical triage roles mapped 1:1 (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` + `docs/adr/` at repo root). See `docs/agents/domain.md`.
