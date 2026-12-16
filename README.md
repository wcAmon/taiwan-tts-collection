# 台灣語音合成集合 Taiwan TTS Collection

本機的一個 HTTP API，用來接多個台灣語言的文字轉語音引擎。目前只接上 **Guā-hâng（外行）** 台語模型；客語、華語或其他台語模型以後以同一套介面加進來，不用改呼叫方式。

伺服器預設只聽 `127.0.0.1:8000`，沒有登入。請留在自己的電腦上。

A localhost HTTP API in front of Taiwanese-language text-to-speech engines. One engine is wired up now, **Guā-hâng**. Further Taigi, Hakka, or Mandarin models can be added later as plug-ins behind the same interface.

The server binds to `127.0.0.1:8000` by default and has no authentication. Keep it on your own machine.

## 引擎 Engines

| id | 語言 Language | 模型 Model | 輸入 Input | 取樣 Sample rate | 選項 Options |
| --- | --- | --- | --- | --- | --- |
| `gua-hang` | 台語 Taiwanese Hokkien（`nan`、`nan-TW`） | [Ryanjelly/gua-hang-taigi-tts](https://huggingface.co/Ryanjelly/gua-hang-taigi-tts) @ `c436620d4d06566b3d2cbef76ea152906dc3f34c` | 台語漢字 Taigi Han characters | 24000 Hz | `sandhi`: `learned`（預設 default）或 `rules` |

**出處 Credit.** [Ryan Jelinek](https://huggingface.co/Ryanjelly) 的 Guā-hâng TTS（外行）：小型 CPU 台語語音，聲學模型 1,830 萬參數，Vocos 聲碼器 1,350 萬參數，24 kHz，一位錄音室發音人。說明與試聽在模型頁：<https://huggingface.co/Ryanjelly/gua-hang-taigi-tts>（[中文](https://huggingface.co/Ryanjelly/gua-hang-taigi-tts/blob/main/README.zh-TW.md)）。

Guā-hâng TTS（外行）by Ryan Jelinek: a small CPU Taiwanese Hokkien voice, 18.3M acoustic parameters plus a 13.5M Vocos vocoder, 24 kHz, one studio speaker. Model card: <https://huggingface.co/Ryanjelly/gua-hang-taigi-tts>.

發音人是台灣媠聲的王秀容（Ông Siù-iông）。不要用這個聲音假裝是她，或其他真人。

The speaker is Ông Siù-iông 王秀容 from the Suí-siann dataset. Do not use the voice to impersonate her, or anyone else.

## 授權 Licences

兩層，不要混在一起。

There are two layers. They are not the same licence.

- **這個儲存庫的包裝程式**（API、測試頁、測試、下載腳本）是 **MIT**。見 `LICENSE`。
- **`gua-hang` 的權重、它附帶的資料，以及用它合成的語音** 是 **CC BY-SA 4.0**。相同方式分享適用於輸出的音檔。另外，作者程式改寫自 Matcha-TTS、Vocos 的部分是 MIT；教育部《臺灣台語常用詞辭典》試算表是 CC BY-ND 3.0 TW。逐檔說明在模型快照裡的 `LICENCES.md` 與 `third_party_licences/`，那些檔案隨模型下載，不放進這個包裝儲存庫。

- **Wrapper code in this repository** (API, test page, tests, download script) is **MIT**. See `LICENSE`.
- **`gua-hang` weights, the data shipped with that model, and audio synthesized from it** are **CC BY-SA 4.0**. Share-alike applies to the audio you generate. The author's code also adapts Matcha-TTS and Vocos (both MIT). The MOE dictionary spreadsheet is CC BY-ND 3.0 TW. The file-by-file notes are `LICENCES.md` and `third_party_licences/` inside the downloaded snapshot. They are not vendored here.

分享音檔或教材時請註明：

> 語音：Ryan Jelinek, Guā-hâng TTS（外行），https://huggingface.co/Ryanjelly/gua-hang-taigi-tts ，CC BY-SA 4.0。發音人王秀容（Ông Siù-iông），台灣媠聲。

When you share audio or teaching pages, attribute it:

> Speech: Ryan Jelinek, Guā-hâng TTS, https://huggingface.co/Ryanjelly/gua-hang-taigi-tts , CC BY-SA 4.0. Speaker: Ông Siù-iông 王秀容, Suí-siann 台灣媠聲.

## 安裝與啟動 Setup

Python 3.11。建議用 [uv](https://docs.astral.sh/uv/)（會依 `.python-version` 抓 3.11）。Linux 與 Windows 的 torch 來自 PyTorch CPU 索引；macOS（含 Apple Silicon）用 PyPI 的 CPU 版，推論固定走 CPU，不用 MPS。主機以 M3 MacBook Air 為目標，這個 Linux 環境也跑過測試。

Python 3.11. [uv](https://docs.astral.sh/uv/) reads `.python-version` and installs 3.11. Torch on Linux and Windows comes from the PyTorch CPU index. macOS, including Apple Silicon, uses the PyPI CPU wheel. Inference is always on CPU, not MPS. The primary machine is an M3 MacBook Air; the tests below were also run on x86 Linux.

```bash
git clone https://github.com/wcAmon/taiwan-tts-collection
cd taiwan-tts-collection
uv sync
uv run python scripts/download_models.py
uv run taiwan-tts
```

或一條指令：`./run.sh`（Windows 沒有 bash 時，用上面三行 `uv`）。

Or one command: `./run.sh`. On Windows without bash, run the three `uv` commands above.

預設 `http://127.0.0.1:8000`。模型約 200 MB，下到 `./models/gua-hang`，已在 `.gitignore`。第一次載入會把教育部辭典試算表解開到該目錄的 `cache/`（約十秒，只做一次）。修訂釘在 `c436620d4d06566b3d2cbef76ea152906dc3f34c`。

The default URL is `http://127.0.0.1:8000`. The snapshot is about 200 MB under `./models/gua-hang` and is gitignored. The first load unpacks the MOE dictionary into `cache/` there (about ten seconds, once). The revision is pinned to `c436620d4d06566b3d2cbef76ea152906dc3f34c`.

不用 uv 時，用 Python 3.11：

Without uv, on Python 3.11:

```bash
pip install -r requirements.txt
python scripts/download_models.py
python -m taiwan_tts
```

`requirements.txt` 用環境標記分開平台。Linux / Windows 需要 CPU 索引，檔案裡已經寫上 `--extra-index-url`。macOS 會選到 PyPI 的 `torch==2.11.0`，不會去裝 `+cpu` 那個只有 Linux / Windows 的輪子。

`requirements.txt` uses environment markers. On Linux and Windows the file points pip at the CPU index. macOS selects `torch==2.11.0` from PyPI and does not try to install the `+cpu` wheel.

若 `import soundfile` 失敗，Linux 請安裝 `libsndfile1`（`sudo apt install libsndfile1`）。macOS 與 Windows 的 wheel 通常自帶資料庫。

If `import soundfile` fails on Linux, install `libsndfile1`. The macOS and Windows wheels normally bundle the library.

### 環境變數 Environment

| 變數 Variable | 預設 Default | 用途 |
| --- | --- | --- |
| `TTS_HOST` | `127.0.0.1` | 綁定位址。容器裡才設 `0.0.0.0`，並且只把連接埠發布到主機的 127.0.0.1 |
| `TTS_PORT` | `8000` | 連接埠 |
| `TTS_ENGINES` | `gua-hang` | 啟動時載入的引擎，逗號分隔。未知的 id 會讓程序起不來 |
| `GUA_HANG_MODEL_DIR` | `./models/gua-hang` | 這個引擎的快照目錄 |
| `TTS_MODEL_DIR` | （未設） | 各引擎的上層目錄：`TTS_MODEL_DIR/<engine>`。若這個路徑的資料夾名稱就是引擎 id，或裡面已經有該引擎的進入點（`gua_hang_tts.py`），就直接用它 |
| `TTS_MAX_TEXT_CHARS` | `2000` | 單次文字上限（以原始字串長度計） |
| `TTS_THREADS` | `4` | CPU 執行緒 |
| `TTS_CORS_ORIGINS` | `http://127.0.0.1:8000`、`localhost:8000`、`:3000`、`:5173`、`:8080` | 允許的瀏覽器來源，逗號分隔。設成空字串則不開放跨來源。設定的 `TTS_PORT` 也會自動加上 `127.0.0.1` 與 `localhost` |

`TTS_HOST` is the bind address. Set `0.0.0.0` only inside a container, and publish the port to the host's `127.0.0.1`. `TTS_ENGINES` is the comma-separated list loaded at startup; an unknown id prevents the process from starting. `TTS_MODEL_DIR` is a parent of per-engine folders unless that folder is already named the engine id or already contains the engine entry point. An empty `TTS_CORS_ORIGINS` allows no cross-origin browser calls. The configured port is also added for `127.0.0.1` and `localhost`.

### Docker（可選）

映像只在容器內聽 `0.0.0.0`，好讓連接埠對應得到。請對到主機的 loopback，不要公開到網路上。第一次啟動會下載模型。

The image listens on `0.0.0.0` inside the container so the published port works. Map it to host loopback. The first start downloads the model.

```bash
docker build -t taiwan-tts .
docker run --rm -p 127.0.0.1:8000:8000 taiwan-tts
```

### 測試 Tests

```bash
uv run pytest
```

會下載模型（若還沒有），載入引擎，打 `/health`、`/engines`，把「歹勢，我毋知影。」合成成 24 kHz WAV，並檢查「我明仔載早起6點半就愛出門。」的台羅。

This downloads the model if needed, loads the engine, calls `/health` and `/engines`, synthesizes「歹勢，我毋知影。」to a 24 kHz WAV, and checks the Tâi-lô of「我明仔載早起6點半就愛出門。」.

## 端點 Endpoints

OpenAPI：`http://127.0.0.1:8000/docs`

| 方法 | 路徑 | 說明 |
| --- | --- | --- |
| `GET` | `/` | 測試頁：文字框、引擎、變調、播放器 |
| `GET` | `/health` | `{"status":"ok","engines":["gua-hang"]}` |
| `GET` | `/engines` | 已載入的引擎、語言、選項、授權、模型修訂 |
| `POST` | `/tts` | JSON 合成，回 `audio/wav` |
| `GET` | `/tts` | 查詢字串合成，方便 curl |
| `POST` | `/tailo` | 回傳 gua-hang 前端的台羅 JSON |
| `POST` | `/transcribe` | 與 `/tailo` 相同 |
| `GET` | `/docs` | Swagger UI |

`POST /tts` 的 JSON：

```json
{"text": "歹勢，我毋知影。", "engine": "gua-hang", "options": {"sandhi": "learned"}}
```

`engine` 預設 `gua-hang`。`options.sandhi` 是 `learned` 或 `rules`，省略時為 `learned`。多的欄位（例如把 `sandhi` 放在最外層）會是 422。

`engine` defaults to `gua-hang`. `options.sandhi` is `learned` or `rules`, default `learned`. Extra JSON fields, including a top-level `sandhi`, are 422.

錯誤：空字串或只有空白、超過長度上限是 **400**。未知或沒啟用的引擎是 **404**。`sandhi` 不合法、未知選項是 **400**。前端沒有產出可唸的內容（例如整句都是小寫英文）是 **422**。

Empty or whitespace-only text, and text over the length cap, are **400**. An unknown or disabled engine is **404**. A bad `sandhi` value or an unknown option is **400**. If the front end produces nothing to speak (for example the whole line is lowercase English) the status is **422**.

`learned` 與 `rules` 是兩個聲學權重（c2 與 c1），啟動時各載入一次，之後留在記憶體。同一個引擎的請求用鎖排隊。印出的台羅不隨 `sandhi` 改變；變調只影響聲音。

`learned` and `rules` are two acoustic checkpoints (c2 and c1). Both are loaded once at startup and kept in memory. Requests for one engine are serialized with a lock. The printed Tâi-lô does not change with `sandhi`; sandhi only changes the audio.

GET 會把文字放進 URL，也會進存取紀錄。較長或私人的句子用 POST。

GET puts the text in the URL and in the access log. Use POST for longer or private text.

## 範例 Examples

健康檢查與引擎清單：

```bash
curl -s http://127.0.0.1:8000/health
curl -s http://127.0.0.1:8000/engines
```

合成（POST）：

```bash
curl -s http://127.0.0.1:8000/tts \
  -H 'content-type: application/json' \
  -d '{"text":"歹勢，我毋知影。","engine":"gua-hang","options":{"sandhi":"learned"}}' \
  -o out.wav
```

合成（GET）：

```bash
curl -sG http://127.0.0.1:8000/tts \
  --data-urlencode 'text=歹勢，我毋知影。' \
  --data-urlencode 'engine=gua-hang' \
  --data-urlencode 'sandhi=rules' \
  -o out.wav
```

台羅。這一句應為 `gua2 bin5-a2-tsai3 tsa2-khi2 lak8 tiam2 puann3 to7 ai3 tshut4-mng5.`

```bash
curl -s http://127.0.0.1:8000/tailo \
  -H 'content-type: application/json' \
  -d '{"text":"我明仔載早起6點半就愛出門。"}'
```

Python：

```python
import json
import urllib.request

req = urllib.request.Request(
    "http://127.0.0.1:8000/tts",
    data=json.dumps(
        {"text": "歹勢，我毋知影。", "options": {"sandhi": "learned"}},
        ensure_ascii=False,
    ).encode(),
    headers={"content-type": "application/json"},
)
with urllib.request.urlopen(req) as resp:
    open("out.wav", "wb").write(resp.read())
```

瀏覽器（頁面與 API 都在 localhost，或來源已列在 `TTS_CORS_ORIGINS`）：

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
const url = URL.createObjectURL(await res.blob());
document.querySelector("audio").src = url;
```

公開的教材頁不能呼叫 `127.0.0.1`。先在本機把 WAV 生出來再放進網站；若要 MP3，用 ffmpeg 轉好再嵌入。見下方「已知限制」，以及 `skills/taiwan-tts-collection/SKILL.md`。

A public teaching page cannot call `127.0.0.1`. Pre-generate the WAV and commit those files. Convert to MP3 locally with ffmpeg if the page wants MP3. See the limits below and `skills/taiwan-tts-collection/SKILL.md`.

## 加一個新引擎 Add an engine

1. 在 `taiwan_tts/engines/` 加一個模組（不要叫 `base` 或 `registry`）。匯入時會自動註冊。
2. 做一個 `TTSEngine` 子類別，標上 `@register("<id>")`，`id` 類別屬性要和註冊名稱一樣。
3. 實作 `download`（若需要權重）、`_load`、`_synthesize`。有台羅就設 `supports_tailo = True` 並實作 `_tailo`。
4. 基底類別會用一把鎖把 `synthesize` / `tailo` 排隊，這兩個方法裡不要再呼叫自己。
5. 用 `TTS_ENGINES=gua-hang,<id>` 啟用。啟動時每個啟用的引擎只載入一次。

Add a module under `taiwan_tts/engines/` (not named `base` or `registry`). It is imported and registered automatically. Subclass `TTSEngine`, decorate it with `@register("<id>")`, and set the same `id` on the class. Implement `download` if it has weights, plus `_load` and `_synthesize`. Set `supports_tailo = True` and implement `_tailo` when the engine can return Tâi-lô. The base class serializes `synthesize` and `tailo` with one lock; do not call them again from those hooks. Enable the engine with `TTS_ENGINES=gua-hang,<id>`. Each enabled engine is loaded once at startup.

```python
from taiwan_tts.engines.base import TTSEngine
from taiwan_tts.engines.registry import register

@register("example")
class ExampleEngine(TTSEngine):
    id = "example"
    name = "Example"
    languages = ("nan-TW",)
    description = "What this voice reads."
    sample_rate = 24000
    license = "the model's licence"
    attribution = "who made it, and a link"
    options = ()

    def download(self) -> None:
        ...

    def _load(self) -> None:
        ...

    def _synthesize(self, text: str, options: dict[str, str]) -> bytes:
        ...
```

`gua-hang` 的做法是：用 `huggingface_hub.snapshot_download` 把作者的 repo 釘在一個 git 修訂，下到本地目錄，再從那個目錄匯入作者的 `GuaHangTTS`。不要把權重或作者的程式提交進這個儲存庫。

`gua-hang` pins a git revision and downloads the author's repo with `huggingface_hub.snapshot_download`, then imports their `GuaHangTTS` from that directory. Do not commit weights or the author's code.

## 已知限制 Known limits

這些是 gua-hang 模型自己的限制，包裝層沒有把它們修掉：

These come from the gua-hang model. The wrapper does not fix them.

- 小寫英文（`call`、`Google`）會被默默丟掉。全大寫會逐個字母拼讀。
- 部分數字讀法未定：年份的 8 和 5（pat / peh、ngóo / gōo）、元和 $、每月 1 號和 2 號、24 小時制、110、多數英文字母（出處只有 A、P、T、O、K）。
- 921（地震）會被當成數字，而不是逐字唸。像「I仔」這樣的台羅名字會被唸成字母 I。
- 斷詞走詞數最少的切法，可能切錯（「便當店」可能變成「便」加「當店」；「有事」應唸 ū tāi）。
- 只有王秀容一位發音人，約 3.6 小時錄音。聽者多半聽得出是合成的。
- 輸入是台語漢字，不是華語句子。客語、華語引擎還沒有接。
- 長文在 `。！？!?` 和換行處切開，句與句之間加 0.3 秒靜音。
- 單次文字預設最長 2000 個字元。
- 只在 CPU 上測試與執行，輸出 24 kHz、16-bit PCM WAV。API 不回 MP3。
- 沒有身份驗證。不要把這個埠公開到網際網路。

- Lowercase English words (`call`, `Google`) are dropped silently. Capital letters are spelled one by one.
- Some number readings are unsettled: 8 and 5 in years (pat or peh, ngóo or gōo), 元 and $, days 1 and 2 of a month, the 24-hour clock, 110, and most letter names (only A, P, T, O, and K are sourced).
- 921 (the earthquake) is read as a number, not digit by digit. A Tâi-lô name like「I仔」is spelled as the letter I.
- Word splits follow the lexicon's fewest-words cut and can be wrong (便當店 can come out as 便 + 當店; 有事 should be ū tāi).
- One speaker, Ông Siù-iông, about 3.6 hours of audio. Listeners usually hear that it is synthesized.
- Input is Taigi Han characters, not Mandarin sentences. Hakka and Mandarin engines are not connected yet.
- Long text is split on `。！？!?` and newlines, with 0.3 s of silence between sentences.
- The default cap is 2000 characters per request.
- CPU only. The response is 24 kHz 16-bit PCM WAV, not MP3.
- No authentication. Do not publish this port on the internet.

## 給程式代理的技能檔 Agent skill

`skills/taiwan-tts-collection/SKILL.md` 是一份自足的 Agent Skill（YAML 前言只有 `name` 和一行 `description`），不綁定特定的技能目錄或代理產品。把整個資料夾複製到代理讀取技能的目錄即可，例如：

- `~/.agents/skills/taiwan-tts-collection/`
- `~/.claude/skills/taiwan-tts-collection/`
- `~/.codex/skills/taiwan-tts-collection/`

其他代理若使用自己的 skills 目錄，同樣複製這個資料夾。技能內文是繁體中文，說明如何安裝、啟動、呼叫 API，以及如何把預先產生的 WAV / MP3 嵌進靜態教材頁。

`skills/taiwan-tts-collection/SKILL.md` is a self-contained Agent Skill (YAML frontmatter is only `name` and a one-line `description`). It does not target a specific skills registry or agent product. Copy the folder into the directory that agent reads, for example:

- `~/.agents/skills/taiwan-tts-collection/`
- `~/.claude/skills/taiwan-tts-collection/`
- `~/.codex/skills/taiwan-tts-collection/`

If an agent uses a different skills directory, copy the same folder there. The body is Traditional Chinese and covers install, startup, the API, and embedding pre-generated WAV or MP3 in a static teaching page.
