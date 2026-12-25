# MuScriptor 轉譜記錄

核對日期：2026-10-23。

## 版本與更新

- 官方穩定版 0.4.0，2026-10-20 發布；本次驗證來自 PyPI 的安裝。
- 依官方 release 記錄，0.3.0 增加節拍偵測、起拍修正、推論模式與介面改善；0.4.0 增加 tempo map、節拍修正、量化 MIDI 匯出及樂譜匯出。
- 樂譜匯出是額外功能，本專案使用 MIDI 時不需要因此加裝 MuseScore。
- Large 權重的上游 revision（`8809fdfbed2affa7ade94a7059e746e3880720e7`）仍與已下載版本一致，因此 0.4.0 是執行程式與功能升級，沒有證據可宣稱換上更準的新權重。

## 授權

程式碼為 MIT，模型權重為 CC BY-NC 4.0 並附模型頁使用條件；不能把程式碼授權當作權重可商用的依據。

## 模型比較要點

- 明確選擇 `large`：官方 CLI 預設是 `medium`，直接用預設不等於既有 Large。
- 鋼琴分離音軌可用官方樂器條件 `acoustic_piano`；比較時記錄是否啟用此限制。
- 原始轉譜比較應使用 `--detect-tempo false`，不啟用量化、補空隙或裁除前導小節，再統一使用本專案的 BPM 與第一拍對齊。
- 新版節拍偵測使用 Beat This；相關節拍模型未在本次執行或確認快取，首次使用可能需要額外下載。

## 已知限制

- 官方 0.4.0 載入器先在 GPU 建立模型，再把完整 safetensors 權重也載入同一 GPU；兩份模型暫時並存，顯存需求高，顯存緊缺時載入可能 OOM。此限制未修在套件中，官方 CLI 直接載入仍可能遇到。
- 尚未執行節拍偵測、人工試聽評分或官方 Web UI。轉譜成功不等於已驗證準確率。

## La la 勇気のうた：鋼琴限定實際轉譜

使用與 [Transkun 比較](lala-bytedance-transkun-comparison.md) 相同的 256.077 秒分離鋼琴 WAV，來源 SHA-256 為 `3c962dd413c6bdc95d2b79655f3583c5a3ff018d1b10fda3f7a1ccd55ca582e1`。

| 項目 | 本次設定或結果 |
|---|---|
| 模型 | Large，revision 同上 |
| 執行環境 | MuScriptor 0.4.0、PyTorch 2.9.1、GPU |
| 精度 | float32；CUDA 計算沿用官方 autocast 行為 |
| 樂器限制 | `--instruments acoustic_piano`，在生成階段限制 |
| 解碼 | 單片段 batch 1、beam 1、CFG 1、保留 prelude forcing，未啟用 sampling |
| 額外後處理 | 關閉節拍偵測、量化、補空隙；未套用本專案清理 |
| 成功執行耗時 | 346.223 秒，不含初次載入失敗 |
| 音符數 | 2,550 |
| 有音符的 MIDI channel | 0（零起算） |
| 有音符的 MIDI program | 0（零起算，Acoustic Grand Piano） |
| 鼓通道 | 無 |
| 力度 | 所有音符固定 100，不能當成估計出的演奏力度 |

輸出 MIDI SHA-256：`ab1163f58b24e59294d9d2d2181860b6672daf83d87aac52f48752bce664342a`。

初次 float32 載入因上述顯存限制 OOM；成功執行採用僅對該程序生效的載入函數替換：safetensors 先在 CPU 解碼，再由官方 `load_state_dict()` 複製至 GPU 模型。未變更權重、float32 精度、官方解碼邏輯或已安裝套件原始碼，也未終止其他服務。

完整執行腳本、命令列、來源與輸出雜湊、日誌，以及執行環境的安裝與配置紀錄，保存在專案私有資料倉 `piano-midi-cleanup-data`，不在本公開倉發布。結果 MIDI 已取回本機 repo 的 `testdata/transkun-lala-20261023/lala-muscriptor-piano-raw.mid`；原始資料依 repo 規則不提交。

## 官方資料

- [版本更新記錄](https://github.com/muscriptor/muscriptor/releases)
- [PyPI](https://pypi.org/project/muscriptor/)
- [官方使用說明](https://github.com/muscriptor/muscriptor)
- [Large 模型資訊](https://huggingface.co/MuScriptor/muscriptor-large)