# 變體版本同步表（VARIANT_SYNC）

本變體（`dsh-DIRECTOR-WORKER` `6.1.0+ds.15`）跟隨基板 `6.1.0`（commit `6b1376d`，還沒發版）。合入新的基板凍結版時，`BASE_COMMIT` 和〈覆寫〉表一起改。

檢查（不寫檔、不花額度）：

```text
python -I -X utf8 tools/base_sync_check.py --sync --latest <最新基板版號，或最新基板的資料夾> --strict
```

合入新基板後，受影響的基板測試用基板自己的 `python -I -X utf8 tools/selftest.py --only 名稱,名稱` 跑（5.0.0 C4B 起有 `--only`，KI-264），一組一組跑完、印出組數和項數。

下面三行由工具讀，格式照抄，只改值：

```text
BASE_VERSION = 6.1.0        # 跟的基板版本，要和 BASE_VERSION 檔一樣
BASE_COMMIT = 6b1376d   # 合併進來的基板 commit（7～40 位 hex）
<!-- 6.1.0：BASE_COMMIT 是合併時的基板 6.1.0 提交；基板發版前再有提交時，合進來後一起改。 -->
MAX_BEHIND_MINOR = 1        # 最新基板多出幾個 MINOR 還算可以；超過就 WARN
```

## 差幾版

不手寫，由工具每次現算 `LAG major_behind=… minor_behind=… patch_behind=…`。

## 覆寫

改過的基板檔，一檔一列，與 `adapters/deepseek/BASE_SYNC.json` 的 `overrides` 一致：

| 基板檔 | 為什麼要改 |
|---|---|
| `START.md` | 給 AI 讀的入口：第 1 節選版本和基板一字不差，第 2 節是 DeepSeek Harness 的讀法和安裝，檔案地圖多一列平台說明 |
| `CHANGELOG.md` | 變體自己的版本歷史（基板原檔完整保存於 `CHANGELOG-upstream.md`） |
| `VERSION` | 變體版號 `6.1.0+ds.15`（接續 `4.0.0+ds.9`、`3.0.0-ds.8` 不歸 1；基板版號在 `BASE_VERSION`） |
| `.gitleaksignore` | 多六行：dsh 提交 48dd25b、69e24ba 裡測試用的假值，掃整段歷史才看得到（一行認一個提交，這兩個提交只有 dsh 有） |
| `.gitignore` | 基板的行照原順序不動（5.0.0 起基板已含 `.DS_Store`、`Thumbs.db`、`.dw_state/`），後面多擋 DSH 工作副本會產生的 `.memsearch/`、`_work/`（KI-124） |

## 所屬系列

本變體＝基板 `6.1.0`（`6b1376d`）＋`adapters/deepseek/`。五個版本的網址和適合誰用見 `README.md`「選哪一個版本」，版號看各自的發行頁。

## 新增（只有這個變體有）

`adapters/deepseek/`（內容見它的 `README.md`）。
`README_REPO.json` 寫這個平台自己的字，兩頁和圖由基板的樣板產生（`tools/readme_build.py --write`），不手改。

## 沿用上游（和基板逐位元組相同）

覆寫 5 檔（`CHANGELOG.md`、`VERSION`、`.gitleaksignore`、`.gitignore`、`START.md`）；其餘全部沿用，理由見 `adapters/deepseek/BASE_SYNC.json`；`.gitignore` 多擋 `.memsearch/`、`_work/`。

## 拿掉（NOT_PORTED）

hook（改用 `START.md`「在 DSH 上」表裡的指令）；Claude 專用工具不用。

## 跨變體借用

無：已併進基板（`CHANGELOG-upstream.md` 3.0.0）。

## 版號規則

基板 `X.Y.Z`；變體 `X.Y.Z+ds.N`，序號接續前一版，不歸 1；舊 `-` 版號仍有效；`ds_version.py` 檢查。
