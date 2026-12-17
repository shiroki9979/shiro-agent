---
name: delegate-to-grok
description: Grok 派工：把任務或技能交給 xAI Grok Build CLI 在背景執行並驗收結果。使用於要求讓 Grok 執行任務、在 Grok 中跑某個技能或 slash command，或接續先前的 Grok session 時。
---

# delegate-to-grok

> 建立日期：2026-12-10
> 最後更新：2026-12-18

以 [`scripts/delegate.py`](scripts/delegate.py) 呼叫 `grok -p` 執行一個任務，讀回 JSON 報告後由呼叫端驗收，最後清理本次建立的 worktree。Grok 以 `--always-approve` 執行，會直接改檔與執行指令；隔離、驗收與清理是本技能的責任。

## 步驟

### 1. 確定派工內容

完成條件：已知 `--cwd`（目標 repo 根目錄）、任務文字、要觸發的技能名稱（若有），以及 model 與 effort。

- 技能名稱用 Grok 的名稱，不帶 Claude 的 plugin 命名空間：`/shiro-agent:implement-spec-without-review` 傳為 `--skill implement-spec-without-review`。短名稱與內建指令或其他技能衝突時，Grok 只接受限定名稱，此時改傳 `grok inspect --json` 中該技能的 `invocableAs`（例如 `--skill user:docs`）。
- 任務文字需自足：Grok 看不到本對話，路徑、issue 編號、驗收標準都寫進去。
- model 與 effort：使用者有指定時傳 `--model <id>`、`--effort <level>`。未指定時，model 用帳號預設（腳本從 `grok models` 讀出），effort 用 `high`。可用 model 以 `grok models` 列出；effort 可用 `none`、`minimal`、`low`、`medium`、`high`、`xhigh`、`max`，實際可用的等級依 model 而定。

### 2. 選擇隔離方式

預設由 Grok 開新的 git worktree，原 checkout 保持不變。腳本先讀出 `--cwd` 目前的 commit，傳 `--worktree=delegate-<id> --worktree-ref=<該 commit>`；worktree 位於 `~/.grok/worktrees/` 下，是從該 commit 建立的乾淨工作樹：原 checkout 未提交的改動不會帶過去，需要時先提交。Grok 不指定 ref 時會複製這些改動，混進驗收時看到的 diff，因此腳本固定指定 commit。`--cwd` 不是有 commit 的 git repo 時，腳本回報 `failed`，此時改用 `--no-worktree`。以下情況加 `--no-worktree`：

- 被派的技能自己會建立 worktree（例如 `implement-spec-without-review`）。
- 使用者明確要求在目前 checkout 上修改。

### 3. 執行

```bash
python3 <本技能目錄>/scripts/delegate.py --cwd <repo> [--skill <name>] [--model <id>] [--effort <level>] [--no-worktree] -- "<任務文字>"
```

- 任務文字放在 `--` 之後，以 `-` 開頭的文字（例如 `-h`）才不會被當成腳本參數。
- 實作類任務常超過數分鐘，以背景方式執行（Claude Code 為 Bash 的 `run_in_background`），完成後再讀輸出。
- 派出後立即回報：腳本啟動 Grok 前會在 stderr 印出一行 `{"event": "dispatched", ...}`，含 `model`、`effort`、`session_id`，使用 worktree 時另有 `worktree` 與 `base_commit`（worktree 建立時依據的 commit）。讀出這一行（背景執行時讀一次輸出檔即可），向使用者說明派給哪個 model、用哪個 effort，以及 session 與 worktree。
- 查詢進度：執行中的 session 以 `grok export <session_id>` 輸出為 Markdown（預設輸出到 stdout；給第二個參數則寫入該檔，檔案不可已存在），列出 Grok 已完成的每則訊息與每次工具呼叫。內容以完成的訊息為單位更新，進行中的那一步不會出現。使用者問進度時讀最後幾段回報，不必等派工結束。
- `--resume <session_id>` 接續同一 session：`--cwd` 傳上次報告的 `cwd`；報告沒有 `cwd` 時（例如逾時），以 `grok worktree show <worktree>` 輸出的 `Path` 代替。腳本不會另開 worktree，以沿用 session 留下的未提交改動。
- 其他參數：`--max-turns`（預設 200）、`--timeout` 秒數（預設 3600）。
- `grok` 不在 PATH 時，設定環境變數 `GROK_BIN` 為絕對路徑（官方安裝位置為 `~/.local/bin/grok`）。

### 4. 讀取報告

腳本在 stdout 輸出單一 JSON，參數錯誤時也一樣。新 session 的 `session_id` 由腳本預先指定，各狀態都會帶出；派出後的報告另有 `model`、`effort`，Grok 有回報時再加上實際用到的 `models_used`；使用 worktree 時另有 `worktree` 名稱與 `base_commit`。依 `status` 分支：

| status | 處理 |
| :--- | :--- |
| `success` | Grok 正常結束且 `stopReason` 為 `end_turn`。進入步驟 5；`cwd` 為 Grok 實際工作目錄（使用 worktree 時即 worktree 路徑） |
| `failed` | 回報 `error`、`grok_exit_code` 與 `result`（部分回覆）；模型拒答、輸出截斷也屬此類。`cwd` 有值表示 session 已啟動，能補充指示時以 `--resume <session_id> --cwd <cwd>` 再派一次；`grok_exit_code` 為 `null` 表示 Grok 未執行（參數錯誤或執行檔問題），依 `error` 修正後重派 |
| `timeout` | 回報逾時；腳本已對 Grok 的行程群組送出 SIGTERM，30 秒後再送 SIGKILL。脫離該群組的行程（例如 Grok 啟動的背景服務）不會收到訊號，可能仍在執行。以 `grok worktree show <worktree>` 找到工作目錄（`--no-worktree` 時即 `--cwd`）檢查半成品，需要時以 `--resume` 接續 |
| `refused` | 目前已在被派工的 agent 內（`SHIRO_DELEGATE_DEPTH` 已設定），直接自行處理任務或回報，不再轉派 |

### 5. 驗收

完成條件：在報告的 `cwd` 中執行專案文件記載的完整測試指令並取得結果，且已讀過 `git status`、`git log` 與 `git diff`（Grok 常留下未提交的改動）。

最終回報包含：`status`、`model` 與 `effort`（`models_used` 與 `model` 不同時一併列出）、`session_id`、工作目錄或分支、測試結果、變更摘要與發現的問題。合併回使用者分支或推送遠端，留待使用者指示。

### 6. 清理

完成條件：本次派工建立的 worktree 已移除；或仍保留，並已在最終回報說明原因與移除指令。`failed`、`timeout` 與 `success` 都要執行這一步；`--no-worktree` 時沒有要清理的 worktree。

在報告的工作目錄（沒有 `cwd` 時用 `grok worktree show <worktree>` 的 `Path`）檢查是否有成果，`<base_commit>` 取自報告：

```bash
git -C <worktree 路徑> status --porcelain
git -C <worktree 路徑> log --oneline <base_commit>..HEAD
git -C <worktree 路徑> branch --show-current
```

- 三者皆無輸出：表示沒有成果需要保留（例如 review、查詢類任務），不必詢問，直接執行 `grok worktree rm <worktree>`。Grok 在 worktree 裡建立分支並提交時，第三條會輸出分支名稱，即使那些 commit 已在分支上，也算有成果。
- 有輸出：成果已合併、推送，或使用者表示不需要後，才執行 `grok worktree rm <worktree>`；尚未決定時保留，並在最終回報附上這條指令。
- 一律不加 `-f`：Grok 拒絕移除時（仍在使用中或有未存改動），回報拒絕訊息，不強制刪除。逾時後若 worktree 仍在使用中，可能是脫離行程群組的行程還在執行，一併回報。
