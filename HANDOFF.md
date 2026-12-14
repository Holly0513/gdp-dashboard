# 短影音版型 交接（2026-12-14）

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

## 待辦（缺素材）
1. 放入昨天的臥室錢包圖 → `assets/bg/bedroom_wallet.png`，重跑腳本出正式 story_editorial 樣張
2. 放入 Holly Q 版大頭貼 → `assets/heads/holly.png`
3. 生成兒子大頭貼 `son_doubt.png`、`son_surprised.png`（疑惑抓頭／驚訝，白貼紙描邊+柔影）。**生圖前須先報價**；尚未確定生圖工具與單價，請用戶提供
4. 正式「錢袋鼠 Holly」logo 檔（目前是文字暫代）
5. 真人錄音後跑 `templates/clean_voice.sh`，依實際音質調參

## 注意
- 預覽文案與數字為示意，非真實資料
- comic_split 字幕用深藍字、無漸層（藍圖未指定，待用戶確認）
