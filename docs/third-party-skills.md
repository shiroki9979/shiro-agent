# 第三方 Agent Skills 功能與架構參考手冊

建立日期：2026-08-24  
最後更新：2026-12-22
本文件詳細彙整透過社群標準 CLI（`npx skills` / [skills-lock.json](../skills-lock.json)）安裝之 62 個第三方 Agent Skills。內容涵蓋套件來源、觸發情境、運作機制、輸出產物與核心工作流程。

第三方技能檔案不納入版控：[skills-lock.json](../skills-lock.json) 是唯一來源紀錄，新 clone 後執行 `make skills-restore` 還原至本機 `.agents/skills/`。下方技能連結指向 lock 檔鎖定 commit 的上游 `SKILL.md`。

## 1. 技能總覽與分類架構

使用工作流前可先查看 [來源核對與版本差異](skills-workflow-research.md)；要將流程整理成自建技能時，參閱 [技能撰寫與驗證指南](skill-authoring-guide.md)。

目前的 62 個第三方技能主要源自 `mattpocock/skills`（37 個）、`anthropics/skills`（16 個）、`dietrichgebert/ponytail`（6 個）、`cathrynlavery/diagram-design`（1 個）、`vercel-labs/skills`（1 個 `find-skills`）與 `humanlayer/skills`（1 個 `show-me`），依軟體開發生命週期與功能定位分為 12 大類別：

| 分類領域 | 包含技能 | 核心功能摘要 |
| :--- | :--- | :--- |
| **1. 流程導航與探索** | [`ask-matt`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/ask-matt/SKILL.md), [`find-skills`](https://github.com/vercel-labs/skills/blob/fbf1a44bbc4ba991ba6efdba08580f82dbbb8c75/skills/find-skills/SKILL.md) | 技能路由器、開源生態系技能搜尋與安裝 |
| **2. 需求質詢與決策** | [`grilling`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/productivity/grilling/SKILL.md), [`grill-me`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/productivity/grill-me/SKILL.md), [`grill-with-docs`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/grill-with-docs/SKILL.md), [`to-questionnaire`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/productivity/to-questionnaire/SKILL.md), [`wait-what`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/productivity/wait-what/SKILL.md) | 設計樹質詢原型、無狀態/狀態化訪談、問卷生成、重述對齊 |
| **3. 宏觀規劃與迷霧探索** | [`wayfinder`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/wayfinder/SKILL.md) | 超大型任務決策地圖（Map）與決策工單驅散戰爭迷霧 |
| **4. 領域建模與架構設計** | [`domain-modeling`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/domain-modeling/SKILL.md), [`codebase-design`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/codebase-design/SKILL.md), [`improve-codebase-architecture`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/improve-codebase-architecture/SKILL.md), [`setup-ts-deep-modules`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/in-progress/setup-ts-deep-modules/SKILL.md) | 領域語言收斂與 ADR 門檻、深模組（Deep Module）設計詞彙、視覺化架構報告、TypeScript 邊界隔離配置 |
| **5. 規格制定與工單拆分** | [`to-spec`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/to-spec/SKILL.md), [`to-tickets`](https://github.com/mattpocock/skills/blob/fe3b143d813e0d9f0b22531e4e4c5f239745d643/skills/engineering/to-tickets/SKILL.md) | 對話無訪談綜合規格書、Tracer-bullet 垂直切片與阻擋依賴工單拆解 |
| **6. 開發實作與測試驅動** | [`implement`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/implement/SKILL.md), [`implement-spec`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/implement-spec/SKILL.md), [`tdd`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/tdd/SKILL.md), [`prototype`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/prototype/SKILL.md), [`migrate-to-shoehorn`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/misc/migrate-to-shoehorn/SKILL.md), [`frontend-design`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/frontend-design/SKILL.md), [`mcp-builder`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/mcp-builder/SKILL.md), [`webapp-testing`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/webapp-testing/SKILL.md), [`skill-creator`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/skill-creator/SKILL.md) | 單 Session/多 Agent 並行實作、TDD 垂直切片、邏輯與 UI 拋棄式原型、測試型別斷言遷移、反模板化前端視覺、MCP Server 建構、Playwright 本機測試、Skill 撰寫與評測 |
| **7. 程式碼審查與除錯維護** | [`code-review`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/code-review/SKILL.md), [`diagnosing-bugs`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/diagnosing-bugs/SKILL.md), [`pr`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/pr/SKILL.md) | 規範與需求雙軸並行 Code Review、頑固 Bug 與效能回歸診斷閉環、視覺化 PR 說明與合併風險評估 |
| **8. 工單分流與儲存庫配置** | [`setup-matt-pocock-skills`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/setup-matt-pocock-skills/SKILL.md), [`triage`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/triage/SKILL.md) | 儲存庫 Issue Tracker 與標籤初始化配置、議題與外部 PR 狀態機分流 |
| **9. 交接、輔助與寫作系統** | [`handoff`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/productivity/handoff/SKILL.md), [`claude-handoff`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/in-progress/claude-handoff/SKILL.md), [`research`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/research/SKILL.md), [`wizard`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/wizard/SKILL.md), [`teach`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/productivity/teach/SKILL.md), [`loop-me`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/in-progress/loop-me/SKILL.md), [`writing-for-agents`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/productivity/writing-for-agents/SKILL.md), [`writing-fragments`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/in-progress/writing-fragments/SKILL.md), [`writing-shape`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/in-progress/writing-shape/SKILL.md), [`writing-beats`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/in-progress/writing-beats/SKILL.md), [`git-guardrails-claude-code`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/misc/git-guardrails-claude-code/SKILL.md), [`setup-pre-commit`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/misc/setup-pre-commit/SKILL.md), [`scaffold-exercises`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/misc/scaffold-exercises/SKILL.md), [`doc-coauthoring`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/doc-coauthoring/SKILL.md), [`internal-comms`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/internal-comms/SKILL.md), [`retro`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/retro/SKILL.md) | 對話交接文件/背景派發、一手來源研究、人工操作互動式嚮導、長期教學工作區、生活工作流規格化、Agent 文件寫作準則、寫作三部曲、Git 防護鉤子、Pre-commit 與練習題骨架、結構化共寫文件、內部溝通套版、Session 回顧與 Agent 環境改善 |
| **10. 文件產製與編輯** | [`docx`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/docx/SKILL.md), [`pptx`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/pptx/SKILL.md), [`pdf`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/pdf/SKILL.md), [`xlsx`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/xlsx/SKILL.md) | Word／PowerPoint／PDF／試算表之建立、讀取、編輯與轉換（Anthropic source-available，非 Apache 2.0） |
| **11. 視覺設計與生成產出** | [`canvas-design`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/canvas-design/SKILL.md), [`algorithmic-art`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/algorithmic-art/SKILL.md), [`theme-factory`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/theme-factory/SKILL.md), [`brand-guidelines`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/brand-guidelines/SKILL.md), [`slack-gif-creator`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/slack-gif-creator/SKILL.md), [`web-artifacts-builder`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/web-artifacts-builder/SKILL.md), [`diagram-design`](https://github.com/cathrynlavery/diagram-design/blob/95425ddeaa260935288e498ac36f1a8a7cbd90e6/skills/diagram-design/SKILL.md), [`show-me`](https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/plugins/show-me/skills/show-me/SKILL.md) | 靜態海報／藝術 PNG／PDF、p5.js 生成藝術、工件主題套用、Anthropic 品牌樣式、Slack GIF、複雜 React HTML artifact、54 種編輯級系統架構與流程圖表（HTML/SVG/PNG/PDF）、對話主題的精簡視覺化說明 |
| **12. 極簡實作與防過度工程** | [`ponytail`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail/SKILL.md), [`ponytail-audit`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail-audit/SKILL.md), [`ponytail-debt`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail-debt/SKILL.md), [`ponytail-gain`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail-gain/SKILL.md), [`ponytail-help`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail-help/SKILL.md), [`ponytail-review`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail-review/SKILL.md) | 最短路徑 YAGNI 實作階梯、全儲存庫過度工程稽核、捷徑債務帳本追蹤、基準省工記分板、速查卡、過度複雜度審查 |

---

Matt Pocock 技能體系定義了一套從構想到交付的標準工作流路徑：

```text
[ Idea / 構想 ]
      │
      ▼
[/grill-with-docs] ──(需驗證狀態/UI)──► [/handoff] ──► [/prototype] ──► [/handoff]
      │                                                                     │
      ▼                                                                     │
(確認為多 Session 專案?) ◄───────────────────────────────────────────────────┘
 ├── 是 ──► [/to-spec] ──► [/to-tickets] ──(單一 Ticket 清理 Context)──► [/implement]
 └── 否 ─────────────────────────────────────────────────────────────────► [/implement]
                                                                                │
                                           ┌────────────────────────────────────┘
                                           ▼
                                   [/tdd] (紅綠循環切片)
                                           │
                                           ▼
                                   [/code-review] (雙軸審查: Standards + Spec)
                                           │
                                           ▼
                                      [ Commit / PR ]
```

---

## 3. 各技能詳細功能說明

### 類別 1：流程導航與生態探索 (Routing & Discovery)

#### [`ask-matt`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/ask-matt/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/ask-matt/`)
- **觸發情境**：使用者不確定當前工作階段該使用哪一個技能或工作流時呼叫。
- **功能描述**：技能體系的頂層路由器（Router）。內建完整的「Idea → Ship」主流程、三條匯入主流程的匝道（On-ramps：Triage, Diagnosing, Wayfinder）、程式碼健康維護與底層語彙對照表。
- **輸入 / 輸出**：接收使用者當前情境描述，輸出推薦執行的技能名稱與下一步工作指引。

#### [`find-skills`](https://github.com/vercel-labs/skills/blob/fbf1a44bbc4ba991ba6efdba08580f82dbbb8c75/skills/find-skills/SKILL.md)

- **來源**：`vercel-labs/skills` (`skills/find-skills/`)
- **觸發情境**：使用者要求尋找或安裝技能，或詢問是否有可安裝的技能能處理某項任務時；一般的操作問題不觸發。
- **功能描述**：透過 `npx skills find` 與 [skills.sh](https://skills.sh/) 搜尋開源生態系中的 Agent 技能，並依據安裝量、來源信譽、GitHub Stars 與 skills.sh 安全稽核進行品質把關後提供安裝指令；搜尋結果視為不受信任的第三方資料，未經使用者明確確認不安裝。
- **輸入 / 輸出**：關鍵字查詢，輸出推薦技能名稱、來源、安裝指令（`npx skills add <pkg>`，預設專案範圍，使用者明確要求才加 `-g`，不加 `-y`）。

---

### 類別 2：需求質詢與決策 (Grilling & Decision Making)

#### [`grilling`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/productivity/grilling/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/productivity/grilling/`)
- **觸發情境**：壓力測試構想、檢驗設計邊界或任何包含 `grill` 觸發詞之場景。
- **功能描述**：質詢機制的底層核心（Primitive）。將決策建模為「設計樹（Design Tree）」，按輪次（Rounds）推進「前沿邊界（Frontier）」。每輪一次性提出前提已滿足的全部問題，為每題編號並附上建議答案。環境事實由 Agent 自行查證，決策留給使用者裁定。
- **輸入 / 輸出**：使用者構想或需求，輸出逐輪結構化問答與收斂後的決策清單。
- **本地補充**：[skill-addenda/grilling.md](../skill-addenda/grilling.md) 於編譯時改寫每輪格式：標題只描述問題、取捨以表格呈現、建議置於每題最後，並以純文字粗體標記取代表情符號；整輪回覆「yes」即採納全部建議，未點名的題目採納建議，每輪開頭回顧上輪定案、收斂後另行確認全部決策；`grill-me` 與 `grill-with-docs` 經由 `grilling` 一併套用（[ADR-0004](adr/0004-append-local-addenda-to-third-party-skills.md)）。

#### [`grill-me`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/productivity/grill-me/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/productivity/grill-me/`)
- **觸發情境**：在**無專案儲存庫/無工作目錄**的情境下（例如思考獨立演算法、文章或抽象計畫），進行純對話式高強度質詢。
- **功能描述**：無狀態（Stateless）包裝器，內部直接呼叫 `grilling`，不落盤產出 `GLOSSARY.md` 或 ADR。

#### [`grill-with-docs`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/grill-with-docs/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/grill-with-docs/`)
- **觸發情境**：在**工作目錄/專案庫**中釐清需求或進行架構設計時。
- **功能描述**：狀態化（Stateful）質詢流程。內部同時組合呼叫 `grilling` 與 `domain-modeling`，在推進質詢決策的同時，即時且同步更新 `GLOSSARY.md` 術語表，並在符合條件時建立架構決策紀錄（ADR）。

#### [`to-questionnaire`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/productivity/to-questionnaire/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/productivity/to-questionnaire/`)
- **觸發情境**：關鍵決策所需的資訊不在使用者腦中，而在第三方或特定利害關係人（如 PM、客戶、資深工程師）身上時。
- **功能描述**：將單向質詢反轉為對外部對象的探索問卷。Agent 不對技術本體提問，而是質詢「發送目標（誰來填寫、角色、信任關係）」與「預期產出（需要帶回什麼具體決策）」，生成 Markdown 問卷文件（`to-questionnaire-<slug>.md`）。
- **輸入 / 輸出**：受訪者資訊與決策缺口，輸出排版完善且依主題分組的非同步問卷文件。

#### [`wait-what`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/productivity/wait-what/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/productivity/wait-what/`)
- **觸發情境**：使用者在任何對話過程中發現 Agent 解釋過於晦澀、術語混亂或難以理解時。
- **功能描述**：中斷當前節奏並強制重述。要求 Agent 以簡化技術英語（ASD-STE100 Simplified Technical English）風格與 `GLOSSARY.md` 的通用語言，重新說明當前進度與脈絡。

---

### 類別 3：宏觀規劃與迷霧探索 (Wayfinding & Large Efforts)

#### [`wayfinder`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/wayfinder/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/wayfinder/`)
- **觸發情境**：面對跨多個 Session、範圍巨大且前方路徑模糊的專案（如全新大型系統、架構重構、完整課程規劃）時。
- **功能描述**：
  - **產出決策而非交付物**：在 Issue Tracker 上建立標記為 `wayfinder:map` 的索引地圖（Map Issue），底下掛載子工單（Decision Tickets）。
  - **工單類型**：區分為 `research`（AFK 背景調查）、`prototype`（HITL 拋棄式原型）、`grilling`（HITL 訪談）、`task`（手動解鎖操作）。
  - **戰爭迷霧（Fog of War）**：地圖維護「已決策（Decisions so far）」、「未明確（Not yet specified，迷霧區域）」與「範圍外（Out of scope）」。每解決一張工單即推進前沿並解鎖新工單。
  - **單 Session 單工單原則**：每個對話 Session 僅專注處理一張決策工單，完成後將摘要回填地圖並關閉工單。

---

### 類別 4：領域建模與架構設計 (Domain Modeling & Codebase Design)

#### [`domain-modeling`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/domain-modeling/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/domain-modeling/`)
- **觸發情境**：定義/調整領域模型、修改 `GLOSSARY.md` 詞彙表或評估是否建立 ADR 時。
- **功能描述**：主動挑戰模糊或超載的領域名詞（如區分 User vs Customer），強制維護領域語言純度。嚴格規範 `GLOSSARY.md` 僅能包含通用詞彙（Glossary），不可寫入實作細節；並把關 ADR 建立三大門檻（難以逆轉、無脈絡下令人意外、源自真實取捨）。

#### [`codebase-design`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/codebase-design/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/codebase-design/`)
- **觸發情境**：模組介面設計、尋找深模組重構機會、劃分測試邊界（Seam）或供其他技能調用共用語彙時。
- **功能描述**：深模組（Deep Modules）架構底層規範。定義專用精確語彙：**Module**（模組）、**Interface**（介面完整知識面）、**Depth**（深度/槓桿率）、**Seam**（接縫）、**Adapter**（適配器）、**Leverage**（槓桿）、**Locality**（局部性）。提出「刪除測試（Deletion Test）」：若刪除模組會使複雜度回流至多個呼叫端，該模組即具備高價值。

#### [`improve-codebase-architecture`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/improve-codebase-architecture/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/improve-codebase-architecture/`)
- **觸發情境**：系統定期架構維護、尋找淺模組改善空間以提升可測試性與 AI 可導航性時。
- **功能描述**：掃描 Git Commit 熱點與程式碼摩擦點，於系統暫存目錄產出獨立美觀的 HTML 視覺化架構報告（使用 Tailwind CDN 與 Mermaid 繪製 Before/After 圖表）。使用者選定候選項目後，直接進入 `grilling` 深入設計重構方案。

#### [`setup-ts-deep-modules`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/in-progress/setup-ts-deep-modules/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/in-progress/setup-ts-deep-modules/`)
- **觸發情境**：TypeScript 專案需要強制落實套件邊界封裝，避免內部私有檔案被深層匯入（Deep Import）時。
- **功能描述**：配置 `dependency-cruiser` 規則，強制套件僅能透過根目錄進入點（Root Entry Points，如 `index.ts`, `client.ts`）對外暴露，所有子目錄（`lib/`, `tests/`）皆視為內部私有，並透過暫時性違規匯入進行驗證。

---

### 類別 5：規格制定與工單拆分 (Spec Writing & Ticket Breakdown)

#### [`to-spec`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/to-spec/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/to-spec/`)
- **觸發情境**：對話訪談收斂後，將討論結果轉化為標準規格文件並發布至 Issue Tracker。
- **功能描述**：**不進行額外提問**，純粹綜合當前上下文資訊。依標準模板產出：問題陳述、解決方案、詳盡使用者故事（User Stories）、實作決策（不含易過期的具體檔案路徑）、測試決策（明確約定 Seam）與範圍外事項（Out of Scope），標記為 `ready-for-agent`。
- **相依自建技能**：[custom-skills/to-spec-and-tickets](../custom-skills/to-spec-and-tickets/SKILL.md) 依序讀取 `to-spec` 與 `to-tickets`，以行為描述覆寫兩者的銜接與確認點（Local Markdown tracker 不確認；其他 tracker 於發布前合併確認一次目標、Seam 與工單拆分；工單掛為 spec 的 sub-issue）；`make skills-update` 更新本技能後，須確認覆寫仍對應上游的 Seam 確認與發布行為。手動觸發限制僅涵蓋 Claude（`disable-model-invocation`）與 Codex（`agents/openai.yaml`），Cursor 與 Antigravity 無對應機制。

#### [`to-tickets`](https://github.com/mattpocock/skills/blob/fe3b143d813e0d9f0b22531e4e4c5f239745d643/skills/engineering/to-tickets/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/to-tickets/`)
- **觸發情境**：規格書完成後，需要拆解為可獨立執行之開發工單時。
- **功能描述**：將規格切分為端到端垂直切片（Tracer-bullet）工單，每張工單皆明確宣告阻擋依賴邊（Blocking Edges）。針對大範圍破壞性重構（Wide Refactor）自動套用 **Expand–Contract** 策略。支援發布至本地 Markdown（`.scratch/<feature>/issues/`）或線上 Issue Tracker（GitHub / GitLab / Linear）。
- **相依自建技能**：[custom-skills/to-spec-and-tickets](../custom-skills/to-spec-and-tickets/SKILL.md)，覆寫內容見上方 `to-spec` 條目；`make skills-update` 更新本技能後，須確認覆寫仍對應上游的拆分確認與發布行為。

---

### 類別 6：開發實作與測試驅動 (Implementation, TDD & Testing)

#### [`implement`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/implement/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/implement/`)
- **觸發情境**：單一 Session 內依據規格或單張工單執行具體編碼。
- **功能描述**：於約定的 Seam 上驅動 `tdd` 進行垂直切片開發，定期執行型別檢查與單元測試，完成後調用 `code-review` 驗證，並提交至當前分支。

#### [`implement-spec`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/implement-spec/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/in-progress/implement-spec/`)
- **觸發情境**：需要並行交付整份包含多工單任務圖（Task Graph）之完整規格時。
- **功能描述**：多代理協同模式。解析工單相依關係，建立 Draft PR，利用背景 Sub-agents 在獨立 Git Worktree 中並行實作前沿（Frontier）工單，透過 Merger Agent 逐步合併至 PR 分支，最後統整執行 `code-review`。
- **相依自建技能**：[custom-skills/implement-spec-without-review](../custom-skills/implement-spec-without-review/SKILL.md) 讀取本技能並以行為描述覆寫收尾（不執行 `code-review`、改跑完整測試、PR 保持 draft 並於標題與內文標示未經 `code-review`）；`make skills-update` 更新本技能後，須確認覆寫仍對應上游的收尾行為。

#### [`tdd`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/tdd/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/tdd/`)
- **觸發情境**：以測試先行方式開發功能或修復 Bug。
- **功能描述**：落實嚴格的 Red → Green → Refactor 循環。原則包括：僅在公開介面接縫（Seam）測試、禁止實作細節耦合測試、禁止同構斷言（Tautological Assertions）、禁止預先寫滿全部測試的水平切片（Horizontal Slicing），每次僅專注一個垂直切片。

#### [`prototype`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/prototype/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/prototype/`)
- **觸發情境**：設計決策難以在紙上定案，需透過可執行程式碼驗證狀態邏輯或介面外觀時。
- **功能描述**：拋棄式原型工具，分為兩大分支：
  - **狀態邏輯驗證**：產出單一可點擊互動的 HTML 檔案，包含狀態機切換與引導式演練。
  - **UI 外觀探索**：在單一路由上提供多種視覺風格切換（透過 URL 參數與底部懸浮控制列）。
  - 驗證完成後將決策融入正式程式碼，原型作為一手來源提交至 `prototype/<name>` 分支保存。

#### [`migrate-to-shoehorn`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/misc/migrate-to-shoehorn/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/misc/migrate-to-shoehorn/`)
- **觸發情境**：測試程式碼充斥 `as Type` 或 `as unknown as Type` 假資料斷言時。
- **功能描述**：安裝並遷移至 `@total-typescript/shoehorn`。將局部型別模擬改為 `fromPartial()`，將故意出錯的測試資料改為 `fromAny()`，確保僅在測試範圍內安全模擬型別。

#### [`frontend-design`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/frontend-design/SKILL.md)

- **來源**：`anthropics/skills` (`skills/frontend-design/`)
- **觸發情境**：建立新 UI 或重構現有介面，需要具備辨識度、量身定制之視覺風格、排版與字體設計時。
- **功能描述**：反模板化（Anti-templated）前端視覺設計指引。核心要素包括：
  - **主題收斂**：在設計前明確鎖定主題本質、受眾與單一核心任務，由業務領域名詞推導視覺語彙。
  - **設計原則**：Hero 區塊作為論點、字型承載個性（Display / Body 搭配）、結構即資訊（避免無意義序號裝飾）、克制使用動態微互動與高維度文案。
  - **兩階段規劃**：第一階段規劃精簡 Token 系統（4–6 色彩 Palette、字型組合、ASCII Wireframe 版面、Signature 記憶點）；第二階段自我審查並剔除 AI 常見預設套路後再行實作。

#### [`mcp-builder`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/mcp-builder/SKILL.md)

- **來源**：`anthropics/skills` (`skills/mcp-builder/`)
- **觸發情境**：建立 MCP Server 以讓 LLM 透過工具介接外部 API 或服務時（Python FastMCP 或 TypeScript MCP SDK）。
- **功能描述**：四階段建構指引：研究與規劃（tool 命名、分頁、錯誤訊息）、實作（Zod／Pydantic schema、annotations）、審查測試（MCP Inspector）、撰寫唯讀評測題組。附 Python／TypeScript 實作參考與 evaluation 格式。

#### [`webapp-testing`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/webapp-testing/SKILL.md)

- **來源**：`anthropics/skills` (`skills/webapp-testing/`)
- **觸發情境**：驗證本機 Web 應用前端行為、除錯 UI、擷取瀏覽器截圖或 console log 時。
- **功能描述**：以 Python Playwright 撰寫自動化腳本。內建 `with_server.py` 管理開發伺服器生命週期；採偵察後行動（先等 `networkidle`、截圖／探勘 DOM，再以發現的 selector 執行動作）。

#### [`skill-creator`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/skill-creator/SKILL.md)

- **來源**：`anthropics/skills` (`skills/skill-creator/`)
- **觸發情境**：從零建立 skill、修改既有 skill、跑 eval、或優化 `description` 觸發準確度時。
- **功能描述**：指導 SKILL.md 結構（frontmatter 觸發、漸進式揭露、scripts／references／assets）、反覆評測與 description 優化，避免 under-trigger。

---

### 類別 7：程式碼審查與除錯維護 (Review, Debugging & PR)

#### [`code-review`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/code-review/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/code-review/`)
- **觸發情境**：審查分支、PR 或相對於特定 Git 錨點（Fixed Point）之變更時。
- **功能描述**：**雙軸獨立平行審查**。透過兩個互不干擾的平行 Sub-agents 同時檢查：
  1. **Standards 軸**：檢查是否違反專案編碼規範及內建的 12 項 Fowler Code Smells 基準。
  2. **Spec 軸**：比對原始規格，揪出未實作項目、範圍蔓延（Scope Creep）與實作錯誤。
  - 雙軸報告並列呈現，不互相稀釋或重新加權排序。
- **本地補充**：[skill-addenda/code-review.md](../skill-addenda/code-review.md) 於編譯時附加 PR 固定點處理（PR 讀法以 repo 的 agent 文件優先，預設用 `gh`）、PR 與 base 的試合併檢查、`shared/coding-style.md` 共用規範、執行期設定須實際執行驗證、基準分支過期檢查、Spec 子代理不跑整套測試，Spec 子代理逐條對應驗收條件與證明測試的要求，以及報告首行以 `Reviewed: <fixed-point>..<head-sha>` 記錄審查範圍（[ADR-0004](adr/0004-append-local-addenda-to-third-party-skills.md)）。
- **相依自建技能**：[custom-skills/fix-review-findings](../custom-skills/fix-review-findings/SKILL.md) 讀取本技能的報告，依固定準則分流後以 sub-agents 修正值得修的 finding，並以 `Reviewed:` 行比對被審查分支是否已前進；PR 目標的讀法與試合併引用本地補充的〈PR targets〉與〈Trial merge〉，改動這兩段時須一併確認；`make skills-update` 更新本技能後，須確認報告的雙軸結構與 finding 分類（hard violation、smell、missing／scope creep／wrong）仍與分流準則對應。手動觸發限制僅涵蓋 Claude（`disable-model-invocation`）與 Codex（`agents/openai.yaml`），Cursor 與 Antigravity 無對應機制。

#### [`diagnosing-bugs`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/diagnosing-bugs/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/diagnosing-bugs/`)
- **觸發情境**：遭遇頑固 Bug、間歇性錯誤或效能衰退時。
- **功能描述**：6 階段嚴格除錯閉環：
  - **Phase 1: Build a feedback loop**（核心關鍵：建立秒級、確定性、可自動執行的 Tight Red Loop，未建立前嚴禁推測假說）。
  - **Phase 2: Reproduce + minimise**（最小化重現路徑，剔除無關變數）。
  - **Phase 3: Hypothesise**（提出 3–5 個具備可偽證性的排序假說）。
  - **Phase 4: Instrument**（針對假說單變量插樁，使用唯一標籤如 `[DEBUG-xxxx]`）。
  - **Phase 5: Fix + regression test**（在正確接縫建立回歸測試後套用修復）。
  - **Phase 6: Cleanup**（驗證修復、清除所有除錯日誌與拋棄式程式碼）。

#### [`pr`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/pr/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/pr/`)
- **觸發情境**：撰寫 PR 說明（PR body）時。
- **功能描述**：以固定三段模板產出 PR 說明：**Summary**（挑選最小可說明重點的視圖：虛擬碼、呼叫樹、元件樹、檔案樹、Mermaid 或 `diff` 草圖）、**Evidence**（變更前後對照，截圖優先，其次為測試或輸出結果）、**Merge Danger**（單向門／雙向門判定與 Blast Radius 影響範圍）。用語遵循專案 `GLOSSARY.md`；視覺化手法改編自 `show-me`。

---

### 類別 8：工單分流與儲存庫配置 (Issue Triage & Tracker Integration)

#### [`setup-matt-pocock-skills`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/setup-matt-pocock-skills/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/setup-matt-pocock-skills/`)
- **觸發情境**：新專案首次使用工程技能套件時之初始化配置。
- **功能描述**：引導設定 Issue Tracker（GitHub / GitLab / 本地 Markdown）、分流標籤詞彙表（`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`）與領域文件路徑結構（單一上下文 vs 多上下文），產出 `docs/agents/*.md`。

#### [`triage`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/triage/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/triage/`)
- **觸發情境**：維護者整理未處理之 Issues 或外部 PRs 時。
- **功能描述**：議題狀態機管理。分類 `bug` / `enhancement`，驗證重現路徑與程式碼重複性；必要時發起質詢，為合格工單產出可直接派發給 Agent 執行的 Agent Brief，或將拒絕項目歸檔至 `.out-of-scope/`。

---

### 類別 9：交接、輔助與寫作系統 (Handoff, Automation & Writing)

#### [`handoff`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/productivity/handoff/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/productivity/handoff/`)
- **觸發情境**：需結束當前 Session 並將上下文轉移至全新 Agent、新工作目錄或同事時。
- **功能描述**：將對話重點壓縮為可攜式 Markdown 交接摘要，儲存於使用者作業系統的暫存目錄（避免污染專案庫），並包含建議下一個 Agent 調用的技能列表與敏感資訊過濾。

#### [`claude-handoff`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/in-progress/claude-handoff/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/in-progress/claude-handoff/`)
- **觸發情境**：在 Claude Code 環境中，將工作立即派發給背景 Agent 接續執行。
- **功能描述**：產出交接摘要後，直接於系統背景呼叫 `claude --bg --name "<name>" "<summary>"` 啟動非同步執行個體。

#### [`research`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/engineering/research/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/research/`)
- **觸發情境**：需要深度閱讀官方文件、原始碼或 API 規範等一手來源時。
- **功能描述**：啟動背景 Agent 針對一手高信任來源進行閱讀與查證，產出帶有精確引用來源的 Markdown 研究筆記檔案，讓主 Session 可持續進行其他工作。

#### [`wizard`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/wizard/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/wizard/`)
- **觸發情境**：需要引導人類完成 Agent 無法代勞的手動操作（如雲端主機開通、第三方後台點擊、API 金鑰申請、一次性遷移）時。
- **功能描述**：生成互動式 Bash 嚮導腳本（基於標準化模板），具備跨平台開啟瀏覽器網頁、隱藏金鑰輸入、自動寫入 `.env` 與 GitHub Secrets、分段確認與進度展示等功能。

#### [`teach`](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/productivity/teach/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/productivity/teach/`)
- **觸發情境**：跨 Session 長期學習特定領域知識或技能。
- **功能描述**：將當前目錄視為教學工作區，維護 `MISSION.md`、`RESOURCES.md`、`learning-records/` 與美觀自包含的 HTML 課程（`lessons/*.html`），透過難度適中（Zone of Proximal Development）的提取練習強化長期記憶。

#### [`loop-me`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/in-progress/loop-me/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/in-progress/loop-me/`)
- **觸發情境**：梳理使用者日常生活或開發流程中的重複循環並規格化為工作流程時。
- **功能描述**：以循環鏡頭（Loop Lens）質詢使用者習慣與觸發條件（Trigger/Checkpoint/Push-right/Brief），產出 `workflows/*.md` 規格。

#### [`writing-for-agents`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/productivity/writing-for-agents/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/productivity/writing-for-agents/`)
- **觸發情境**：撰寫或修改 Agent 技能（`SKILL.md`）、`AGENTS.md` 或 `CLAUDE.md` 時。
- **功能描述**：為 Agent 設計文件的頂層指導方針。核心概念包括：上下文指針（Context Pointer）、上下文負載與認知負載權衡、漸進式揭露（Progressive Disclosure）、明確完成條件（Completion Criteria）、前置詞（Leading Words）與冗餘修剪（Pruning）。

#### [`writing-fragments`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/in-progress/writing-fragments/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/in-progress/writing-fragments/`)
- **觸發情境**：寫作探索初期（Explore 階段），收集靈感與原始素材。
- **功能描述**：透過發散式訪談收集金句、論點、代碼片段或前置詞碎片，無結構地累加記錄於單一 Markdown 文件中。

#### [`writing-shape`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/in-progress/writing-shape/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/in-progress/writing-shape/`)
- **觸發情境**：寫作提煉階段（Exploit 階段），將碎片礦山雕塑為結構化文章。
- **功能描述**：界定讀者認知前提（Grounding），段落式推進寫作，針對段落形式（散文/清單/表格/引用）進行結構性辯論與雕塑。

#### [`writing-beats`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/in-progress/writing-beats/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/in-progress/writing-beats/`)
- **觸發情境**：寫作推進階段（Exploit 階段），將素材組織為節奏鮮明的冒險歷程。
- **功能描述**：在已鋪墊概念（Grounded Concepts）的約束下，每次提供 2–3 個候選節奏點（Beats）供作者選擇，步步解鎖並推進文章旅程。

#### [`git-guardrails-claude-code`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/misc/git-guardrails-claude-code/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/misc/git-guardrails-claude-code/`)
- **觸發情境**：防止 Agent 誤執行破壞性 Git 操作時。
- **功能描述**：於 `.claude/settings.json` 或全域設定中配置 PreToolUse 攔截腳本，封鎖 `git push`（含 `--force`）、`git reset --hard`、`git clean -f`、`git branch -D` 與 `git checkout .`。

#### [`setup-pre-commit`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/misc/setup-pre-commit/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/misc/setup-pre-commit/`)
- **觸發情境**：專案需要快速配置提交前品質檢查時。
- **功能描述**：自動偵測套件管理器並安裝配置 Husky、lint-staged (Prettier)、Typecheck 與 Tests 腳本。

#### [`scaffold-exercises`](https://github.com/mattpocock/skills/blob/5863806dd4e15c63174bee4e7515a4256792ecfa/skills/misc/scaffold-exercises/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/misc/scaffold-exercises/`)
- **觸發情境**：建置課程章節或程式練習題結構時。
- **功能描述**：依照標準命名（`XX-section/XX.YY-exercise/`）自動建立 `problem/`、`solution/`、`explainer/` 子目錄與 `readme.md` 模板，並通過 linter 檢查。

#### [`doc-coauthoring`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/doc-coauthoring/SKILL.md)

- **來源**：`anthropics/skills` (`skills/doc-coauthoring/`)
- **觸發情境**：撰寫文件、提案、技術規格、決策文件、PRD 或 RFC 等結構化內容時。
- **功能描述**：三階段共寫工作流：Context Gathering（補齊作者與模型的脈絡落差）→ Refinement & Structure（逐節腦力激盪、篩選、起草）→ Reader Testing（以無上下文的新對話驗證讀者能否正確解讀）。

#### [`internal-comms`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/internal-comms/SKILL.md)

- **來源**：`anthropics/skills` (`skills/internal-comms/`)
- **觸發情境**：撰寫內部溝通稿，如 3P updates、公司電子報、FAQ、狀態報告、領導層更新、專案更新或事故報告時。
- **功能描述**：依溝通類型載入 `examples/` 對應指引（`3p-updates.md`、`company-newsletter.md`、`faq-answers.md`、`general-comms.md`），套用該類型之格式、語氣與資訊蒐集步驟。

#### [`retro`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/retro/SKILL.md)

- **來源**：`mattpocock/skills` (`skills/engineering/retro/`)
- **觸發情境**：使用者明確要求對某次 Coding Session 進行回顧時（`disable-model-invocation: true`，僅能手動呼叫）。
- **功能描述**：先載入 `writing-for-agents` 寫作準則，閱讀指定 Session（預設為當前 Session）的一手紀錄，從 Navigation、Automated checks、Coding standards、Global AGENTS.md、Tool economy、No-ops、Information access 七個面向找出 Agent 環境的改善點，依嚴重度排序提出。機械式違規優先轉為 Linter／Pre-commit／CI 檢查，判斷型規則才寫入 `CODING_STANDARDS.md`。

---

### 類別 10：文件產製與編輯 (Document Creation & Editing)

此組技能為 Claude 文件能力之 source-available 參考實作，授權為 Anthropic proprietary（非 Apache 2.0）。

#### [`docx`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/docx/SKILL.md)

- **來源**：`anthropics/skills` (`skills/docx/`)
- **觸發情境**：建立、讀取、編輯 Word 文件（`.docx`／`.dotx`），或產出含目錄、標題、頁碼、信頭的專業文件時。
- **功能描述**：新建文件以 `docx`（npm）腳本產出；既有檔案採 unzip → 編輯 `word/document.xml` → zip。支援修訂追蹤、註解、找替與影像插入；產出後以 LibreOffice 轉 PDF 做視覺核對。

#### [`pptx`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/pptx/SKILL.md)

- **來源**：`anthropics/skills` (`skills/pptx/`)
- **觸發情境**：任何涉及 `.pptx`／`.potx` 的工作：建立投影片或 pitch deck、讀取／擷取文字、編輯既有簡報、合併／拆分、處理講者備註或註解。
- **功能描述**：新建 deck 以 `pptxgenjs` 腳本產出；既有檔案編輯 XML。可用 `markitdown` 讀內容，或以 thumbnail 腳本做視覺格狀預覽。

#### [`pdf`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/pdf/SKILL.md)

- **來源**：`anthropics/skills` (`skills/pdf/`)
- **觸發情境**：讀取或擷取 PDF 文字／表格、合併拆分、旋轉、浮水印、填表、加解密、抽圖、掃描件 OCR，或產出新 PDF 時。
- **功能描述**：以 `pypdf`、`pdfplumber`、`reportlab` 與 `qpdf`／Poppler 等工具對應常見操作；表單填寫另見 `FORMS.md`。

#### [`xlsx`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/xlsx/SKILL.md)

- **來源**：`anthropics/skills` (`skills/xlsx/`)
- **觸發情境**：試算表為主要輸入或輸出時（`.xlsx`／`.csv`／`.tsv` 之建立、編輯、公式、圖表、髒資料清理或格式轉換）。
- **功能描述**：以 `openpyxl`／`pandas` 操作；強制使用公式而非寫死結果，並以 LibreOffice 重算驗證。避開 LibreOffice 無法求值的新版 Excel 函數（如 `XLOOKUP`）。

---

### 類別 11：視覺設計與生成產出 (Visual Design & Generative Output)

#### [`canvas-design`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/canvas-design/SKILL.md)

- **來源**：`anthropics/skills` (`skills/canvas-design/`)
- **觸發情境**：使用者要求海報、靜態藝術、設計或其他靜態視覺作品時。
- **功能描述**：先產出設計哲學（`.md`），再以該哲學繪製單頁 PNG／PDF。文字極少、以構圖與空間傳達；附 `canvas-fonts` 字型資源。禁止複製既有藝術家作品。

#### [`algorithmic-art`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/algorithmic-art/SKILL.md)

- **來源**：`anthropics/skills` (`skills/algorithmic-art/`)
- **觸發情境**：以程式碼、生成藝術、演算法藝術、流場或粒子系統創作時。
- **功能描述**：先寫演算法哲學，再以 p5.js 實作為可互動的單一 HTML（seeded randomness、參數滑桿、種子巡覽）。禁止複製既有藝術家作品。

#### [`theme-factory`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/theme-factory/SKILL.md)

- **來源**：`anthropics/skills` (`skills/theme-factory/`)
- **觸發情境**：為投影片、文件、報告或 HTML landing page 套用一致配色與字體時。
- **功能描述**：內建 10 套主題（Ocean Depths、Midnight Galaxy 等），先展示 `theme-showcase.pdf` 供選擇後套用；亦可依描述現場產生新主題。

#### [`brand-guidelines`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/brand-guidelines/SKILL.md)

- **來源**：`anthropics/skills` (`skills/brand-guidelines/`)
- **觸發情境**：產出物需套用 Anthropic 官方品牌色與字體時。
- **功能描述**：套用 Anthropic 視覺識別（主色 `#141413`／`#faf9f5`、強調橘 `#d97757` 等；標題 Poppins、內文 Lora）。此為 Anthropic 品牌，非通用品牌系統。

#### [`slack-gif-creator`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/slack-gif-creator/SKILL.md)

- **來源**：`anthropics/skills` (`skills/slack-gif-creator/`)
- **觸發情境**：製作給 Slack 使用的動畫 GIF（訊息或 emoji）時。
- **功能描述**：提供 Slack 尺寸／色盤／時長限制、GIFBuilder 組幀與驗證、easing 與常見動畫概念（shake、pulse、bounce 等）。Emoji 建議 128×128、訊息 480×480。

#### [`web-artifacts-builder`](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/web-artifacts-builder/SKILL.md)

- **來源**：`anthropics/skills` (`skills/web-artifacts-builder/`)
- **觸發情境**：製作需要狀態管理、路由或 shadcn/ui 的複雜 HTML artifact，而非單檔 HTML／JSX 時。
- **功能描述**：以腳本初始化 React + TypeScript + Vite + Tailwind + shadcn/ui 專案，開發後打包為單一 `bundle.html`。刻意避開紫漸層、Inter 等常見 AI 預設審美。

#### [`diagram-design`](https://github.com/cathrynlavery/diagram-design/blob/95425ddeaa260935288e498ac36f1a8a7cbd90e6/skills/diagram-design/SKILL.md)

- **來源**：`cathrynlavery/diagram-design` (`skills/diagram-design/`)
- **觸發情境**：使用者要求繪製架構圖、流程圖、時序圖、狀態機、資料模型、Git graph、封包結構、行政程序圖等 54 種視覺圖表，或需將 draw.io / Mermaid / Excalidraw / PlantUML 重繪為獨立 HTML/SVG/PNG 時。
- **功能描述**：支援 54 種編輯級專業圖表（架構、資料流、時序、狀態機、分支與發布流程等），提供 Minimal Light、Minimal Dark 與 Full-editorial 三種樣式，另內建 blueprint、mono-print、graphite 三組樣式設定檔（`references/presets/`），並支援從網站擷取品牌色彩或 Excalidraw 手繪風格重繪。依使用者要求以 `scripts/export_svg.py`、`export_png.py`、`export_pdf.py` 手動匯出 SVG／PNG／向量 PDF（PDF 可選 A4／A3／Letter 版面或保留完整編輯版面）。

#### [`show-me`](https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/plugins/show-me/skills/show-me/SKILL.md)

- **來源**：`humanlayer/skills` (`plugins/show-me/skills/show-me/`)
- **觸發情境**：使用者明確要求以視覺方式理解當前對話主題時（`disable-model-invocation: true`，僅能手動呼叫）。
- **功能描述**：挑選最小可說明重點的視圖：虛擬碼、呼叫樹、元件樹、檔案樹、Mermaid、`diff` 草圖或完整程式碼區塊；資訊過於密集時改為產出單一聚焦的 HTML 圖解或簡報並開啟。視覺緊貼其說明文字，只保留回答當前問題所需的元素。

---

### 類別 12：極簡實作與防過度工程 (Minimalism & Anti-Overengineering / Ponytail)

#### [`ponytail`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail/SKILL.md)

- **來源**：`dietrichgebert/ponytail` (`skills/ponytail/`)
- **觸發情境**：任何編程任務（撰寫、新增、重構、修復、審查或設計程式碼、挑選依賴套件），或使用者提及 "ponytail"、"be lazy"、"lazy mode"、"simplest solution"、"minimal solution"、"yagni"、"do less"、"shortest path" 或抱怨過度工程與樣板時。
- **功能描述**：強制採用最偷懶、最短且確實可行的解法。落實七級階梯：YAGNI 質疑需求 ➔ 現有程式碼複用 ➔ 標準函式庫優先 ➔ 原生平台功能 ➔ 既有依賴 ➔ 一行化 ➔ 最小實作程式碼。支援 `lite`、`full`（預設）與 `ultra` 三種強度。刻意取捨之處留下 `ponytail:` 註解標註上限與升級路徑。

#### [`ponytail-audit`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail-audit/SKILL.md)

- **來源**：`dietrichgebert/ponytail` (`skills/ponytail-audit/`)
- **觸發情境**：使用者要求 "audit this codebase"、"audit for over-engineering"、"what can I delete from this repo"、"find bloat" 或呼叫 `/ponytail-audit` 時。
- **功能描述**：全專案掃描過度工程，產出按精簡幅度排序的單次稽核報告。使用 `delete:`、`stdlib:`、`native:`、`yagni:`、`shrink:` 等標籤標註可刪除、以標準庫/原生取代或簡化的項目。僅報告不直接修改程式碼。

#### [`ponytail-debt`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail-debt/SKILL.md)

- **來源**：`dietrichgebert/ponytail` (`skills/ponytail-debt/`)
- **觸發情境**：使用者要求 "ponytail debt"、"/ponytail-debt"、"what did ponytail defer"、"list the shortcuts" 或 "ponytail ledger" 時。
- **功能描述**：掃描儲存庫中所有 `ponytail:` 註解標籤，彙整為單一債務帳本（Debt Ledger），列出刻意留下的捷徑、限制上限與後續升級路徑，防止暫時性妥協變成永久爛帳。

#### [`ponytail-gain`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail-gain/SKILL.md)

- **來源**：`dietrichgebert/ponytail` (`skills/ponytail-gain/`)
- **觸發情境**：使用者輸入 `/ponytail-gain`、"ponytail gain"、"what does ponytail save"、"show ponytail impact" 或 "ponytail scoreboard" 時。
- **功能描述**：以 ASCII 長條圖展示 Ponytail 在公開基準測試中帶來的精簡效益記分板（程式碼行數減少、成本降低、回應速度提升等中位數數據）。

#### [`ponytail-help`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail-help/SKILL.md)

- **來源**：`dietrichgebert/ponytail` (`skills/ponytail-help/`)
- **觸發情境**：使用者輸入 `/ponytail-help`、"ponytail help"、"what ponytail commands" 或詢問如何使用 ponytail 時。
- **功能描述**：顯示 Ponytail 模式、強度等級（Lite / Full / Ultra）與相關技能指令的單次速查參考卡。

#### [`ponytail-review`](https://github.com/dietrichgebert/ponytail/blob/96608e078b2d5ea607c5c3b8b5a54d1c1fba6846/skills/ponytail-review/SKILL.md)

- **來源**：`dietrichgebert/ponytail` (`skills/ponytail-review/`)
- **觸發情境**：使用者要求 "review for over-engineering"、"what can we delete"、"is this over-engineered"、"simplify review" 或呼叫 `/ponytail-review` 時。
- **功能描述**：專門針對 Git Diff 進行過度工程審查。每條 finding 採一行格式：位置、刪除標籤（`delete:`、`stdlib:`、`native:`、`yagni:`、`shrink:`）與替代方案，目標是讓 Diff 變得更短。

---

## 4. 相關設定與鎖定檔案

- **技能鎖定檔**：[skills-lock.json](../skills-lock.json)（記錄各技能之來源儲存庫、相對路徑與 SHA256 雜湊值）。
- **Cursor 常駐規則**：[configs/cursor/rules/ponytail.mdc](../configs/cursor/rules/ponytail.mdc)（在 Cursor 環境中以 always-on 模式套用 Ponytail 最小實作原則）。
- **自建技能目錄**：[custom-skills/](../custom-skills/)（與第三方技能隔離，支援模板展開）。
