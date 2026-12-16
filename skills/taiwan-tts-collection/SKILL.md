---
name: taiwan-tts-collection
description: 從文字產生台語（Taiwanese Hokkien）語音。當需要透過本機 taiwan-tts-collection API 把台語漢字合成 WAV、查 Tâi-lô，或把預先產生的音檔嵌進靜態教材頁時使用。
---

# 台語語音：taiwan-tts-collection

本機 HTTP API。輸入台語漢字，取得 24 kHz WAV。目前只有引擎 `gua-hang`（Guā-hâng／外行，作者 Ryan Jelinek）。服務預設只聽 `127.0.0.1`，沒有登入。

## 安裝並啟動

需要 Python 3.11 與 [uv](https://docs.astral.sh/uv/)。

```bash
git clone https://github.com/wcAmon/taiwan-tts-collection
cd taiwan-tts-collection
uv sync
uv run python scripts/download_models.py
uv run taiwan-tts
```

`./run.sh` 做同一件事。聽 `http://127.0.0.1:8000`。權重與作者程式下到 `./models/gua-hang`，不要提交進 git。第一次載入會把教育部辭典解開到該目錄的 `cache/`（約十秒，只做一次）。

可選環境變數：

| 變數 | 預設 | 用途 |
| --- | --- | --- |
| `TTS_HOST` | `127.0.0.1` | 綁定位址 |
| `TTS_PORT` | `8000` | 連接埠 |
| `TTS_ENGINES` | `gua-hang` | 要載入的引擎，逗號分隔 |
| `GUA_HANG_MODEL_DIR` | `./models/gua-hang` | 這個引擎的快照目錄 |
| `TTS_MODEL_DIR` | （未設） | 各引擎的上層目錄，見專案 README |
| `TTS_MAX_TEXT_CHARS` | `2000` | 單次文字上限 |
| `TTS_THREADS` | `4` | CPU 執行緒 |
| `TTS_CORS_ORIGINS` | 幾個 localhost 來源 | 允許的瀏覽器來源 |

模型修訂釘在 `c436620d4d06566b3d2cbef76ea152906dc3f34c`。

## 先確認服務

```bash
curl -s http://127.0.0.1:8000/health
curl -s http://127.0.0.1:8000/engines
```

`/health` 應為 `{"status":"ok","engines":["gua-hang"]}`。`/engines` 的語言是 `nan` 與 `nan-TW`。選項 `sandhi` 為 `learned`（預設）或 `rules`。互動說明在 `http://127.0.0.1:8000/docs`。瀏覽器試聽頁是 `http://127.0.0.1:8000/`。

## 合成語音

`engine` 可省略。POST 的 `sandhi` 放在 `options` 裡。

```bash
curl -s http://127.0.0.1:8000/tts \
  -H 'content-type: application/json' \
  -d '{"text":"歹勢，我毋知影。","engine":"gua-hang","options":{"sandhi":"learned"}}' \
  -o out.wav
```

GET 適合終端機。文字會出現在 URL 與存取紀錄；較長或私人的句子用 POST。

```bash
curl -sG http://127.0.0.1:8000/tts \
  --data-urlencode 'text=歹勢，我毋知影。' \
  --data-urlencode 'engine=gua-hang' \
  --data-urlencode 'sandhi=rules' \
  -o out.wav
```

同一個位址上的頁面，或已放進 `TTS_CORS_ORIGINS` 的 localhost 頁面：

```javascript
const res = await fetch("http://127.0.0.1:8000/tts", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({
    text: "我明仔載早起6點半就愛出門。",
    engine: "gua-hang",
    options: { sandhi: "learned" },
  }),
});
if (!res.ok) throw new Error(JSON.stringify(await res.json()));
const blob = await res.blob();
const url = URL.createObjectURL(blob);
document.querySelector("audio").src = url;
```

空字串、只有空白、超過長度上限：400。未知引擎：404。`sandhi` 不是 `learned` 或 `rules`：400。整句被前端丟掉、沒有可唸的內容：422。

## 台羅

`POST /transcribe` 與 `POST /tailo` 相同。

```bash
curl -s http://127.0.0.1:8000/tailo \
  -H 'content-type: application/json' \
  -d '{"text":"我明仔載早起6點半就愛出門。"}'
```

這一句的 `tailo` 是：

`gua2 bin5-a2-tsai3 tsa2-khi2 lak8 tiam2 puann3 to7 ai3 tshut4-mng5.`

印出的台羅不隨 `sandhi` 改變。`sandhi` 只影響聲音裡的變調。

## 變調 sandhi

- `learned`：預設。拿到辭典本調，變調是從錄音學的（權重 c2）。
- `rules`：用課本規則算出變調（權重 c1）。

兩個權重都在程序啟動時載入一次，之後留在記憶體裡。同一引擎的請求會排隊，不會同時跑兩次。

## 嵌進靜態教材頁

公開網頁不能呼叫 `127.0.0.1`。先在本機把音檔生出來，放進網站目錄，再部署那些檔案。不要在公開頁面的 JavaScript 裡 fetch localhost。

```bash
mkdir -p site/audio
curl -sG http://127.0.0.1:8000/tts \
  --data-urlencode 'text=歹勢，我毋知影。' \
  --data-urlencode 'sandhi=learned' \
  -o site/audio/phainn-se.wav
```

```html
<figure>
  <figcaption>歹勢，我毋知影。</figcaption>
  <audio controls src="audio/phainn-se.wav"></audio>
</figure>
```

API 只回 WAV。頁面若要 MP3，在本機轉好再嵌入：

```bash
ffmpeg -y -i site/audio/phainn-se.wav -codec:a libmp3lame -qscale:a 4 site/audio/phainn-se.mp3
```

```html
<audio controls src="audio/phainn-se.mp3"></audio>
```

頁面上用文字註明下面的出處與授權。

## 限制

- 輸入是台語漢字。這不是華語 TTS，目前也沒有客語引擎。
- 小寫英文（`call`、`Google`）會被默默丟掉。全大寫會逐個字母拼讀。
- 部分數字讀法還沒定（年份的 8 和 5、元、$、每月 1 號和 2 號、24 小時制、110、多數英文字母）。921 會被當成一個數字，而不是逐字唸。
- 斷詞依詞數最少的切法，可能切錯（例如「便當店」、「有事」）。
- 只有一位錄音室發音人，自然度有限。
- 預設單次最長 2000 個字元。長文在 `。！？!?` 和換行處切開，句與句之間加 0.3 秒靜音。
- 只在 CPU 上跑，輸出 24 kHz、16-bit PCM WAV。
- 沒有身份驗證。請留在本機，不要綁到公開網卡。

## 授權與署名

這個 API、測試頁和測試的包裝程式是 **MIT**。

`gua-hang` 的權重、它附帶的資料，以及用它合成的語音，是 **CC BY-SA 4.0**（必須以相同方式分享）。Matcha-TTS 與 Vocos 的程式是 MIT。教育部辭典試算表是 CC BY-ND 3.0 TW。這些第三方條文在下載下來的快照裡（`LICENCES.md`、`third_party_licences/`），不在這個包裝儲存庫。

分享音檔或教材時請註明：

> 語音：Ryan Jelinek, Guā-hâng TTS（外行），https://huggingface.co/Ryanjelly/gua-hang-taigi-tts ，CC BY-SA 4.0。發音人王秀容（Ông Siù-iông），台灣媠聲。

不要用這個聲音假裝是王秀容，或任何其他真人。
