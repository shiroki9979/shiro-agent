---
name: delegate-to-grok
description: Grok 派工：把任務或技能交給 xAI Grok Build CLI 在背景執行並驗收結果。使用於要求讓 Grok 執行任務、在 Grok 中跑某個技能或 slash command，或接續先前的 Grok session 時。
---

# delegate-to-grok

> 建立日期：2026-12-10
> 最後更新：2026-12-17

以 [`scripts/delegate.py`](scripts/delegate.py) 呼叫 `grok -p` 執行一個任務，讀回 JSON 報告後由呼叫端驗收。Grok 以 `--always-approve` 執行，會直接改檔與執行指令；隔離與驗收是本技能的責任。

## 步驟

### 1. 確定派工內容

完成條件：已知 `--cwd`（目標 repo 根目錄）、任務文字，以及要觸發的技能名稱（若有）。

- Grok 的技能名稱沒有 plugin 命名空間：`/shiro-agent:implement-spec-without-review` 傳為 `--skill implement-spec-without-review`。
- 任務文字需自足：Grok 看不到本對話，路徑、issue 編號、驗收標準都寫進去。

### 2. 選擇隔離方式

預設由 Grok 開新的 git worktree（腳本傳 `--worktree`），原 checkout 保持不變。Grok 的 worktree 位於 `~/.grok/worktrees/` 下，從 `--cwd` 的 HEAD 以 detached HEAD 建立：原 checkout 未提交的改動不會帶過去，需要時先提交。以下情況加 `--no-worktree`：

- 被派的技能自己會建立 worktree（例如 `implement-spec-without-review`）。
- 使用者明確要求在目前 checkout 上修改。

### 3. 執行

```bash
python3 <本技能目錄>/scripts/delegate.py --cwd <repo> [--skill <name>] [--no-worktree] "<任務文字>"
```

- 實作類任務常超過數分鐘，以背景方式執行（Claude Code 為 Bash 的 `run_in_background`），完成後再讀輸出。
- `--resume <session_id>` 接續同一 session：`--cwd` 傳上次報告的 `cwd`，腳本不會另開 worktree，以沿用 session 留下的未提交改動。
- 其他參數：`--max-turns`（預設 200）、`--timeout` 秒數（預設 3600）。
- `grok` 不在 PATH 時，設定環境變數 `GROK_BIN` 為絕對路徑（官方安裝位置為 `~/.local/bin/grok`）。

### 4. 讀取報告

腳本在 stdout 輸出單一 JSON，依 `status` 分支：

| status | 處理 |
| :--- | :--- |
| `success` | 進入步驟 5；`cwd` 為 Grok 實際工作目錄（使用 worktree 時即 worktree 路徑） |
| `failed` | 回報 `error` 與 `grok_exit_code`；有 `session_id` 且能補充指示時，以 `--resume` 搭配上次的工作目錄再派一次 |
| `timeout` | 回報逾時；Grok 已被終止，檢查 `--cwd` 或 worktree 中的半成品 |
| `refused` | 目前已在被派工的 agent 內（`SHIRO_DELEGATE_DEPTH` 已設定），直接自行處理任務或回報，不再轉派 |

### 5. 驗收

完成條件：在報告的 `cwd` 中執行專案文件記載的完整測試指令並取得結果，且已讀過 `git status`、`git log` 與 `git diff`（Grok 常留下未提交的改動）。

最終回報包含：`status`、`session_id`、工作目錄或分支、測試結果、變更摘要與發現的問題。合併回使用者分支、推送遠端或以 `git worktree remove` 清除 worktree，留待使用者指示。
