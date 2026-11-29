# 8. 執行器、報告與檢查工具

## 統一執行器

程式：`src/postprocess.py`。依固定順序執行後處理，每一步可開關。`audio_to_midi.py` 同樣接受 `--time-signature`（`4/4`、`3/4`、`6/8`）；它會把拍號寫進轉譜 MIDI，再連同 `--audio` 交給 `postprocess.py`。

| 順序 | 步驟 | 預設 | 開關 |
|:---:|---|:---:|---|
| 1 | BPM 修正、第一拍對齊、調號 | 給 `--bpm` 或 `--audio` 時執行 | `--no-first-beat`、`--first-beat 秒數`、`--no-key-signature`、`--time-signature 拍號` |
| 2 | 規則清理 | 開 | `--no-clean`、`--semitone-pairs` |
| 3 | 可彈性清理（兩手時；三手改在分手後） | 關 | `--playable` |
| 4 | 分手 | 開 | `--no-split`、`--hands 2/3/4` |
| 5 | 截斷重疊 | 開 | `--no-trim`、`--fast-figure-hands`、`--no-pedal-protection` |
| 6 | 捲簾截圖 | 關 | `--snapshot landscape/portrait` |

### 重建語義

- 不給 `--bpm`／`--audio` 時不建立也不沿用 `song_bpmfix.mid`：直接處理所選的 MIDI，輸出「原檔名_cleaned.mid」（例如 `song.mid` 產生 `song_cleaned.mid`）。重跑時要保留手動第一拍，選已對齊的檔案再使用這個方式。
- 給 `--bpm`／`--audio` 時才建立 `song_bpmfix.mid`，之後每次重跑都從它重新產生 `song_bpmfix_cleaned.mid`；關閉清理時直接複製。改設定重跑不會疊加前次結果，也不會多出 MIDI。若從原始 `song.mid` 重算並執行自動第一拍，可能覆蓋手動對齊。
- 輸入可以是同一首的 `song.mid`、`song_bpmfix.mid` 或 `song_bpmfix_cleaned.mid`；不處理 BPM 時輸出以所選檔案命名。

### 不成立的組合

執行前檢查，不成立時不執行：

- `--bpm` 必須是正數、有限，且能表示為 MIDI tempo；無效值在執行前報錯。
- 可彈性清理：兩隻手時在分手前；三隻手時在分手後，只處理第一個人的 left 和 right，second_right 不動；四隻手不支援。兩手時，清理的每手音數與跨度限制也會套用到分手，未解決的組保留原樣。
- 截斷必須在分手之後。

### 參數覆蓋

`--set 名稱=值`（可重複）覆蓋門檻，`--list-parameters` 列出全部可調參數與預設值。有改的值記在報告的步驟清單。各參數的意義與依據見各章參數表。

## GUI 面板

程式：`src/postprocess_panel.py`（tkinter）。選 MIDI、BPM 來源、各步驟開關與按主題分頁的參數；面板把選擇轉成 `postprocess.py` 的命令列執行，並先印出該命令。

- 開關與參數可存成預設組合（例如「一人彈」「三手」）。上次的選擇與預設組合存在 `~/.piano-midi-cleanup-panel.json`。
- 選擇四隻手時，自動取消並停用可彈性清理；切回兩或三隻手時恢復可選，不自動勾選。載入上次設定或預設組合時同樣檢查。其他不成立的步驟組合在啟動背景處理前提示錯誤。BPM 為空白、非數字、非有限或超出 MIDI tempo 範圍時同樣顯示錯誤，不會結束面板。
- 「詳細報告」以項目／值兩欄顯示 `song_stats.txt`，介面語言為英文、繁體中文、簡體中文（`src/gui_i18n.py`）。
- 首次開啟內容區為 1280 × 720；之後記住一般視窗大小、位置與最大化狀態。處理頁左右面板填滿可用高度，「開始處理」只在處理步驟框的右下角。
- 「依踏板狀態限制截斷」在面板預設關閉，選擇隨預設組合保存；命令列預設不同，見第 7 章。

### 鋼琴捲簾

程式：`src/pianoroll_canvas.py`（`PianoRollView`），主面板的一個分頁，不另開視窗。

| 項目 | 內容 |
|---|---|
| 載入 | 顯示目前選取的檔案；從原始 MIDI 手動儲存第一拍，或手動 BPM／音訊處理成功後，預覽改為 `song_bpmfix.mid`（從 cleaned 儲存則維持 cleaned），沿用來源時維持目前預覽。不會自動改用 `song_bpmfix_cleaned.mid`；切換到此頁或檔案變更時重載，同一檔重載保留捲動與縮放，新曲依可見音域置中 |
| 音符 | 依聲道上色：右手藍、第二右手橙、第二左手紫、左手綠（與 `pianoroll_snapshot.py` 共用顏色）；深淺表示力度，可在「顯示」選單關閉 |
| 軸 | 上方小節號，首次調號與轉調處標示 `Key=C Major`／`Key=A minor`；左側音名，網格為小節、拍、十六分音符 |
| 和弦 | 小節尺下方的和弦軌，可在「顯示」選單收起；背景分析，不改寫 MIDI；滑鼠提示其他讀法、低音與組成音 |
| 踏板 | 底部畫 CC64 踩下的區間；各手踏板相同時合併為一列 |
| 播放 | 單一播放／暫停按鈕；預設由 Coopiano 合成至系統預設音訊輸出，仍可選本機 MIDI 埠；工具列圖例以方形色塊列出曲中有的手與顏色，點擊即靜音該手（色塊變空心、音符變淡），順序為左手、右手、第二左手、第二右手；處理開始前停止播放，輸出選擇保存於面板設定 |
| 第一拍 | 速度與第一拍位置的網格即時預覽；顯示 cleaned 時儲存會同時寫入 `song_bpmfix.mid` 與顯示中的 cleaned、重寫調號並平移修改痕跡；顯示原始 MIDI 時建立或覆寫 `song_bpmfix.mid`，不改原檔，儲存後預覽切到 bpmfix；顯示 bpmfix 或 cleaned 時儲存後仍顯示原檔案；缺少 `song_bpmfix.mid` 時以顯示中的檔案建立（第 2 章） |
| 操作 | BPM 與第一拍位置輸入框取得焦點時，下方浮出兩行按鍵提示（方向鍵微調的步進）；點擊定位；焦點在卷簾時空白鍵播放／暫停；切換分頁不自動聚焦輸入框；Ctrl／Alt + 滾輪縮放，Shift + 滾輪水平捲動 |
| 提示 | 所有音符懸停時，底部狀態欄顯示音名與力度；比較差異另用滑鼠提示框說明，處理紀錄只記錄處理環節 |

### 音符編輯

捲簾提供最基本的編輯。編輯先只改畫面（試聽也播放改過的內容），按「保存」才寫入顯示中的 MIDI：

- 在捲簾上拖曳畫框選取音符（按住 Shift 加選）；單純點擊仍是定位並清除選取，Esc 也清除選取。選取的音符加深色外框，框選後游標旁浮出「D 刪除／C 換手」提示。
- `D`（或 Delete、Backspace）刪除選取的音符；保存時後面的事件時間不變。
- `C` 把選取的音符改到下一隻手：在曲中有的手之間依左手、右手、第二左手、第二右手的順序循環（至少包含左右手），連按繼續循環，顏色立即更新，選取保留。
- 「保存」旁的「撤銷」按鈕或 Cmd／Ctrl+Z 撤銷上一步未保存的編輯，最多 20 步；沒有可撤銷的編輯時按鈕變灰。保存後清空。
- 有未保存的編輯時，工具列說明改為「有未保存的音符修改」。按「保存」時，若 BPM 與第一拍位置沒有改動，只寫入音符修改；有改動則先寫入音符修改，再照原本流程保存第一拍。
- 切換檔案、檔案被外部改寫或關閉視窗前，若有未保存的編輯，會詢問是否保存（可取消，取消則維持原狀）；切換介面語言時只問保存或放棄。
- 版本比較依檔案計算，保存後才反映編輯。
- 任何顯示中的版本都能編輯，保存寫入顯示中的 MIDI。編輯後 `.changes.json` 與 `.answer.json` 的指紋不再相符，版本比較改用通用比較，不再顯示處理環節。

### 版本與比較

捲簾右側的「版本」側欄（「顯示」選單可收起）列出同曲現有的版本：原始 `song.mid`、`song_bpmfix.mid`、`song_bpmfix_cleaned.mid`，以及任一份有效 `.answer.json` 指向的答案 MIDI；顯示中的檔案不屬於這幾個時另列為「其他檔案」。每列標題是檔名後綴（`bpmfix`、`bpmfix_cleaned`），沒有後綴的原始檔與答案用檔名本身，下面一行是完整檔名；不另取「處理結果」之類的別稱。點擊即切換卷簾顯示該版本（面板視為預覽，切換分頁不會改回）。處理結果下方依 `.changes.json` 列出規則清理、雙手簡化、重疊清理各刪除或截短的數量。

每個非顯示中的版本有「比較」標記，選一個作為對照方，再按一次取消。比較區先寫明「當前檔案 對照 bpmfix」，下面「在捲簾上標出：」列出四行完整的句子：只在對照方有、只在當前檔案有、對照方音尾較長、當前檔案音尾較長。每行有勾選框（勾選才在捲簾上畫出，預設全部不勾，勾選狀態換曲後保留）、捲簾畫法的色塊與數量，有差異時右側的「下一個」把播放頭移到播放頭之後的下一處並捲到該音；數量為 0 的行變灰、不能勾選。這些句子不假設哪一方正確，也不推斷差異原因（不稱「漏音」「多音」）；滑鼠提示只說「只在 A，B 沒有」或「A 的音尾長幾毫秒」。版本列表標題下有一行操作提示。工具列圖例也列出目前顯示中且有差異的種類。疊圖不影響播放。

- 比較規則沿用對答案：同音高、起音差 50 毫秒以內一對一配對。沒配上的音記為該方獨有；配上的音尾端相差超過 30 毫秒時，記為尾端較晚的一方音尾較長。
- 時間軸：bpmfix 與 cleaned 共用時間軸；原始檔與它只差第一拍平移（BPM 修正保留秒數），以兩者最早的音對齊；答案用 `.answer.json` 的對齊直線，且只在答案的時間窗內比較。
- 顯示處理結果、比較速度修正版時，`.changes.json` 有效就直接使用，滑鼠提示另外列出處理紀錄記載的環節；紀錄過期時改用上述通用比較，不顯示環節。
- 預設比較：顯示處理結果時比速度修正版（沒有則比答案），顯示速度修正版或其他檔案時比答案，顯示原始檔時不比較。使用者選過的比較對象在換曲後仍優先使用。
- 疊圖畫法：只用一種形狀與兩種顏色，顏色代表哪一方有聲音：對照方才有的音或較長的音尾畫成淡紅色實心方塊；當前檔案自己才有的部分畫成黃色底，墊在音符下並向外多出 2 像素。側欄與工具列圖例的色塊同此。

`postprocess.py` 將規則清理、雙手簡化及重疊截斷的逐環節差異寫入最終 MIDI 旁的同名 `.changes.json`，每次完整處理覆寫。紀錄綁定最終 MIDI 的 SHA-256；外部修改或缺少紀錄時不推測舊版刪音位置。卷簾同步儲存第一拍時會平移痕跡並更新指紋，其他工具修改造成的不符仍拒絕載入。

`compare_answer.py` 寫在 MIDI 旁的同名 `.answer.json` 同樣綁定 MIDI 的 SHA-256，MIDI 改過（包括調第一拍）就不載入，需重新比對；側欄只用它找出答案檔與對齊直線，差異由卷簾重新計算。

### 對答案（`compare_answer.py`）

`python src/compare_answer.py answer.mid model_a.mid [model_b.mid ...]`

- 判定：同音高、起音差 50 毫秒以內算對，一對一配對（匈牙利演算法）。答案時間範圍內沒配上的模型音算多出，沒配上的答案音算漏掉，各計一個錯；不看音長、力度、踏板。
- 對齊：答案可用自己的時間軸（例如從 0 秒開始的譜面片段）。以一條直線 `模型秒 = offset + rate × 答案秒` 對到模型，對所有給定模型合併的起音做格點搜尋（rate 0.97–1.03）後，用 80 毫秒內的配對做兩次最小平方。直線由所有模型共同決定，不會偏向其中一個；也可用 `--offset`、`--rate` 指定。給定的模型必須共用同一時間軸（同一段音訊、同樣的後處理平移）。
- 範圍：答案 MIDI 長度（含 end of track）對應的時間窗，外面的模型音不計。
- 輸出：每個模型一份 `<model>.answer.json`，含對齊參數、時間窗、命中／多出／漏掉數量與每個錯誤音的區間。

### 和弦分析

`src/chord_analysis.py` 以半拍為格累計音級發聲長度，納入低音與踏板延音，再由移植自 Magenta note-seq 的 `src/chord_inference.py` 以 HMM／Viterbi 推斷和弦段落。段落由 Tonal.js 命名；弱起不標和弦，低音非根音時可顯示轉位。需要 Node.js，缺少時在和弦軌提示，其他功能照常。分析在背景執行，結果存成 MIDI 旁的 `.chords.json`，以 MIDI 內容的 SHA-256 與分析版本（`CHORD_CACHE_VERSION`）比對；卷簾另以檔案路徑與修改時間做記憶體中的快速檢查。結果只供檢視，未接入刪音規則。

### 音源與關於

`src/coopiano_output.py` 在背景初始化 Coopiano，按需準備擊弦資料，透過原生橋接與 sounddevice 輸出；初始化完成前不開始播放時鐘。停止或切換輸出會清除內建音源的延音。Windows x64 DLL 與 macOS 通用庫已附帶，Linux 需本機建置；建置與授權詳見 `sound_sources/README.md`。RDP 需有可用的系統播放裝置，不能把編譯成功視為已驗證聽感。

「關於」分頁位於詳細報告右側，提供版本、專案首頁、問題回報、AGPLv3 授權全文，以及 Coopiano、Tonal.js、note-seq、Essentia.js 的來源和本地授權全文。`src/app_info.py` 統一保存名稱、版本、授權及元件資訊；版本由它提供，分頁顯示 `Version: {}`。本專案原創程式碼採用 `AGPL-3.0-only`，第三方元件保留原有授權。

## 報告

程式：`src/report_utils.py`。所有步驟的統計寫進同一份 `song_stats.txt`，每一步一個區塊，標題為 `MIDI … stats`。

| 區塊 | 步驟 |
|---|---|
| `MIDI quality stats` | 原始 MIDI 統計 |
| `MIDI BPMFix stats` | BPM 修正 |
| `MIDI auto first beat stats`、`MIDI first beat stats` | 自動、手動第一拍 |
| `MIDI key signature stats` | 調號 |
| `MIDI rule cleaning stats` | 規則清理 |
| `MIDI playable reduction stats` | 可彈性清理 |
| `MIDI provisional hand split stats` | 分手 |
| `MIDI overlap trim stats` | 截斷 |
| `MIDI post-processing run` | 本次執行的步驟清單與參數覆蓋 |

更新規則：

- 同一區塊逐行更新：相同的行保留，值變更時更新，新增的項目加入，新版已不存在的項目移除。
- 其他區塊保留；重複的舊區塊只留最新一份；內容完全相同時不寫檔。
- 執行器先在最終報告旁建立暫存檔並寫入，全部步驟成功後才替換最終報告；任何步驟失敗時保留原報告並刪除暫存檔。
- 重跑 BPM 修正時整份報告重寫。不處理 BPM 時，保留原始統計、BPM 修正、第一拍、調號區塊，其餘重建。

## 檢查工具

都不修改 MIDI，也不屬於預設流程。

| 工具 | 用途 |
|---|---|
| `src/midi_stats.py` | 音符數、極短音（< 0.05 秒）、低力度音（≤ 30）、音域、平均力度、最多同時按鍵數 |
| `src/note_text_review.py` | 每個起音組一行文字：小節、拍位、每個音的手、音名與長度（拍）；可改用顯示小節、吸附小節線、標示空小節，或另產逐小節只讀品質審閱 |
| `src/pianoroll_snapshot.py` | 每 4 小節一張捲簾 PNG，顏色區分手；橫向或直向 |
| `src/pianoroll_video.py` | 捲簾錄影：見下節 |
| `src/generate_chord_review.py` | 開發中。輸出每拍的和弦候補表（Tonal.js 判斷） |
| `src/chord_analysis.py` | 現行卷簾和弦分析，也可由命令列輸出和弦段落；與舊候補表工具不同 |

「最多同時按鍵數」依 MIDI 音長計算，不加踏板延音；上游音長已含延音時，這個數字會高估實際按鍵，不能單憑它判定彈不到。

### 逐小節品質審閱（只讀）

程式：`src/note_text_review.py`，分析在 `src/measure_quality.py`。原文字輸出與 `--bars`、`-o` 行為不變；只有加上 `--quality-json` 或 `--quality-markdown` 時才分析，且不寫回 MIDI／MusicXML。

```text
python src/note_text_review.py song_bpmfix.mid --musicxml song.musicxml   --bar-offset -2 --quality-json review.json --quality-markdown review.md
```

- 三個維度彼此獨立：演奏可行性（起音音數、兩手切法與跨度、快速雙音、手位移、單小節快速變化和弦、下譜表極高音）、音型自然度（四音 2+2 空隙和弦、八度音型缺一顆或夾單音、八度中突然增厚、遠距雙音、兩音琶音、近音雙音、單音旋律突然加倍、重複和弦單音半音偏移、快速短音群候選、裝飾音候選）、譜面整潔度（需 MusicXML：額外 voice、斷梁、延音鏈、短休止符）。純 MIDI 時譜面維度為 `not_evaluated`，不填 0 分。
- 裝飾音、近音雙音、快速短音群等只是待審候選；其中快速短音群與部分音型需再比對音訊，報告會寫明僅憑 MIDI／譜面無法確定。所有旗標都不構成正確性判定。
- 每一項疑點保留類型、原因、拍位／秒數、staff／voice（有譜面時），以及可追溯的 MIDI event（track、channel、pitch、start/end tick、秒數、力度）與建議複核類別（疑似多餘音／疑似漏音／疑似時值／僅記譜問題／演奏困難）。
- 分數只是可解釋的風險排序，高風險不等於已證實錯音。工具只偵測，不刪音、不改 MIDI／MusicXML、不重排譜。

### 小節定位（`src/measure_map.py`）

文字標籤、`--bars` 過濾與逐小節品質審閱共用同一個 `BarMap`，同一個 tick 不會被判到兩個小節。不加任何定位旗標時，小節仍是 MIDI 小節，文字輸出與舊版逐 byte 相同。

- `--bar-offset N`：`顯示小節 = MIDI 小節 + N`，標籤、`--bars` 與 MusicXML 都用顯示小節。
- `--midi-bar-one-tick TICK`：顯示第 1 小節在 MIDI 的哪個 tick（影片工程 `song.json` 的 `midi_bar_one_tick`，例如 480 PPQ 下兩小節前導是 3840）；前導小節因此編為 0 與負號。前導是整數小節時用這個比 `--bar-offset` 精確。
- `--snap-ticks [N]`：起音落在小節線前 N ticks 以內時，歸到它預期的那一節（只往前，恰在小節線的起音不動）；不給值就用 1/16 beat（480 PPQ 時 30 ticks）。不加這個旗標就不吸附。被吸附的起音，拍位會小於 1.0，表示比對齊的 downbeat 早到。
- `--show-empty-bars`：沒有新起音的小節也列一行——有前段延音時 `m16 [no onsets] sustaining: D3, F#4`，完全沒有音時 `m16 [empty]`。
- `--show-midi-bar-numbers`：同時顯示兩套編號，例如 `m20 (midi m22)`；括號內是該小節起點的 MIDI 小節。
- 品質 JSON 的每一小節另給 `midi_measure`（該小節起點的 MIDI 小節）與 `display_measure`，`inputs` 記 `midi_bar_one_tick` 與 `snap_ticks`；Markdown 標題同時顯示兩者。
- 使用影片或譜面小節前，仍須先核實該曲 MIDI／影片／譜面的小節對應（前導空小節、`midi_bar_one_tick`、弱起小節），不可盲目套用固定偏移；吸附只處理「整條起音比 grid 早幾 ms」，不會把真正的弱起或切分搬到下一節。


### 捲簾錄影（`pianoroll_video.py`）

`python src/pianoroll_video.py song_bpmfix_cleaned.mid --bars 9-20 --audio bounce.wav --out section.mp4 [--answer] [--language zh_CN]`

- 不開視窗，用 PIL 逐格畫，直接送進 ffmpeg 編成 H.264（預設 1920×1080、60 fps，`--size`、`--fps` 可改）；需要 PATH 上有 `ffmpeg`。
- 畫面是卷簾面板的捲簾按畫面高度等比放大：同樣的顏色、格線、小節尺、手別顏色、力度深淺與踏板帶，不畫和弦與清理修改痕跡。音域依段落內的音決定，整段固定。
- 翻頁和面板播放相同：播放線碰到右邊界前 `PAGE_MARGIN`（面板 40 px，按比例放大）就整頁翻過，翻完播放線在左邊同樣距離處。正在發聲的音以深色外框標示（`--no-highlight` 關閉）。
- 橫向比例預設和面板相同，`--zoom` 相對放大；`--bars-per-page N` 依 MIDI 速度換算，讓一頁（扣掉翻頁邊界）剛好放 N 小節。
- 圖例在右上角：段落內有兩隻以上手時列出手別顏色；`--answer` 時加上多寫、漏掉的音框。`--no-legend` 不畫圖例（例如分手結果不打算當成重點時）。
- 只畫指定段落內的音與踏板。範圍用小節尺的編號 `--bars`（含結束小節）或 `--start`/`--end` 秒數。
- `--audio`：由同一份 MIDI 渲染的音訊，0 秒對 MIDI 0 秒（前面有預留時用 `--audio-offset`），自動切出段落後合成，音畫共用 MIDI 時間。
- `--answer`：畫出 `.answer.json` 的錯誤（和面板疊圖相同），右上角計數器在播放線經過錯誤音的起音時累加；沒給範圍時錄對答案的時間窗。

## 開發用腳本

| 腳本 | 用途 |
|---|---|
| `windows/compare_pedal_trim.py` | 以既有測試曲比較舊版截斷與目前截斷，並檢查聲音提前量是否在容差內 |
| `windows/capture_gui.py` | 擷取 GUI 畫面供文件使用 |
| `windows/build_coopiano.cmd` | 建置隨專案分發的 Windows x64 Coopiano 播放 DLL；使用靜態 MSVC runtime |
| `windows/create_shortcut.cmd` | 產生本機的根目錄啟動快捷方式，使用 pythonw 不顯示命令列；快捷方式不納入版本控制 |
| `macos/create_app.command` | 產生本機的 macOS App 啟動入口，不開 Terminal；產生前先檢查面板能否載入，執行中的輸出寫入 `~/Library/Logs/Piano MIDI Cleanup/panel.log`，失敗時顯示錯誤對話框；入口不納入版本控制 |
