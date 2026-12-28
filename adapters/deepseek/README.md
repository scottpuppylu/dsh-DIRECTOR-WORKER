# adapters/deepseek：DeepSeek Harness 轉接層（dsh-DIRECTOR-WORKER 6.1.1+ds.16）

這個資料夾是 dshdw 和基板 DIRECTOR-WORK 唯一的差別（另外改了四個基板檔，見根目錄 `VARIANT_SYNC.md`「沿用上游」）。
裝到專案時放在 `<REPO>/DIRECTOR/adapters/deepseek/`，基板工具在 `<REPO>/DIRECTOR/tools/`：DSH 工具先找自己的資料夾，再找兩層上的 `tools/`。
所有工具只用標準函式庫，Python 3.9 以上；最後一行是 `<名稱>: PASS|FAIL ...` 這類結論，exit 0 才算過，沒有結束碼（逾時、被殺、啟動失敗）一律當失敗。

**這一版沒有接 hook，靠紀律＋事後稽核，不是即時擋。** DSH 本身沒有專案層級的 hook 設定（官方有一個實驗性外掛，見「hook 橋」），所以改成：開工和壓縮後先跑 `dsh_audit.py checkin`（印出等著給總監的提醒），開 worker 前跑 `dsh_dispatch.py`（印 GO 才開；它自己先跑一次 checkin），收工前一定跑 `dsh_audit.py closeout --session <總監 session id> --config director_work.json`（它也跑 `guard`，只查這個 session 和它開的子代理有沒有危險指令和總監寫檔；FAIL 就照 NEXT 做完再收）。這些都是工具自己的結束碼，DSH 不會因為它們停下任何動作。例外只有 AI 發起的 `git push`：由 git 自己的檢查真的擋（見「推送前檢查」）。

**Windows 沙箱設不了資料夾權限時（5.0.0 實跑發現）** `--permission-mode workspace-write`（或 App 的工作區權限）在某些 Windows 資料夾會出現 `windows-acl workspace grant failed ... Win32 5`：沙箱沒辦法替專案資料夾加寫入權，所有 shell 指令都不會執行，連 `git --version` 都跑不了。這不是 dshdw 的關卡，照流程等也不會好。看到這個錯誤，請使用者在 DSH 把這個對話切到完全權限（CLI：`--permission-mode danger-full-access`）一次，再叫總監「繼續」；總監規則仍由 `dsh_dispatch.py`、`dsh_audit.py closeout` 把關。總監遇到它只問一次，寫進 `PO_PENDING.md`，不要每輪重試再問。

## 新增（基板沒有的）

| 檔案 | 做什麼 | 為什麼基板沒有 |
|---|---|---|
| `dsh_dispatch.py` | 開 worker 前跑。4.0.0 閘門：pause 旗標、派工提示詞第一行 `LANG:`、`round_check --across` 第 4 輪要有根因研究、用量到停止線不開重工作；再跑 spec_gate、`gate_check --hash`、`worktree.py open`。全過才印 `DSH_DISPATCH: GO`。6.0.0：最前面固定跑一次 `dsh_audit.py checkin`，算雜湊前跑基板 `dispatch_check.py`（已經做過、撞號、重複的工作、送審訊息先寫了結論），兩個都只提醒；工單寫了重度資源的字、總監讀過其實不重，就加 `--light "<原因>"` | 基板靠 PreToolUse hook 擋；DSH 沒有 hook |
| `dsh_audit.py` | 從 DSH session 紀錄事後重建動作紀錄（`build`／`verify`）、打轉（`loops`）、讀檔量（`reads`）；4.0.0 加 `closeout`（收工判斷）和 `guard`（危險指令、總監寫檔）；`closeout` 也跑 `guard`，有 ERROR 就 FAIL；5.0.0 加 `wakes`（紀錄裡的 `schedule_*` 呼叫：有沒有排喚醒、排得對不對，KI-126）；6.0.0 加 `checkin`（開工和每次派工時的提醒，一次最多三則，急的在前，其餘寫還有幾則和全文在哪個檔） | 基板靠 hook 即時做 |
| `agents_section.py` | 從基板 `templates/AGENTS.md` 產生 `AGENTS_PROJECT_SECTION.md`（N10） | 基板範本就是那份 |
| `dsh_setup_check.py` | 第 13 步檢查 `DIRECTOR/`（`PENDING_METHOD`、`PO_PENDING.md` 格式、`INDEX.md`） | DSH 沒有私人網頁，待決帳格式不同 |
| `dsh_usage.py` | 從 DSH 的 session 快取算 token 和上下文；最後一行 `USAGE_UNKNOWN RESET_AT: UNKNOWN poll=30m` | 基板的 `get_usage` 是 Claude Desktop 工具 |
| `dsh_session.py` | 讀 DSH session 資料的共用函式庫 | DSH 的紀錄格式 |
| `dsh_approve.py` | 5.0.0：PO 在對話說確認後，從總監 session 紀錄取 PO 自己的話交基板 `spec_gate.py approve --from-chat`（KI-028）；6.0.0 加 `--read N` | DSH 的對話紀錄格式 |
| `dsh_consent.py` | 6.0.0：把 DSH 的對話抄成基板讀得懂的一份，並讓總監記錄使用者的同意（KI-372，見「使用者的同意」） | DSH 的對話紀錄格式 |
| `dsh_push_check.py` | 6.0.0：AI 發起的 `git push` 送出前，由 git 自己檢查有沒有使用者同意的紀錄（見「推送前檢查」） | DSH 沒有動作前的 hook，git 有 |
| `dsh_wake.py` | 5.0.0：在 `WAKE_AT` 開 DSH 的一次性系統排程，總監自己建、只刪自己建的（KI-029）；基板 `stop_gate.py wake` 另排的 `wake_os` 任務只記有沒有準時觸發，`runtime.stop_gate.wake_os` 不設 `open`（設了會和這個工具在同一分鐘各開一次 DSH） | `schedule_create` 要桌面版開著才送得到 |
| `dsh_stop.py` | 5.0.0：停下失控的工作線（它的程式、背景工作清單、暫停旗標、紀錄），不請 PO 按 GUI（KI-030） | DSH 沒有中斷子代理的工具 |
| `dsh_doctor.py` | 環境自我檢查；4.0.0 加 `--rules-load`（N11，見下），`--record-out` 轉成基板格式 | 基板 `doctor.py` 查的是 Claude 設定 |
| `dsh_guard.py` | 危險指令自我檢查（基板 `guard_rules.json`）；4.0.0 加基板 `runtime.danger`、`runtime.roles`（DW6），只提醒不攔 | 基板 `hook_guard.py` 是 hook |
| `verify_dsh_run.py`、`test_verify_dsh_run.py`、`VERIFY_DSH_RUN.json`、`fixtures/` | 不信 DSH 自述，從檔案和紀錄驗一次試跑 | DSH 試跑專用 |
| `ds_version.py` | 版號 `<BASE_VERSION>+ds.<N>`（4.0.0 以前是 `-ds.<N>`，照讀），N 比之前每一版都大（序號接續，不歸零） | 變體自己的序號規則 |
| `release_ds.py` | 發版：`ds_version` → `base_sync_check` → `selftest_deepseek`（6.0.1 起看 GitHub 上同一個提交的綠燈，沒有就停；加 `--tests-here` 才在本機跑）→ 基板 `release.py` | 同上 |
| `base_sync_check.py`、`BASE_SYNC.json` | 每個基板檔逐位元組相同，或登記成覆寫並寫理由；入口呼叫基板 `tools/base_sync_check.py` | 登記表是變體才有的 |
| `KEPT.json` | 6.0.0：上一版有、這一版換了位置或寫法的東西各去了哪裡（`regress_all.py --kept`） | 變體自己的東西 |
| `VARIANT.json` | `default_strength` light；6.0.0：`hook_files` 寫明沒有 hook 檔和理由、`consent_command` 和 `rollback_command` 讓基板印的指令直接是 DSH 的、`agent_tools` 讓基板認得 `subagent`；`rules_section` 指向 `AGENTS_PROJECT_SECTION.md`（量必讀鏈時算進去）；5.0.0 `config_keys` 宣告 dsh 自己讀的 director_work.json key（`loop_guard`，設定物件），基板 `setup_check` 不再當打錯字，也不套基板的 true/false 型別 | 基板的預設是 standard |
| `RULES_REGISTRY.json` | 5.0.0：dsh 自己的規則登記表。`dsh_guard.py` 的四條擋下規則（`DSH_GIT_DISCARD`、`DSH_GIT_DELETE_REF`、`DSH_KILL_BY_NAME`，6.0.0 加 `DSH_WORKER_RECORD`）和 `dsh_push_check.py` 的 `DSH_PUSH_NOT_AGREED` 登記成 block 列；目的、合法出口、反例寫在兩支程式的 `BLOCK_RULES`，基板 `rules_registry.py check` 一起讀 | 這幾條是 dsh 自己的程式判斷的 |
| `install_deepseek.py` | 把本資料夾裝進 `<REPO>/DIRECTOR/adapters/deepseek/`，先備份、驗雜湊；6.0.0 `rollback` 一行把工具和這個資料夾一起換回上一版（KI-422） | 基板 `install.py` 只裝 `tools/` |
| `selftest_deepseek.py` | 本資料夾的測試（每條 4.0.0 閘門和收工判斷都有，並各有改壞就要抓到的 mutation） | 同上 |
| `DSH_EFFORT_TABLE.json` | DSH 的 effort 表（off／low／high／max），給基板 `dispatch_check.py --table` 用 | 基板預設表是 Claude 的等級 |
| `AGENTS_PROJECT_SECTION.md` | 貼在專案 `AGENTS.md` 最上方的總監段落（由 `agents_section.py` 產生，不要手改） | 基板範本的 repo 位址不同 |
| `DSH_OPERATIONS.md` | DSH 能力對照、開 worker 流程、省 token | 對應基板 `docs/11`（Claude 專用） |
| `DSH_USER_GUIDE.md` | 給第一次用的人看的說明 | 基板 `docs/14` 是 Claude 畫面 |

## 4.0.0 各項在 DSH 上怎麼做

| 項目 | 在 DSH 上 |
|---|---|
| **P-LANG**（含 DW1） | DSH 沒有「回覆結束」和「使用者送出訊息」的 hook。替代：`dsh_audit.py closeout` 對最後回覆跑基板 `lang_check.py`，整段換成別種文字時提醒一行，不擋（6.0.1，KI-514）；`dsh_dispatch.py` 要派工提示詞第一行是 `LANG: <語言>`，沒有就不印 GO，所以子代理一定拿到 `LANG:` 行。新 session 拿到語言的方式：DSH 每個 session 開頭都會讀專案 `AGENTS.md`（見 N11），總監段落裡有語言規則。 |
| **R-13 重置時間** | DeepSeek 沒有官方的額度百分比、5 小時／每週視窗或重置時間（見「額度、重置時間、喚醒」），一律記 `RESET_AT: UNKNOWN`，改成每 30 分鐘輪詢。`dsh_usage.py` 的最後一行和 JSON 的 `quota` 都寫這個。 |
| **N10 共同規則檔** | DSH 本來就讀 `AGENTS.md`，所以共用規則和 DSH 規則是同一個檔。`AGENTS_PROJECT_SECTION.md` 由 `agents_section.py` 從基板 `templates/AGENTS.md` 產生：基板段落一字不改（只把 repo 位址換成本變體），後面加一小段 DSH 專屬（293 B，上限 400 B）。基板改了就跑 `agents_section.py --write`；`agents_section.py`（預設 `--check`）不同就 exit 1，selftest `agents_section` 比對。其餘 DSH 專屬細節搬到本檔「DSH 專屬做法」，因為總監段落算在 24 KB 必讀鏈裡。 |
| **N11 規則載入紀錄** | DSH 沒有「規則載入」事件，基板 `doctor.py --rules-load-record` 沒辦法當 hook 接。但 DSH 內建的 `@deepseek-ai/dsh-agent-instructions` 外掛會在每個 session（根和子代理都有）開頭放一則 `user/message`，`data.source` 是 `{"kind": "agent-instructions", "baseline": true, "changes": [{"action": "set", "path": "AGENTS.md", "digest": "<檔案 UTF-8 原文的 SHA-1>"}]}`，之後檔案改了會再放 `replace`／`remove`。`dsh_doctor.py --rules-load --project <REPO>` 讀最近 20 個（`--last`）cwd 是該專案的 session：沒有 AGENTS.md 是 `✗ ERROR RULES_LOAD_MISSING`（exit 1）；雜湊和現在的檔不同是 `~ WARN RULES_LOAD_STALE`（session 讀的是舊版）；沒有 AGENTS.md、沒有 session、沒有 Node 就是 `~ WARN RULES_LOAD_UNKNOWN`（exit 0）。一般 `dsh_doctor.py` 加 `--project` 時多一項 `rules_load` 檢查，不加就是 NOT_VERIFIED。加 `--record-out <資料夾>` 會把查過的 session 寫成基板 `doctor.py --rules-load` 讀的兩個檔（`sessions.jsonl` 每個 session 一行、`rules_load.jsonl` 有載入的才一行，欄位照 `runtime.rules_load` 預設），`director_work.json` 的 `runtime.rules_load.log`／`sessions_log` 指過去，基板 doctor 就查得到；這是事後轉檔，不是即時紀錄。限制：只查專案根目錄的 `AGENTS.md`，在子資料夾開的 session 不算；這是外掛內部格式，DSH 改版可能會變（變了就會是 MISSING／UNKNOWN，不會假裝 OK）。 |
| **DW6 總監不改檔** | DSH 沒有「拿掉寫檔工具」的設定（見「權限」）。替代：總監 session 設環境變數 `DW_SESSION_ROLE=director`（基板 `runtime.roles.identity_env` 的預設），寫檔前跑 `dsh_guard.py --write-path <檔>`、跑指令前跑 `dsh_guard.py --command "<指令>"`：寫檔、`git commit`／`push` 等會印 `DW6 director_write`（勸告式，exit 1；`--mode block` exit 2）；使用者同意並記錄過的那個推送或刪除不算。`runtime.roles.director_may_write` 列的路徑（例如 `**/DIRECTOR/**`）不算。事後：`dsh_audit.py guard --root-director`（或 `runtime.roles.director_sessions`、`--director ID`）把總監 session 的每一次寫檔印成 `✗ ERROR DIRECTOR_WRITE [DW6]`、exit 1。基板 `gate_check.py` 是基板程式，變體不改它，所以「事後判 ERROR」由 `dsh_audit.py guard` 做，`dsh_audit.py closeout` 也會跑它，收工時一定查到。也可以把總監 session 開在唯讀沙箱，見「權限」。 |
| **N1 整樹停止** | `pause_ctl.py on` 寫的 PAUSE 旗標：`dsh_dispatch.py` 第 0 關看到就不開新 worker；`dsh_guard.py` 自己找到旗標（在專案裡、子資料夾、worker 的 worktree 都一樣，不用帶 `--pause-flag`），寫檔和執行都印 BLOCK、exit 2；讀檔、`git status`／`add`／`commit`、寫 `RESUME_STATE.md`、DW 自己的檢查照常（6.0.0，KI-409）。沒先跑它就動手的，事後 `dsh_audit.py guard` 印 `RAN_WHILE_PAUSED`。已經在跑的 worker 不會被停（DSH 沒有 hook），要靠它們讀 `RESUME_STATE` 和訊息自己停。 |
| **N3 用量停止線** | 基板 `usage_line.py`：`dsh_dispatch.py` 第 3 關，到 85% 擋新的重工作，80% 印 NOTE。DeepSeek 沒有官方百分比，所以實際上是 `USAGE_UNKNOWN`，照基板規則不擋；有人自己在 `--usage-file` 寫了百分比才會擋。 |
| **N7 危險指令** | 基板 `runtime.danger`（D01–D06）：事前 `dsh_guard.py --config director_work.json --command ...`（勸告式），事後 `dsh_audit.py guard --config director_work.json`（`✗ ERROR DANGER [Dxx]`，exit 1）。同一份設定、同一套基板函式。`run_code` 程式自己用 node `fs` 寫檔、用 `child_process` 跑指令時，DSH 紀錄裡沒有那一筆工具呼叫：路徑或指令直接寫在程式碼裡的，事後照樣查（5.0.0 KI-125）；路徑或指令是算出來的就查不到，印 `~ NOTE RUN_CODE_UNSEEN`（不算 ERROR），只有 session 沙箱擋得住。 |
| **N13 回報要附實際輸出** | 在基板 `stop_gate.py` 裡，`dsh_audit.py closeout` 會跑它。6.0.0：看這個對話的事實（改了東西之後有沒有跑過），不看字；沒跑就 FAIL 一次，同一個修改不再擋第二次；真的不用測就在回覆寫 `沒測：<原因>`。 |
| **待送的提醒**（6.0.0，KI-347、KI-359、KI-375） | 基板把提醒放進專案的信箱，由 hook 在下一輪交給 AI；DSH 沒有這種 hook。替代：`dsh_audit.py closeout` 把信箱裡的提醒印成 `REMINDER` 行，總監自己跑這個指令，輸出就是它讀到的工具結果。先印出來，才記成已送達。6.0.0（KI-405）：不靠 closeout 也收得到，`dsh_audit.py checkin` 在開工時跑，`dsh_dispatch.py` 每次派工自己跑一次；上一輪有動手卻沒跑 closeout，也會在這裡說。兩個都沒跑的一輪仍然看不到。這一步在真的 DSH App 裡**未實測**。 |
| **檢查說清楚查了什麼**（6.0.0，KI-348） | `dsh_audit.py guard` 印 `CHECKED`／`NOT_CHECKED`（哪些工具沒有規則在看）；`guard`、`loops`、`reads` 一個對話都沒對到時是 `NOT_RUN`、exit 2，不當成通過。 |
| **N16 沒理由不准停** | 同上：最後回覆說要收工、待辦沒做完、又不是三種合法情況，closeout 就 FAIL，印 NEXT。第二次同一則回覆是 REPEAT，在 Claude Code 只提醒，這裡照樣 FAIL（沒有卡死問題：DSH 本來就不會被它擋住）。 |
| **N17 喚醒鏈** | 同上，重置時間讀不到，所以基板 `stop_gate.py wake` 給 `RESET_AT: UNKNOWN` 和 30 分鐘後的 `WAKE_AT`。喚醒由總監自己用 `schedule_create`（`target: this_session`）在 `WAKE_AT` 排：開始提示詞第 3 點就是使用者事先的明確要求，不再叫使用者自己排（見「額度、重置時間、喚醒」；DSH 認不認這種事先要求**未實測**，不認時的退路也寫在那裡）。 |
| **B7 接點** | 呼叫工具前（`hook_guard.py --hook pre-tool`）、回覆結束（`stop_gate.py --hook stop`）、規則載入（`doctor.py --rules-load-record`）：DSH 都沒有對應事件，本平台不支援。替代：`dsh_guard.py`／`dsh_audit.py guard` 呼叫同一支 `hook_guard` 的函式；`dsh_audit.py closeout` 把最後回覆組成 Stop hook 同款 stdin JSON 餵 `stop_gate.py --hook stop --hook-format json`；規則載入改讀 DSH 自己的指令外掛紀錄（`dsh_doctor.py --rules-load`，`--record-out` 轉成基板格式）。 |
| **N18 只有效能測試排隊** | 照基板 PERF／FUNC 分類。`selftest_deepseek.py` 全部是 FUNC（不量效能），可以和別人一起跑；基板全套 selftest 照基板規矩（拿 dwlock／重工作鎖）。 |
| **預設裝在專案層級** | `install_deepseek.py` 只寫 `<REPO>/DIRECTOR/` 和這個專案自己的 git 設定（推送前檢查）；本變體沒有任何使用者層級的設定要裝（hook 橋沒有接），所以不問要不要裝到使用者層級。 |

## 額度、重置時間、喚醒（R-13、N3、N17；查證結果）

- **額度百分比、重置時間：NOT_AVAILABLE。** DeepSeek API 是預付餘額制。官方 API 文件「Get User Balance」（`GET /user/balance`，api-docs.deepseek.com）只回 `is_available` 和餘額；「Rate Limit」頁只寫併發限制和 429，沒有百分比、視窗或重置時間。DSH 桌面版（本機 0.2.2-rc.5 安裝包）的紀錄只有每一步的 token 數，額度用完時只有「沒有可用餘額，請儲值」的對話框。所以一律 `USAGE_UNKNOWN`／`RESET_AT: UNKNOWN`，每 30 分鐘輪詢，不用猜的數字。
- **排程喚醒：總監自己排（開始提示詞事先要求；未實測）。** 出處同上（本機 0.2.2-rc.5 安裝包 `resources/app.asar` 裡 `dsh-tool-schedule` 的說明）：
  - `schedule_create(title, prompt, rrule, target)` 到點把 `prompt` 當成「使用者送來的排程訊息」送進目標 session；`target: this_session` 就是叫醒總監自己這個 session。桌面版要開著才會到點；停機後只補送最近一次。只有根 session 能用，子代理呼叫會被拒。
  - 工具政策只有一句：「Only create or modify scheduled tasks at the user's explicit request」。開始提示詞第 3 點是使用者自己貼的話，寫明要總監在 `WAKE_AT` 用 `schedule_create` 排喚醒，所以總監照做，不再另外問。
  - 做法：`stop_gate.py wake` 寫好 `WAKE_AT` 後，`schedule_create` 一次（`rrule` 兩行：`DTSTART` = `WAKE_AT`，要寫 UTC 結尾 `Z` 或 `TZID`；`RRULE:FREQ=DAILY;COUNT=1` 是只叫一次；`target: this_session`；`prompt` 寫「讀 DIRECTOR/RESUME_STATE.md 接續」），再用 `schedule_list` 確認並記進 `GUARDS.md`。
  - **未實測**：模型會不會把開始提示詞當成這條政策要的明確要求，要在真的 DSH 帳號跑過才知道（會花 DeepSeek 餘額，本版沒跑）。
  - 5.0.0 查本機的真實紀錄（KI-126）：這台電腦 132 個 DSH session（2026-10-23～12-02）一次 `schedule_*` 呼叫都沒有，所以還是**未實測**，要 PO 在真的 DSH 帳號跑一輪才驗得到（交 PO 最後驗）。跑過後總監自己跑 `python -I -X utf8 <D>/adapters/deepseek/dsh_audit.py wakes`：列出每次 `schedule_*` 呼叫，`schedule_create` 另列 `target`、有沒有 `DTSTART`、是不是只叫一次（`COUNT=1`）、DSH 有沒有拒絕；最後一行 `DSH_WAKES ... schedule_create=0` 就是還沒排過。到點有沒有真的送到，紀錄裡看不出來（`NOT_VERIFIED`），要看那個 session 在 `WAKE_AT` 之後有沒有接著跑。
  - 退路（DSH 不認、或拒絕建立時）：① 用 `ask_user_question` 請使用者在對話回一句「好，幫我排」，這句就是當下的明確要求，再排；② 桌面版到時可能沒開：總監自己跑 `python -I -X utf8 <D>/adapters/deepseek/dsh_wake.py arm --wake-at <WAKE_AT>`，建一次性的系統排程在 `WAKE_AT` 開 DSH（`dsh://open`；只在使用者登入時跑、不存密碼、到點一小時後自己刪；只刪自己記在 `<D>/dsh_wake.json` 的），桌面版一開，`schedule_create` 排的訊息就會送到。開始提示詞第 3 點已同意，不另外問、不請使用者自己設。目前只有 Windows（`schtasks`）；**未實測**：真的系統排程沒在本機建過（測試用假的排程器），到點開 DSH 後訊息有沒有送到也沒試。③ 排程工具不在（`minimal` 預設）時，開 app 也不會自己接續：寫好 `RESUME_STATE.md` 停下，回報裡寫明「下次開對話就接續」；要自動接續得在 DSH 開排程工具（使用者層設定，照開始提示詞第 3 點先列清單問）。
  - 餘額用完不是時間到就會好：儲不儲值、儲多少是 PO 的決定（要付錢，只有 PO 能付；5.0.0 KI-038）。總監在回報的「要你決定的事」只寫一句「DeepSeek 餘額不足，要儲值才能繼續；要不要儲值？」，不寫操作步驟；喚醒只是到時再試。

## 權限（DW6；查證結果）

出處是本機 DSH 桌面版 0.2.2-rc.5 安裝包（`resources/app.asar`）裡各套件的原始碼和說明：
- **沒有拿掉寫檔工具的設定。** `write`／`edit`／shell 工具一直都在。
- **唯讀沙箱：** 檔案沙箱模式 `read-only` 會拒絕所有寫入（`FS_SANDBOX_DENIED`）；權限預設（`permissionPresets.presets`）可以把 `{sandbox: "read-only", approval: "never"}` 設成一組，`approval: "never"` 會自動拒絕每個請求（包括要求放寬沙箱）。子代理繼承父 session 的沙箱設定。
- **限制：** 這是 session 層級的選擇，不是角色；總監也就不能寫自己的 `DIRECTOR/` 狀態檔，跟總監制「總監要寫 RESUME_STATE、決策登記」衝突；shell 指令是否全部受沙箱限制沒有實測（NOT_VERIFIED）。所以預設不用它，改用上面 `DW_SESSION_ROLE=director`＋`dsh_guard`＋事後 `dsh_audit.py guard`，並寫清楚這是勸告式、事後才抓得到。

## hook 橋

DSH 官方有 hook 橋外掛 `@deepseek-ai/dsh-hooks-claude-code`（另有 Codex 版），2026-12-22 查官方 repo `deepseek-ai/deepseek-harness` 的標籤 `dsh-v0.3.0-rc.4`（`packages/experimental/hooks-claude-code/README.md`）：

- 它讀 Claude Code 格式的 hook 設定，接得上開工、使用者送出訊息、呼叫工具前後、停下。呼叫工具前回 exit 2 會真的擋住，理由給模型看得到；停下前可以要求再做一步。
- 官方放在實驗區，寫明不承諾支援。hook 當掉、逾時、設定讀不到時，動作照常執行。
- 要用得先裝外掛，再改使用者層的 `~/.dsh` 設定檔；官方文件沒有寫只對單一專案開的方法。

這一版沒有接：改使用者層設定要使用者同意，而且還沒有在真的 DSH 上跑過（**未實測**）。所以本頁寫的都是不靠 hook 的做法。

## DSH 專屬做法（從舊 `AGENTS_PROJECT_SECTION.md` 搬來）

- **總監和 worker**：總監是 DSH 根 session，PO 的代理人。Worker 是總監用 `subagent` 開的子代理，接 `<D>/orders/WO-*.md`；gate 完成、卡住、要決定時用 `send_message` 送 TASK REPORT 給總監，不直接問 PO。
- **開 worker**：每次先跑 `python -I -X utf8 <D>/adapters/deepseek/dsh_dispatch.py <工單> --prompt <提示詞檔> --repo <REPO>`，印出 `DSH_DISPATCH: GO` 才開，`cwd` 用它開的 worktree；BLOCKED 就照 NEXT 做。
- **待決帳**：DSH 沒有網頁，`DIRECTOR/PENDING_METHOD` 寫 `file`；要 PO 回覆的事先記進 `<D>/PO_PENDING.md`，再用 `ask_user_question` 問。
- **恢復**：壓縮或中斷後先跑 `python -I -X utf8 <D>/tools/resume_inject.py --file <RESUME_STATE.md>`，再照 `docs/06b_on_demand_procedures.md` 恢復。
- **收工**：`python -I -X utf8 <D>/adapters/deepseek/dsh_audit.py closeout --session <總監 session id> --config director_work.json`（也跑 `guard`，只查被檢查的這個 session 和它的子代理，不查以前的 session 和別的專案；`--config` 讓 `runtime.roles.director_may_write` 列的路徑，例如總監自己的 `DIRECTOR/RESUME_STATE.md`，不算總監寫檔；session id 是 DSH 紀錄資料夾 `sessions/<專案>/<session id>/` 的名字，`--session lead` 會比對到每個根 session，只會檢查其中最新一則回覆；FAIL 照 NEXT 做完再收）；`dsh_usage.py --project-dir <REPO> --out <D>/usage.json`；`gate_check.py --final <D>`；要看每一筆危險指令和總監寫檔用 `dsh_audit.py guard`。
- **安全**：push、公開、刪除、付費、帳號、使用者層設定要 PO 核准；這些不靠工具擋，總監一律先問 PO。

## 沿用上游

除了 `VARIANT_SYNC.md` 列的五個覆寫，基板檔全部原樣沿用（`safety_gate.py`、`memory_size_check.py --chain`、`loop_guard.py`、`base_sync_check.py`、`readme_check.py`、`worktree.py`、`_common.py`、`hook_guard.py`、`stop_gate.py`、`lang_check.py`、`usage_line.py`、`round_check.py`、`doctor.py` 等）。DSH 工具呼叫基板那一份，不留第二份。
`dsh_session.py` 的 `--worker-worktree`、`--cwd-check`、`--temp-env`、`--worktree-status` 只印 `MOVED: ... tools/worktree.py ...`，不做事。

## 拿掉（NOT_PORTED）

| 基板功能 | 為什麼 | 少了會怎樣 | 替代 |
|---|---|---|---|
| PreToolUse 派工 hook（R6） | 這一版沒有接 hook（見「hook 橋」） | 不跑 `dsh_dispatch` 也開得了 worker | `dsh_dispatch.py`；事後 `dispatch_check.py --log`、`gate_check.py --match --dispatch-log` exit 非 0 |
| PostToolUse 動作紀錄 hook | 同上 | 沒有即時紀錄 | `dsh_audit.py build` 事後重建 |
| B7 hook 接點（`hook_guard --hook pre-tool`、`stop_gate --hook stop`、`doctor --rules-load-record`） | 這一版沒有接 | 危險指令、總監寫檔、不該收工都不會被即時擋 | `dsh_guard.py`、`dsh_audit.py guard`／`closeout`、`dsh_doctor.py --rules-load`（上表） |
| Claude 專用工具：`setup_project_settings`、`poll_hint`、`context_probe`、`usage_report`、`usage_mix`、`transcript_audit`、`choice_reconcile`、`browser_check`、`tools/container/`；`docs/11`；Claude 範本 | 讀寫 Claude 的設定、紀錄、網頁 | 在 DSH 上不能用 | 上表的 `dsh_*`；檔案照基板留著（逐位元組相同），只是不跑 |

## R6 護欄和已知繞過

`dsh_dispatch.py` 是防手滑，不是安全邊界：
- DSH 不跑它也能呼叫 `subagent`；代理也可以自己跑 `spec_gate.py approve`（Claude Code 有 hook 擋，DSH 沒有）。
- 事後一定查得到：沒有 DISPATCH 行的派工，`dispatch_check.py --log` 和 `gate_check.py --match --dispatch-log` 會 exit 非 0；`dsh_audit.py build` 重建的紀錄裡，每一次 `subagent` 呼叫都有一行。

## 對話核准初衷卡（5.0.0，KI-028）

使用者在 DSH 對話裡說「對，開始做」，總監自己跑一次，不要請使用者貼指令或按任何東西：

    python -I -X utf8 <D>/adapters/deepseek/dsh_approve.py --brief <D>/BRIEF.md --evidence dsh

- 它讀總監（根 session）的 DSH 紀錄，把對話寫成 `brief-history/dsh-chat-<時間>.jsonl`，交給基板 `spec_gate.py approve --from-chat --transcript` 判斷；核准紀錄 `<版次>-<sha256>.approval.json` 另外記 `host: dsh`、讀了哪些 session。
- 只有對話框送出的訊息（`source.kind` 是 `user`、帶 `rpcId`）算使用者的話。模型自己的回覆、別的代理轉述（agent-message）、子代理完成通知、系統塞的提示、外掛訊息、app 自己產生的訊息、worker session 都不算：原話只出現在那些地方時是 `SELF_APPROVAL`／`NO_USER_WORDS`，不寫核准紀錄。
- 不會擋：附圖片一起送的確認、同一專案較早的總監 session 裡說的確認、空白或換行不同的原話。
- 讀不到紀錄（沒有 Node、找不到 session）時印 `DSH_APPROVE: NOT_RUN`；這時基板的 `spec_gate.py approve --from-chat`（不帶 transcript）照樣能記，只是標成 `source=brief verified=false`。
- 驗證狀態：本機真實 DSH 0.2.2 紀錄讀取與核准已驗；DSH 裡由總監在真的專案跑一整輪（WO-18）**未實測**，排程送來的訊息算不算使用者的話也**未實測**（本機紀錄沒有這種訊息）。

## 使用者的同意（6.0.0，KI-372）

使用者在對話裡同意推送、刪分支或刪工作樹時，由總監讀懂他的話並記一次，程式只查事實：那則話是不是使用者自己說的、是不是同一個動作和對象、之後他有沒有再說話。沒有詞表，使用者不用多做任何事。

    python -I -X utf8 <D>/adapters/deepseek/dsh_consent.py messages
    python -I -X utf8 <D>/adapters/deepseek/dsh_consent.py grant --message <訊息編號> -- git push origin main
    python -I -X utf8 <D>/adapters/deepseek/dsh_guard.py --command "git push origin main"

- 有紀錄時 `dsh_guard.py` 印 `NOTE` 和原話、exit 0；別的分支、`--force`、標籤照樣要停。`git reset --hard`、`git clean` 會丟掉東西時，同意過也不放行：先提交存檔點，真的要做由使用者自己執行。沒有紀錄時它寫明下一步是什麼。
- 同意過一次、以後也一樣（`grant --always`）：之後同樣的推送直接照做，不再問使用者。紀錄要對得上 DSH 對話裡登記它的那一次執行（基板 KI-586）：被改過，或那次執行不在對話裡，就停下，總監用同一則訊息重新記一次，不用再問使用者。`dsh_consent.py grant` 單獨跑一次、輸出留完整，跑完才推送。
- 使用者之後又說了別的話：`dsh_guard.py` 列出那幾則，總監讀完用 `dsh_consent.py read --upto <編號> --verdict 沒收回|不同意|不確定` 記一次：沒收回就繼續，不用重問；另外兩種先問他。只有圖片的訊息會寫「只有圖片」，要自己打開看，不能當同意的依據。
- 只有對話框送出的訊息和選擇題的回答算使用者的話；工單、外掛訊息、工具輸出、子代理的話都不算。只有總監記錄和使用：子代理跑 `dsh_consent.py grant` 或自己改紀錄檔，`dsh_guard.py` 叫它停（`DSH_WORKER_RECORD`）；它推送或刪除時拿總監的紀錄也不算數，要回報總監。已經記下的，`dsh_audit.py guard` 列成 `CONSENT_BY_WORKER`。
- 一次同意好幾個版本庫（基板 KI-535，`grant --always … -- scope --repo …`）：要在總監的對話裡先跑 `dsh_consent.py checked …`，推送那一行單獨寫。子代理的紀錄是另一個 session，它跑的 `checked` 這裡對不到，所以由總監自己跑。在 DSH App 裡**未實測**。
- 刪資料庫、儲存區或雲端上的東西（基板 G59，KI-475）一樣記：`grant --message <訊息編號> -- <那一行指令>`，只放行那一行。
- 使用者說收工檢查只要提醒（KI-481）：`grant --always --message <訊息編號> -- stop-gate-remind`，之後 `closeout` 只提醒；`done <G 編號>` 恢復照擋。
- `dsh_audit.py guard` 事後對照：跑了但沒有紀錄的推送或刪除印 `CONSENT_NOT_ON_RECORD`。要對得上，執行前先跑一次 `dsh_guard.py`；先檢查不會用掉那次同意，真的推出去（git 推送前那次檢查）才算用掉。刪檔沒有第二次檢查：檢查過、之後又跑了別的指令，就算用過了。
- 對話抄本放在系統暫存資料夾的 `dw-dsh-chat/`，密鑰先遮掉，每次從 DSH 的紀錄重做；`DW_DSH_CHAT_DIR` 可以換位置。紀錄一段一段讀，不整份放進記憶體（6.0.0，KI-427）：60 MB 的紀錄第一次抄約 8 秒、之後約 1 秒，記憶體約 4 MB；`loops`、`inject`、`build`、`guard`、`closeout` 仍要把要查的那個對話放進記憶體。
- 刪檔案（`grant … --context <你列名字的那則> -- rm a.txt b.txt`）查三件事實：要刪的每個名字都在總監列給他看的那則或他自己的話裡，實際刪的不能多；他的回覆在清單之後；他後來說的話總監讀過。萬用字元照當時符合的檔案算，資料夾照裡面的檔案算，後來多出來的要再問。沒有紀錄時 `dsh_guard.py` 叫你先別刪（G10），並印出搬到回收處的那一行；沒有紀錄就刪了的，`dsh_audit.py guard` 會列出來，暫存資料夾和這個對話自己寫的檔不算。
- 讀不到 DSH 的紀錄時不放行，其他指令照常檢查。檢查程式自己壞掉時印 `HOOK_ERROR`，exit 2：這個指令不要跑，總監也一樣；只是讀取或存檔的指令 exit 1，可以跑。
- **守門沒有回答時不要做。** `dsh_guard.py` 被切斷、逾時、開不起來，或結束碼不是 0、1、2：都不算「可以」，那個動作先不要做，再問一次；還是沒有回答就回報總監。DSH 沒有掛鉤，程式擋不了，這一條靠 AI 照做；只有 `git push` 有 git 那一關，沒查成一律不送出。
- 驗證狀態：用真的 DSH 0.2.2 紀錄（唯讀）和假專案驗過；在 DSH App 裡走一整輪**未實測**。

## 推送前檢查（6.0.0）

DSH 沒有動作前的檢查，git 有：`dsh_push_check.py` 裝成 git 的 pre-push 檢查。AI 發起的推送沒有使用者同意的紀錄就不送出，並寫明原因和下一步。`install_deepseek.py install --execute` 會一起裝，使用者不用做事。

- 只管 AI 發起的推送（DSH 給 AI 的指令視窗都有 `DSH_SESSION_ID`）。使用者在自己的終端機推，不會被擋。
- 專案原本的 pre-push 檢查照跑、照樣算數，不會被蓋掉。git 2.54 以上用專案的 git 設定，完全不動原本的檔案；舊版 git 先跑原本那支，再跑這支。專案把 hook 放在 `.git` 以外的地方而 git 又太舊時不裝，會寫明。
- 改寫遠端歷史的強制推送永遠不放行，由使用者自己推。
- 檢查本身壞掉時，AI 的推送先停並說明原因，使用者的不受影響。
- 不要它：`dsh_push_check.py remove`，之後升級也不會再裝回來；`install` 裝回。

擋不住的，照實寫：

- **掛鉤時限做不到（KI-432）。** DSH 沒有能設時限的掛鉤；git 的 pre-push 也沒有時限，要等檢查跑完才送出。真的卡住時按停止再推一次；檢查自己出錯會停下 AI 的推送並說原因。
- **刪檔和花錢事前擋不住。** 只有 `dsh_guard.py` 自我檢查、DSH 自己的核准視窗，和事後的 `dsh_audit.py guard`；花錢的外掛工具連事後也只列出「沒有規則在看」。
- `git push --no-verify`、用 `gh` 或網頁推、使用者接手操作 AI 開的終端機。

驗證狀態：用真的 git（2.55）和假專案驗過兩種裝法；`DSH_SESSION_ID` 是從本機安裝的 DSH 程式和它自己的說明查到的，在 DSH App 裡推一次**未實測**。

## 基板的提醒怎麼送到（6.0.0，KI-405）

DSH 沒有 hook，所以基板靠 hook 說的話，改由總監自己跑的指令說：`dsh_audit.py checkin`（開工、壓縮後；`dsh_dispatch.py` 每次派工自己跑一次）和 `closeout`（收工）。它們把上次看過之後的工具呼叫交給基板同一批函式判斷，所以判斷只有一份，只是**晚一點說、不會先擋**。checkin 一次列三則，其餘下次列。基板給的每一行都會印，**印出來才記成說過**：輸出中斷或這次沒列到的，下次再說（6.1.0，KI-559）。兩個都沒跑的一輪看不到；下一次 checkin 會說上一輪沒跑。`dw.py health` 在 DSH 會說 hook 一個都沒接，這是事實；提到 `setup_project_settings.py` 的行只和 Claude Code 有關，總監略過。

「假對話」：用真的 DSH 紀錄格式在假專案跑過，沒有在 6.0.0 的 DSH App 裡看過。

| 基板的提醒 | 基板什麼時候說 | 這裡怎麼送 | 狀態 |
|---|---|---|---|
| 接續檔開頭、待辦、時間 | 開新對話、壓縮後 | `AGENTS.md` 的總監段落要它先讀 `RESUME_STATE`；checkin | 假對話 |
| 換手清單對不起來（B14，`handoff.py takeover`） | 開新對話 | checkin | 假對話 |
| 保管的提醒（要求清單、專案檢查、額度等，`notices.py`） | 工具呼叫前後 | checkin、closeout，印出來才記成說過 | 假對話 |
| 寫檔、派工、寄訊息、背景指令的提醒（H-178M、H-179、H-181、H-182、H-183、H-186、H-403、H-405、H-420、H-455、PO_FILE、TODO、TODO_INLINE、PLAN、LOG_TIME） | 工具呼叫前後 | 同上 | 假對話，逐種跑過（PLAN、LOG_TIME 和 TODO 走同一條路） |
| 「現成的」清單和之後的一行提醒（H-559，6.1.0） | 要做新腳本、新表格、計畫或派工之前 | 同上，整份印、一段對話一次；新不新看 DSH 寫檔工具回的 `Created file`，指令寫的看 git 第一次提交的時間 | 假對話；第一支寫完才看得到，下一支之前就有了 |
| 他說過的話、專案裡已經有的（H-544、H-529，附帶 H-545 的一句） | 派工、寫規則和工單之前 | 同上 | 假對話 |
| 他這次說的和以前糾正過的很像（H-343、H-544） | 使用者說話時 | checkin，還沒動手寫檔或派工之前跑才會說 | 假對話 |
| 動工具前說的那句：語言不對、日期沒有來源（H-355、H-400） | 工具呼叫後 | checkin、closeout，逐句看動工具前說的話 | 假對話 |
| 一直看同一份 log、乾等（`poll_hint.py`，KI-426） | 工具呼叫後 | 同上；背景工作的 `job_output` 也算 | 假對話 |
| 外來文字像指令（`inject_scan.py`） | 工具呼叫後 | 同上；要查整份紀錄用 `dsh_audit.py inject` | 假對話；讀到的當下不會提醒 |
| 核准過的同一件事不重問（H-185、H-185S） | 工具呼叫前 | 同上；推送和刪除在 `dsh_guard.py` 當下就說 | 假對話 |
| 回合結束的提醒（H-176、H-177、H-386、H-405、H-522、`stop_gate.py`、`lang_check.py`） | 回合結束 | closeout；沒跑的下一次 checkin 說 | 假對話 |
| 背景工作有結果了，跟使用者說一句（H-186 的另一半） | 平台通知工作完成時 | DSH 的完成通知不經過 DW 的程式；總監照常駐規則自己說 | 做不到（沒有這個時機） |
| 動手前先停一次：和他說過的相反、已經有很像的、一樣的工作交辦過、問他之前先想更好的做法（H-540、H-542、H-543、H-545，6.1.0） | 工具呼叫前 | DSH 沒有動作前的掛鉤，這幾項不會跑，做完再說也來不及；一樣的工作由派工前檢查（`dsh_dispatch.py`）看 | 做不到（要即時） |
| 派工前檢查（做過了沒、撞號、送審先寫結論，`dispatch_check.py`） | 派工前 | `dsh_dispatch.py` | 假對話 |
| 額度停止線、暫停（`usage_line.py`、`pause_ctl.py`） | 工具呼叫前 | `dsh_dispatch.py` 當下停；`dsh_guard.py` 印 BLOCK | 假對話；DeepSeek 沒有百分比，額度線實際上讀不到 |
| 同一個工具打轉（`loop_guard.py`） | 工具呼叫前 | `dsh_audit.py loops`，自己跑 | 假對話 |
| 只有總監才能開新對話（H-178S） | 開新對話前 | 沒有開新對話的工具 | 不適用 |
| 工作線做太久沒回報（KI-425） | 子代理呼叫工具前 | DSH 沒有子代理動手前的時機；子代理是另一份紀錄，由總監看 `list_agents` 和它的 `RESUME_STATE` | 做不到（要即時） |
| 動手前先擋（危險指令、總監寫檔、刪檔、花錢） | 工具呼叫前 | 只有 AI 發起的 `git push` 由 git 擋；其他靠 `dsh_guard.py` 自我檢查和事後 `dsh_audit.py guard` | 做不到（平台沒有動作前的檢查；見「hook 橋」） |

## 停下失控的工作線（5.0.0，KI-030）

DSH 沒有中斷或封存子代理的工具，`job_kill` 只停背景工作。失控的工作線由總監自己停，PO 不用到 GUI 操作：

```text
python -I -X utf8 <D>/adapters/deepseek/dsh_stop.py WO-012 --worktree <那條工作線的 worktree> [--pause] [--dry-run]
```

1. 結束在那個 worktree 跑的程式：命令列寫到那個資料夾（不會誤中名字更長的資料夾），或裝了 psutil 時工作資料夾在裡面的，整棵程式樹交給基板 `tools/pause_ctl.py stop` 結束、確認真的沒了、記在 `<D>/stop_tree.log`。總監自己這條指令和它上面的程式不會被結束。
2. 讀那條工作線的 session 紀錄，列出還沒結束的背景工作，印成 `NEXT: job_kill(...)`，總監照著呼叫。
3. 印出 `NEXT: send_message`：請它停下、寫 `RESUME_STATE.md`、等。
4. `--pause` 再打開暫停旗標（基板 `pause_ctl.py on`）：`dsh_dispatch` 不再開新工作線、`dsh_guard` 對每個指令都印 BLOCK，直到 `pause_ctl.py off`（`dsh_guard` 是自我檢查，DSH 本身不會攔指令）。會連帶停住其他工作線，只在它不聽訊息時用。
5. 記一行 `STOP_WORKER` 在 `<D>/DIRECTOR_LOG.md`。`--dry-run` 只列出會停什麼。

最後一行 `DSH_STOP: DONE|REMAINING|DRY_RUN|NOT_RUN`；有程式停不掉時 exit 1。做不到的事照實寫：子代理的模型迴圈本身沒有工具能停，DSH 也不會照暫停旗標攔它的指令；能做的是停掉它的程式和背景工作、傳訊息、開暫停旗標。它若還繼續動，照實回報。

驗證狀態：本機用假的 worktree 與真的程式驗過（只停對的程式、名字相近的不動、背景工作清單、暫停旗標）；**未實測**：在 DSH 裡對真的失控子代理跑一次。

## 版本

本資料夾和 repo 同版：`VERSION` 是 `6.1.1+ds.16`，`BASE_VERSION` 是 `6.1.1`。新發行照基板 4.0.0 的寫法 `<BASE_VERSION>+ds.<N>`；已發布的舊版（例如 `3.0.0-ds.8`）照舊，工具照讀。`3.0.0-ds.9` 沒有發行。改了什麼看根目錄 `CHANGELOG.md`。
