# ADR-0005：ADR 只保留目前有效的決策，被取代即刪除

> - Related: [ADR-0004](0004-append-local-addenda-to-third-party-skills.md)

## Plain Language Summary

架構決策紀錄原本只增不刪：決策被推翻時，舊紀錄標上「已取代」後繼續留著。後來外部作者的格式規範改為只保留目前有效的決策，舊紀錄直接刪除，歷史交給版本控制；兩套規則同時存在，同一份紀錄會因 AI 助理讀到哪一套而得到相反的處理。因此決定以外部規範為基準，本地規範只寫它沒有的補充，並拿掉狀態欄位。代價是被推翻的決策要回版本歷史才找得到，其他專案照舊規則寫下的紀錄也不會自動轉換。

## Decision

[Third-party Skill](../../GLOSSARY.md) `domain-modeling` 的 ADR 格式在上游改版後規定決策改變時刪除舊 ADR，與 [Custom Skill](../../GLOSSARY.md) `adr-writing` 原本的規則相反：後者以 Proposed、Accepted、Superseded 等 5 種狀態追蹤每份 ADR，定稿後正文不再修改，被取代時新舊兩份互相連結並保留舊的。因此改以 `domain-modeling` 的 ADR 格式為唯一基準：ADR 只保留目前有效的決策，不設狀態欄位；決策改變時寫新 ADR，在 Considered Options 交代舊做法，並刪除舊 ADR。`adr-writing` 改為只寫基準之外的本地延伸，例如編號標題、正文寫法與有條件的 Plain Language Summary。另以 [Skill Addendum](../../GLOSSARY.md)（見 [ADR-0004](0004-append-local-addenda-to-third-party-skills.md)）讓經由 `domain-modeling` 撰寫 ADR 的流程也套用這些延伸。

## Considered Options

- **只增不刪的 5 態生命週期**：曾採用。被推翻的決策留在原處，以狀態欄位與新舊 ADR 之間的互相連結串起演變。上游改版後與基準直接衝突，因而放棄。
- **以 Skill Addendum 覆蓋上游、保留 5 態**：不必改動既有規則，但兩份完整規範會長期分歧，上游每次調整 ADR 格式都要重新檢查覆蓋是否仍成立。
- **維持現狀**：零成本，但處理方式取決於 AI 助理載入哪一個技能，結果不一致。

## Consequences

- 被刪除的 ADR 只能從 Git 歷史找回；被推翻決策的來龍去脈，只剩新 ADR 的 Considered Options 會交代。
- 其他專案依 5 態寫下的 ADR 維持原狀，新規則只套用於新增與修訂。
- 上游 ADR 格式再變動時，`adr-writing` 會直接繼承；延伸規則若與新基準衝突，需要在同步上游時人工檢查。
- `adr-writing` 指向基準的連結只在編譯後的技能目錄中成立，在原始碼目錄裡無法解析。
