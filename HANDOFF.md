# 短影音版型 交接（2026-12-14，第二次更新）

分支：`claude/nice-planck-erldhr`（repo: holly0513/gdp-dashboard）

## 已完成
- `templates/render_previews.py`：渲染 story_editorial / dark_pro / comic_split（1080x1920），輸出 `previews/*.png`
  - 執行：`python3 templates/render_previews.py`
- 思源黑體（Noto Sans TC）：`assets/fonts/`
- `templates/clean_voice.sh`：真人錄音降噪（高通 90Hz、afftdn、-16 LUFS），ffmpeg 已安裝，尚未用真實錄音測過
- 資料夾：`assets/voice/raw/`（原始錄音，如 story_001.m4a）、`assets/voice/clean/`（輸出 wav）、`assets/heads/`、`assets/bg/`

## 規格重點
- 色：深海軍藍 #0B1F3A、琥珀金 #E8B84A、舊制灰藍 #5C7699、暖米白 #F7F1E3
- story_editorial：底部 40% 平滑 #0B1F3A 漸層 + 思源黑體無粗描邊字幕 + 字幕上方細金線小標
- dark_pro：無框、140px 金色大數字(y=420)、30px 後 400x2 金線、40px 乳白說明、36px 圓角雙進度條
- comic_split：上格兒子(頭像左/白氣泡)、下格 Holly(頭像右/深藍氣泡)；講話者 1.04 倍 100%，另一格 0.96 倍 65%

## 本次已完成
- Holly 大頭貼：`assets/heads/holly.png`（取自 Drive「影片自動上架/assets/heads/smile.png」；另有 7 種表情在同資料夾，需要再取）
- 大兒子貼紙：`assets/heads/son_doubt.png`（疑惑 v2）、`son_surprised.png`（驚訝 v2 偏男生版）。Canva generate-image 生成（共 4 次）、去背、加白邊柔影。來源只有 200px，已放大 4 倍；沒有參考照（Canva 上傳網址被環境擋），臉不一定像本人
- 大兒子「懂了」貼紙：`assets/heads/son_understood.png`（Canva 生成 1 次，去背放大 4 倍；用戶已確認，已接進 render_previews.py，輸出 previews/comic_split_holly_speaking_understood.png）
- 圓形品牌標：`assets/brand/logo_circle.png`（深藍圓、白線錢袋鼠，取自用戶手機截圖）；`logo()` 三套共用，深色底加金邊。完整藍線白底 PNG：`assets/brand/logo_full.png`；Drive 另有 SVG（透明深藍線/白線）
- comic_split 三處微調完成：手動斷行、對話區 ZOOM=1.1（版面內縮）、氣泡內距 PAD_X=40；兒子標籤只寫「大兒子」（用戶不要年齡）
- 用戶確認可定案 comic_split（待其看過最新樣張）

## 2026-12-14 用戶確認（第三輪）
- 臥室錢包底圖：不用提供，正式出片走流水線預設 AI 生圖流程
- 時間軸：對齊流水線 subtitle_mode: narration（只有小句層級時間）；轉接器 templates/narration_timeline.py
- 「規格模式統一」＝所有風格（kuaishai／hand_write／comic_split／story）遵守 holly-video-spec 第 13 節最高規範；登記表 templates/styles.json
- 待 Holly 決定：hand_write（及其他預覽）版面不符安全區規範（見 CLAUDE.md「安全區與最高規範的衝突」）

## 待辦（舊，部分已解決）
1. 臥室錢包底圖 → `assets/bg/bedroom_wallet.png`（用戶尚未提供），然後重跑 `python3 templates/render_previews.py` 出正式 story_editorial
2. 「規格模式日後要統一」：用戶原話，意思未確認；建議問清楚，可能是把邊距/內距/Logo 位置/字級抽成三套共用設定
3. （已完成）「懂了」Q 版貼紙已確認並接進腳本
4. 真人錄音後跑 `templates/clean_voice.sh`
5. 若要更高解析兒子貼紙，需在電腦前用參考照重生

## 注意
- 用戶多半用手機，看不到電腦檔；給圖一律用 SendUserFile，必要時附 Canva 連結
- 生圖前先報價並取得同意（Holly 規定）
- 預覽文案與數字為示意，非真實資料
- comic_split 字幕用深藍字、無漸層

## hand_write（手繪紙筆試算風，主力招牌版型）
- 完整規格、動作 type、三種 mode、關鍵字觸發、分鏡標註範例：見 `CLAUDE.md`
- 程式 `templates/hand_write.py`；範例 `templates/hand_write_scene_example.json` / `hand_write_words_example.json`
- 定案封存：純手繪版（便利貼／筆刷揭露已移除）；圖片出現＝手輕點一下 + 圓角圖片 0.95 倍 ease_out 浮現（`photo`）；舞台已上移 30px
- 手部素材 `assets/hand_pen.png`：俯視角度（Canva 生成共 2 次，第 1 次側面被退回）
- 待辦：專案內無既有逐字時間軸，格式為約定的 words.json，需對接實際輸出；尚無分鏡文字→JSON 的解析器（可選）
