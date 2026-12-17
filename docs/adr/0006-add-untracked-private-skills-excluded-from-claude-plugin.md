# ADR-0006：內容不可公開的技能放在整個不進版控的目錄，只部署到本機、不打包上傳 claude.ai

> - Related: [ADR-0002](0002-separate-custom-and-third-party-skills.md)、[ADR-0003](0003-multi-target-global-skills-dispatch.md)、[ADR-0004](0004-append-local-addenda-to-third-party-skills.md)

## Plain Language Summary

本專案是公開的程式碼庫，但有些技能（擴充 AI 開發助理能力的說明檔）含有公司內部流程、內部主機名稱或客戶資訊，不能公開；現有兩種技能存放位置，一個會被提交到公開的程式碼庫，另一個屬於外部技能管理工具，放進去的檔案可能在還原或更新時被清掉。因此決定新增第三個技能目錄，整個目錄不進版本控制，裡面的技能和專案自寫的技能一樣編譯並部署到本機各 AI 工具，但不打包進要上傳 claude.ai 的套件。和其他來源的技能同名時編譯直接報錯，不互相覆蓋。代價是這些技能只存在於本機，換機器不會跟著程式碼庫走，在 claude.ai 上也用不到；忽略規則一旦被誤改，私密內容就可能被提交，因此另以測試守住這條規則。

## Decision

[ADR-0002](0002-separate-custom-and-third-party-skills.md) 定下兩種技能來源：[Custom Skill](../../GLOSSARY.md) 納入版控，[Third-party Skill](../../GLOSSARY.md) 不納入版控但依 [Skill Lock](../../GLOSSARY.md) 還原。含私密內容的技能放進前者會被提交到公開 repo；放進後者雖然會被編譯，卻會被當成第三方依賴，可能在依 Skill Lock 還原或更新時被清掉，語意也錯置。

因此新增第三種技能來源 [Private Skill](../../GLOSSARY.md)：repo 根目錄下一個固定的目錄，整個被 git 忽略，目錄內不保留任何進版控的檔案；位置與放法見 [AGENTS.md](../../AGENTS.md) 與 [技能撰寫指南](../skill-authoring-guide.md)。Private Skill 的編譯比照 Custom Skill（展開共用規範、套用保留名稱檢查），部署沿用 [ADR-0003](0003-multi-target-global-skills-dispatch.md) 的全域技能目錄與部署清單（部署時記下已部署檔案的紀錄，來源刪除後據此清掉舊副本），不另設部署目標。

Private Skill 不打包進 [Claude Plugin](../../GLOSSARY.md)：上傳 claude.ai 會讓內容離開本機，與它不公開的目的相反。Claude Plugin 只收 Custom Skill 與 Third-party Skill。

三種來源任兩者同名時編譯中止並報錯，延續 ADR-0002 的衝突檢查，不設優先順序。[Skill Addendum](../../GLOSSARY.md) 仍只能對應 Third-party Skill（見 [ADR-0004](0004-append-local-addenda-to-third-party-skills.md)）；Private Skill 和 Custom Skill 一樣直接修改原檔。

## Considered Options

- **Repo 外的路徑（以環境變數或設定檔指定）**：私密內容完全不在 repo 內，但每台機器多一份設定，編譯的輸入不再固定在 repo 內，輸出目錄保護與預覽部署也要另外處理。需要跨機器保存時，使用者可以把另一個私有 repo clone 到 Private Skill 目錄，達到相同效果。
- **在 Custom Skill 目錄內以命名規則排除**：不必新增目錄，但可公開與不可公開的技能混在同一處，命名打錯或忽略規則漏寫一條，私密內容就直接進公開 repo。
- **目錄內保留一份進版控的說明檔**：clone 後就看得到目錄用途，但忽略規則要寫成「忽略整個目錄、例外保留一檔」，比一行忽略整個目錄容易寫錯，也較難用測試確認。用途改由 AGENTS.md 與技能撰寫指南說明。
- **打包進同一個 Claude Plugin**：claude.ai 上也能用，但等於把私密內容上傳到外部服務，而且同一個壓縮檔被轉交時，私密內容會一起外流。
- **另打包第二個 Claude Plugin**：公開與私密內容分開上傳，但內容仍然離開本機，還要多維護一份套件名稱與上傳流程。
- **Private Skill 覆蓋同名技能**：可以用私有版本取代公開技能，但輸出取決於來源優先順序，結果不可預期。調整 Third-party Skill 已有 Skill Addendum，調整 Custom Skill 直接改原檔。
- **命名為 Local Skill**：「local」在本專案已有其他意思，ADR-0004 的 local addenda 指的是本專案對第三方技能的補充；而且這類技能的特徵是內容不可公開，不是存放在本機，Custom Skill 部署後同樣在本機。

## Consequences

- Private Skill 只存在於放置它的機器；本專案不提供跨機器同步或備份，換機器時需要使用者自行搬移。
- 新 clone 或沒有 Private Skill 的機器，目錄不存在時編譯照常成功。
- 刪除某個 Private Skill 後再部署，已部署的副本依部署清單移除並備份，與其他來源相同。
- git 忽略規則是唯一的防線：沒有 pre-commit hook 或編譯期的 git 狀態檢查，強制加入（例如 `git add -f`）仍會把檔案提交進 repo。

## Compliance

[tests/test_build.py](../../tests/test_build.py) 以下列測試守住本決策，執行 `make test` 驗證：

- `test_compile_skills_deploys_private_skill_to_global_skill_dirs`：Private Skill 編譯進輸出並展開共用規範，只派發到全域技能目錄。
- `test_compile_claude_plugin_excludes_private_skill`：Claude Plugin 的目錄與 zip 不含 Private Skill，Custom Skill 與 Third-party Skill 照常存在。
- `test_compile_skills_rejects_private_skill_sharing_name_with_other_source`：Private Skill 與 Custom Skill 或 Third-party Skill 同名時編譯中止。
- `test_compile_skills_rejects_addendum_for_private_skill`：Skill Addendum 對應到 Private Skill 時編譯中止。
- `test_build_rejects_output_directory_inside_private_skills`：輸出目錄位於 Private Skill 目錄內時拒絕編譯。
- `TestRepositoryGitignore.test_gitignore_ignores_private_skills`：對真實 repo 執行 `git check-ignore`，確認 Private Skill 目錄下的檔案被忽略；找不到 git 或不在 git checkout 內時跳過。
