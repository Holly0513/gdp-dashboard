# 專案規則（錢袋鼠 Holly 短影音版型）

## 通用
- 用繁體中文回覆。用戶多半用手機：給圖、給影片一律用 SendUserFile。
- 任何會花錢的動作（Canva 生圖、AI 素材）先報價並取得同意；新素材生成前先看資料夾內既有素材，風格要對齊。
- 品牌色：深海軍藍 #0B1F3A、琥珀金 #E8B84A、暖灰藍 #5C7699、暖米白 #F7F1E3。畫面不用粉紅等非品牌色。
- 預覽文案與數字為示意，非真實資料。

## 主力招牌版型：hand_write（手繪紙筆試算風）【正式定案・封存】
純手繪乾淨紙面：紅筆劃掉迷思＋手寫問號、金色螢光筆刷重點、一筆畫出琥珀金屋頂房子、筆尖輕點數字冒波紋、紅筆圈出重點、手輕點後圓角圖片浮現。
檔案：`templates/hand_write.py`｜範例：`templates/hand_write_scene_example.json`、`templates/hand_write_words_example.json`
手部素材：`assets/hand_pen.png`（正上方俯視、筆尖在左上，HAND_TIP=(6,8)）。**角度已被用戶確認，不要換成側面。**

### 版面規格
- 底：復古暖米灰再生紙（纖維紋理 + 淡點陣），不刺眼。
- 報頭：極細英文副標、超大粗體思源黑體主標（#0B1F3A）、免責小字（試算示意｜非投資建議）、階段標籤列（當前步驟深藍底白字）。
- 舞台：手繪線條、紅色半透明劃掉、琥珀金螢光筆、極簡線條圖示、超大數字。
- 底部：思源黑體字幕（深藍字）＋左下角「錢袋鼠 Holly」品牌標。
- 螢光筆落在文字**中下半部**（約 74% 高度），**不加**重複細黑底線。
- 房子屋頂等填色用琥珀金（低飽和），**不用粉紅**。

### 動作 type
| type | 說明 | 必要欄位 |
|---|---|---|
| `strike` | 紅色半透明筆刷劃掉 | `target`（文字 id） |
| `highlight` | 琥珀金螢光筆（文字中下半部） | `target` |
| `underline` | 金色底線 | `target` |
| `icon` | 手繪圖示一筆一畫長出 | `icon`、`box`=[x,y,w,h]；圖示庫：house / moneybag / scale / arrow_down / arrow_up / check / question |
| `photo` | **圖片出現**：手拿鋼筆移到圖片位置**輕點一下（Tap）**後退場，同時圓角圖片（24px 圓角 + 2px 深藍細邊框 + 柔和投影）以 ease_out 由 0.95 倍柔和放大並淡入浮現（不旋轉、不位移）。`trigger` 對齊「輕點瞬間」，手會提前 0.45 秒入場。`mode`=auto_ink 時手不出現，圖片直接浮現。舊名 `photo_drop` 視為同義 | `image`、`box`=[x,y,w,h]；可選 `radius`、`border_color`、`border_w`、`fade`（浮現秒數，預設 0.6） |
| `tap` | 點重點：輕敲兩下 + 效果 | `target` 或 `box`；`style`=ripple（金色波紋）/ circle（手繪紅圈）/ both |
| `show` | 文字淡入 | `target`（文字 id） |

### 三種 mode（每個動作用 `mode` 指定，避免手一直在飛）
1. `draw`：手握筆，筆尖貼著筆畫末端移動；畫完往右滑出。預設值。
2. `point`：敲黑板，筆尖移到目標旁輕敲兩下（Tap-Tap），同步金色波紋或手繪紅圈。`tap` 預設。
3. `auto_ink`：手不出現，線條／箭頭／螢光筆自己長出來；語速快、資訊滿的幕次用。

**手（拿黑鋼筆）的用途**：紅筆劃掉迷思、金色螢光筆／底線、一筆一畫畫圖示、筆尖輕點（tap／photo）。**禁止**用手左右來回擦／刷出圖片（機械、邏輯不合理）；`reveal`（筆刷揭露）與 `sticky`（便利貼覆蓋）已從程式移除，舊腳本用到會報錯。手只跟著 `draw`／`point` 動作走；兩動作間隔 <1 秒手直接移過去，≥1 秒先退場再入場。

### 聲畫同步（關鍵字觸發）
- 時間軸檔：`[{"w":"租房","s":0.8,"e":1.2}, ...]`（秒；詞或字皆可，詞內各字依長度線性內插）。
- 動作的 `trigger`：旁白念到該關鍵字**第一個字**的瞬間開始。可寫字串，或 `{"kw":"房東","nth":2,"offset":-0.1}`（第幾次出現、前後微調秒數）。
- 沒寫 `trigger` 也沒寫 `at`：該幕 0.2 秒開始。`at`=該幕內固定秒數。
- 找不到關鍵字：印警告，退回預設 0.2 秒（請改關鍵字，不要讓動作亂跳）。
- 場景 `t0`＝該幕在整支旁白中的起始秒數（`trigger` 以整支旁白時間查詢，自動換算成幕內時間）。
- **已確認接法（2026-12-14）**：對齊流水線既有的 `video.subtitle_mode: narration`（story.py，`sub:narration-v4`）。見下方「旁白時間軸對接」。

### 分鏡標註範例（對應 `hand_write_scene_example.json` 幕 A）
```
【分鏡 A｜租房迷思】header.active=2
旁白：很多人說 [租房是在幫房東繳房貸]，這句話 [很蠢]嗎？[其實]是 [房東在幫你繳]。
      一間 [兩千萬]的房子，[頭期款][要四百萬]。

@strike     myth     draw      trigger="幫房東繳房貸"    # 手拿紅筆劃掉迷思
@icon       question auto_ink  trigger="很蠢"            # 紅色手寫問號，手不出現
@show       truth              trigger="其實"            # 結論淡入
@highlight  truth    draw      trigger="房東在幫你繳"    # 手刷金色螢光筆
@icon       house    draw      trigger="兩千萬"          # 手畫房子（屋頂金色）
@show       num                trigger={"kw":"的房子","offset":1.3}   # 畫完房子再出大數字
@tap        down     point     style=both  trigger="要四百萬"  # 敲兩下 + 金波紋 + 手繪紅圈
```
JSON 寫法（單一動作）：
`{"id":"hl","type":"highlight","target":"truth","mode":"draw","trigger":"房東在幫你繳","dur":1.3}`

### 圖片出現 分鏡寫法（範例幕 C）
```
旁白：我們來[看畫面]
@photo  image=assets/xxx.png box=[80,465,920,690] point trigger="看畫面"   # 手輕點一下 → 圖片 0.95 倍浮現
```
JSON：`{"id":"pic","type":"photo","image":"assets/xxx.png","box":[80,465,920,690],"mode":"point","trigger":"看畫面"}`

### 指令
- `python3 templates/hand_write.py` → previews/hand_write_modes_overview.png（範例總覽）
- `python3 templates/hand_write.py --mp4` → previews/hand_write_sceneA.mp4、hand_write_photo_test.mp4（540x960 示意，24fps）
- 程式內：`render_frame(scene, t, words)`、`render_mp4(scene, words, path)`

### 舞台位置（定案）
- 範例幕 A：房子 box y=860、大數字 y=1185、頭期款 y=1355（**已整體上移 30px，定案，不要再移**：房子尖端與上方螢光筆僅約 20px，再上移會重疊；紅圈下緣與字幕留白約 120px）。

### 刷出底圖排版（定案）
- 範例幕 C：`photo`，box y=465~1155，24px 圓角 + 2px 深藍邊框（可用 `border_color` 改琥珀金）。

### 已知限制
- 手部素材來源僅 200px 放大 4 倍，邊緣略軟；手是通用女性手，非 Holly 本人。
- 台股慣例漲紅跌綠，`arrow_up`/`arrow_down` 預設皆深藍（down 範例改紅）；用顏色需與腳本一致，可用 `color` 覆蓋。
- 範例底圖 `assets/demo/reveal_demo.png` 為示意漸層，非正式素材。

## 旁白時間軸對接（已與 Holly 確認：直接對齊 subtitle_mode: narration）
- 既有系統（story.py）把旁白在「，。！？；：」切成小句，用 ffmpeg silencedetect 找講話時段，再把每次換句分配到講話時間並對齊配音停頓（`speech_times`）。**既有系統只有「小句」層級的時間，沒有每字時間。**
- hand_write 的 `trigger` 關鍵字就是在這些小句裡找；小句內依字數比例內插到每個字（精度與逐字顯現字幕同級）。關鍵字可跨小句，但標點不算（旁白裡的「，。」在比對時已去掉，`？！`保留）。
- 轉接器：`templates/narration_timeline.py`
  - `phrases_to_words(小句, 每句開始秒, dur, offset)`：**推薦**，用流水線實際算出的換頁時間。
  - `timeline_from_audio(旁白, 配音.wav)`：沒有匯出時的估算（只做按字數分配，沒有對齊停頓，誤差約 ±0.2～0.5 秒）。
  - 命令列：`python3 templates/narration_timeline.py 旁白.txt 配音.wav --offset 該幕起始秒 > words.json`
- 要和字幕**完全同步**：需在流水線 story.py 的 `speech_times(...)` 後把 `times` 與小句匯出成 JSON（約 10 行，**尚未動流水線**，要改請 Holly 同意）。
- 每幕的 `t0` = 該幕在整支旁白的起始秒數；單幕 narration 時間軸可直接用 `--offset` 接起來。

## 風格統一（試算表指定 style 套用）
- 登記表：`templates/styles.json`（name＋aliases＋實作位置＋現況）。已登記：kuaishai（貼紙圖文）、hand_write、comic_split、story（電影感寫實，別名 story_editorial）；dark_pro 保留。
- 臥室錢包底圖等 AI 底圖：**不用另外提供**，正式出片走流水線預設 AI 生圖流程（先寫「送出描述.txt」→「待確認描述」→ 生圖 →「待審圖」→ 合成）；Holly 規定生圖前先報價，流水線的確認步驟就是這個關口。`assets/bg/bedroom_wallet.png` 只用於本 repo 的靜態預覽。
- 全部風格共同遵守 holly-video-spec 第 13 節「視覺與配音標準（最高規範）」：思源黑體（Noto Sans TC，不可微軟正黑）、不可孤字斷行（1～2 字或單一標點不可獨立一行）、免責小字與字幕框至少留白 12px、全片繁體、品牌色（#0B1F3A／#E8B84A／#F7F1E3／#5C7699）、無粗黑框。
- 現況限制（如實）：
  - 「在試算表填 style 就自動套用」**目前流水線還沒有**：貼紙圖文各支用專用程式；`sheet.py` 沒有 style 欄的分派。要做需改流水線（`sheet.py`＋出片入口），尚未動。
  - 本 repo 的 comic_split／story_editorial／dark_pro 只是 1080x1920 **靜態預覽渲染器**，不是影片渲染。

### ⚠ 安全區與最高規範的衝突（待 Holly 決定，尚未改）
holly-video-spec 第 1～3 節：安全區 x 60～960、y 300～1560；字幕 y 1114～1380；logo 左下 x54、y 1414～1490；上方 y 0～300 與下方 y 1560～1920 是危險區。
hand_write 定案版（以及本 repo 其他預覽）目前**不符合**：
| 項目 | 規範 | hand_write 現況 |
|---|---|---|
| 報頭（英文副標、主標、免責） | 不可在 y<300 | y 96～320，進入上方危險區 |
| 字幕 | y 1114～1380 | y 1560 起（兩行到約 1700） |
| logo | x54、y 1414～1490 | y 1752～1836（下方危險區） |
| 舞台內容 | y 300～1560 | 大致在內，但字幕/logo 往上移後要重排 |
要符合規範，報頭要整體下移、字幕與 logo 要上移，舞台也要重排，會改變已定案的版面。**未經 Holly 同意不改。**

## 其他版型（保留不動）
story_editorial / dark_pro / comic_split 規格見 HANDOFF.md 與 `templates/render_previews.py`。

## 流水線套件（pipeline_package/，2026-12-14）
- 已與 Holly 確認：把風格規則併進「影片製作流水線」，讓試算表指定風格就知道怎麼出片。**不直接改正在跑的流水線**，改成套件＋安裝說明，由電腦上的 Claude Code 備份後套用、試跑。
- 內容：`styles/`（hand_write 出片、動作欄解析、風格登記與分派、旁白時間軸轉接）、`patches/`（sheet.py、pipeline.py 的 diff＋規格文件新增一節）、`README_安裝說明.md`。
- 試算表新增欄：`風格`、`動作`。風格留空＝story，舊影片行為不變。
- 已在模擬環境端對端驗證（story.py 以替身代替）；真實 story.py／Gemini 配音／Google 試算表／封面／上傳尚未驗證，見安裝說明。
- 在安全區問題決定前，hand_write 不要直接發佈。
