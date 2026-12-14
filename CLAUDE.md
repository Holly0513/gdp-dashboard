# 專案規則（錢袋鼠 Holly 短影音版型）

## 通用
- 用繁體中文回覆。用戶多半用手機：給圖、給影片一律用 SendUserFile。
- 任何會花錢的動作（Canva 生圖、AI 素材）先報價並取得同意；新素材生成前先看資料夾內既有素材，風格要對齊。
- 品牌色：深海軍藍 #0B1F3A、琥珀金 #E8B84A、暖灰藍 #5C7699、暖米白 #F7F1E3。畫面不用粉紅等非品牌色。
- 預覽文案與數字為示意，非真實資料。

## 主力招牌版型：hand_write（手繪紙筆試算風）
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
| `reveal` | 筆刷遮罩揭露底圖（手左右刷動，不需分解圖）；底圖固定 24px 圓角 + 2px 深藍細邊框 | `image`、`box`、`rows`；可選 `radius`、`border_color`、`border_w` |
| `tap` | 點重點：輕敲兩下 + 效果 | `target` 或 `box`；`style`=ripple（金色波紋）/ circle（手繪紅圈）/ both |
| `show` | 文字淡入 | `target`（文字 id） |

### 三種 mode（每個動作用 `mode` 指定，避免手一直在飛）
1. `draw`：手握筆，筆尖貼著筆畫末端移動；畫完往右滑出。預設值。
2. `point`：敲黑板，筆尖移到目標旁輕敲兩下（Tap-Tap），同步金色波紋或手繪紅圈。`tap` 預設。
3. `auto_ink`：手不出現，線條／箭頭／螢光筆自己長出來；語速快、資訊滿的幕次用。

手只跟著 `draw`／`point` 動作走；兩動作間隔 <1 秒手直接移過去，≥1 秒先退場再入場。

### 聲畫同步（關鍵字觸發）
- 時間軸檔：`[{"w":"租房","s":0.8,"e":1.2}, ...]`（秒；詞或字皆可，詞內各字依長度線性內插）。
- 動作的 `trigger`：旁白念到該關鍵字**第一個字**的瞬間開始。可寫字串，或 `{"kw":"房東","nth":2,"offset":-0.1}`（第幾次出現、前後微調秒數）。
- 沒寫 `trigger` 也沒寫 `at`：該幕 0.2 秒開始。`at`=該幕內固定秒數。
- 找不到關鍵字：印警告，退回預設 0.2 秒（請改關鍵字，不要讓動作亂跳）。
- 場景 `t0`＝該幕在整支旁白中的起始秒數（`trigger` 以整支旁白時間查詢，自動換算成幕內時間）。
- 注意：目前專案內**沒有**既有逐字時間軸系統；上述 words.json 是約定格式。若實際輸出（SRT、每字秒數等）格式不同，再補轉接器。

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

### 指令
- `python3 templates/hand_write.py` → previews/hand_write_modes_overview.png（7 格範例）
- `python3 templates/hand_write.py --mp4` → previews/hand_write_sceneA.mp4（540x960 示意，24fps）
- 程式內：`render_frame(scene, t, words)`、`render_mp4(scene, words, path)`

### 舞台位置（定案）
- 範例幕 A：房子 box y=860、大數字 y=1185、頭期款 y=1355（已整體上移 30px，紅圈下緣與字幕留白約 120px）。

### 刷出底圖排版（定案）
- 範例幕 C：底圖 box y=465~1225（較初版上移 35px），與下方提示小字留白充足；底圖 24px 圓角 + 2px 深藍邊框（可用 `border_color` 改琥珀金）。

### 已知限制
- 手部素材來源僅 200px 放大 4 倍，邊緣略軟；手是通用女性手，非 Holly 本人。
- 台股慣例漲紅跌綠，`arrow_up`/`arrow_down` 預設皆深藍（down 範例改紅）；用顏色需與腳本一致，可用 `color` 覆蓋。
- 範例底圖 `assets/demo/reveal_demo.png` 為示意漸層，非正式素材。

## 其他版型（保留不動）
story_editorial / dark_pro / comic_split 規格見 HANDOFF.md 與 `templates/render_previews.py`。
