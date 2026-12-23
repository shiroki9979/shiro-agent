# xAI Grok Build CLI 無頭模式與腳本化使用研究

建立日期：2026-12-17  
最後更新：2026-12-18  
查證範圍：docs.grok.com 的 Grok Build Terminal UI 官方文件（2026-12-17 存取），以及本機安裝的 `grok 2.0.21 (87734434fd21, public 1.0.112) [unified]`。本機來源分兩種：`grok --help`、`grok help` 與子命令 `--help` 的輸出，標為「本機 grok 2.0.21 --help」；安裝時附帶的使用手冊 Markdown 文件（位於 `~/.grok/docs/user-guide/`，檔名如 `14-headless-mode.md`、`08-skills.md`，抽查段落與執行檔內嵌的手冊相符），標為「本機 grok 2.0.21 內嵌文件 `<檔名>`」；標記沿用最初從執行檔讀取時的名稱，檔名與內容相同，因此未改。Grok 升級後重新查證時，本機行為一律從 `~/.grok/docs/user-guide/` 開始 `grep`，再以 `--help` 輸出補充。官方 changelog（`https://grok.com/product/build/changelog`）回應 HTTP 403，未納入。

## 結論摘要

- 網頁版 [Headless & scripting](https://docs.grok.com/build/cli/headless-scripting)（2026-12-17 存取）只列 `plain`、`json`、`streaming-json` 三種輸出格式，沒有寫 JSON 欄位與結束碼。2.0.21 的 `--help` 列出五種格式（本機 grok 2.0.21 --help），完整的 JSON 欄位、錯誤物件與結束碼只在內嵌文件 `14-headless-mode.md` 中（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- `--output-format json` 成功時輸出 `type: "result"` 物件，同時帶 camelCase（`sessionId`）與 snake_case（`session_id`）欄位。失敗時輸出 `{"type":"error","message":...}`，結束碼非 0，且**錯誤物件沒有 `session_id`**（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- **結束碼 0 不保證任務完成**：模型拒答、輸出被 token 上限截斷時，回報 `"subtype": "success"`、`"is_error": false`，結束碼為 `0`（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- 到達 `--max-turns` 時，`json` 物件為 `"subtype": "error"`、`"is_error": true`；文件未說明此時的結束碼與 `--max-turns` 預設值（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- `--worktree` 從目前 HEAD 建立 worktree，**包含未提交的改動**；`--worktree-ref`（別名 `--ref`）才是乾淨 checkout（[Terminal UI worktrees](https://docs.grok.com/build/features/worktrees)（2026-12-17 存取））。`-w -r <id>` 會把既有 session 接到一個新的 worktree（同頁）。
- `--no-auto-update` 有寫在網頁文件與內嵌文件中，只是沒出現在 2.0.21 的 `--help` 裡；另有 `GROK_DISABLE_AUTOUPDATER` 與 `[cli] auto_update = false` 可用，stderr 不是 TTY 時也會自動抑制更新檢查（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- 無頭模式會解析開頭的 slash 命令與 user-invocable skill，`--verbatim` 可關閉這個行為（本機 grok 2.0.21 內嵌文件 `04-slash-commands.md`）。Grok 會從 `~/.agents/skills/` 探索技能（[Skills, plugins & marketplaces](https://docs.grok.com/build/features/skills-plugins-marketplaces)（2026-12-17 存取））。

## 輸出格式（`--output-format`）

### 文件與本機版本的差異

| 來源 | 列出的格式 |
| :--- | :--- |
| 網頁 [Headless & scripting](https://docs.grok.com/build/cli/headless-scripting)（2026-12-17 存取） | `plain`、`json`、`streaming-json` |
| 本機 grok 2.0.21 --help | `plain`（預設）、`json`、`streaming-json`、`streaming-messages-json`、`stream-json` |

`grok help` 的說明（本機 grok 2.0.21 --help）：

- `streaming-json`：NDJSON，每行一個 ACP session update，是 agent 的原生格式。
- `streaming-messages-json`：NDJSON，採 Anthropic Messages API wire format。
- `stream-json`：NDJSON，事件為 `system`、`user`、`assistant`、`thinking`、`tool_call`、`retry`、`result`。

內嵌文件另載 `plain` 的別名 `text`（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。`--json-schema` 會隱含 `--output-format json`（本機 grok 2.0.21 --help）。

### `json`：成功（及提前結束）物件

回應完成後輸出單一 JSON 物件（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）：

| 欄位 | 說明 |
| :--- | :--- |
| `text` | 與 `plain` 相同的回覆文字，不含 Task subagent 的文字 |
| `stopReason` | snake_case token，例如 `end_turn`、`max_tokens`；hook 結束回合時為 `hook_blocked` 或 `hook_stopped`。文件要求把不認得的值視為非成功 |
| `sessionId`、`requestId` | session 與 request ID |
| `cwd` | session 實際執行的資料夾；搭配 `--worktree NAME` 時位於新 worktree 內 |
| `thought` | 有推理內容時才出現 |
| `usage`、`num_turns`、`modelUsage`、`total_cost_usd` 等 | prompt 有送到模型時才出現的花費欄位 |
| `error` | hook 停止回合時出現，內容為 hook 的訊息 |
| `type` | 固定為 `result` |
| `subtype` | `success`；run 被取消、到達回合上限或被 hook 停止時為 `error` |
| `is_error` | `false`；上述三種情況為 `true` |
| `duration_ms`、`duration_api_ms` | 從送出 prompt 起算的毫秒數，兩者同值 |
| `result` | 與 `text` 相同 |
| `session_id`、`request_id` | 與 `sessionId`、`requestId` 同值，供 print-mode 腳本讀取 |

補充規則（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）：

- 模型拒答或被 token 上限截斷的回合，回報 `"subtype": "success"`、`"is_error": false`，結束碼 `0`。
- 使用 `--json-schema` 時，沒有符合 schema 的答案則為 `"subtype": "error_max_structured_output_retries"`、`"is_error": true`，附 `errors` 陣列，結束碼仍為 `0`。
- `num_turns` 計算主 agent 的模型回合數（subagent 不計入），與 `--max-turns` 屬於同一計數系列，但文件不保證兩者完全相等。

網頁 [Sessions](https://docs.grok.com/build/features/sessions)（2026-12-17 存取）的範例只讀取 `.sessionId`，網頁文件沒有提到 `session_id`。

### `json`：錯誤物件

失敗時輸出錯誤物件，結束碼非 0（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）：

```json
{"type":"error","message":"Couldn't start session: ..."}
```

- session 啟動後，錯誤物件會帶 `cwd`；已印出部分回覆時帶 `text`；有推理內容時帶 `thought`。
- 錯誤物件**沒有** `subtype`、`is_error`、`duration_ms`、`duration_api_ms`、`result`、`session_id`、`request_id`。
- prompt 之後的回合失敗時，輸出以錯誤物件結束，也不含 session ID。文件建議需要續接時，事先用 `-s <uuid>` 指定 ID。
- 團隊停用無頭模式或 always-approve 時，`message` 為管理員停用的完整說明，沒有 `Couldn't start session:` 前綴。

### 串流格式的結束訊號

- `streaming-json`：最後一個事件是 `end`；失敗時改以 `error` 事件結束，hook 停止則是帶 `error` 的 `end`。`end.stopReason` 的值包括 `end_turn`、`max_tokens`、`max_turn_requests`、`refusal`、`cancelled`、`hook_blocked`、`hook_stopped`；也可能出現 `max_turns_reached` 與 `auto_compact_*` 事件（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- `stream-json`：失敗、取消、到達 `--max-turns` 或被 hook 停止時都不寫 `result` 行，所以沒有 `result` 行就代表沒完成；拒答與 `max_tokens` 仍以 `success` 的 `result` 結束（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- `streaming-messages-json`：錯誤 subtype 為 `error_max_turns`、`error_during_execution`、`error_max_structured_output_retries`（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。`error_max_turns` 只出現在這個格式，`json` 格式到達回合上限時的 subtype 是 `error`。

## 結束碼

網頁 [Headless & scripting](https://docs.grok.com/build/cli/headless-scripting)（2026-12-17 存取）未說明結束碼。內嵌文件的定義如下（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）：

| 碼 | 意義 |
| :--- | :--- |
| `0` | prompt 正常完成；或在 goal 之外，失敗的 prompt 之後最後一個回合正常完成 |
| `1` | 認證失敗、網路錯誤、執行期錯誤；背景工作在等待期限內未結束；prompt 之後由 agent 執行的回合失敗；hook 阻擋 prompt 或停止 agent |
| `130` | SIGINT |
| `143` | SIGTERM |

錯誤但結束碼為 `0` 的已知情況（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）：

- 模型拒答、`max_tokens` 截斷（`is_error: false`）。
- `--json-schema` 沒有產出符合 schema 的答案（`is_error: true`）。
- 未開 always-approve（包括 `--permission-mode plan`）時，需要核准的工具呼叫被拒；stderr 會印一次 `permission required: ... was not run, as a headless run cannot ask for approval`，結束碼維持 `0`。
- `/workflow <name>` 啟動失敗或名稱不存在時，回覆原因並以 `0` 結束。
- `Stop`／`SubagentStop` hook 的 `continue: false` 以 `end_turn` 結束，結束碼 `0`。

到達 `--max-turns` 時的結束碼：官方文件未說明。結束碼表沒有列出這種情況；`stream-json` 一節把「失敗（結束碼非 0）」與「取消、到達回合上限」分開敘述。

其他會以 `1` 結束的情況（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）：

- 無頭模式下 `-r` 沒有值，例如 `-r "$ID"` 但 `ID` 未設定：在開啟任何 session 前以 `1` 結束。
- 模型呼叫重試用盡，或超過 300 秒沒有輸出的期限。

## Sessions 與 `--resume`

- 無頭 run 都會存成 session（[Headless & scripting](https://docs.grok.com/build/cli/headless-scripting)（2026-12-17 存取））。每次 `grok -p` 預設開新 session（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- `-r <ID>` 續接指定 session，session 不存在時報錯；非 UUID 的值會比對目前目錄的 session 標題，因此腳本應傳 ID（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- `-s <UUID>` 只用來建立新 session，ID 已存在就報錯；要與 `-r`／`-c` 併用，必須加 `--fork-session`（本機 grok 2.0.21 --help；[Sessions](https://docs.grok.com/build/features/sessions)（2026-12-17 存取））。
- `--restore-code`：續接時還原原 session 的 repository snapshot；不加時只還原對話（本機 grok 2.0.21 --help）。
- `--add-dir` 不能與 `-r`／`-c` 併用，續接的 session 沿用建立時的資料夾（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。

### `--resume` 與 `--worktree`、`--cwd`

- `grok -w -r <session-id>` 會在**新的** worktree 中續接（[Terminal UI worktrees](https://docs.grok.com/build/features/worktrees)（2026-12-17 存取））。內嵌文件寫法相同：「With `-r`, the session is resumed into the new worktree」，且不能與 `--fork-session` 併用（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- 不加 `-w` 時，在 daemon route 上，session ID 也能找到 daemon 記錄在 repository 主 checkout 或其 `grok -w` worktree 中的 session，並在該資料夾開啟（本機 grok 2.0.21 內嵌文件 `17-sessions.md`）。內嵌文件在多處區分 daemon route 與 shell（native）route，但本研究讀到的段落沒有說明何時走哪條路線。
- 非 daemon route 下，若 `--cwd` 與 session 原本的資料夾不同，續接後在哪個目錄工作：官方文件未說明。

## Worktree

- 位置：`~/.grok/worktrees/<repo>/<name>`；需要 git repository；從目前 HEAD 建立，包含未提交的改動；以 detached HEAD 停在基準 commit（[Terminal UI worktrees](https://docs.grok.com/build/features/worktrees)（2026-12-17 存取））。
- `grok worktree create --help` 說明不加 `--ref` 時為「HEAD plus uncommitted changes」（本機 grok 2.0.21 --help）。內嵌文件寫成「from the current checkout (dirty changes included)」（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- `--worktree-ref <REF>`（別名 `--ref`）：以分支、tag 或 commit 為基準，省略時用來源 checkout 的目前 HEAD（本機 grok 2.0.21 --help）。網頁 CLI reference 只列 `--ref`（[CLI reference](https://docs.grok.com/build/cli/reference)（2026-12-17 存取））。使用 `--ref` 時是乾淨 checkout，不疊加 dirty 改動（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- 命名陷阱：`-w` 會吃掉下一個詞當名稱，`grok -p -w fix the test` 會把 worktree 命名為 `fix`，應寫成 `-w=name` 或把旗標放在 prompt 之後。同名 worktree 已存在時，Grok 報錯並且不建立任何東西。從子目錄啟動時，會落在 worktree 的對應子目錄（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- `strict` 這類無法建立 worktree 的 sandbox profile 會讓 `--worktree` 在 session 啟動前報錯（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。

### 清理

- 結束或刪除 session 不會移除 worktree（[Terminal UI worktrees](https://docs.grok.com/build/features/worktrees)（2026-12-17 存取））。
- 自動 GC：啟動 session 時執行，最多每 6 小時一次，在 macOS 與 Linux 上移除超過 7 天的 session worktree。仍有未提交改動、未推送 commit、只存在於該處的 ignored／untracked 內容，或正被行程使用的 worktree 會保留。可用 `[worktree.auto_gc] enabled = false` 關閉（同頁）。
- 網頁列出的命令：`grok worktree list`、`show <id>`、`rm <ids...>`（`--dry-run`）、`gc`（`--max-age 7d`）（同頁）。
- 2.0.21 另有 `create`、`detach`、`salvage`、`clean-artifacts`、`db`、`redirect` 子命令。`gc` 不加 `--max-age` 時不會讓任何 worktree 過期；`rm --force` 可移除使用中或有未保存工作的 worktree（本機 grok 2.0.21 --help）。

## 權限模式

| 來源 | 內容 |
| :--- | :--- |
| 網頁 [Permissions](https://docs.grok.com/build/features/permissions)（2026-12-17 存取） | Ask、Auto（TUI 預設）、Always-approve；Always-approve 下 `deny` 規則與 PreToolUse hook 仍生效；預設值設定於 `[ui] permission_mode` |
| 網頁 [Enterprise deployments](https://docs.grok.com/build/enterprise)（2026-12-17 存取） | 無頭與 CI 另有 `dontAsk`（沒有明確 allow 規則就靜默拒絕）與 `acceptEdits`（自動核准檔案編輯，shell 命令仍需詢問） |
| 本機 grok 2.0.21 --help | `--permission-mode` 可用值：`default`、`acceptEdits`、`auto`、`dontAsk`、`bypassPermissions`、`plan` |

- `--always-approve`、`--yolo` 與 `--permission-mode bypassPermissions` 是同一個模式（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。網頁 CLI reference 列 `--yolo` 為別名（[CLI reference](https://docs.grok.com/build/cli/reference)（2026-12-17 存取）），但 2.0.21 `--help` 沒有列出 `--yolo`；實測 `grok --yolo --help` 以 0 結束，未知旗標則以 2 結束並顯示 `unexpected argument`（本機 grok 2.0.21 --help）。
- `grok -p` 與 `grok agent` 預設從 ask（`default`）模式開始（本機 grok 2.0.21 內嵌文件 `22-permissions-and-safety.md`）。
- 管理員可用 `requirements.toml` 的 `disable_bypass_permissions_mode = true` 鎖掉 always-approve（[Enterprise deployments](https://docs.grok.com/build/enterprise)（2026-12-17 存取））。在 hosted route 上，團隊關閉 Run Everything 時，always-approve 的 run 會在送出 prompt 前以 `1` 結束（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。

### 唯讀任務（如 code review）適用的組合

- 官方範例：`grok -p "Review the API changes" --permission-mode dontAsk --allow 'Bash(git *)' --allow 'Bash(gh *)' --allow 'Read' --allow 'Grep' --deny 'Bash(rm -rf *)' --sandbox strict`（[Enterprise deployments](https://docs.grok.com/build/enterprise)（2026-12-17 存取））。
- 唯讀工具（`read_file`、`list_dir`、`grep`、`web_search`、呼叫 skill 等）與內建唯讀 shell 命令（`git status`、`git diff`、`git log` 等）在所有模式下都不需詢問，包含 `dontAsk`（本機 grok 2.0.21 內嵌文件 `22-permissions-and-safety.md`）。
- Sandbox profile `read-only`：可讀取任何位置，只能寫入 `~/.grok/` 與暫存目錄，子行程網路被封鎖（只在 Linux 強制），官方標示用途為 code review 與稽核。`strict` 只能讀 CWD 與系統路徑（[Sandbox](https://docs.grok.com/build/features/sandbox)（2026-12-17 存取））。
- `GROK_WRITE_FILE=0` 可停用 `write` 工具（[Settings reference](https://docs.grok.com/build/settings/reference)（2026-12-17 存取））。
- `--permission-mode plan` 的無頭 run 會拒絕 plan 檔以外的所有編輯，即使有 allow 規則涵蓋也一樣（本機 grok 2.0.21 內嵌文件 `22-permissions-and-safety.md`）。

## `--max-turns`

- 說明為「Maximum number of agent turns」（本機 grok 2.0.21 --help；[CLI reference](https://docs.grok.com/build/cli/reference)（2026-12-17 存取））。只在無頭模式有效，TUI 中會印警告並忽略（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- 預設值：官方文件未說明。
- 到達上限時：`json` 物件為 `"subtype": "error"`、`"is_error": true`，沒有 `structured_output` 與 `errors`；`stream-json` 不寫 `result` 行；`streaming-messages-json` 的 subtype 為 `error_max_turns`；`streaming-json` 可能發出 `max_turns_reached` 事件（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- 到達上限時，`json` 物件的 `stopReason` 是否為 `streaming-json` 列出的 `max_turn_requests`：官方文件未明說。

## 自動更新

| 方式 | 範圍 | 來源 |
| :--- | :--- | :--- |
| `--no-auto-update` | 單次 session | [Headless & scripting](https://docs.grok.com/build/cli/headless-scripting)（2026-12-17 存取）；本機 grok 2.0.21 內嵌文件 `14-headless-mode.md` |
| `GROK_DISABLE_AUTOUPDATER=1` | 行程 | [Settings reference](https://docs.grok.com/build/settings/reference)（2026-12-17 存取） |
| stderr 不是 TTY（自動偵測） | 自動 | 本機 grok 2.0.21 內嵌文件 `14-headless-mode.md` |
| `[cli] auto_update = false`（`~/.grok/config.toml`） | 永久 | [Headless & scripting](https://docs.grok.com/build/cli/headless-scripting)（2026-12-17 存取）；[Settings reference](https://docs.grok.com/build/settings/reference)（2026-12-17 存取） |

- 網頁文件建議在腳本、CI 中搭配 `-p` 或 `grok agent stdio` 使用 `--no-auto-update`（[Headless & scripting](https://docs.grok.com/build/cli/headless-scripting)（2026-12-17 存取））。
- 2.0.21 `--help` 沒有列出 `--no-auto-update`，但實測 `grok --no-auto-update --help` 以 0 結束，可見 parser 接受這個旗標（本機 grok 2.0.21 --help）。
- `GROK_DISABLE_AUTOUPDATER` 設為 `0`、`false`、`off`、`no` 或空字串時視為未設定。更新訊息寫到 stderr，`--output-format json` 的 stdout 不受影響（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。

## Slash 命令、技能與指示檔

### `-p` 是否展開 `/<skill>`

- 網頁文件：user-invocable skill 會出現為 `/<skill-name>` slash 命令，名稱衝突時用 `/local:commit` 這類限定形式（[Modes and commands](https://docs.grok.com/build/modes-and-commands)（2026-12-17 存取）；[Skills, plugins & marketplaces](https://docs.grok.com/build/features/skills-plugins-marketplaces)（2026-12-17 存取））。網頁文件沒有明說 `-p` 是否展開。
- 內嵌文件：「In the TUI and in headless mode」，以 slash 名稱開頭、但 session 內沒有對應命令的 prompt 不會送到模型；Grok 會直接回覆「命令不存在」、「技能已停用或 `user-invocable: false`」，或名稱對應多個技能。這是 shell route 的行為；daemon route 目前會把未知或停用的技能名稱原樣送給模型。`--verbatim` 的 prompt，以及第一個詞含另一個 `/`（如 `/tmp/build.log`）的 prompt，都原樣送出（本機 grok 2.0.21 內嵌文件 `04-slash-commands.md`）。
- 同名時內建命令優先；技能衝突可用 `/local:<name>`、`/user:<name>`、`/<plugin-name>:<name>`（本機 grok 2.0.21 內嵌文件 `04-slash-commands.md`）。
- daemon route 上，`grok -p '/<name> ...'` 可直接啟動 workflow（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- 「未知技能」的回覆在 `json` 中的 `is_error` 與結束碼：官方文件未說明。

### 技能探索位置

- 網頁文件列出：`./.grok/skills/`（往上走到 repo root）、`~/.grok/skills/`、已啟用 plugin 的 `skills/`、`~/.grok/config.toml` 的 `[skills] paths`，以及 `~/.agents/skills/`、`~/.agents/commands/`；Grok 也會讀取 Claude Code 的技能與指示檔（[Skills, plugins & marketplaces](https://docs.grok.com/build/features/skills-plugins-marketplaces)（2026-12-17 存取））。
- 內嵌文件列得更完整：在 CWD、各層父目錄到 repo root、家目錄三個層級，各自讀取 `.grok/`、`.agents/`、`.claude/`、`.cursor/` 下的 `skills/` 與 `commands/`。同名時較高優先層覆蓋較低層。**未信任的資料夾會跳過專案技能與命令**（本機 grok 2.0.21 內嵌文件 `08-skills.md`）。

### 指示檔

- 載入順序：先讀 `~/.grok/` 的全域規則，再讀 repo root 到工作目錄的每一層，較深層優先。每層讀取 `AGENTS.md`、`Agents.md`、`AGENT.md`、`CLAUDE.md`、`Claude.md`、`CLAUDE.local.md` 與 `.grok/rules/*.md`，被 `.gitignore` 忽略的檔案會跳過；`.claude/rules/`、`.cursor/rules/` 只讀直接位於該層的 `*.md`（[AGENTS.md](https://docs.grok.com/build/features/project-rules)（2026-12-17 存取））。
- `grok inspect` 可列出實際載入的規則、技能、plugin、hook 與 MCP server（[CLI reference](https://docs.grok.com/build/cli/reference)（2026-12-17 存取））。
- 專案根目錄的判定方式：從 `--cwd` 往上找 `.git`（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。

## 其他無頭相關選項

### Prompt 輸入

- `-p`、`--prompt-file`、`--prompt-json` 都會觸發無頭模式。`-p` 不帶詞或寫成 `-p -` 時從 stdin 讀取 prompt；命令列已給 prompt 時，不會附加 piped stdin（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- 沒有 TTY 時（例如 CI、cron），不加 `-p` 的 prompt 也會以無頭模式執行（同上）。
- 緊接在 `-p` 的值或任何旗標後面、且名稱與 grok 子命令相同的詞（如 `update`），會被當成子命令，Grok 會拒絕執行；prompt 直接作為 `-p` 的值則不受影響（同上）。

### 執行期限與背景工作

- 無頭 run 在最後一個回合結束後，最多等待它啟動的背景工作 10 分鐘，可用 `--background-wait-timeout <secs>` 調整，或用 `--no-wait-for-background` 不等待。等待期滿時工作仍在執行，run 以 `1` 結束（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- 模型呼叫重試：無頭模式預設最多 15 次。單次模型呼叫連續 300 秒沒有輸出就結束 run，可用 `GROK_HEADLESS_RETRY_DEADLINE_SECS` 或 `[models] headless_retry_deadline_secs` 調整（同上）。
- SIGINT／SIGTERM：session 狀態保存到最後完成的工具呼叫，檔案修改不會回滾；文件建議送 SIGTERM 後至少等待 10 秒以上再送 SIGKILL（同上）。

### 記憶

- `--memory-flush`：無頭 run 結束前等待記憶擷取完成（本機 grok 2.0.21 --help；本機 grok 2.0.21 內嵌文件 `13-memory.md`）。
- `--no-memory` 或 `GROK_MEMORY=0` 停用跨 session 記憶（本機 grok 2.0.21 --help；[Settings reference](https://docs.grok.com/build/settings/reference)（2026-12-17 存取））。

### 認證

- 無頭與 CI 使用 `XAI_API_KEY` 環境變數，或先以 `grok login`／`grok login --device-auth` 登入後沿用快取憑證（[Enterprise deployments](https://docs.grok.com/build/enterprise)（2026-12-17 存取））。
- 有多組憑證時，依 `model.api_key` > `model.env_key` > session token > `XAI_API_KEY` 的順序解析（同頁）。
- 團隊可停用無頭模式，此時 run 在送出 prompt 前以 `1` 結束（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。

### 環境變數

| 變數 | 用途 |
| :--- | :--- |
| `GROK_HOME` | 設定、認證、session 的根目錄，預設 `~/.grok` |
| `GROK_SANDBOX` | sandbox profile，等同 `--sandbox` |
| `GROK_SUBAGENTS` | 啟用或停用 subagent |
| `RUST_LOG`、`GROK_LOG_FILE` | 無頭 stderr 與記錄檔的 log 設定 |

來源：[Settings reference](https://docs.grok.com/build/settings/reference)（2026-12-17 存取）。

### Folder trust

未信任的資料夾中，專案 hook、專案技能與 `.grok/workflows` 都不會載入，可用 `--trust` 信任資料夾（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`、`08-skills.md`、`10-hooks.md`）。Grok 建立的 worktree 是否繼承主 checkout 的信任狀態：官方文件未說明。

### 文件有記載、2.0.21 `--help` 未列的旗標

`--yolo`、`--no-auto-update`、`--experimental-memory`、`--plugin-dir`、`--trust`、`--background-wait-timeout`、`--dangerously-skip-permissions` 都沒有列在 2.0.21 的 `--help` 中，但搭配 `--help` 實測都以 0 結束，未知旗標則以 2 結束（本機 grok 2.0.21 --help）。網頁 CLI reference 列出 `grok import`（[CLI reference](https://docs.grok.com/build/cli/reference)（2026-12-17 存取）），但 2.0.21 的子命令清單沒有 `import`，`grok import --help` 印出的是頂層說明（本機 grok 2.0.21 --help）。

## 對 delegate-to-grok 的影響

依據 commit `7d39973` 的 `custom-skills/delegate-to-grok/scripts/delegate.py` 與 `SKILL.md` 逐題對照；之後的修正見文末「處理狀態」。

| # | delegate.py／SKILL.md 的假設 | 狀態 | 依據 |
| :--- | :--- | :--- | :--- |
| 1 | 讀取 `type`、`subtype`、`is_error`、`result`、`session_id`、`num_turns`、`cwd`；錯誤讀 `message`／`error` | 部分確認，有風險 | 成功物件確實含上述欄位；錯誤物件只有 `type`、`message`，session 啟動後另有 `cwd`，**沒有 `session_id`**（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。網頁文件只記載 `sessionId`（[Sessions](https://docs.grok.com/build/features/sessions)（2026-12-17 存取）） |
| 2 | 結束碼非 0 或 `is_error` 為 true 時視為失敗 | 部分確認，有缺口 | 拒答與 `max_tokens` 截斷時 `is_error: false` 且結束碼 0，腳本會回報 `success`；文件要求把不認得的 `stopReason` 視為非成功（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`） |
| 3 | 續接時不加 `--worktree`，以免另開 worktree；`--cwd` 傳上次的 `cwd` | 確認 | `-w -r` 會接到新的 worktree（[Terminal UI worktrees](https://docs.grok.com/build/features/worktrees)（2026-12-17 存取））；不加 `--restore-code` 時只還原對話（本機 grok 2.0.21 --help）。非 daemon route 下續接 session 的工作目錄如何決定：未驗證 |
| 4 | `--no-auto-update` 可用 | 確認 | 網頁文件記載（[Headless & scripting](https://docs.grok.com/build/cli/headless-scripting)（2026-12-17 存取））；`--help` 未列但 parser 接受（本機 grok 2.0.21 --help）；`capture_output` 讓 stderr 不是 TTY，本來就會自動抑制更新（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`） |
| 5 | `--always-approve` 讓 Grok 直接改檔與執行命令 | 確認 | 等同 `bypassPermissions`，`deny` 規則與 hook 仍生效；團隊關閉 Run Everything 時以 `1` 結束（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`、`22-permissions-and-safety.md`）。唯讀任務可改用 `dontAsk` 搭配 `--allow` 與 `--sandbox read-only`（[Enterprise deployments](https://docs.grok.com/build/enterprise)、[Sandbox](https://docs.grok.com/build/features/sandbox)（2026-12-17 存取）） |
| 6 | `--max-turns` 預設 200（腳本自訂值），到達時視為失敗 | 部分確認 | 到達時 `is_error: true`，腳本會判為失敗；但 `subtype` 是 `error`，物件沒有 `message`／`error`，錯誤訊息只會是 `error; stderr: ...`。結束碼與 Grok 自身的預設值：官方文件未說明（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`） |
| 7 | `/<skill> <task>` 會觸發技能；技能名稱沒有 plugin 命名空間 | 部分確認 | 無頭模式會解析 slash 技能（本機 grok 2.0.21 內嵌文件 `04-slash-commands.md`），也會探索 `~/.agents/skills/`（[Skills, plugins & marketplaces](https://docs.grok.com/build/features/skills-plugins-marketplaces)（2026-12-17 存取））。但有 `/local:`、`/user:`、`/<plugin>:` 限定形式；技能不存在時 shell route 不送模型，直接回覆，`is_error` 與結束碼未說明；未信任資料夾會跳過專案技能（本機 grok 2.0.21 內嵌文件 `08-skills.md`） |
| 8 | SKILL.md：worktree 在 `~/.grok/worktrees/` 下、detached HEAD、「原 checkout 未提交的改動不會帶過去」；清除用 `git worktree remove` | 部分推翻 | 位置與 detached HEAD 正確；**未提交改動會帶過去**，`--worktree-ref` 才是乾淨 checkout（[Terminal UI worktrees](https://docs.grok.com/build/features/worktrees)（2026-12-17 存取）；本機 grok 2.0.21 --help）。官方清除命令是 `grok worktree rm`／`gc`，另有 7 天自動 GC（同頁） |
| 9 | 逾時 3600 秒；認證沿用本機登入 | 未驗證細節 | 背景工作最多再等 10 分鐘，模型 300 秒無輸出即結束（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。文件建議 SIGTERM 後等 10 秒以上；Python `subprocess.run` 逾時時直接 kill 子行程，這部分屬 Python 行為，不在本研究查證範圍。認證可用快取登入或 `XAI_API_KEY`（[Enterprise deployments](https://docs.grok.com/build/enterprise)（2026-12-17 存取）） |

處理狀態（PR #28 後續 commit 已落實）：

- 新 session 一律以 `--session-id=<uuid>` 預先指定 ID，`failed`、`timeout` 報告都會帶出，可用於續接。
- `failed` 報告寫入錯誤物件的 `cwd` 與部分回覆（`text`）。
- 成功判定加上 `stopReason == "end_turn"`；讀 ID 時以 `sessionId` 為主、`session_id` 為備援。
- 預設 worktree 傳 `--worktree-ref=<派工時的 commit>`，從乾淨的 commit 建立，報告附 `base_commit` 供清理時比對；SKILL.md 改以 `grok worktree rm` 清除。
- 逾時改為對行程群組送 SIGTERM，等 30 秒後送 SIGKILL：文件要求 harness 等待超過 `docker stop` 的 10 秒（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。
- 第 6 項已查證：`json` 格式提早結束（取消、到達回合上限、hook 停止）時為 `"subtype": "error"`，沒有 `errors`（本機 grok 2.0.21 內嵌文件 `14-headless-mode.md`）。腳本在沒有 `message`、`error` 時，錯誤訊息改為 `subtype` 加上 `stopReason`。

## 官方來源

- [llms.txt（文件索引）](https://docs.grok.com/llms.txt)（2026-12-17 存取）
- [Headless & scripting](https://docs.grok.com/build/cli/headless-scripting)（2026-12-17 存取）
- [CLI reference](https://docs.grok.com/build/cli/reference)（2026-12-17 存取）
- [Sessions](https://docs.grok.com/build/features/sessions)（2026-12-17 存取）
- [Terminal UI worktrees](https://docs.grok.com/build/features/worktrees)（2026-12-17 存取）
- [Permissions](https://docs.grok.com/build/features/permissions)（2026-12-17 存取）
- [Sandbox](https://docs.grok.com/build/features/sandbox)（2026-12-17 存取）
- [AGENTS.md](https://docs.grok.com/build/features/project-rules)（2026-12-17 存取）
- [Skills, plugins & marketplaces](https://docs.grok.com/build/features/skills-plugins-marketplaces)（2026-12-17 存取）
- [Modes and commands](https://docs.grok.com/build/modes-and-commands)（2026-12-17 存取）
- [Settings reference](https://docs.grok.com/build/settings/reference)（2026-12-17 存取）
- [Enterprise deployments](https://docs.grok.com/build/enterprise)（2026-12-17 存取）
- 本機 `grok 2.0.21`：`grok --version`、`grok --help`、`grok help`、`grok worktree [create|list|rm|gc] --help`、`grok agent --help`、`grok update --help`、`grok sessions --help`、`grok login --help`、`grok inspect --help`
- 本機 `grok 2.0.21` 使用手冊（`~/.grok/docs/user-guide/`）：`04-slash-commands.md`、`08-skills.md`、`10-hooks.md`、`13-memory.md`、`14-headless-mode.md`、`17-sessions.md`、`22-permissions-and-safety.md`
