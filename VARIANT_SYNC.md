# 變體版本同步表（VARIANT_SYNC）

本變體（`dsh-DIRECTOR-WORKER` `5.0.1+ds.11`）跟隨基板 `5.0.1`（公開發版標籤 `v5.0.1`，commit `14483cb`）。合入新的基板凍結版時，`BASE_COMMIT` 和〈覆寫〉表一起改。

檢查（不寫檔、不花額度）：

```text
python -I -X utf8 tools/base_sync_check.py --sync --latest <最新基板版號，或最新基板的資料夾> --strict
```

合入新基板後，受影響的基板測試用基板自己的 `python -I -X utf8 tools/selftest.py --only 名稱,名稱` 跑（5.0.0 C4B 起有 `--only`，KI-264），一組一組跑完、印出組數和項數。

下面三行由工具讀，格式照抄，只改值：

```text
BASE_VERSION = 5.0.1        # 跟的基板版本，要和 BASE_VERSION 檔一樣
BASE_COMMIT = 14483cb   # 合併進來的基板 commit（7～40 位 hex）
<!-- 5.0.1：BASE_COMMIT 是基板發版提交 14483cb（標籤 v5.0.1），5.0.0 之後只改測試的提交（KI-279）、KI-280 和 KI-281 都在裡面。 -->
MAX_BEHIND_MINOR = 1        # 最新基板多出幾個 MINOR 還算可以；超過就 WARN
```

## 差幾版

不手寫，由工具每次現算 `LAG major_behind=… minor_behind=… patch_behind=…`。

## 覆寫

改過的基板檔，一檔一列，與 `adapters/deepseek/BASE_SYNC.json` 的 `overrides` 一致：

| 基板檔 | 為什麼要改 |
|---|---|
| `README.md` | DeepSeek Harness 變體說明頁（`5.0.1+ds.11`、系列表、新增／沿用／拿掉／跨變體借用／安裝，配合 24 KB 必讀鏈上限） |
| `CHANGELOG.md` | 變體自己的版本歷史（基板原檔完整保存於 `CHANGELOG-upstream.md`） |
| `VERSION` | 變體版號 `5.0.1+ds.11`（接續 `4.0.0+ds.9`、`3.0.0-ds.8` 不歸 1；基板版號在 `BASE_VERSION`） |
| `.gitignore` | 基板的行照原順序不動（5.0.0 起基板已含 `.DS_Store`、`Thumbs.db`、`.dw_state/`），後面多擋 DSH 工作副本會產生的 `.memsearch/`、`_work/`（KI-124） |

## 從別的變體借的做法

寫在 `README.md` 的〈跨變體借用〉表，這裡不重寫。
