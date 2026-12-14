# 風格套件（styles）安裝說明 — 給電腦上的 Claude Code／Holly

目的：讓流水線依試算表「風格」欄決定怎麼出片。**不影響現有影片**：「風格」欄留空 = 維持原本 story 行為，一個字都沒變。
目前可直接出片的風格：`hand_write`（手繪紙筆試算）。其他風格已登記名稱，要出片時會清楚告訴你「還不能自動出片、程式在哪裡」。

## 在電腦上怎麼做（Holly 只要說一句話）
在電腦開 Claude Code，資料夾選流水線專案資料夾（有 `pipeline.py`、`sheet.py`、`story.py` 的那個），貼這句：

> 請讀 `pipeline_package/README_安裝說明.md`（repo holly0513/gdp-dashboard 的 `claude/nice-planck-erldhr` 分支），照裡面的步驟把風格套件裝進這個流水線。先備份，再套用，再跑測試，最後把結果告訴我。

## 步驟（照順序，每步做完要確認）
1. **備份**：把 `sheet.py`、`pipeline.py`、`check.py` 複製到 `備份/<今天日期>_加入風格欄前/`（照專案慣例）。
2. **放入套件**：把 `pipeline_package/styles/` 整個資料夾複製到流水線專案資料夾（和 `story.py` 同層）。
   - 字型：用 `C:\Windows\Fonts\NotoSansTC-VF.ttf`（最高規範指定）；找不到會報錯並提示設定 `HOLLY_FONT`。
3. **套用兩個修改**（`patches/sheet.py.diff`、`patches/pipeline.py.diff`，各自只有幾十行）：
   - 這些 diff 是對雲端硬碟上 2026-12-13/14 的 `sheet.py`、`pipeline.py` 產生的。**本機檔案若和它不同，不要硬套，改成手動照 diff 的意思加進去**（只有 4 處：COLS 加兩個欄名、collect 讀風格與動作、風格 hand_write 不要求圖片、pipeline.build 加一個分派）。
4. **試算表**：在「影片排程」分頁右側新增兩欄表頭：`風格`、`動作`（欄名要一模一樣；順序不拘）。
   - `風格`：每支影片第 1 幕填一次：`hand_write`（或別名「手繪紙筆試算」）。留空 = story。
   - `動作`：hand_write 專用，一行一個動作，寫法見 `styles/hand_write_dsl.py` 開頭和 `examples/動作欄範例.txt`。
   - hand_write 的列：「圖片」「畫面描述」可以留空；「旁白」要填（動作要對齊旁白時間）；「配音」不要選「不配音」。
5. **更新規格文件**：把 `patches/試算表填寫規格_風格欄.md` 的內容貼到 `試算表填寫規格.md`（新增一節）。
6. **檢查**：`python check.py`。
   - 若它對 hand_write 的列抱怨「缺圖片／畫面描述」，只在 `check.py` 對 `風格=hand_write` 放寬這一條，其他檢查不動。
7. **試跑**：新增一支測試影片（編號例如 `HWTEST-L`，狀態「核准」，兩幕就好）→ `python pipeline.py --sheet --only HWTEST-L`（或照專案現有跑法）。
   - 成品在 `out/HWTEST-L.mp4`。用手機看：動作有沒有在旁白念到那幾個字時才出現、字幕有沒有跟著旁白換句、有沒有孤字。
8. **回報**：把 `out/HWTEST-L.mp4` 和遇到的任何錯誤告訴 Holly。**不要自己核准或上傳**。

## 還原
把 `備份/<日期>_加入風格欄前/` 的三個檔案複製回來，刪掉 `styles/`，試算表多出的兩欄不用刪（程式不讀就沒影響）。

## 這個套件已經驗證了什麼、還沒驗證什麼（如實）
已驗證（在模擬環境）：
- 動作欄 → 場景 → 影片，從試算表列到 1080x1920、30fps、h264+aac 的 mp4 整條走通（2 幕、約 10 秒，渲染約 17 秒）。
- `sheet.py` 修改後：風格欄留空的舊影片行為不變；hand_write 的列可以不填圖片。
- 字幕跟著旁白換句、平均斷行、防孤字；腳本沒變時第二次會略過。

**還沒驗證（要在你電腦上試跑才知道）**：
- 真正的 `story.py` 的 `scene_audio`（Gemini 配音／錄音濾噪）和 `render_end_card`：模擬環境用替身代替，介面照你的程式讀的，但沒實際跑過。
- 動作對齊旁白的準度：只用合成音檔測過；真人／Gemini 配音要看實際結果。目前是「按字數分配到講話時間」，沒有對齊停頓，可能差 0.2～0.5 秒；要完全同步，要在 `story.py` 匯出 `speech_times` 的結果（尚未做）。
- 真實的 Google 試算表讀寫、封面（cover.py，hand_write 沒有第 1 幕圖片，封面與 YouTube 縮圖要手動處理）、上傳。
- 安全區：hand_write 目前的版面（報頭 y96～320、字幕 y1560、logo y1752）**不符合** holly-video-spec 的安全區規範，待 Holly 決定後再調（見 CLAUDE.md）。**在 Holly 決定前，不要把 hand_write 直接發佈**。
