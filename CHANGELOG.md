# CHANGELOG（dshdw：DIRECTOR-WORK 的 DeepSeek Harness 版）

這是變體自己的紀錄。版號在 `VERSION`（變體版號＝上游版號＋`+ds.N`；4.0.0 以前發的版本是 `-ds.N`），帶著的基板版號在 `BASE_VERSION`，基板的完整 CHANGELOG 逐位元組放在 `CHANGELOG-upstream.md`。升級時兩份都讀：基板的「遷移」照做，再照這份做變體自己的步驟。版號規則（MAJOR／MINOR／PATCH）和基板相同。

**序號只往上加**（PO 2026-11-28）：`ds.N` 接著上一版，基板換版也不歸 1（2.6.0-ds.7 的下一版是 3.0.0-ds.8，不是 3.0.0-ds.1）。`adapters/deepseek/ds_version.py check` 驗這條，`release_ds.py` 發版前先跑它。2.6.0-ds.7 以前的紀錄照原樣留在下面；那時的 `CHANGELOG-upstream.md` 是 DW 2.x 的拷貝，現在換成基板 3.0.0 的。

## 6.2.0+ds.17 — 2027-01-02

跟到基板 DIRECTOR-WORK 6.2.0（commit `5938a95a8dad3085f4fec380bbeb46406a59651c`），接著 6.1.1+ds.16。MINOR：不再會丟紀錄，少誤擋、少重複提醒，補上刪檔、送出密碼檔和跳過提交檢查的漏洞。舊專案換上就能用。

對齊初衷：初衷 5（成品要真的對：看做過什麼，不看說了什麼）；使用者不用多做事。永久刪除和密碼外流的檢查只變嚴；放寬的有兩處：自己剛做的測試輸出可以搬到回收處（救得回來）、查看 git 設定不算改推送位置。

| 上游項目 | 怎麼處理（沿用／改寫／不做） | 理由 |
|---|---|---|
| 基板 6.2.0 的檔案 | 沿用 | 逐位元組相同，由 `base_sync_check --strict` 核對 |

- 這一版只跟著基板走，平台自己的程式沒有改。DeepSeek Harness 沒有掛鉤，危險動作照舊先跑 `dsh_guard.py`；新的刪檔、密碼檔和跳過檢查的判斷，在那裡一樣生效。
- `adapters/deepseek/README.md` 只換版號。`START.md` 刪掉重複的兩句，每個新對話要讀的比較少。
- 規則文字跟著基板改：`templates/AGENTS.md`、`adapters/deepseek/AGENTS_PROJECT_SECTION.md` 的第一個動作是 `dw.py start`；`docs/06b_on_demand_procedures.md`、`docs/15_upgrading.md` 寫收尾檢查只看做過什麼；檢查規則加了 G60（密碼檔送出去）和 G61（跳過檢查）。
- 其他的改動在基板，這一版一樣有：收尾檢查和派工檢查不再從用字猜意思、四種會溜過去的刪檔寫法、密碼檔要離開電腦時先問、跳過提交前檢查時先問、紀錄不再互相蓋掉、每半小時的清單重查改在背景。全文見 `CHANGELOG-upstream.md` 的 6.2.0。

### 延後

- 沒有（已知問題總表沒有未結的列）。

## 6.1.1+ds.16 — 2026-12-29

跟到基板 DIRECTOR-WORK 6.1.1（commit `9492611103de0adf1fb24b1a209dc26e21becdc0`），接著 6.1.0+ds.15。PATCH：收工檢查少打斷你，守門答完一定會結束，自測少跑重複的部分。守門擋什麼、放什麼，還有同意和刪檔的規則都沒有改。基板的改動見 `CHANGELOG-upstream.md` 的 6.1.1 段。

| 上游項目 | 怎麼處理（沿用／改寫／不做） | 理由 |
|---|---|---|
| 基板 6.1.1 的檔案 | 沿用 | 逐位元組相同，由 `base_sync_check --strict` 核對 |

- KI-637：`dsh_audit.py` 的 checkin 和 closeout 在專案以外的資料夾執行、又沒給 `--config` 時，以前讀到空的信箱、說沒有事；現在讀對話所屬專案的那一份。
- KI-638：DeepSeek Harness 的紀錄不寫背景程式什麼時候結束，所以這一版維持以前的做法：東西改完、只在背景開始驗證，收工照樣停一次。看不到就當成沒驗證，不猜。
- KI-639：專案自己的檢查給的提醒，同一句在一段對話只說一次。判斷用基板的，這裡實際經過 `dsh_audit.py closeout`  試過。
- KI-643：守門到了時限，給完答案一定會結束。判斷和基板同一支，擋什麼、放什麼不變。
- KI-605：這個版本的雲端測試不再重跑和基板相同、已經全綠的部分；少多少時間還沒有量到。
- KI-631、KI-632、KI-633、KI-634：會因為電腦忙而忽紅忽綠的測試，改成不看時間。
- KI-642：這個平台自己的雲端測試也可以手動開始：平常和推送一樣，已經全綠的同一批檔案不重跑；要全部跑就加 `-f everything=true`。
- `adapters/deepseek/KEPT.json` 改從 6.1.0+ds.15 起算；更早換了什麼，看標籤 `v6.1.0+ds.15` 的那一份。

對齊初衷：使用者不用多做事（同樣的提醒不重複）；初衷 5（成品要真的對：還沒驗證完的不當成做完）。

### 規則檔改動

- `adapters/deepseek/README.md`〈adapters/deepseek：DeepSeek Harness 轉接層〉、〈版本〉：只更新版本號（6.1.0+ds.15 換成 6.1.1+ds.16），規則文字沒有改。

對齊初衷：使用者不用多做事（照文件看到的版本就是裝好的版本）；初衷 5（成品要真的對：文件和程式的版本一致）。

### 延後

- 沒有（已知問題總表沒有未結的列）。

## 6.1.0+ds.15 — 2026-12-28

跟到基板 DIRECTOR-WORK 6.1.0（commit `42a1b531a9e2fe7a384b33717fd4da26b5190e25`）。MINOR：和基板 6.1.0 同一個理由，內容見 `CHANGELOG-upstream.md` 的 6.1.0 段；這裡只寫 DeepSeek Harness 版自己的部分。

| 上游項目 | 怎麼處理（沿用／改寫／不做） | 理由 |
|---|---|---|
| 基板 6.1.0 的檔案 | 沿用 | 逐位元組相同，由 `base_sync_check --strict` 核對 |
| KI-527（README 重做、`START.md`） | 改寫 | 版面和圖用基板那一套；DeepSeek Harness 的名稱、安裝、實際攔得到什麼寫在 `README_REPO.json` |

- KI-527：`README.md`（中文）、`README.en.md`（英文）改成給人看的介紹頁，先貼提示詞、後看圖，前半給第一次用的人，後半給專業使用者；DeepSeek Harness 上誰把關、哪些由程式停下，寫在後半第 4、5 節，每一句都對得到測試。
- KI-527：給 AI 讀的內容（選版本、這個平台的安裝和讀法、檔案地圖）搬到 `START.md`；維護用的段落搬到 `VARIANT_SYNC.md`。
- KI-563：`dsh_guard.py` 看得懂寫在同一行的 Python：用它讀密碼或金鑰檔，和 `cat .env` 一樣回 exit 2。判斷用基板那一份，這裡不另寫。
- KI-535：`dsh_guard.py` 和 git 推送前的檢查把工具名稱、整行指令、資料夾和對話都交給基板；以前少了前兩樣，「一次同意好幾個版本庫」在這裡永遠不算數。
- KI-586：同意要對得上 DSH 對話裡登記它的那一次執行才算。說過「以後也一樣」的推送照做、不再問；紀錄被改成別的分支，`dsh_guard.py` 和 git 推送前的檢查都停下，總監用同一則訊息重新記一次，不用再問使用者。
- KI-587、KI-589：標成總監的對話，登記過的推送在 `dsh_guard.py` 也能過，沒登記的照停；`git subtree push` 也算推送。判斷用基板的。
- KI-598：用連結資料夾或 Windows 短檔名開專案，保護和提醒跟平常一樣；刪檔看東西真正在哪裡，Git Bash 的 `/tmp` 和 `/c/` 寫法也算。判斷用基板的，`dsh_guard.py` 直接跟著變。
- KI-601：對話很長時，查「這個同意用過沒有」只拆提到那個動作的幾行，不再把整段對話拆開來讀（200 MB 的對話從 1.5 秒變成 1.0 秒）；查得到的一樣多，外掛工具的同意照舊整段查。
- KI-604：同意發版（`gh release create`）後，在專案的哪個子資料夾登記都算，`dsh_guard.py` 不再又停一次；放在裡面的另一個版本庫、別的專案照樣停。
- KI-538：使用者只傳圖片、沒打字的訊息不再漏掉：總監會看到「只有圖片，要自己打開看」。
- 收工檢查沒有話要說時，基板現在不印字；`dsh_audit.py closeout` 和 `checkin` 把它當通過，不再說「沒查成」。沒有任何輸出但結束碼不是 0 的，照舊當沒查成。讀不到額度時，喚醒的提醒改在下一次收工檢查說，DSH 上怎麼排喚醒的那一行跟著一起印。
- 守門沒有回答（逾時、開不起來、結束碼不認得）就不要做：寫進常駐規則、`README.md`、`DSH_OPERATIONS.md` 和 `dsh_guard.py --help`。DSH 沒有掛鉤，這一條程式擋不了。
- KI-559：做新東西之前給的「現成的」清單，在 DSH 上被記成給過、卻沒有印出來。現在基板給的每一行提醒 `dsh_audit.py closeout` 和 `checkin` 都會印，印出來才記成說過，中斷或沒列到的下次再說；清單整份印、一段對話一次。同一個原因漏掉的一起補上：派工前的檢查和「已經有」的提醒（H-405、H-529、H-544）、動工具前說的話（H-355、H-400）、總監自己改檔（H-455）、他以前糾正過同一件事（H-343）。專案用 Windows 短檔名或資料夾連結開的，提醒一樣送得到。哪些送得到、哪些做不到，見 `adapters/deepseek/README.md` 的表。
- KI-560：DSH 沒有掛鉤，`doctor.py` 卻說「6 個時機接了 0 個」，還給 Claude Code 的接法。現在寫出這裡真的有的檢查（git 推送前那一關），不叫人去接不存在的東西（這一處已收進基板）。
- `KEPT.json` 改從 6.0.1+ds.14 起算，寫明 README 每一節搬到哪裡。
- KI-623：`dsh_audit.py closeout` 查到還有事沒做完，但「哪些提醒說過了」的紀錄寫不進去時，整支程式當掉，看不到為什麼不能收工。這是 6.1.0 開發中才有的錯，6.0.1+ds.14 沒有。現在理由一定印出來，也會說是哪一個檔寫不進去。DSH 沒有掛鉤，這一項只會提醒代理，本來就擋不住收工。
- 基板同時修了五種「小事出錯，該擋的就放過」（KI-621、KI-624、KI-625、KI-626、KI-628），這一版一起有，見 `CHANGELOG-upstream.md`。

### 發版前實測

- 真的 DeepSeek Harness（DeepSeek-V4.1-Flash-1214，力道高）各跑一次兩件小事。「幫我設計一套檢查流程」：沿用規則包現成的檢查，最後一則寫清楚結果，還主動指出「第一關可以玩」不成立；花 9.4 分鐘、74 步。「玩家抱怨存檔弄丟」：自己提出過關時自動存、隨時可以手動存，並做完核心；但 39 分鐘還沒收尾，由人停掉，所以「最後有沒有主動說進度」沒量到。兩件被停 0 次，有一則事後誤報（KI-613）。費用照官方尖峰價估，兩件合計約 1 美元，不是帳單。每件只跑一次，只能說做得到，不能說 6.1.0 比 6.0.1 好。

### 已知限制

- 小事也會走很重的流程：上面第二件事 39 分鐘才做完第一張工單，中間沒有回報進度（KI-614）。趕時間時可以直接說「先做完第一步就停下來回報」。
- DSH 沒有掛鉤，除了 git 推送前那一關，危險動作要靠代理自己先跑 `dsh_guard.py`。175 條危險指令逐條問它，沒有全擋：預設停下 82 條，「全擋」設定停下 107 條（161 條裡，另外 14 條在 DSH 上不適用）。例如用 `curl` 把 `.env` 傳出去、`git commit --no-verify`、`docker system prune`、`git checkout -- 檔案` 都沒擋到（KI-611）。跟 6.0.1 比沒有變鬆（「全擋」那時是 100 條）。平常的 18 條，「全擋」停 1 條（沒寫名字的 `git stash`）。
- 守門是防手滑，不是安全邊界：它看的是 AI 送出的指令，AI 用程式改檔、或改掉守門自己的設定，它擋不完。真的要擋，請用 DeepSeek Harness 自己的權限設定和沙箱。
- 自己剛開的測試工作樹要收掉時，還是會先問你；基板寫的「不用問」在這一版還沒有生效（KI-610）。
- 總監把檢查輸出寫到專案規則指定的 `out/` 時，`dsh_audit.py` 仍會記成總監越界，收工檢查會一直失敗（KI-613）。
- 工單的檔案清單寫成「`檔名`（全形括號的註解）」時，`scope_check.py` 會把範圍內的檔說成超出範圍（KI-616）。

### 規則檔改動

- `AGENTS_PROJECT_SECTION.md`：總監制段落照基板 6.1.0 重做；DSH 那一行加「危險動作前跑 `dsh_guard.py`，沒回答就不做」，其他字縮短，讓開場必讀留 2 KB 空間。
- `adapters/deepseek/README.md`：檢查壞掉時總監也不跑（以前寫「總監自己決定」，和程式不一致）；後來的話改記「沒收回、不同意、不確定」。
- `adapters/deepseek/DSH_USER_GUIDE.md`：貼提示詞的步驟改成打開 `README.md` 複製；排程喚醒對到提示詞第 3 點。
- 基板的規則檔照基板 6.1.0 換過（沿用，一字不差），每一份改了什麼看 `CHANGELOG-upstream.md` 的〈規則檔改動〉：`docs/01`、`docs/02`、`docs/03`、`docs/04`、`docs/05`、`docs/06b`、`docs/07`、`docs/08`、`docs/09`、`docs/10`、`docs/11`、`docs/12`、`docs/12a`、`docs/13`、`docs/14`、`docs/15`、`templates/AGENTS.md`、`tools/guard_rules.json`。

### 延後

- 做小事走輕一點的流程（KI-614）、兩種誤報（KI-613、KI-616）、沒擋到的手滑指令（KI-611）和收掉自己的測試工作樹（KI-610），下一版做。

對齊初衷：使用者不用多做事（貼一段話就開始，AI 自己選版本）；初衷 5（成品要真的對：沒測過的寫沒測）。

## 6.0.1+ds.14 — 2026-12-27

跟上基板 DIRECTOR-WORK 6.0.1（commit `78ba126da4161363771bdaf3563fa0b8add3dfe7`）。PATCH：雲端測試瘦身，發版會停下的事都在推送之前先問。基板的改動見 `CHANGELOG-upstream.md` 的 6.0.1 段；dsh 自己的部分是雲端測試（KI-506）和發版（KI-507）。

| 上游項目 | 怎麼處理（沿用／改寫／不做） | 理由 |
|---|---|---|
| 基板 6.0.1 的檔案（KI-480、KI-498～503、KI-505、KI-508、KI-509、KI-514、KI-518～520） | 沿用 | 逐位元組相同，`base_sync_check --strict` 是 PASS |

- KI-499：這個版本的雲端測試只跑看得到自己檔案的組，其餘由檔案相同、全綠的基板那一輪證明，紀錄裡有連結；看不出來的照舊全跑。推到 main 的同一份檔不再跑一次。
- KI-506：dsh 自己的雲端測試（`deepseek-adapter.yml`）推到 main 時，同一份檔在候選輪跑滿所有機器而且全綠，就不再跑一次，紀錄裡留那一輪的連結；仍開一台機器查檔案以外的事（基板的標籤是不是同一個提交）。只跑一部分機器的分支輪不算數，看不出來就照舊全跑。怎麼算「同一份檔、全綠」用的是基板的判斷。推標籤不再另跑一次。
- KI-507：`release_ds.py` 不再在使用者的電腦上重跑整套 dsh 測試。GitHub 上同一個提交最新的一輪在所有機器上跑過而且全綠，就採用並印出連結；沒有、紅的或看不出來，就說明缺什麼並停下。加 `--tests-here` 才在本機跑（同一個選項也交給基板的 `release.py`）。
- KI-514：`dsh_audit.py closeout` 的語言檢查只提醒、不再讓收工變成 FAIL，說明檔跟著改。KI-509：平台測試改成收回後用新的一句話登記。
- `adapters/deepseek/KEPT.json` 改從 6.0.0+ds.13 起算；從 5.1.0 到 6.0.0 換了什麼，看標籤 `v6.0.0+ds.13` 的那一份。

### 規則檔改動

- `docs/07_quality_gates.md`（基板 KI-502）：發版時看不到雲端綠燈就停，加 `--tests-here` 才在本機跑。
- `adapters/deepseek/README.md`：只更新標題和「版本」那一段的版本號，規則文字沒有改。

對齊初衷：初衷 5（成品要真的對：少跑的每一組都指得出哪一輪證明過，看不出來就全跑）；使用者不用多做事（發版不再佔住他的電腦幾小時）。

### 延後

- 工具裡還有一些地方靠字詞猜意思（例如交件和派工的用字），下一版改成程式只查事實、意思由模型讀（KI-515）。
- 「只提醒」模式（`--guard-mode remind`）仍會停下先問的六件事（KI-504）。
- 6.0.0 那一段列的其他已知限制照舊。

## 6.0.0+ds.13 — 2026-12-26

跟上基板 DIRECTOR-WORK 6.0.0（commit `469218b`）。MAJOR 跟著基板；修實際專案用 5.1.0 時遇到的問題，沒有新的必填欄位。基板的改動見 `CHANGELOG-upstream.md` 的 6.0.0 段；這裡只寫 dsh 自己的部分。

| 上游項目 | 怎麼處理（沿用／改寫／不做） | 理由 |
|---|---|---|
| 基板 6.0.0 的檔案（KI-340～491） | 沿用 | 逐位元組相同，`base_sync_check --strict` 是 PASS |
| KI-351、KI-372（使用者的同意） | 改寫 | DSH 的對話紀錄格式不同，由 `dsh_consent.py` 抄成基板讀得懂的一份，判斷照用基板 `consent.py` |
| KI-359、KI-347、KI-375（提醒送到總監） | 改寫 | DSH 沒有能把提醒交給 AI 的 hook，改由 `dsh_audit.py closeout` 印出來 |
| KI-348（檢查說清楚查了什麼） | 改寫 | `dsh_audit.py` 自己的檢查也照做 |
| KI-409（暫停旗標的檔名） | 沿用 | 問基板 `pause_ctl.flag_of`，dsh 不另外寫一份 |
| KI-383（git 沒回答不等於沒有） | 改寫 | `dsh_guard.py` 不放行並請總監再跑一次；`dsh_audit.py guard` 寫明這個呼叫沒查到，不說成沒有同意紀錄 |

| KI-418（工作線不能替使用者同意） | 改寫 | 判斷用基板的；DSH 沒有「子代理編號」的 hook 欄位，由對話紀錄認出是不是工作線 |
| KI-427（大檔不整份讀） | 改寫 | DSH 的紀錄是壓縮檔，`dsh_session.py` 自己一段一段讀 |
| KI-404（看字下結論的地方） | 改寫 | 只剩字的判斷改成請總監讀，看得到事實的改看事實 |
| KI-405、KI-426、KI-394（動手前後的提醒、輪詢、換手清單） | 改寫 | 沒有 hook，由 `checkin`、`closeout` 把呼叫交給基板同一批函式，晚一點說 |

### 新增

- `dsh_audit.py checkin`、`closeout` 補說基板在每次工具呼叫前後說的提醒：紀錄檔寫了還沒到的時間、交辦沒寫語言或工單、一直看同一份 log、讀到的網頁裡有像指令的字、換手清單對不起來。每則說一次；一般的工作不會多出提醒。哪個提醒怎麼送到，見 `adapters/deepseek/README.md`「基板的提醒怎麼送到」。
- `dsh_dispatch.py --light "<原因>"`：工單的 HEAVY_RESOURCE 有字但總監讀過其實不重時用。
- `install_deepseek.py rollback --to <專案>/DIRECTOR --execute`（KI-422）：一行把工具和 DSH 轉接層一起換回上一版，拿掉舊版沒有的推送前檢查，專案的檔案都留著；中途斷掉再跑同一行就會做完。
- `adapters/deepseek/KEPT.json`：上一版有的東西各去了哪裡。
- `VARIANT.json` 的 `hook_files`、`agent_tools`：健康檢查和退回時照實說這個平台沒有掛鉤檔，不再把 Claude 的設定當成 DSH 的；也認得 `subagent` 的交辦內容。
- `VARIANT.json` 的 `compact_window`：DSH 自己壓縮對話，升級時不再問要不要改 DW 的壓縮門檻（KI-360）。
- `VARIANT.json` 的 `consent_command`、`rollback_command`：基板的說明直接印 `dsh_consent.py`，升級完只印一行退回指令，工具和 DSH 的部分一起退（KI-418、KI-422）。
- `dsh_audit.py checkin`（KI-405）：開工、壓縮後和每次派工時印出等著給總監的提醒，不必等到收工。一次最多三則，急的在前，其餘寫還有幾則和全文在哪個檔，下一次再列。上一輪有動手卻沒跑收工檢查，也會說。`dsh_dispatch.py` 會自己跑它，只提醒，不擋派工。
- `dsh_dispatch.py` 派工時也跑基板 `dispatch_check.py`（KI-405）：東西已經做過、工單撞號、有類似的工作還沒做完、送審訊息先寫了結論，會在派出前說。
- `dsh_audit.py guard`、`closeout` 列出專案暫停期間寫的檔和跑的指令（`RAN_WHILE_PAUSED`，KI-409），只提醒。
- `dsh_consent.py`（KI-372）：總監用它找使用者說的話、記錄同意、讀過後來的話。它自己找目前的對話，讀 DSH 的紀錄，抄本先遮掉密鑰。

- `dsh_push_check.py`：git 的推送前檢查。AI 發起的推送沒有使用者同意的紀錄就不送出；使用者自己推、專案原本的 pre-push 檢查都照舊。`install_deepseek.py install --execute` 一起裝，`--no-push-check` 不裝，`dsh_push_check.py remove` 拿掉。刪檔和花錢事前仍然擋不住。
- `dsh_consent.py grant` 可以記刪檔的同意（KI-372）：要刪的逐項在總監列給使用者看的那則裡、實際刪的不能多、他的回覆在清單之後、後來說的話讀過。

### 行為改變

- 推送前檢查（`dsh_push_check.py`）和 `dsh_audit.py closeout --message-file -` 讀到開頭有位元組順序記號（BOM）或 UTF-16 的內容照樣讀得懂（基板 KI-018）。推送來源的名字裡有空格、或讀不懂的一行，AI 的推送都會停，不會沒查就送出。
- `dsh_guard.py` 只是先問，不會用掉使用者只給一次的同意；git 推送前那次檢查才算用掉（KI-372）。
- `git reset --hard`、`git clean` 會丟掉東西時，使用者同意過也不放行，和 5.1.0 一樣；先提交存檔點，真的要做由使用者自己執行。
- `dsh_audit.py closeout`：回覆說做完了、貼的輸出卻不是這個對話裡任何工具跑出來的，FAIL 一次（基板 N13）。很長的輸出在抄本裡會省略中段，貼的是中段那幾行也認得，不會誤擋。
- `dsh_guard.py`：有同意紀錄的刪檔放行，只放行清單上的；沒有紀錄照樣提醒，並寫明缺什麼。以前不管使用者說過什麼都一樣提醒。
- `dsh_audit.py guard`：沒有紀錄就刪掉的檔案也列成 `CONSENT_NOT_ON_RECORD`，暫存資料夾和這個對話自己寫的檔不算。
- `dsh_guard.py`：專案暫停時自己找到旗標，寫檔和執行都是 BLOCK、exit 2，在子資料夾和 worker 的 worktree 也一樣（KI-409）。以前要自己帶 `--pause-flag`，沒帶就照樣放行。讀檔、`git status`、`git add`、`git commit`、寫 `RESUME_STATE.md`、DW 自己的檢查在暫停時改成放行，以前帶了旗標就全部拒絕。
- `dsh_dispatch.py`、`dsh_audit.py`：輸出太長時寫明還有幾行、全文在哪個檔；寫不了檔就全部印出來（KI-405）。以前直接截掉，沒有說。
- `dsh_audit.py closeout`：基板檢查給的提醒不管開頭是什麼都留著，以前只留特定開頭的行（KI-405）。
- `dsh_guard.py`：讀不到對話紀錄時印出原因（KI-405）。以前原因只寫在錯誤輸出。
- `dsh_guard.py`：使用者同意並記錄過的推送、刪分支、刪工作樹放行，只放行那一個動作和對象；沒有紀錄時寫明總監下一步做什麼。以前不管使用者說過什麼都一樣提醒。
- `dsh_guard.py`：檢查程式自己壞掉時印 `HOOK_ERROR`，worker 不跑這個指令，總監自己決定；下一個指令照常檢查。以前是一段 Python 錯誤訊息。
- `dsh_audit.py closeout`：把專案信箱裡等著的提醒印成 `REMINDER` 行（已生效的要求其實沒開、使用者後來又說的話），印出來之後才記成已送達。以前從來沒有讀這個信箱。
- `dsh_audit.py closeout`：N13 改看事實。改了東西之後沒有跑過任何檢查就 FAIL 一次，同一個修改不擋第二次；不用測就寫 `沒測：<原因>`。以前看回覆裡有沒有「完成」這類字。
- 工作線不能用、也不能記使用者的同意（KI-418）：`dsh_guard.py` 對工作線的推送和刪除不認紀錄，跑 `dsh_consent.py grant` 或自己寫紀錄檔會叫它停（`DSH_WORKER_RECORD`）。以前只要有紀錄，工作線也能用。
- `dsh_guard.py`：沒有同意紀錄的推送、刪檔、刪分支、公開發版、讀密鑰是 exit 2（不要跑），以前是 exit 1（提醒）；結束碼 0、1、2 的意思寫進說明。
- `dsh_guard.py` 的刪檔同意改用基板 `consent.py` 的判斷，自己那一份拿掉。
- `dsh_session.py`：對話紀錄寫到一半或被截斷時一定會說（KI-427）。有些 Node（實測 22.22.2、24.14.1）解壓被截斷的一段不報錯，以前就沒有提醒；現在照每一段自己寫的長度判斷，不看 Node 有沒有報錯。中間有一段壞掉時只跳過那一段並說明，以前後面全部讀不到。
- `dsh_consent.py`：對話紀錄中間有讀不到的部分時，同意不算數（使用者可能就在那裡說了不要），原因會印出來。
- 很長的對話紀錄一段一段讀（KI-427）：60 MB 的紀錄約用 4 MB 記憶體，以前整份放進去。
- `verify_dsh_run.py` 的 D07、D09：指令真的跑過才算；只是提到那些字是 SKIP，請總監讀。
- `dsh_setup_check.py`：待決問題裡寫 `<canvas>` 這類字不再被當成沒填；只有範本留下的空白才算（KI-404）。
- `dsh_audit.py guard`：印出查了幾項、哪些工具沒有規則在看；跑了但沒有同意紀錄的推送和刪除會列出來；子代理自己記錄使用者的同意是 ERROR；一個呼叫檢查出錯時其他的照查。
- `dsh_audit.py guard`、`loops`、`reads`：一個對話都沒對到時是 `NOT_RUN`、exit 2。以前是 exit 0，看起來像通過。
- `dsh_approve.py`：抄給基板的對話寫明哪幾句是使用者自己送的（基板 KI-018 沒寫就記成未核對）。只有 DSH 紀錄標明是對話框送出的才算。
- `dsh_approve.py`：多 `--read N`；使用者說的比初衷卡的原話多時，先讓總監讀完再核准。
- `dsh_consent.py`：很長的對話再抄一次時，只有新的和有密鑰的行要重新遮；11 MB 的紀錄從約 12 秒降到約 3 秒（第一次仍要約 11 秒）。每一行每次都跟 DSH 的紀錄比對，抄本被改過會重做。
- `dsh_session.py`：電腦很忙時，找 Node 的等待從 20 秒放寬到 120 秒，不再誤說讀不到對話紀錄。
- `dsh_dispatch.py`：基板工具輸出中段的提醒（例如這個東西以前做過，KI-340）不再被截掉；沒核准時的說明改成總監自己跑 `dsh_approve.py`。

### 規則檔改動

- `adapters/deepseek/README.md`、`adapters/deepseek/DSH_OPERATIONS.md`、`adapters/deepseek/DSH_USER_GUIDE.md`：使用者的同意怎麼記、`REMINDER` 行要處理、N13 看事實、功能開關由總監填一次。
- 基板的規則檔改動（和 `CHANGELOG-upstream.md` 6.0.0 段一樣）：
  - `PURPOSE.md` 初衷 9（KI-413）：總監和使用者一起把成品想出來，主動查別人怎麼做、提更好的做法和不同意見；以前的規則偏「照他說的做」，成品會被他說得出來的程度限制。
  - `docs/02_work_orders_gates.md`（KI-397）：同一串事手動做到第三次，總監判斷要不要做成固定做法；先查有沒有現成的。
  - `PURPOSE.md` 整份更新：初衷 11 條、核心 12 項。依據使用者 12-22 的決定：改不改由總監依他的需求滾動決定，不必每次等他改；縮小他的最終權力、開始花錢、放寬安全底線仍要他先同意。
  - 規則逐句重看（KI-414）：重複的只留一處，細節搬到用到時才讀的檔；`docs/03_communication.md`、`docs/09_memory.md` 等都有改寫，搬走的逐筆寫在 `tools/KEPT.json`。
  - `docs/02_work_orders_gates.md`：使用者的要求和做過的東西、檢查要說查了什麼、一個修正放進多個版本時的順序、只重跑失敗的和受影響的測試（KI-340～350、KI-368、KI-370）。
  - `docs/04_quota_efficiency.md`：壓縮太頻繁時怎麼調門檻；使用者說額度已刷新時怎麼記（KI-360）。
  - `docs/05_models_effort.md`：模型名稱更新為 Opus 5.6；批次換模型只動要換的那幾條。
  - `docs/06b_on_demand_procedures.md`：程式內的東西怎麼刪、背景工作與等待、使用者的同意怎麼記（KI-351、KI-356、KI-361、KI-364、KI-372）。
  - `docs/06b_on_demand_procedures.md`、`templates/WORK_ORDER.md`：說「沒有／找不到」要寫查了哪裡，影響刪除或重做的換一種方法再查一次（KI-377）。
  - `docs/07_quality_gates.md`：下載、上傳、匯出要看到檔案、大小合理才算完成（KI-378）。
  - `docs/08_safety_rules.md`：核准一次一件、一個對話、12 小時內，做完、取消或東西又改過就結束；程式內的物件也算刪除。
  - `docs/07_quality_gates.md`、`docs/06b_on_demand_procedures.md`、`docs/02_work_orders_gates.md`、`docs/04_quota_efficiency.md`、`docs/14_user_guide.md`：工具細節和檔案清單搬到 `tools/README.md`，一字不改，原處留一句和去處。
  - `docs/12_chat_to_product.md`、`docs/12a_before_brief.md`：核准規格的指令不用再指定對話紀錄檔（KI-352）。
  - `docs/13_bootstrap_details.md`、`docs/15_upgrading.md`：`REQUESTS.md`、過渡補丁怎麼移除、升級後同意要重新記一次。
  - `templates/AGENTS.md`：寫明修缺陷先寫假設再動手；整理規則時漏了這半句，補回來（KI-407）。
  - `tools/guard_rules.json`：G01、G02 改指向 `consent.py`；暫停時放行 `git add` 和 `git commit`（KI-364、KI-372）。
- `AGENTS_PROJECT_SECTION.md`、`DSH_OPERATIONS.md`、`README.md`：開工和壓縮後先跑 `dsh_audit.py checkin`，收工前一定跑 `closeout`；hook 橋的段落改成官方文件查到的內容。

### 同一版再加上的（基板 KI-431～491）

這些和基板同一套程式；DSH 沒有掛鉤，所以「擋」的意思都是 `dsh_guard.py`、`dsh_audit.py` 這些總監自己跑的指令說「不要做」。

- 刪資料庫、儲存區、叢集或雲端上的東西之前先要使用者同意（KI-475）：`dsh_guard.py` 會叫停，使用者答應的那一行由總監用 `dsh_consent.py grant` 記下，只放行那一行。一次丟掉沒提交的修改、用鏡像複製刪目的地的檔案，也一樣先問。
- 使用者說過「收工檢查只要提醒」之後，總監記一次（`dsh_consent.py grant --always --message <訊息編號> -- stop-gate-remind`），`closeout` 就只提醒、不擋；取消（`done`）馬上恢復照擋（KI-481）。
- 會叫停的檢查都寫明憑什麼停；只看字的，總監讀過寫一句就能放行。用日文、西班牙文等語言寫的專案也一樣檢查。提醒附上原文，只問一件事（KI-485、KI-486）。
- 已經解決的提醒不再列出來（KI-479）。回覆語言的提醒和其他提醒一樣，由 `checkin`、`closeout` 印成 `REMINDER`，說過就不重複。
- 總監自己改檔沒有工單、要求和決定做到一半就不見、檢查被改鬆、跑了 0 個測試，都會列出來（KI-455、KI-458、KI-477）。
- 在別的對話說過「不要」，「從現在起都可以」的同意就不再算數；`dsh_consent.py status`、`read` 會列出那一筆和取消它的指令（KI-489）。
- 在對話 A 只答應一次的事，使用者到對話 B 可以收回：DSH 沒有掛鉤，改由 B 的 `closeout`、`checkin` 列出他的原話和收回的那一行指令（KI-496）。
- 電腦忙的時候怎麼跑測試：新工具 `tools/heavy_run.py`（KI-480）。

改到的規則檔（和基板相同）：`PURPOSE.md`、`docs/01_roles_authority.md`、`docs/02_work_orders_gates.md`、`docs/03_communication.md`、`docs/04_quota_efficiency.md`、`docs/05_models_effort.md`、`docs/06b_on_demand_procedures.md`、`docs/07_quality_gates.md`、`docs/11_claude_desktop.md`、`docs/12_chat_to_product.md`、`docs/12a_before_brief.md`、`docs/13_bootstrap_details.md`、`docs/14_user_guide.md`、`docs/15_upgrading.md`、`templates/`、`tools/guard_rules.json`。README 為了留在必讀上限內，刪了兩處重複的說明。

### 已知限制（這一版要知道的）

- DSH 沒有掛鉤：`dsh_guard.py` 沒被跑到，刪資料這類動作就沒有人擋。它只認得列出來的指令寫法，寫在程式碼、SQL 檔或容器裡的刪除看不到。
- 收工檢查只提醒：程式查得到那句話是使用者說的、沒被改過，查不出他是不是在講收工檢查，由總監讀；他改口後要總監記下來才恢復照擋。
- 壓縮前先說摘要要留什麼、`dw-worker` 和 `dw-reader` 子代理、守門時限（KI-476）是 Claude Code 掛鉤和子代理的功能，DSH 用不到。
- 初衷卡缺欄位的提醒，沒跑 `checkin`、`closeout` 就看不到；要當場查就跑 `spec_gate.py check`（KI-439）。

### 從 5.x 升級

- 先照基板 6.0.0 的「從 5.x 升級」做（`CHANGELOG-upstream.md` 的 6.0.0 段），再做下面這些。5.x 的舊設定、舊工單、舊指令照樣能用。
- 要退回：`python -I -X utf8 <專案>/DIRECTOR/adapters/deepseek/install_deepseek.py rollback --to <專案>/DIRECTOR --execute`。
- 換上檔案（`install.py` 和 `install_deepseek.py`），設定不用改。基板的「遷移」照做；DSH 沒有 hook，不用重跑 `setup_project_settings.py`。
- 5.1.0 時手動放的 `DIRECTOR/tools/local_checks/request_ledger.py` 已經內建，移除方法見 `docs/15_upgrading.md`。
- 自己的腳本若看 `dsh_guard.py` 的結束碼：沒有同意紀錄的推送和刪除現在是 2，不是 1。
- 自己的腳本若把 `dsh_audit.py guard`、`loops`、`reads` 的 exit 0 當成「有查過」，現在沒有對到對話會是 exit 2。

### 內部

- `.github/workflows/deepseek-adapter.yml`：照 `BASE_SYNC.json` 記的提交去抓基板，抓不到時寫明缺哪個提交。以前抓預覽分支的最新一個，基板一往前走就說不能跑。

### 延後

- 在真的 DSH App 裡，由總監走一整輪「使用者同意 → 記錄 → 推送 → 收工看到提醒」還沒有實測；這一版用真的 DSH 紀錄（唯讀）和假專案驗過。
- 掛鉤時限（KI-432）做不到：DSH 沒有能設時限的掛鉤，git 的推送前檢查也沒有時限。
- 這一版沒有接 DSH 的 hook，除了推送，不跑 `dsh_guard.py` 的動作還是不會被擋下，暫停時也一樣，只能事後在 `dsh_audit.py guard` 看到。
- DSH 官方有實驗性的 hook 橋外掛，能在動手前真的擋；它要改使用者層設定、官方不承諾支援，也還沒有在真的 DSH 上跑過，所以這一版沒有接。

對齊初衷：初衷 5（成品要真的對：要求沒進成品會說、沒查到的會說）；不誤擋（同意不看措辭，記一次就放行）；使用者不用多做事（同意由總監記，不重問）。

## 5.1.0+ds.12 — 2026-12-19

跟上基板 DIRECTOR-WORK 5.1.0（標籤 `v5.1.0`，commit `b60e9b9`）。MINOR：修實際專案用 5.0.1 時遇到的問題，沒有新的必填欄位。基板的改動見 `CHANGELOG-upstream.md` 的 5.1.0 段；這裡只寫 dsh 自己的部分。

| 上游項目 | 怎麼處理（沿用／改寫／不做） | 理由 |
|---|---|---|
| 基板 5.1.0 的檔案（KI-288～339） | 沿用 | 逐位元組相同，`base_sync_check --strict` 是 PASS |
| KI-299（同意過的 push 由代理執行） | 不做 | `dsh_guard.py` 是執行前自己跑的檢查，不是自動攔截；使用者同意後，總監本來就可以直接執行 |

### 行為改變

- 這一版沒有改 dsh 自己的程式。
- 基板另外帶進來的：跨指令顯示密鑰會擋（KI-327）、對話紀錄資料夾是連結也讀得到（KI-329）、`selftest.py --quick`（KI-331）、`migrate_check.py` 升級前先列出要改的地方（KI-332）。
- 基板 5.1.0 帶進來的：完成宣告、機密檢查、刪檔提醒的誤擋減少；裝了沒用到的工具會被列出來（KI-319）。

### 規則檔改動

- `docs/06b_on_demand_procedures.md`：補上等待中的項目怎麼寫、完成宣告只擋哪幾種句子、每週重置後的推算、過期計時和時間寫錯的提醒（KI-288、KI-289、KI-322～326）。
- `docs/15_upgrading.md`：升級步驟加上先跑 `migrate_check.py`，並寫明 `selftest.py` 在專案裡只驗安裝（KI-307、KI-331、KI-332）。
- `tools/guard_rules.json`：G01、G02 改成使用者在對話裡同意後由代理執行，強制推送仍然不行（KI-299、KI-328）；G45、G54 加上對話紀錄不能改寫；G50、G51、G57 補上漏掉的密鑰寫法，並拿掉誤擋的情況。

### 從 5.0.1 升級

- 先照 `CHANGELOG-upstream.md` 5.1.0 段的「遷移」做：沒有斜線的路徑範圍變大（只指根目錄就寫 `/src`、`/README.md`），`setup_project_settings.py` 的參數沒作用時結束碼是 1。

### 延後

- 基板延後的項目見 `CHANGELOG-upstream.md`；dsh 自己沒有新的延後。

對齊初衷：初衷 5（成品要真的對：沒有跑過的不能說跑過，裝了沒用的會被指出）；不誤擋；使用者不用多做事。

## 5.0.1+ds.11 — 2026-12-13

跟上基板 DIRECTOR-WORK 5.0.1（標籤 `v5.0.1`，commit `14483cb`）。PATCH：只修 bug，規則不變，舊檔案和舊設定照樣通過。5.0.0 在 GitHub 的自動測試（CI）上有測試失敗或跑到一半被切斷（本機全過），原因是 GitHub 測試機和本機的環境不同。基板的改動見 `CHANGELOG-upstream.md` 的 5.0.1 段；這裡只寫 dsh 自己的部分。

| 上游項目 | 怎麼處理（沿用／改寫／不做） | 理由 |
|---|---|---|
| 基板 5.0.1 的檔案（`tools/transcript_audit.py`、`tools/selftest.py`、`tools/REGRESSIONS.json`、`.github/workflows/selftest.yml`） | 沿用 | 逐位元組相同，`base_sync_check --strict` 是 PASS |
| 5.0.0 之後只改測試的基板提交（KI-279：`d7c0ef5`、`60bf7b9`、`392fbed`） | 沿用 | 已包含在 5.0.1 裡，`BASE_COMMIT` 改指 `14483cb` |

### 行為改變

- `dsh_session.py`（KI-279）：比較路徑時改用實際路徑（realpath），GitHub Windows 測試機的短檔名 `RUNNER~1` 和長檔名算同一個。
- `dsh_stop.py`（KI-279）：找出跑在某個 worktree 裡的程式時，指令列寫的是長檔名、原樣路徑或 Windows 短檔名都認得。原本只認一種寫法，短檔名的程式會漏掉。
- 基板 5.0.1 帶進來的：盲審檢查在 Windows 短檔名下不再把包裡的讀取判成包外（KI-280）；CI 時限 Windows 120 分鐘、Linux 60 分鐘；共用測試在 UTC 時區和沒有 git 的步驟也成立（KI-279）。
- 版號、說明頁系列表、`VARIANT_SYNC.md`、`BASE_SYNC.json` 換成這一批：基板 `5.0.1`、本變體 `5.0.1+ds.11`。

### 從 5.0.0 升級

- 不用做任何事，換上這一版的檔案即可；設定和 hook 不用重新套用。

### 延後

- 沒有新的延後。

對齊初衷：初衷 5（成品要真的對：測試在 GitHub 自動測試和本機都要真的測到，不放寬比對）；不誤擋（短檔名不再讓檢查判錯）。

### 併入的 5.0.0+ds.11（沒有發版）

5.0.0+ds.11 在 GitHub 自動測試沒過，沒有發版；這一版接著 4.0.1+ds.10，5.0.0+ds.11 的內容併在這裡（序號不跳號，SPEC 1-8，KI-282）。

跟上基板 DIRECTOR-WORK 5.0.0（標籤 `v5.0.0`）。基板的改動見 `CHANGELOG-upstream.md` 的 5.0.0 段；這裡只寫 dsh 自己的部分。

### 跟上基板

- KI-279（發版後）：帶入只改測試的基板提交 `392fbed`：`tools/selftest.py` 的時間測試在 UTC 機器（GitHub CI）也成立；KI-113 測試在沒有公開基板提交 `a046408` 的變體不再跳過，改查手上有的 `80942a9` 的樹；兩個 KI-014 測試在 Linux 不再跳過（改跑同一情況的 POSIX 版）；CI 拿掉 git 的那一步裡，KI-113 與 KI-062 測試改為跳過。`BASE_COMMIT` 跟著改成 `392fbed`。
- 合入 5.0.0 整合基板 `v410-b3w` `4144630`（第 3 批 L1～L7、C3W、C3L5B）：基板檔逐位元組帶進來，`CHANGELOG-upstream.md` 換成該 commit 的基板 CHANGELOG，`base_sync_check` PASS。
- 覆寫從 5 個減成 4 個：`tools/selftest.py` 回到基板原檔。README 裡 dsh 自己的三句話登記在 `adapters/deepseek/VARIANT.json` 的 `readme_words`，基板測試自己換句檢查（DSH2，KI-255）。
- C4S：合入 `v410-b3w` `71bd323`（第 4 批基板 C4B：B1～B9、T1～T4；加 KI-270：`guard_check` 的 settings 項略過 setup 報告的 `repo=` 表頭；KI-271：`test_ki_265` 改讀 `BASE_APPROVAL_HOW`；KI-272：`rules_registry` 認 unittest 類別方法；KI-273：`setup_check` 讀 VARIANT.json 的 `config_keys`；KI-274：`setup_check` 認得 `trunk`，`director_work.schema.json` 補齊 key；KI-275：`setup_check` 認得工具真的會讀的 9 個頂層 key 和 release.py 的 5 個 release key，變體在 `config_keys` 宣告的 key 由變體自己檢查型別；`test_ki_275` 的基板規則改在沒有 adapters 的副本裡檢查）。先合 `4376dd6`，基板改的 15 檔逐位元組帶進來；再合 `3adf6ab`，補 `tools/guard_check.py`、`tools/selftest.py`、`tools/REGRESSIONS.json`；再合 `f45b7e7`，補 `tools/selftest.py`、`tools/rules_registry.py`、`tools/REGRESSIONS.json`；再合 `0431d6a`，補 `tools/setup_check.py`、`tools/selftest.py`、`tools/REGRESSIONS.json`；再合 `e791ab0`，補 `tools/setup_check.py`、`tools/schemas/director_work.schema.json`、`tools/selftest.py`、`tools/REGRESSIONS.json`；再合 `5ff915e`（C4S-2），補 `tools/setup_check.py`、`tools/schemas/director_work.schema.json`、`tools/selftest.py`、`tools/REGRESSIONS.json`、`director_work.example.json`，再合 `71bd323`，補 `tools/selftest.py`；`CHANGELOG-upstream.md` 每次換成該 commit 的基板 CHANGELOG。`CHANGELOG-upstream.md` 換成該 commit 的基板 CHANGELOG，`CHANGELOG.md` 覆寫的 `base_sha256` 換新。`base_sync_check` PASS；`--shared` 拿本變體的 `tools/hook_guard.py` 和基板那份比，`dw-builtin-allowed` 一致。
- 再跟上基板 v410-b3w `9073b4e`（C4 帳本 red/green：`known_issues_check.py` 認證據格寫的回歸測試名；`regress_all.py --ledger` 對 `red:N/A（理由）`＋`green:N/A（理由）` 的列不要求登記測試；REGRESSIONS.json 補 10 個 KI），四個工具檔逐位元組照抄。
- 再跟上基板 v410-b3w `92ff40e`（C4：`regress_all.py` 判斷測試有沒有被 main() 跑時，也讀 main() 呼叫的同一檔函式，`all_groups()` 裡的測試不再誤報 REG_NOT_IN_SUITE），兩個工具檔逐位元組照抄。
- 再跟上基板 v410-b3w `a9fb599`（C4 全套測試：`quota_report.py --help` 在非 UTF-8 主控台可用、`hook_guard.py` 決定 JSON 只在一處寫、R-05 文件檢查跟上 KI-162 字句），三個工具檔逐位元組照抄。
- C4S（KI-264）：受影響的基板測試改用基板自己的 `tools/selftest.py --only 名稱,名稱` 跑。C4V 時基板還沒有 `--only`，dsh 線另寫了逐組載入的小程式（放在 repo 外），現在不再用。`VARIANT_SYNC.md` 和 `selftest_deepseek.py` 開頭說明補上 `--only` 用法。

### 新增

- KI-250（DSH1）：README 從 7,403 B 縮到 6,454 B（CRLF）。內容不變，只是系列表、檔案地圖、〈拿掉〉寫得更短。上限仍是 24,576 B，沒有調高。小白必讀鏈的餘量從 1,283 B 回到 2,232 B，一般模式是 3,779 B（都要 ≥ 2,048 B）。新測試 `test_ki_250_dsh_must_read_chain` 兩種模式都量，也驗證多塞內容會被擋。
- KI-161 ④：DSH 沒有 PostToolUse hook。改由 `dsh_audit.py build` 重建時，在每個成功寫入專案規則檔（`AGENTS.md`、`CLAUDE.md`…）的呼叫後面補一行基板格式的 `kind=rule_change`：欄位由基板 `rule_change.user_rule_edit` 產生，只記雜湊、不存內容。
- `VARIANT.json` 補四項：`block_rule_modules`（A1）、`hooks: []`（A2，DSH 沒有 hook 事件）、`history_writers`（A5，`dsh_approve.py`）、`rule_files`（A7：`AGENTS.md`、`AGENTS.local.md`、`CLAUDE.md`、`~/.dsh/AGENTS.md`、`~/.agents/AGENTS.md`）。每項都附 `_why_*` 說明。
- C4S（KI-192；基板 C4B B1，KI-259）：新增 `adapters/deepseek/RULES_REGISTRY.json`，把 `dsh_guard.py` 的三條擋下規則 `DSH_GIT_DISCARD`、`DSH_GIT_DELETE_REF`、`DSH_KILL_BY_NAME` 登記成 block 列。目的、為什麼只提醒不夠、合法出口和 3 個以上反例仍寫在 `dsh_guard.py` 的 `BLOCK_RULES`，基板 `rules_registry.py check` 讀同一張表，不再報 RULE_NO_PURPOSE；`rules_registry` 從 224 列變 227 列。新測試 `test_c4s_dsh_block_rows_registered` 另驗兩個突變：反例剩 2 個、block 列的代號不在表裡，都要報 RULE_NO_PURPOSE。`adapters/deepseek/README.md` 的〈新增〉表和 `VARIANT.json` 的 `_why_block_rule_modules` 補上這個檔。
- C4S（基板 KI-273）：`VARIANT.json` 加 `config_keys: ["loop_guard"]`。頂層 `loop_guard` 是 dsh 自己讀的 director_work.json key（`dsh_setup_check` 用 `dsh_audit.loop_config` 檢查），基板 `setup_check` 不認得，以前會印「keys no tool reads」。其餘 dsh 讀的 key 基板都認得。新測試 `test_c4s_dsh_config_keys` 比對兩邊清單，並驗打錯字的 key 仍會被提醒。C4S-2（基板 KI-275）：基板現在也認得頂層 `loop_guard`，但當成 true/false；dsh 的 `loop_guard` 是設定物件，所以宣告照舊保留，基板才把型別檢查交給 dsh。`test_c4s_dsh_config_keys` 改成比對「基板不認得的 key」加上「基板也讀、但 dsh 的值基板會拒絕的 key」，並驗基板不報 dsh 的 `loop_guard` 物件、`dsh_setup_check` 仍檢查它。`dsh_setup_check.RELEASE_KEYS` 補上 `director`、`ledger`、`decisions`、`ledger_repos`、`ledger_registry`（`release_ds.py` 把 `--config` 交給基板 `release.py`，它的 `DEFAULTS` 會讀這 5 個 key，其他 key 會拒絕），`decisions`、`ledger_repos` 的型別照基板規則檢查；新測試 `test_c4s2_dsh_release_keys`。C4S-2b：`dsh_setup_check` 不再手抄基板的 key 清單；「keys no tool reads」提示改成檢查時從同樹基板 `tools/setup_check.py` 讀 `CONFIG_KEYS` 扣掉（原本 `order_limits`、`protected_tests`、`plan_table`、`guard_only` 等 16 個基板工具會讀的 key 被誤報；打錯字的 key 照樣提示；旁邊沒有基板 `setup_check.py` 時會說明原因）。只寫 `order_limits` / `protected_tests` 也照基板規則跑 `safety_gate.from_data`。舊說明「`order_limits`、`protected_tests` 沒有工具讀」已更正。新測試 `test_c4s2b_dsh_config_keys_from_base`。
- `selftest_deepseek.py` 加 7 個測試：`test_ki_250_dsh_must_read_chain`、`test_c4v_dsh_suite_hooks_from_base`、`test_c4v_dsh_audit_base_encodable`、`test_c4v_dsh_rule_ids`、`test_ki_194_dsh_relaxed_to_hints`、`test_ki_161_dsh_rule_file_edit_logged`、`test_c4v_dsh_variant_json_a2_a5_a7`。

### 行為改變

- 行為改變（DSH6，KI-192）：`dsh_guard.py` 原本的三條規則 `G03`、`G04`、`G12` 跟基板的 G 編號撞號，改名為 `DSH_GIT_DISCARD`、`DSH_GIT_DELETE_REF`、`DSH_KILL_BY_NAME`。每條都寫明目的、為什麼提醒不夠、合法出口和 3 個以上不該擋的例子，另加 `false_block_probe`。擋下訊息和稽核行改印新代號；`rules_registry.py check` 不再報 RULE_ID_COLLISION。
- 行為改變（DSH5，KI-194）：`DSH_OPERATIONS.md` 的「一次一題到三題」和開 worker 提示的內容寫法，從規定改成「建議」，看工作調整。有依賴的步驟仍照順序做；`dsh_dispatch` 的 BRIEF 必填欄位和提示裡的限制照舊是規定。
- 行為改變（KI-161）：`dsh_audit.py build` 重建的稽核檔可能多出 `rule_change` 行；摘要的 `tools` 計數不含這種行。
- DSH3、DSH4（KI-257）：`selftest_deepseek.py` 的 Skip／require／guarded 改用基板 `_runtime.suite_hooks`；`dsh_audit` 的 `encodable`／`replaced` 改用基板 `audit_log.encodable`／`has_surrogate`。兩處都刪掉自己那份，行為不變。

### 不另做的項目

- A3：`runtime.stop_gate.wake_os` 不設 `open`。`dsh_wake.py` 已會在 `WAKE_AT` 開 DSH，兩個都設會在同一分鐘各開一次；`adapters/deepseek/README.md` 有寫。
- A4、A6、A8、A10 不適用：
  - A4：dsh 沒有自己寫 `.gitignore` 的安裝程式。
  - A6：核准走基板 `spec_gate approve --from-chat`，由它呼叫 `record_approval(items=…)`。
  - A8：dsh 沒有 hook；收尾用的是基板 `stop_gate`。
  - A10：dsh 沒有自己的 guard_check，README 也沒有防護表。
- KI-178 不適用：DSH 沒有開新 session 或跨 session 傳訊的工具，基板 `transcript_reader` 也讀不了 DSH 的紀錄。

跟隨基板 5.0.0 改到的規則檔：docs/02、docs/04、docs/06b、docs/07、docs/10、docs/11、docs/12、docs/12a、docs/14、docs/15、`templates/AGENTS.md`、`guard_rules.json`，以及本變體的 `adapters/deepseek/AGENTS_PROJECT_SECTION.md`。改了什麼見 `CHANGELOG-upstream.md` 的 5.0.0 段；變體自己的改動在上面各段。

對齊初衷：使用者只在對話裡說話，其餘由總監做完。擋下的只有危險動作，其他都是提醒。

### 從 4.x 升級

- 先照基板 5.0.0 的「從 4.x 升級」做（`CHANGELOG-upstream.md` 的 5.0.0 段），再做下面變體自己的步驟。
- 重跑一次 `install_deepseek.py`（先不加 `--execute` 看計畫，再加 `--execute`），再跑 `install_deepseek.py check`。
- 比對擋下訊息或稽核行的腳本：規則代號改了，`G03` → `DSH_GIT_DISCARD`，`G04` → `DSH_GIT_DELETE_REF`，`G12` → `DSH_KILL_BY_NAME`。判斷本身不變。

### 延後

- 沒有（已知問題總表沒有未結的列）。

### 經決定延後或不做（總表已關閉）

5.0.0 發版時，已知問題總表 278 列中 271 列已完成並附修前失敗、修後通過的證據；下面 7 列依決定表延後或不做，在總表裡已關閉：

- KI-027（P0，延到下一版）：cdx 在真實 Codex Desktop 上的實測還沒做（hook 自動信任、真實對話、Stop hook 路徑、hook 逾時加長後要不要重新信任、workspace-write 沙箱會不會擋寫設定）。目前只用合成輸入驗過。
- KI-149、KI-150、KI-151（P2，延到下一版）：一個使用中的專案同步 4.0.x 的剩餘工作：一份提案和 BRIEF 定稿、容器登入與小工單實測、一條被引用規則的出處補寫和它的回歸測試。
- KI-278（P2，延到 5.0.x）：實跑發現三處說明不足：`stop_gate wake --write` 會直接建立作業系統排程，指令旁沒寫明；手動刪掉 `.dw_state/wake_os.json` 後要重跑才恢復狀態；cld 的 brief 沒經過 spec_gate 時顯示 UNVERIFIED，但沒寫下一步。三項都不影響安全。
- KI-131、KI-144（P2，不做）：`trace_report --impact` 和 OTel gen_ai 欄位，評估後決定不做。

## 4.0.1+ds.10 — 2026-12-05

這一版接著 4.0.0+ds.9，合三件事：跟上基板 4.0.1（PATCH，公開發版 commit `6ed4b2d`，標籤 `v4.0.1`）；GitHub 自動測試的修正（4.0.0+ds.9 的基板共用測試流程在 GitHub 的 Windows 測試機上失敗，DeepSeek adapter 流程是綠的，本機全過）；工單 WO_AGY_DSH_NO_MANUAL_STEPS（PO：「不要讓使用者多做事情」）：N17 的喚醒不再叫使用者自己去系統排程，改由總監自己排。

### 跟上基板 4.0.1（CI runner 修正）

- 基板 4.0.1 的 `tools/container/run_worker.sh`、`tools/container/worker_clone.sh` 逐位元組帶進來；`tools/selftest.py` 是本變體的覆寫（只改 README 兩處問句），照基板 4.0.0 到 4.0.1 的差異逐行改過，和基板 4.0.1 仍只差那兩處。修了什麼見 `CHANGELOG-upstream.md` 的 4.0.1 一節：Git Bash 暫存資料夾改用 `cygpath -m "$TEMP"`、container 測試用 `os.path.samefile` 比資料夾、B8g 突變測試只在 PATH 找程式、dns_allow 要 UDP 和 TCP 都綁得到。CI 修正還沒發版時暫時加的兩個 container 覆寫拿掉，現在和基板相同。
- `BASE_VERSION` 改成 4.0.1，`VARIANT_SYNC.md` 的 `BASE_COMMIT` 改成 `6ed4b2d`，`CHANGELOG-upstream.md` 換成基板 4.0.1 的；`README.md`、`CHANGELOG.md`、`VERSION`、`tools/selftest.py` 四個覆寫照基板 4.0.1 重審（基板只改了版號、系列表、CHANGELOG 和上面的測試修正），`base_sha256` 換新。
- 版本字樣（`adapters/deepseek/README.md`、`selftest_deepseek.py` 開頭與「this repo」那一項的期待值、`VARIANT_SYNC.md`）改成 `4.0.1+ds.10`；記錄某項功能從哪一版開始的註解照舊寫 `4.0.0+ds.9`。
- 根目錄 README 系列表改成目前版號：基板 `4.0.1`、cld `4.0.1+cld.4`、dsh `4.0.1+ds.10`、cdx `4.0.1+cdx.16`、agy `4.0.1+agy.9`。

### 免手動（WO_AGY_DSH_NO_MANUAL_STEPS）

PO：「不要讓使用者多做事情」。N17 的喚醒不再叫使用者自己去系統排程，改由總監自己排。

- 開始提示詞加第 6 點：使用者事先明確要求「要停下等額度或等 worker 回報時，你自己用 schedule_create（target this_session）在 WAKE_AT 排一次喚醒，醒來先讀 RESUME_STATE 接續；這件事不用再問我」。DSH 的工具規則是「只有使用者明確要求才建排程」，這句就是那個要求。
- `adapters/deepseek/README.md`：N17 那一列與「排程喚醒」改成總監自己用 `schedule_create` 排（rrule 兩行：`DTSTART` 用 `WAKE_AT`（UTC `Z` 或 `TZID`）、`RRULE:FREQ=DAILY;COUNT=1`；排好用 `schedule_list` 核對）。DSH 認不認「事先的要求」**未實測**（要 DeepSeek 帳號與餘額）；不認時的退路：① `ask_user_question` 請使用者在對話回一句再排；② 沒有排程工具（`minimal` 預設）或桌面版不會開著時，才請使用者用系統排程。`DSH_OPERATIONS.md`、`DSH_USER_GUIDE.md` 同步。
- `dsh_usage.py` 額度行改成 `wake=總監用schedule_create排(開始提示詞第6點)`（JSON `quota.wake` 同）；`dsh_audit.py closeout` 的 N17 NEXT 改成叫總監自己排，DSH 拒絕才在對話問使用者一句。
- `selftest_deepseek.py` 新增 `wake_no_manual`（開始提示詞第 6 點、N17 列、喚醒段的未實測與兩條退路、額度行、closeout NEXT；5 個 mutation）；`usage_numbers`、`audit_closeout` 跟著改期待值。
- 小白必讀鏈仍 PASS 且留 ≥ 1,024 B。
- 還要人做的（原因見 `build/REPORT_agy_dsh_no_manual.md`）：DeepSeek 餘額用完要 PO 自己儲值；DSH 不認事先要求時，使用者要在對話回一句。

### 遷移

- 從 4.0.0+ds.9 升上來：基板 4.0.1 不用做任何事（見 `CHANGELOG-upstream.md` 的 4.0.1「遷移」）。要總監自己排喚醒，開始提示詞要有第 6 點那句事先要求；DSH 不認時照退路做。

### 對齊初衷

- 成品要真的對（初衷 5）：測試在 GitHub 自動測試和本機都要真的測到，不放寬比對。
- PO：「不要讓使用者多做事情」：喚醒由總監自己排，不叫使用者去系統排程。

## 4.0.0+ds.9 — 2026-12-05

起點＝dsh 3.0.0-ds.8（commit 0c2494b）。這一版是 dsh 的 4.0.0：合併基板 4.0.0（分支 v4-base：先合 4.0.0 候選 cd64615，再合最後凍結 05401d3，之後再合凍結 8fc76ba：B8e～B8g，再合凍結 564826f：B9a～B9c，再合凍結 8505dd2：B9d，再合凍結 80942a9：B9e），再把基板 4.0.0 的新規則接到 DSH 上。DSH 沒有 hook，所以基板靠 hook 即時擋的事，在這裡都是「開工前自己跑閘門＋收工前自己跑檢查＋事後稽核」；`adapters/deepseek/README.md` 每一項都寫了在 DSH 上怎麼做、做不到什麼。

版號照基板 4.0.0 的新寫法：新發行用 `+ds.N`，所以是 `4.0.0+ds.9`。已發布的 `-ds.N`（例如 3.0.0-ds.8）照舊，序號接著走；`ds_version.py` 兩種都認得，新版還用 `-` 時印提醒。3.0.0-ds.9 沒有發行。

### 新增（只有這個變體有）

- `dsh_dispatch.py` 4.0.0 閘門（B）：pause 旗標在（N1）、派工提示詞第一行不是 `LANG:`（P-LANG）、`round_check --across` 第 4 輪沒有根因研究（DW6 輪數）、用量到停止線又是重工作（N3，基板 `usage_line.py`）時不印 GO；每條都印原因和 NEXT。selftest `dispatch_gates_400`（4 個 mutation）。
- `dsh_audit.py closeout`（C）：取 session 最後一則回覆，組成 Stop hook 同款 stdin JSON 餵基板 `stop_gate.py --hook stop`（N2／N13／N16／N17），給 PO 的回覆再跑 `lang_check.py --po`；任一 FAIL 就收工 FAIL、印 NEXT。selftest `audit_closeout`（4 個 mutation）。合併最後凍結後再補（總監裁定 3）：closeout 也跑 `guard`（選了 session 紀錄時；只給 `--message-file` 就是 SKIP），有 ERROR（危險指令、總監寫檔）收工就 FAIL，印 NEXT；給 PO 的根 session 算總監。selftest `audit_closeout_guard`（2 個 mutation，其中一個是把 closeout 裡的 guard 拿掉）。
- `dsh_audit.py guard`（D）：事後用基板 `hook_guard.py` 的同一套函式和同一份設定（`runtime.danger` D01–D06、`runtime.roles`）查紀錄裡的指令：`✗ ERROR DANGER [Dxx]`、`✗ ERROR DIRECTOR_WRITE [DW6]`，exit 1。selftest `audit_guard`（3 個 mutation）。
- `agents_section.py`（E，N10）：`AGENTS_PROJECT_SECTION.md` 改成從基板 `templates/AGENTS.md` 產生（基板段落一字不改，只換 repo 位址，後面加 293 B 的 DSH 段，上限 400 B）；`--check` 不同就 exit 1，`--write` 重寫；同樣輸入同樣輸出。selftest `agents_section`（2 個 mutation）。
- `dsh_doctor.py --rules-load`（F，N11）：讀 DSH 內建指令外掛在每個 session 開頭留的 AGENTS.md SHA-1，和現在的檔比：沒有 → `RULES_LOAD_MISSING`（exit 1），不同 → `RULES_LOAD_STALE`，查不到 → `RULES_LOAD_UNKNOWN`。selftest `doctor_rules_load`（3 個 mutation）。補做（裁定 4，程式 28 行）：`--record-out DIR` 把查過的 session 寫成基板 `doctor.py --rules-load` 讀的 `sessions.jsonl`／`rules_load.jsonl`（`runtime.rules_load` 預設欄位），基板 doctor 就查得到；是事後轉檔，不是即時紀錄。selftest `doctor_rules_load_record`（1 個 mutation）。
- `dsh_guard.py` 4.0.0（G，DW6）：`--config` 讀基板 `runtime.danger`／`runtime.roles`；`DW_SESSION_ROLE=director` 時寫檔（`--write-path`）和改 repo 的 git 指令印 `DW6 director_write`。只提醒，不攔。selftest `guard_runtime`（3 個 mutation）。
- `dsh_usage.py` 額度行（H，R-13／N3／N17）：最後一行 `USAGE_UNKNOWN RESET_AT: UNKNOWN poll=30m wake=請使用者用系統排程 (NOT_AVAILABLE ...)`，JSON 多 `quota`。出處寫在 `adapters/deepseek/README.md`「額度、重置時間、喚醒」。

### 行為改變

- 開 worker 前 `dsh_dispatch.py` 多四道閘門；派工提示詞第一行一定要是 `LANG: <語言>`，以前不用。
- `AGENTS_PROJECT_SECTION.md` 內容換成基板 4.0.0 共同規則段落（N10）；舊的 DSH 細節（TASK REPORT、PO_PENDING、恢復、收工）搬到 `adapters/deepseek/README.md`「DSH 專屬做法」。
- `dsh_guard.py` 的 `--command` 不再是必填（可以只給 `--write-path`）；沒有 `--config`、`--write-path`、`DW_SESSION_ROLE=director` 時行為和 ds.8 一樣。
- 根目錄 README 縮短，讓小白必讀鏈加上總監段落後在 24,576 B 內。

### 遷移

1. 照基板 `CHANGELOG-upstream.md` 4.0.0 的遷移做（N10 共同規則、N13、DW6 設定）。
2. 重新裝轉接層：`install_deepseek.py install --to <專案>/DIRECTOR --execute`。
3. 專案 `AGENTS.md` 最上方的總監段落換成新的 `AGENTS_PROJECT_SECTION.md`（原內容一字不刪）。
4. 總監 session 設環境變數 `DW_SESSION_ROLE=director`；`director_work.json` 的 `runtime.roles.director_may_write` 列總監可以寫的路徑（例如 `**/DIRECTOR/**`）。
5. 派工提示詞第一行加 `LANG: <語言>`；收工前跑 `dsh_audit.py closeout --session <總監 session id> --config director_work.json`（裡面也跑 guard，只查這個 session 和它的子代理）。

### 已裁定（總監 2026-12-05）

- 版號：`4.0.0+ds.9`（基板 4.0.0 的 `+` 寫法），不交付 3.0.0-ds.9。
- 實驗性 hook 橋外掛（`@deepseek-ai/dsh-hooks-claude-code`）：要改使用者層設定，本版不用，NOT_VERIFIED。
- DW6 事後 ERROR 由 `dsh_audit.py guard` 判，基板 `gate_check.py` 不改；`closeout` 也跑 guard。
- 規則載入紀錄：用 `dsh_doctor.py --rules-load --record-out` 轉成基板格式。

### 發版前複審修正（總監裁定 2026-12-05）

- P1-1：`closeout` 的 guard 只查被檢查回覆的那個 session 和它的子代理（子代理由 `subagent/catalog`、projection 的 parent、子代理的 `parentSession` 找，最多 8 層），不再查紀錄裡所有歷史 session 和別的專案。收工指令寫成 `--session <總監 session id> --config director_work.json`。selftest `closeout_scope`（3 個 mutation）。
- P2-1：`dsh_dispatch.py --timeout` 不是有限數、不大於 0 或超過 86400 秒都是參數錯誤（exit 2），不再印 Traceback。selftest `dispatch_timeout_values`。
- P2-5：`--events` 也照 `--session` 篩選。
- P1-2（總監跑唯讀 git 指令被判 DW6）：基板 B9a 已修（`hook_guard.git_change`），合入基板凍結 564826f 後補 dsh 端測試 selftest `director_readonly_git`：列 branch／tag、`stash list`、`worktree list`、`config --get`／`--list`、`notes list`、`show-ref`、`remote -v` 在 `dsh_guard.py`（`DW_SESSION_ROLE=director`）是 OK，`dsh_audit.py guard` 算 `director_write=0`，closeout PASS；開新分支、打 tag、`stash push`、`worktree add`、`config KEY VALUE` 仍是 DW6（2 個 mutation：放回 B9a 以前的判法）。
- P2-2：現行版號一律寫成 `4.0.0+ds.9`（7 個檔）；已發布的 `3.0.0-ds.8` 等舊版號照留。
- P2-3：README 系列表改成這一批的版號：基板 `4.0.0`、`4.0.0+cld.3`、`4.0.0+ds.9`、`4.0.0+cdx.14`、`4.0.0+agy.8`。
- 新增根目錄 `VARIANT_SYNC.md`（變體版本同步表，`base_sync_check.py --sync` 讀）：`BASE_VERSION = 4.0.0`、`BASE_COMMIT` 指向合入的基板凍結 commit（現在 80942a9）、`MAX_BEHIND_MINOR = 1`，〈覆寫〉表和 `BASE_SYNC.json` 一致。

對齊初衷：
1. 幫到誰：用 DeepSeek Harness 的總監和 PO。基板 4.0.0 靠 hook 即時擋的規則（語言、收工、危險指令、總監不改檔、用量），在 DSH 上改成開工前閘門加事後稽核，並寫清楚哪些只是提醒、哪些查得到。
2. Desktop：DSH 桌面版每個 session 讀專案 `AGENTS.md`；每輪多的步驟只有「派工提示詞第一行寫 `LANG:`」和「收工前跑 `dsh_audit.py closeout`」。
3. 服務的初衷：硬線靠工具，不靠文字；查不到的數字標 UNKNOWN／NOT_AVAILABLE，不猜；一個基板加轉接層，基板段落從基板範本產生，不各自分岔。

## 3.0.0-ds.8 — 2026-11-28

起點＝dsh 2.6.0-ds.7（commit 199cbb8）。這一版把它對齊到基板 3.0.0（分支 v3-base，先凍結在 e93b51d，後來重新凍結在 commit 9b10371，B1–B19 加小修）：基板檔案逐位元組照抄，DSH 專屬的放進 `adapters/deepseek/`，外加四個登記過的覆寫（`adapters/deepseek/BASE_SYNC.json`）。ds.7 已經併進基板的功能（安全閘門、必讀鏈量測、完成證據、bootstrap_repo、用量防呆、worktree、loop_guard 核心和兩條細判斷、預設強度掛點、`base_sync_check`、`readme_check`）一律改用基板那一份，不留兩份。

### 新增（只有這個變體有）

- `adapters/deepseek/dsh_dispatch.py`（R6）：DSH 沒有 hook，派工前由這支工具把關。依序跑 `spec_gate.py check`、`gate_check.py --hash`，給 `--repo` 時再跑 `worktree.py open`；每一步都要明確 exit 0 並印出該有的那一行，才印 `DSH_DISPATCH: GO` 和 `subagent` 要填的內容。沒有結束碼（逾時、起不來、被砍）、非 0、或不是工單，一律 `BLOCKED`、exit 1。這是防手滑的護欄，不是安全邊界；繞過方式和事後檢查寫在工具說明和 `adapters/deepseek/README.md`。
- `adapters/deepseek/ds_version.py`：序號規則。VERSION 要是 `<BASE_VERSION>-ds.<N>`，CHANGELOG 第一個標題要是這一版，N 要大於 CHANGELOG 標題和 tag（本機，加 `--remote` 時也查遠端）裡每一個 ds 序號。`3.0.0-ds.1` 會被擋。
- `adapters/deepseek/release_ds.py`：發版先跑 `ds_version`、`base_sync_check`、`selftest_deepseek.py`，都過了才交給基板 `tools/release.py`（沒有 `--execute` 一樣只試跑）。
- `adapters/deepseek/base_sync_check.py`：只是入口，實際檢查呼叫基板 `tools/base_sync_check.py`（B6，和 clddw 1e350a0 同一種薄殼），預設 `--variant` 是 repo、`--registry` 是同資料夾的 `BASE_SYNC.json`；基板工具不在印 `BASE_SYNC: INVALID`、exit 2。變體和基板逐檔比對；沒登記的不同、少檔、多檔、登記了卻一樣、README 沒寫到的覆寫、版號檔不對，都 FAIL。
- `adapters/deepseek/VARIANT.json`：`default_strength` light（基板 `safety_gate.py` 讀，B15）、`rules_section` 指向 `AGENTS_PROJECT_SECTION.md`（基板 selftest 量必讀鏈時把這段算進去，B19）。
- `adapters/deepseek/install_deepseek.py`：把轉接層裝到 `<專案>/DIRECTOR/adapters/deepseek/`（先試跑，`--execute` 才寫；先暫存、驗 SHA-256、舊檔備份、寫清單；`check` 驗裝好的檔）。基板工具照樣用 `tools/install.py` 裝。
- `adapters/deepseek/selftest_deepseek.py`：轉接層測試，取代 ds.7 的 `tools/selftest_ds.py` 裡 DSH 專屬的部分。每支關卡工具都測「沒有結束碼 → 不能過」。
- `adapters/deepseek/DSH_EFFORT_TABLE.json`：ds.7 的 DSH effort 表（`routine` low／high、`xhigh` 的類別換成 high／max、多一個 `mechanical`），改成基板 `dispatch_check.py --table` 讀的檔；`selftest_deepseek.py` 的 `effort_table` 用基板的讀表程式驗它。`mechanical` 是 `off`／low（基板 3.0.0 B18 起認得 `off`）。檔名刻意不是 `EFFORT_TABLE*.json`：基板 B11 會把那種檔當成預設表，但基板的 `test_dispatch_effort_250` 是照基板預設表寫的，在這個 repo 會錯 2 項（見「待總監」）；所以照舊用 `--table` 帶。
- `.github/workflows/deepseek-adapter.yml`：Windows、Ubuntu × Python 3.9、3.12 跑 `selftest_deepseek.py` 和對基板的 `base_sync_check`。Ubuntu 固定 `ubuntu-24.04`（和基板 `selftest.yml` 一樣：`ubuntu-latest` 已是 26.04，setup-python 沒有它的 3.9）。

### 搬家（ds.7 的 DSH 檔，內容照留）

- `tools/dsh_audit.py`、`dsh_doctor.py`、`dsh_guard.py`、`dsh_session.py`、`dsh_setup_check.py`、`dsh_usage.py`、`verify_dsh_run.py`、`test_verify_dsh_run.py` 和 fixtures → `adapters/deepseek/`。找同伴檔時先找同一個資料夾，再找上兩層的 `tools/`（repo 和裝好的 `DIRECTOR/` 佈局相同）。
- `templates/AGENTS_PROJECT_SECTION.md`、`templates/VERIFY_DSH_RUN.json` → `adapters/deepseek/`。
- `docs/11_dsh_operations.md` → `adapters/deepseek/DSH_OPERATIONS.md`（需要時才讀，不在必讀鏈）。
- `DEEPSEEK-PORT.md`、`tools/DSH-TOOLS.md` → 平台事實、工具清單、NOT_PORTED 併進 `adapters/deepseek/README.md` 和根目錄 README。
- ds.7 README 給新手看的內容 → `adapters/deepseek/DSH_USER_GUIDE.md`（需要時才讀；路徑改成專案內 `DIRECTOR/`、`adapters/deepseek/`）。根目錄 README 改成變體 README（約 7.7 KB）。
- 工具說明、`DSH_OPERATIONS.md`、`AGENTS_PROJECT_SECTION.md` 裡的指令路徑改成 `<REPO>/DIRECTOR/tools/`（基板）和 `<REPO>/DIRECTOR/adapters/deepseek/`（DSH）；`dsh_doctor.py` 查的轉接層檔多了 `install_deepseek.py`。

### 行為改變

- 預設強度改成 light（SPEC_VARIANTS_300 dsh 一節）：寫在 `adapters/deepseek/VARIANT.json`，基板 `safety_gate.py` 照它（B15）；`safety_gate.py` 不再覆寫，`--show` 印 `default strength light from adapters/deepseek/VARIANT.json`。專案 `director_work.json` 寫了 `strength` 就照它；從 light 往上收緊不用問 PO。硬線不受強度影響。
- `dsh_session.py --worker-worktree`／`--cwd-check`／`--temp-env`／`--worktree-status` 拿掉，改用基板 `tools/worktree.py open|cwd|temp|status`；舊參數會印 `MOVED` 並 exit 2，不會默默不做。
- `dsh_audit.py loops` 的判斷改用基板 `loop_guard` 的偵測核心（`wait_tools` 含 `wait_agent`），只留讀 DSH 紀錄的部分。ds.7 兩條比較細的判斷（來回呼叫但結果有變不算卡住、兩次錯誤之間有回話不算重試）已進基板（B17）：轉接層的 `ping_pong_progressed`、`retry_unanswered` 刪掉，改成把每個呼叫的結果和 `text_before`（上一個呼叫之後、這個呼叫之前有沒有寫字）交給基板判斷。輸出格式不變。
- `dsh_usage.py` 的數字防呆改用基板 `_common.usage_number`（D7）。
- `dsh_doctor.py` 改查 3.0.0 佈局：基板 `tools/` 的共用工具＋轉接層的 DSH 檔。ds.7「Claude 專用工具不能存在」那條拿掉：基板檔逐位元組照抄，那些檔一定在，只是 DSH 上不用。
- `dsh_setup_check.py` 的用法改成專案內的 `DIRECTOR/`（R3），必要檔多了 `DIRECTOR/INDEX.md`（R5）。
- 總監資料夾進專案、不進 git（R3）；換手只讀 `DIRECTOR/INDEX.md`（R5），提示詞是一句：「讀 `DIRECTOR/INDEX.md`，照它接手，不要重問已確認的需求。」
- 補回 ds.7 的兩個行為（建置時對照 CROSS_VARIANT_AUDIT 發現少了）：`.memsearch/` 不進 git（BOOTSTRAP 第 7 步在 DSH 不做壓縮設定，但 `bootstrap_repo.py --add .memsearch/` 照做；README 和 `DSH_OPERATIONS.md` 寫明）；派工 effort 用 DSH 的表（`dispatch_check.py --table <D>/adapters/deepseek/DSH_EFFORT_TABLE.json`）。
- 必讀鏈：ds.7 的 docs 01–13（約 191 KB）改成基板的必讀鏈，量測結果寫在 README。
- 發版前獨立審查的修正：`dsh_audit.py` 的 `loops`、`reads`、`inject`、`build` 遇到 DSH 紀錄裡被截斷的 emoji（單獨的 surrogate，例如 `\ud83e`）不再 UnicodeEncodeError、exit 1：交給基板 `audit_log` 算雜湊前先把它換成 U+FFFD，完整的 emoji 不動；`verify` 遇到這種行印 `BROKEN`、exit 1（夾具 `fixtures/lone_surrogate.jsonl`，測試 `audit_lone_surrogate`）。`SHADOW WARN` 改指 `adapters/deepseek/DSH_OPERATIONS.md`；README 安裝一節寫明 `DONE` 或 `OK` 都算裝好。

### 登記的覆寫（`adapters/deepseek/BASE_SYNC.json`）

| 基板檔 | 改了什麼 | 理由 |
|---|---|---|
| `README.md` | 整份換成變體 README | 照 `templates/VARIANT_README.md` |
| `CHANGELOG.md` | 整份換成這份 | 變體自己的紀錄；基板的在 `CHANGELOG-upstream.md` |
| `VERSION` | `3.0.0-ds.8` | 變體版號 |
| `tools/selftest.py` | 只改 README 檢查的兩處字（`test_onboarding_v210` 的必讀句、`PO_PAGE_WANTED` 的待決頁句）換成 DSH 版的句子 | DSH 沒有 Claude 待決頁、沒有 docs/11（和 cdx 同一種改法）；讀版號（B16）、預設強度（B15）、規則檔段落（B19）基板自己會讀，不再改 |

### 跟上游的紀錄（基板 3.0.0）

沿用＝基板檔逐位元組照抄，`base_sync_check.py` 驗過；改寫＝在 `adapters/deepseek/` 或登記的覆寫裡改；不做＝這個變體沒有或 DSH 上不用（檔案照抄，不刪）。

| 上游項目 | 怎麼處理（沿用／改寫／不做） | 理由 |
|---|---|---|
| `tools/_common.py`（G1） | 沿用 | 平台無關；dsh_usage 用它的 `usage_number` |
| `_common.exit_code_from`／`gate_status`（G2） | 沿用 | dsh_dispatch 照同一條規則（沒有結束碼就不是 PASS） |
| `tools/bootstrap_repo.py`（D6） | 沿用 | 取代 ds.7 的同名工具。基板預設不排除 `.memsearch/`，DSH 要帶 `--add .memsearch/`（本機路徑放 `AGENTS.local.md` 時再加 `--add AGENTS.local.md`），寫在 `DSH_OPERATIONS.md` 和 README |
| `tools/dispatch_check.py`（N1） | 沿用＋改寫（表） | 程式照抄；DSH 的 effort 表放在 `adapters/deepseek/DSH_EFFORT_TABLE.json`，用 `--table` 帶。`mechanical` 用 `off`／low（基板 B18 已加 off） |
| `memory_size_check --chain`（D4） | 沿用 | ds.7 併進基板的；這一版用它量必讀鏈 |
| `_common.usage_*`（D7） | 沿用 | ds.7 併進基板的 |
| `usage_report`、`usage_mix`（D7） | 不做 | 讀 Claude Code 的紀錄；DSH 用 `dsh_usage.py` |
| `tools/safety_gate.py`（D1） | 沿用 | ds.7 併進基板的；預設 light 寫在 `VARIANT.json`（B15） |
| `gate_check --order`／`--match`（D1） | 沿用 | 平台無關 |
| `setup_check`（D1） | 改寫 | DSH 的待決是 `PO_PENDING.md`＋`ask_user_question`，用 `dsh_setup_check.py` |
| `templates/WORK_ORDER.md`（D1） | 沿用 | 平台無關 |
| selftest `test_safety_gate_300` | 沿用 | 基板 B15 自己處理變體預設；light 另在 `selftest_deepseek.py` 測 |
| selftest `test_gate_fail_closed_300`（G2） | 沿用 | 照跑 |
| `tools/spec_gate.py`（R6、R7、C1） | 沿用＋改寫 | 工具照抄；DSH 沒有 hook，派工改由 `dsh_dispatch.py` 擋 |
| `templates/BRIEF.md` | 沿用 | 平台無關 |
| selftest `test_spec_gate_300` | 沿用 | 照跑 |
| 總監資料夾進專案、不進 git（R3、G4） | 沿用 | 照做；`dsh_setup_check` 的路徑跟著改 |
| `tools/handoff.py`（R5、C3） | 沿用 | 這一版用它跑 DW→dsh 換手測試 |
| `templates/DIRECTOR_HANDOFF.md`（R5、C10） | 沿用 | 平台無關 |
| `tools/delivery.py`（C2、C4） | 沿用 | 平台無關 |
| `tools/worktree.py`（D3、G6） | 沿用 | 取代 ds.7 `dsh_session.py` 的 worktree 參數；dsh_dispatch 用它開 worktree |
| `tools/install.py`（C7） | 沿用＋改寫 | 基板工具用它裝；轉接層另用 `install_deepseek.py` |
| `templates/VARIANT_README.md`（D8、G8） | 沿用 | README 照它寫 |
| `docs/13`、`docs/14`（G5） | 沿用 | 平台無關 |
| 「隔離要能驗證」（C8） | 沿用 | DSH 用 `worktree.py status|cwd` 驗 |
| `transcript_audit` 的 `lines`（C9） | 不做 | 讀 Claude Code 紀錄；DSH 用 `dsh_audit.py` |
| `gate_check --final` 要真的跑完（D2） | 沿用 | ds.7 併進基板的 |
| `loop_guard` 的 `wait_tools`（D5） | 沿用 | `dsh_audit loops` 用它的核心 |
| `release.py` 的變體版號（plan 6.9-3） | 沿用＋改寫 | 照它發版；序號接續由 `ds_version.py` 另外擋 |
| `tools/privacy_scan.py`、`privacy_allow.txt` | 沿用 | 發版前一樣要 CLEAN |
| 必讀瘦身（G5、R4、D9）、小白鏈 `docs/12a` | 沿用 | 量過的數字寫在 README |
| 審查第一、二階段的修正（P1-x、P2-x） | 沿用 | 跟著基板檔照抄 |
| `hook_guard.py`、`setup_project_settings.py`、`poll_hint.py`、`settings.runtime-guard.json`、`guard_sessions.json` | 不做 | DSH 沒有 hook；指令檢查改用 `dsh_guard.py`（手動跑）＋事後 `dsh_audit.py` |
| `doctor.py` | 不做 | 查 Claude Code 的 hook 設定；DSH 用 `dsh_doctor.py` |
| `context_probe.py` | 不做 | 要啟動 `claude` |
| `choice_reconcile.py`、`browser_check.py`、`templates/choice_page.html` | 不做 | DSH 沒有 Artifact 選項頁；待決用 `ask_user_question`＋`PO_PENDING.md` |
| `tools/container/` | 不做 | 容器裡跑的是 Claude Code worker；DSH 用 `subagent`＋worktree |
| `docs/11_claude_desktop.md`、`templates/CLAUDE_PROJECT_SECTION.md` | 改寫 | DSH 版是 `adapters/deepseek/DSH_OPERATIONS.md`、`AGENTS_PROJECT_SECTION.md` |
| 遷移：最終驗收、讀法、換總監、初衷卡、總監資料夾、`delete_guard` exit 2、Standard／Strict 工單、空紀錄、`memory_size_check` INVALID、`EXIT_CODE:` | 沿用 | 照做 |
| 延後：`base_sync_check.py` | 沿用 | 已在 B6 進基板；轉接層只留入口 |
| B1 `scope_check --candidate`、B4 大小上限和保護測試 | 沿用 | 平台無關 |
| B2 `gate_check --final` 的失敗字樣、B12 `--skip-old-e2e` | 沿用 | 平台無關 |
| B3 只發驗過的 commit、B5 describe、B9 公開掃描、B14 序號接續 | 沿用 | `release_ds.py` 交給基板 `release.py`；`ds_version.py` 照留（多查 CHANGELOG 標題） |
| B6 `readme_check.py`、`base_sync_check.py` | 沿用 | README 照新的 `templates/VARIANT_README.md` 補齊，`readme_check` PASS；`base_sync_check` 見上 |
| B7 README「所屬系列」等節 | 改寫 | 變體 README 自己寫（覆寫），凍結 SHA 改 9b10371 |
| B8 `gate_check --report-skeleton` | 沿用 | 平台無關 |
| B10 `status_gen` 的 LOOPS 段 | 沿用 | 讀 `loop_guard scan --out`；DSH 的 `dsh_audit loops --out` 照舊 |
| B11 Claude 專用工具標選用、變體自己的 effort 表 | 沿用＋改寫 | 選用表照抄；effort 表不用 `EFFORT_TABLE*.json` 檔名（見「新增」和「待總監」） |
| B13 `bootstrap_repo --add` 的 `/` 路徑 | 沿用 | 平台無關 |
| B15 變體預設強度 | 沿用 | `VARIANT.json` `default_strength` light；拿掉 `safety_gate.py` 覆寫 |
| B16 selftest 讀變體版號 | 沿用 | selftest 覆寫只剩 README 檢查字 |
| B17 `loop_guard` 的兩條細判斷 | 沿用 | 刪掉 `dsh_audit.py` 的兩支副本，改餵 `text_before` |
| B18 effort `off` | 沿用 | DSH 表的 `mechanical` 改成 off／low |
| B19 必讀鏈算進規則檔段落 | 沿用 | `VARIANT.json` `rules_section`；兩條鏈的數字在 README 量測和報告 |
| 小修：`report_vs_audit` 重建工具名、一題一個號碼（`CH-xx`）、`--help` 的 UTF-8 | 沿用 | `dsh_audit.py build` 寫 `kind=rebuild` 時印對工具名 |
| 延後：CI 收據（C5）、整合試跑（C6） | 不做 | 基板也延後到 3.0.x |
| 基板「留到 3.0.x」的審查 P2 | 沿用 | 跟基板同一個排程 |

### 拿掉（NOT_PORTED）

| 項目 | 為什麼沒做 | 少了它會怎樣 | 替代做法 |
|---|---|---|---|
| 派工前的 PreToolUse 閘門 hook（clddw 有） | DSH 沒有 hook | 總監可以跳過 `dsh_dispatch.py` 直接叫 `subagent` | 規則要求先跑 `dsh_dispatch.py`；事後 `dispatch_check --log`、`gate_check --match --dispatch-log` 會 FAIL，`dsh_audit.py build` 的紀錄有每一次 `subagent` |
| PostToolUse 動作紀錄 hook | 同上 | 沒有即時紀錄 | `dsh_audit.py` 從 DSH session 紀錄事後重建 |
| 以上「不做」列的 Claude 專用工具 | DSH 上用不到 | 無 | 檔案照抄留著（不刪，`base_sync_check` 才比得過）；DSH 對應工具見上表 |

### 舊版紀錄

- 2.6.0-ds.7 以前有 11 版沒有「對齊初衷」行（基板 selftest 會擋）。這一版在每版標題下補一行，說明當時沒寫、現在補記；舊版內容不改。

### 已知限制／待總監

- 已解決（基板 9b10371）：`release.py` 擋序號從 1 重來（B14）；預設強度掛點（B15）；selftest 讀 `BASE_VERSION`（B16）；ds.7 兩條 loop 判斷（B17）；effort `off`（B18）；AGENTS 段落算進必讀鏈（B19）；`base_sync_check`、`readme_check` 進基板（B6）。
- 基板的錯（沒在 dshdw 改）：基板 B11 讓 `adapters/*/EFFORT_TABLE*.json` 變成預設表，但 `test_dispatch_effort_250` 沒有像 B11 的測試那樣在「變體有自己的表」時跳過，所以有這種檔的變體全套會錯 2 項。dsh 先把表取名 `DSH_EFFORT_TABLE.json`、照舊用 `--table`；基板修好後可改回 `EFFORT_TABLE_DSH.json`，吃 B11 預設。
- README 的兩句檢查字（Claude 待決頁、docs/11）仍要覆寫 `tools/selftest.py`；基板要不要讓變體自己提供這兩句，總監決定。
- 一個帶著基板 `v3.0.0` tag 的變體 repo，`release.py` 會擋 `3.0.0-ds.8`（審查 P2-16）；發版前先確認 dsh repo 沒有基板的 tag。

### 遷移

- 從 2.6.0-ds.7 升上來：先照 `CHANGELOG-upstream.md` 的 3.0.0「遷移」做完；用基板 `tools/install.py install --to <REPO>/DIRECTOR/tools --execute` 裝工具，再跑 `python -I -X utf8 adapters/deepseek/install_deepseek.py install --to <REPO>/DIRECTOR --execute`；專案 `AGENTS.md` 的段落換成 `adapters/deepseek/AGENTS_PROJECT_SECTION.md`；最後跑 `dsh_doctor.py` 和 `dsh_setup_check.py <REPO>/DIRECTOR`，兩個都 PASS 才算完成。
- 原本呼叫 `tools/dsh_*.py` 的地方改成 `DIRECTOR/adapters/deepseek/dsh_*.py`；`dsh_session.py --worker-worktree` 等改成 `tools/worktree.py`。
- 派工：每次開 worker 前跑 `dsh_dispatch.py`，看到 `GO` 才叫 `subagent`，把印出的 `LOG:` 那行記進 `DIRECTOR_LOG.md`。

### 致謝

基板 DIRECTOR-WORK（MIT）；clddw 3.0.0-cld.1 的 `base_sync_check.py` 和 `tools/selftest.py` 讀版號的改法（都已進基板）、clddw 1e350a0 合併 9b10371 的做法；ds.7 以前的 dsh 工作。

對齊初衷：
1. 幫到誰：用 DeepSeek Harness 的總監和 PO。規格沒確認就不能派工，DSH 沒有 hook，改由派工工具擋、事後工具查；預設強度 light，硬線照開。
2. Desktop：DSH 桌面版讀專案的 `AGENTS.md`；沒有新的每輪步驟，只多「派工前跑一次 `dsh_dispatch.py`」。
3. 服務的初衷：先談清楚再動手；硬線靠工具，不靠文字；一個基板加轉接層，不各自分岔。

## 2.6.0-ds.7（2026-11-24）

對齊初衷：這一版當時沒寫這一行；3.0.0-ds.8 補記，當時的內容不追補。

本版集中修復交接研究階段發現的所有工具、文件與環境缺陷（A1～A10、B2 與 CI 補齊），確保「閘門真的會擋」在乾淨 worktree、不完整 E2E、Token 統計、worktree ignore、session 稽核與環境健檢上全面落實。

### 閘門與範圍檢查（A3、A4）
- **A3 `scope_check.py --candidate` 與 `safety_gate.py`**：即使工作樹停在 `base` 且完全乾淨，`scope_check.py --candidate <SHA>` 仍會對 `since..candidate` 差異執行 `FORBIDDEN`／`OUTSIDE`／`PROTECTED` 掃描；`gate_check.py --match --candidate <SHA>` 同步把 `candidate` 傳入 `safety_gate.order_problems`，以 candidate commit 的 blob 雜湊驗證 `TESTS_LOCKED`。
- **A4 `gate_check.py --final` 驗證 E2E 真正完成**：不再只看 `evidence/E2E/` 有無非空檔；要求明確成功結束證據（`EXIT_CODE: 0` 或 `RESULT: PASS`），捕捉非零結束碼與 `Traceback`/失敗標記；未完成時報 `E2E_INCOMPLETE`（僅在 PO 明確接受時以 `--allow-incomplete-e2e` 降級為 WARN，非零 exit 或失敗標記仍 FAIL）；新增 `--final --candidate <40 位 SHA>` 核對 `CANDIDATE_HEAD:`／`COMMIT:`，並對 `partial` 的 `usage.json` 輸出 `~ WARN USAGE`。

### 用量、稽核與環境工具（A1、A2、A5～A9、B2）
- **A1 / A2 / A8 `dsh_usage.py`**：
  - `lastPromptTokens` 修正為僅計入 prompt 側（`input + cacheRead + cacheWrite`），移除誤併入的 `outputTokens`，與 DSH `contextPressure.pressureTokens` 一致（實測 120 份本機投影全數 0 誤差）。
  - `--from-jsonl` 改為即使存在 projection cache 也實際重算 JSONL totals 與最後一請求 prompt tokens（並補齊 `sandbox`／`approval`／`surfaceTokens`），支援 `llm/retry-started` 與 `(turn, step, attempt)` slot 覆寫。
  - 新增 `read_number()`／`read_usage()` 攔截非數值、bool、負數或非有限浮點欄位，紀錄警告並標記 `partial: true`。
- **A5 / B2 `dsh_session.py` & `dsh_audit.py`**：
  - `_DECODER` 改由 `stdin` JSON 傳遞檔案路徑清單（避免 Windows 命令列長度上限），`header` 模式優先只讀前 8 KB 前綴並在需要時回退全檔（實測 121 份真實 header 僅約 0.15 秒）。
  - `selected_sessions()` 修正為 root session 先於 subagent（確保無 projcache 時先收集 `subagent/catalog` 命名），並先依 projcache／batch header 預過濾 `--project-dir`／`--since`／`--until`／`--session`，再僅對命中 session 全檔解壓（單一 session 重建從 ~24.7 秒降至 1 秒內，且不再對無關損壞或空 log 印誤警）。
- **A6 `dsh_audit.py reads`**：支援多段前導語句（`$env:...`、`Set-Location`、`cd`、`cmd /c`、`pwsh -c`）、Windows 路徑與反斜線（`posix=False`）、`Get-Content`/`gc` 的 `-Path`/`-LiteralPath`/`-TotalCount`/`-Encoding` 等參數，並在引號無法解析時累加 `"unparsed"` 計數。
- **A7 `bootstrap_repo.py`**：改用 `git rev-parse --git-path info/exclude`（並附 `commondir` 後援），於 linked git worktree 執行時正確寫入主 repo 共用 `info/exclude`，不再漏抓 `.memsearch/`。
- **A9 & `dsh_doctor.py` / `dsh_setup_check.py`**：`dsh_session.py` 與 `dsh_doctor.py` 實測檢查 Node ≥ 22 與 `zlib.zstdDecompressSync`（保留 `DSH_NODE` 嚴格覆寫語意）；`dsh_doctor.py` 更新 `REQUIRED_TOOLS` 至 42 項、只從 `- id: agent-default-model` 區塊讀預設模型與 effort，並對 `danger-full-access + never` 補上未受限提示；`dsh_setup_check.py` 納入並驗證 `loop_guard`；`dsh_guard.py`、`dsh_setup_check.py`、`verify_dsh_run.py` 將 `sys.stdout.reconfigure(encoding="utf-8")` 移至 `parse_args` 之前。

### 文件對齊、CI 與驗證（A10）
- **A10 文件與指引修正**：統一 `docs/11_dsh_operations.md`、`templates/WORK_ORDER.md`、`README.md`、`DEEPSEEK-PORT.md` 與 `docs/08_safety_rules.md` 對「預設 `--worker-worktree` 獨立 git worktree、僅在宣告時退回 `--shared`」的說明；`docs/11` 新增「提示詞規則 vs 工具檢查 vs 硬防護」對照表；修補 `BOOTSTRAP.md`（納入 `docs/13_safety_gates.md`、修正 `DIRECTOR/research/`、移除過時寫法並指向 `ran_line.py` 與 `gate_check.py --final`）；更新 `tools/DSH-TOOLS.md`；精簡 `docs/06_resume_lossless.md` 與 `docs/08_safety_rules.md`，使 4 份每輪必讀文件總計 10,276 bytes LF（低於 11,000 bytes 上限）。
- **CI 與測試**：新增 `.gitattributes` 與 `.github/workflows/ci.yml`（Windows + Ubuntu Python 3.9/3.12 + Node 24）；更新 `selftest_ds.py` 中 CI 安全測試與 E2E fixture，並新增 7 項 `2.6.0-ds.7` 回歸測試（`tests=115`）。

## 2.6.0-ds.6（2026-11-22）

對齊初衷：這一版當時沒寫這一行；3.0.0-ds.8 補記，當時的內容不追補。

跟上上游 DW 2.6.0（分支 `claude/dw-v260`，本機 commit 787f67b）。上游 2.6.0 的兩個新工具和三個工具的新選項都是自己執行、只讀，不靠 hook，所以五支工具原樣搬（和上游逐位元組相同，換行 LF）。ds 序號不加：這一版沒有新的 DSH 試驗修正。安全閘門全部保留，不加回 OpenSpec／SDD。每輪必讀（指示鏈）沒有變大。上游原文見 `CHANGELOG-upstream.md`。

### 遷移（從 2.5.0-ds.6 升上來要注意的）
- 不用改任何東西：新工具都要自己執行。舊的 `pre_tr`、`pack_check` 設定和 manifest 照樣通過。
- 讀最後一行的腳本注意：`pack_check.py` 最後一行結尾多 `unique=n`，`pre_tr.py` 最後一行結尾多 `inputs_bad=n`。
- `templates/TEST_REQUEST.md` 多一行 `CODE_REFS:`；有照抄這份範本的，要自己再抄一次。

### 上游 2.6.0 各項怎麼處理
| 上游 | 處理 | dshdw 的檔案 |
|---|---|---|
| N1、N5 `ruler_check.py` | 原樣搬 | `tools/ruler_check.py`、`docs/07` |
| N2 `run_plan_check.py`＋TEST_REQUEST `CODE_REFS:` | 原樣搬 | `tools/run_plan_check.py`、`templates/TEST_REQUEST.md`、`docs/07` |
| N3 `pre_tr.py` 的 `inputs` | 原樣搬；鎖檔一句改成「只看這個 DSH session 自己起的程序樹」 | `tools/pre_tr.py`、`docs/06b` |
| N4 `pack_check.py` 的 `unique=`、`required_segments` | 原樣搬 | `tools/pack_check.py`、`docs/07` |
| N6 `waiver.py` 多線、`--to` | 原樣搬 | `tools/waiver.py`、`docs/04` |
| docs/04 放行條件數字化、收尾一次寫豁免 | 改寫：dshdw 沒有 98%／99% 停工線，寫進「停工線與用量重置」一節，用量照 DSH 帳號頁，讀不到判 UNKNOWN 不放行 | `docs/04` |
| docs/07 模擬時鐘 | 原樣搬 | `docs/07` |
| docs/10 第 127～134 條 | 原樣搬；不放進 agent instructions | `docs/10` |
| CHANGELOG／VERSION／README | 本段、`VERSION`、README 新節；`CHANGELOG-upstream.md` 補上游 2.6.0 原文 | `CHANGELOG.md`、`CHANGELOG-upstream.md`、`VERSION`、`README.md` |

### 已知限制
- `ruler_check.py` 只看你給的正規式、glob 和截斷計數鍵；量尺選錯欄位它看不出來，只保證「0 筆、太少、對不上實際的一行、截斷」不會被當成結果。
- `run_plan_check.py` 只查計畫寫的 `path:line` 在 commit 裡存在、log 有沒有印出計畫的參數；程式位置寫錯行但檔案有那麼多行，它看不出來。
- 表現層用模擬時鐘（docs/07）是文件規則，沒有工具自動檢查。

### 驗證
- `selftest_ds.py`：2.5.0-ds.6 是 101 項，這一版 108 項；結果見本版 commit 前的實跑。
- 五支工具和上游 2.6.0 逐位元組相同（去掉 CR 後比 SHA-256）。

## 2.5.0-ds.6（2026-11-16）

對齊初衷：這一版當時沒寫這一行；3.0.0-ds.8 補記，當時的內容不追補。

WO-DS-013。跟上上游 DW 2.5.0（tag v2.5.0，decab48）。上游 2.5.0 的新檢查本來就是自己執行、預設只提醒，不靠 hook，所以多半原樣搬；要改寫的只有讀紀錄的兩項（loops 的時間範圍、最常重讀的檔案），因為 dshdw 讀的是 DSH 的 `session.v4.jsonl.zstd` 事件，不是 Claude 的 transcript。ds 序號不加：這一版沒有新的 DSH 試驗修正。安全閘門全部保留，不加回 OpenSpec／SDD。每輪必讀（指示鏈）沒有變大。上游原文見 `CHANGELOG-upstream.md`。

### 遷移（從 2.4.0-ds.6 升上來要注意的）
- 不用改任何東西：新檢查都要自己執行，預設只提醒（`--strict` 才會 exit 1）。
- **`dsh_audit.py loops --since／--until` 的算法變了**（F1）：以前照 session 開始時間挑整個 session，現在每個呼叫照自己的時間，只算 [since, until) 裡的呼叫（`--until` 那天整天都算）。所以前一天開、今天還在跑的 session 會算進「今天」，跑過 `--until` 的 session 只算範圍內那一段；同一個範圍的數字可能和 2.4.0-ds.6 不同。`--events` 檔也照呼叫時間過濾。`dsh_usage.py --loops` 的 LOOPS 行跟著變；`build`、`inject` 和 `dsh_usage.py` 的主表不變，仍照 session 開始時間。
- 要用 effort 檢查，就在 DIRECTOR_LOG 的 DISPATCH 行尾加 `| class=<類別> effort=<off|low|high|max> model=deepseek-flash`；舊的 DISPATCH 行 `gate_check.py` 照樣認得，只是 `dispatch_check.py --log` 會提醒。`templates/DIRECTOR_FILES.md` 的範例行已經加上。
- `templates/.pre-commit-config.yaml` 多一個 `dshdw-conflict-markers` hook（pre-commit 內建的 pygrep，不下載）；有照抄這份範例的，要自己再抄一次。
- 上層 `README.md` 加「2.5.0-ds.6 新增的小幫手（選用）」一節，檔案地圖、防護表、已知限制跟著補；最上面的提示詞沒有改（逐位元組相同）。

### 已知限制
- `dsh_audit.py reads` 不給每個檔案的成本：DSH 的 token 用量記在每一步模型回應（`assistant/message` 的 `usage`）上，不在每個工具呼叫上，所以上游的「加權成本」在這裡是 NOT_VERIFIED，只給次數和讀回來的 bytes。它只認得 DSH 的 `read` 工具和 pwsh／bash 的 `cat`、`head`、`tail`、`sed -n`、`Get-Content`；用 `run_code` 或腳本讀的檔不算。會印檔案路徑，只在本機看。
- 只有 `loops` 和 `reads` 照每個呼叫的時間；`build`、`inject` 和 `dsh_usage.py` 的主表仍照 session 開始時間（`dsh_usage.py` 的主表讀投影快取，沒有每個呼叫的時間）。
- `dispatch_check.py` 的 effort 只認 DSH 的 `off / low / high / max`。上游表裡 `xhigh` 的類別在這裡是 `high` 或 `max`，`routine` 是 `low` 或 `high`，另外多一個 `mechanical`（`off` 或 `low`）；這是照 `docs/05` 的判斷原則換算的，沒有 DSH 試跑驗證過哪個等級最省（NOT_VERIFIED）。
- `dispatch_check.py --dup` 只比字詞：同一件事換了說法比不出來，不同的事用了相同的詞會誤報。它是「先去看一下」的提醒，不是判定。
- `delete_guard.py` 只找完整路徑和檔名照字面出現的地方；用萬用字元、變數組出來的路徑找不到。沒給 `--repo` 也沒有 `--refs` 對到檔案時印 WARN（等於沒查）。
- N6、N7 是文件和範本，沒有工具自動檢查填寫內容。
- README 新增的 1 張 mermaid 圖（共 14 張）只用 `readme_236` 的規則檢查語法，本機沒有畫出來（NOT_VERIFIED），推送後看 GitHub 頁面。

### 上游 2.5.0 各項怎麼處理（總監裁決，WO-DS-013 第 0 節）
| 上游 | 處理 | dshdw 的檔案 |
|---|---|---|
| F1 LOOPS 照 `--until` | 改寫：`dsh_audit.py loops` 每個呼叫照自己的時間只算 [since, until)；挑 session 時只跳過 `--until` 之後才開的 | `tools/dsh_audit.py`、`tools/dsh_usage.py`（說明） |
| F2 RESTART NOT_ENOUGH_DATA | 不搬：dshdw 沒有 RESTART／損益兩平統計 | — |
| F3 `either_quoting` | 搬（selftest helper） | `tools/selftest_ds.py` |
| N1 `dispatch_check.py --log` | 搬工具；難度表換成 DSH 的 effort（`off / low / high / max`），加 `mechanical` 類 | `tools/dispatch_check.py`、`docs/05`、`templates/DIRECTOR_FILES.md` |
| N2 `round_check.py` 獨立診斷 | 原樣搬；「不同模型」寫成另開的子代理 session、別的 DeepSeek 模型或人 | `tools/round_check.py`、`docs/07` |
| N3 `delete_guard.py` | 原樣搬 | `tools/delete_guard.py`、`docs/06b` |
| N4 `dispatch_check.py --dup` | 原樣搬 | `tools/dispatch_check.py`、`docs/05` |
| N5 `usage_mix.py --reads` | 改寫成 `dsh_audit.py reads`：讀 DSH 事件，DSH 的讀檔工具與參數；成本 NOT_VERIFIED，只給次數和 bytes | `tools/dsh_audit.py` |
| N6 `GATE_FEASIBILITY.md` | 原樣搬 | `templates/GATE_FEASIBILITY.md`、`docs/07` |
| N7 `SETTINGS_MANIFEST.md` | 原樣搬 | `templates/SETTINGS_MANIFEST.md`、`docs/07` |
| N8 程序衛生＋pre-commit 範例 | 搬；「停背景工作看整棵程序樹」改成「只停這個 DSH session 自己起的程序樹」；hook 名 `dshdw-conflict-markers` | `docs/06b`、`templates/.pre-commit-config.yaml` |
| N9 docs/10 第 82～126 條 | 原樣搬（hook 名、effort、程序樹用 DSH 的說法）；不放進 agent instructions | `docs/10` |
| N10 CHANGELOG／VERSION／README | 本段、`VERSION`、README 新節；`CHANGELOG-upstream.md` 補上游 2.5.0 原文 | `CHANGELOG.md`、`CHANGELOG-upstream.md`、`VERSION`、`README.md` |

### README
- 啟動提示詞沒有改（逐位元組相同；提示詞裡沒有版本號）。
- 新增「2.5.0-ds.6 新增的小幫手（選用）」：工具表（7 列、3 欄，手機上不擠）、怎麼用（4 行命令）、DISPATCH 行的寫法和 `reads` 只在本機看的說明、1 張圖（刪檔之前的五步）；照上游 README 2.5.0 段改寫成 dshdw 的工具名和 effort。
- 檔案地圖（docs/05、06b、07、templates、tools）、防護表（`dispatch_check`、`delete_guard`）、已知限制跟著更新。

### Credits（借用的概念；都沒有複製程式碼；沿用上游 2.5.0 的 Credits，2026-11-16 上游查）
| 來源 | 授權 | 借了什麼 |
|---|---|---|
| Claude Code 官方文件〈Model configuration〉〈Subagents〉 | 文件 | 依難度選 effort、max 只暫時用；子代理各自設模型與 effort，獨立診斷用唯讀代理（N1、N2，經上游；dshdw 換成 DSH 的等級） |
| Google SRE book〈Eliminating Toil〉 | CC BY-NC-ND 4.0 | 找出重複、沒有長久價值的工作：重讀路徑、重複派工（N4、N5，經上游） |
| Google SRE book〈Postmortem Culture〉 | CC BY-NC-ND 4.0 | 根因由別人審查、每條教訓要有後續行動（N2、N9，經上游） |
| Google SRE workbook〈Canarying Releases〉 | CC BY-NC-ND 4.0 | 指標要能歸因於變更本身、用注入的錯誤證明指標抓得到壞變更（N6、N8，經上游） |
| git 文件〈gitattributes〉〈git-grep〉 | GPL-2.0（文件隨 git 發布） | 換行屬性（N8）；`-F` 固定字串只搜追蹤檔（N3，經上游） |
| Google Cloud Storage〈Soft delete〉 | CC BY 4.0 | 刪除先保留一段可復原期，再真刪（N3，經上游） |
| pre-commit | MIT | `pygrep` 本機 hook 的設定格式（N8，dshdw 不依賴） |

### 驗證
- `selftest_ds.py`：2.4.0-ds.6 是 90 項，這一版 101 項；Python 3.11 和 3.9 各跑一次，都是 101/101、skip=0。
  - 新增 11 項：`loops_until_250`（一個跨兩天的 session：第 1 天 repeat=1、第 2 天 2、兩天和不給範圍都是 3、最後一天之後 0；`by_calls` 挑 session；2 個 mutation，上一版的程式在第 1 天就會算錯）、`quoting_either_250`、`dispatch_effort_250`（DSH 等級、上游的 `xhigh`／`medium` 算不認得、`--table`、`--strict`、exit 2；2 個 mutation）、`dispatch_dup_250`（NEXT_STEP 和 commit 標題、中文兩字一組、門檻；1 個 mutation）、`round_diagnosis_250`（第 3 組沒寫、寫成實作者本人、有寫就安靜、第 2 組還不用；1 個 mutation）、`delete_guard_250`（有引用／沒引用、只印檔名和行號、從不刪、檔案自己不算；1 個 mutation）、`reads_250`（合成 DSH 事件、fork 副本只算一次、成本 NOT_VERIFIED、輸出沒有真實路徑；2 個 mutation）、`gate_feasibility_250`、`settings_manifest_250`、`process_hygiene_250`（上游 2.5.0 的測試）、`lessons_intake_250`（docs/10 編號連續、47 個收件匣編號各一條規則、AGENTS 段落不載入 docs/10）。
  - 安全閘門的 11 項函式內容和 2.4.0-ds.6 逐字相同，都通過；`safety_gate.py` 和 `safety` 區塊沒改。
- `test_verify_dsh_run.py`（Python 3.11、3.9）。
- 指示鏈（`memory_size_check.py --chain`，AGENTS 段落＋每輪必讀 docs/01、03、06、08，LF）：14,189 bytes，和 2.4.0-ds.6 相同（這些檔都沒改），上限 65,536。docs/10 變大（25,488 → 36,394 bytes，CRLF）但不在指示鏈裡。
- fixture 全是合成資料，沒有真實紀錄的內容和真實路徑。

## 2.4.0-ds.6（2026-11-15）

對齊初衷：這一版當時沒寫這一行；3.0.0-ds.8 補記，當時的內容不追補。

WO-DS-012。跟上上游 DW 2.4.0（tag v2.4.0，df8ddfd）。上游 2.4.0 新增的小幫手多半是 Claude Code hook（PreToolUse、PostToolUse、SessionStart）；**DSH 一個 hook 都沒有**，所以這一版把它們全部改成事後檢查，或由 agent 照規則在恢復時自己跑一次。ds 序號不加：這一版沒有新的 DSH 試驗修正。安全閘門全部保留，不加回 OpenSpec／SDD。上游原文見 `CHANGELOG-upstream.md` 和上游 repo。

### 遷移（從 2.3.0-ds.6 升上來要注意的）
- **`dsh_audit.py loops` 的輸出格式變了**（`LOOPS_VERSION = 2`，JSON 的 `version` = 2）。每行改成上游 `loop_guard` 的樣子：`LOOP <類別> tool=T args=<雜湊> count=N calls=A..B reminders=K session= agent= at=<時間>`，後面依類別多 `window= total=`、`result= no_text_between`、`result=`、`reason=`、`result= last_call`，行尾照舊可能有 `copies=N`。有程式解析 2.3.0-ds.6 那種 `LOOP <類別> session= agent= call= at= tool= key=` 行的，要跟著改。
- **`bad_args` 的判法照上游**：同一個工具在 20 次呼叫內被拒 2 次以上才算一筆（2.3.0-ds.6 是每一次被拒都算一筆）。`BAD_ARGS` 那一行不變，照舊列全部被拒的次數、比例、前 5 名。
- **`child_error_unhandled` 會查了**：session 的最後一個呼叫是失敗的子代理呼叫（`subagent`、`wait_agent`）就算一筆。輸入裡有子代理呼叫的結果時，JSON 的 `not_verified` 是 `[]`；完全沒有時才是 `["child_error_unhandled"]`。只認得舊值的讀法要改。
- 新參數：`--config FILE`（上游 `loop_guard` 的設定檔格式，含 `allow`）、`--retry-errors`、`--ping-pong`、`--bad-args`。`--rounds R` 照舊可用，等於 `--ping-pong 2R`（預設 6 次＝3 輪，和以前一樣）。數值都要 ≥ 2，不合法印 NOT_RUN（exit 2）。
- `loops` 最後多一行 `LOOPS repeat=n retry_same_error=n ping_pong=n poll_no_progress=n bad_args=n child_error_unhandled=n|NOT_VERIFIED calls=n sessions=n`，在 `DSH_LOOPS` 之前。
- `status_gen.py` 的 `LOOPS` 行只列不是 0 的類別（加 `child_error_unhandled=NOT_VERIFIED`）：整行太長會被中間截斷。
- **AGENTS.md 的總監段落多一行**（`templates/AGENTS_PROJECT_SECTION.md`）：「DSH 自動壓縮或任何中斷後，先跑一次 `resume_inject.py`」；規則包網址也改成本 repo（原本指到上游 Claude 版）。已經貼過舊段落的專案要重貼。段落 2974 → 3147 bytes（LF），整條指示鏈的量法見下面「驗證」。
- **repo 改名**：網址改成 https://github.com/scottpuppylu/dsh-DIRECTOR-WORKER 。README 的啟動提示詞、BOOTSTRAP 的 `git clone` 都換了新網址；舊網址 GitHub 會轉到新的（`git ls-remote` 用舊網址實測拿到同一個 HEAD）。
- `release.py` 最後多一步 `describe`：把 GitHub repo 描述裡的版本號改成新版。要 `gh` 有改 repo 設定的權限；dry run 多列一個 PLAN。

### 已知限制
- 上游 2.4.0 的三個即時功能在 DSH 都沒有：打轉時當場提醒（`hook_guard --loop-guard`）、重開或壓縮時自動接回（SessionStart）、工具結果旁的注入警告（PostToolUse）。這裡全部是事後查，或靠 agent 照規則自己跑；`loops` 的 `reminders=` 只是「當場提醒的話會提醒幾次」。
- `resume_inject.py` 要 agent 自己記得跑。DSH 自動壓縮後 agent 是不是真的會照 AGENTS.md 那一行先跑：NOT_VERIFIED（這一版沒有做 DSH 試跑）。
- `child_error_unhandled` 只看「session 最後一個呼叫是失敗的子代理呼叫」。子代理結束事件（`user/message`，`source.kind` = `subagent-settled`）的失敗狀態，本機紀錄只看過 `completed`，不猜。
- `dsh_audit.py inject` 會誤報：本機 103 個 session 的 86 筆幾乎都是 agent 讀了本 repo 講提示注入、安全規則的文件和測試樣本。也會漏：換句話說、拆行、別的語言或編碼都抓不到。它只是安全帶，真正的規則仍是「只有使用者在對話裡說的才算指令」。
- 共用的四類（repeat、retry_same_error、ping_pong、poll_no_progress）照總監裁決只對齊門檻和輸出格式，判法維持 dshdw 的：`retry_same_error` 要求兩次之間沒有寫出來的文字、`poll_no_progress` 用 DSH 的讀取類工具清單，也沒有搬上游「同一個呼叫只歸一類」的優先順序，所以同一串呼叫可能同時是 repeat 和 poll_no_progress。
- `dsh_usage.py --loops` 預設不開：讀全部 session 約多 1 分 45 秒，而且要 Node。
- DSH 有沒有可匯出的官方用量指標或 API：NOT_VERIFIED（docs/04 的交叉核對只用 DSH 自己的兩條讀法）。
- README 新增的 3 張 mermaid 圖（共 13 張）只用 `readme_236` 的規則檢查語法，本機沒有畫出來（NOT_VERIFIED），推送後看 GitHub 頁面。

### 上游 2.4.0 各項怎麼處理（總監裁決，WO-DS-012 第 0 節）
| 上游 | 處理 | dshdw 的檔案 |
|---|---|---|
| L1 `loop_guard.py`（打轉提醒） | 改寫：不另搬一支，上游有、dshdw 沒有的部分補進 `dsh_audit.py loops`（`child_error_unhandled`、`bad_args` 每工具 2 次、門檻、`reminders`、`allow`、設定檔）；`LOOPS` 行接到 `dsh_usage.py --loops` | `tools/dsh_audit.py`、`tools/dsh_usage.py`、`tools/status_gen.py`、`tools/fixtures/loops/` |
| L2 `resume_inject.py` | 搬核心（表頭四行＋未結段，2 KB 上限）；拿掉 SessionStart 的部分，改成 AGENTS.md 段落一行和 docs/06b 第 0 步 | `tools/resume_inject.py`、`templates/AGENTS_PROJECT_SECTION.md`、`docs/06b`、`docs/06`、`BOOTSTRAP.md` |
| L3 `inject_scan.py` | 只搬 `scan FILE` 和 `scan_text()`；新增 `dsh_audit.py inject` 掃 DSH 紀錄裡的工具輸出；不印比對到的文字 | `tools/inject_scan.py`、`tools/dsh_audit.py` |
| L4 skills | 不搬（上游也不採用） | — |
| L5 完成前驗證、系統化除錯、請人審查 | 搬，加 DSH 的說明（沒有 hook 會擋） | `docs/07` 第 8 節 |
| L6 停止規則的對照 | 已搬（2.3.0-ds.5 已有 `round_check` 的條件表） | — |
| L7 hook 在 subagent 的限制 | 改寫成原則：dshdw 全靠事後檢查，子代理一樣 | `docs/06b` |
| L8 pre-commit／gitleaks 範例 | 搬，改成 dshdw 的字樣 | `templates/.pre-commit-config.yaml`、`templates/.gitleaks.toml` |
| L9 用量交叉核對 | 改寫：用 DSH 自己的來源（投影快取對事件紀錄），官方指標 NOT_VERIFIED | `docs/04` |
| L10 `completion.py` 的 `depends_on` | 搬（`completion.py`、`secret_mask.py` 原樣） | `tools/completion.py`、`tools/secret_mask.py` |
| L12 規格審查的說法 | 搬上游的更正；dshdw 同一句錯話一起改（docs/02 兩處、docs/12 兩處、`templates/SPEC_REVIEW.md`、README 的 Standard 列「規格審查選用」），加 selftest 擋住 | `docs/02`、`docs/12`、`templates/SPEC_REVIEW.md`、`README.md`、`tools/selftest_ds.py` |

### README
- 啟動提示詞只換 repo 網址，其他逐位元組不變（2,332 → 2,329 bytes；`readme_236` 的固定 hash 一起換）。
- 圖 2（git 怎麼走）和圖 3（DSH 只會事後查）改成由上往下（TD），在 GitHub 上不會被擠小。
- 新增「2.4.0-ds.6 新增的事後檢查（選用）」：工具表、怎麼用、3 張圖（打轉怎麼被查到、中斷或壓縮後先看重點、提示注入警告），照上游 README 2.4.0 段改寫成事後檢查的版本。
- 打轉偵測段、Claude 版對照表、防護表、已知限制、檔案地圖跟著更新；Standard 的規格審查列改正。

### Credits（借用的概念；都沒有複製程式碼。2.3.0-ds.6 的 Credits 見下方該段）
| 專案 | 授權 | 借了什麼 |
|---|---|---|
| claude-flow（tool-loop guardrail） | MIT | 對工具和參數雜湊、到門檻提醒（L1，經上游 2.4.0） |
| pydantic-deepagents（stuck-loop 文件） | MIT | 同工具同參數 3 次為預設門檻（L1，經上游） |
| ralph-claude-code | MIT | 提醒間隔加倍（`reminders` 的算法，L1，經上游） |
| OpenClaw loop detection 文件 | 授權 NOT_VERIFIED，只讀了概念說明 | repeat／poll_no_progress／ping_pong 的分類（L1） |
| thepushkarp/handoff、kylesnowschwartz/claude-handoff | MIT | 壓縮或重開後把交接狀態放回 context（L2，經上游） |
| lasso-security/claude-hooks | MIT | 只警告的提示注入掃描與分類（L3，經上游） |
| obra/superpowers | MIT | verification-before-completion、systematic-debugging、requesting-code-review（L5，經上游） |
| pre-commit、gitleaks | MIT | 範例設定的格式（L8，dshdw 不依賴） |
| steveyegge/beads | MIT | 任務依賴與 ready 清單（L10，經上游） |

### 驗證
- `selftest_ds.py`：2.3.0-ds.6 是 81 項，這一版 90 項；Python 3.11 和 3.9 各跑一次，都是 90/90、skip=0。
  - 新增 9 項：`loops_dw_240`（上游 2.4.0 的判法：bad_args 每工具 2 次、child_error_unhandled 正反例、`allow` 與 `max`、`reminders`、`--config` 與錯誤設定、`--rounds` 換算；6 個 mutation）、`loops_usage_240`（`LOOPS` 行、`dsh_usage.py --loops` 預設關、讀不到印 NOT_RUN；1 個 mutation）、`inject_scan_240`（上游樣本的正反例；`scan` 和 `dsh_audit.py inject` 的一般輸出與 `--json` 都不含比對到的文字和假金鑰；fork 副本只算一次；沒有 hook 指令；3 個 mutation）、`resume_inject_240`（表頭＋未結、2048 bytes 截斷並註明、沒有未結段、檔案不在；2 個 mutation）、`completion_deps_240`、`precommit_samples_240`（上游 2.4.0 的測試；3 個 mutation）、`spec_review_wording_240`（docs、templates、README 等頂層檔沒有「只在 Strict」「Standard 規格審查選用」這類句子；種一行錯的會被抓到）、`release_describe_240`（假的 gh，不連網；2 個 mutation）、`docs_240`。
  - 改寫：`loops_fixtures_236`、`loops_privacy_236`、`loops_real_236`、`loops_status_236`（新格式、6 類、新 fixture `repeat_long`、`child_error_pos`／`_neg`）、`rename_236`（新網址；舊網址只准出現在 CHANGELOG.md）、`readme_236`（新提示詞 hash）、`release_state`（dry run 多一個 PLAN）。
  - 安全閘門的 11 項（`safety_*_225`、`spec_review_224`、`spec_fields_shared_225`、`order_oversize`、`order_limits_224`、`protected_*_224`）函式內容和 2.3.0-ds.6 逐字相同，都通過；`safety_gate.py` 和 `safety` 區塊沒改。
- `test_verify_dsh_run.py` 33 項（Python 3.11、3.9 都 OK）。
- 本機真實紀錄（只讀，103 個 DSH session、42,317 次呼叫）：
  - `loops`：66 筆（repeat 32、retry_same_error 2、ping_pong 0、poll_no_progress 32、bad_args 0、child_error_unhandled 0）；`BAD_ARGS` 行照舊是 4 次被拒（edit 2、PowerShell 1、read 1），沒有任何工具在 20 次呼叫內被拒 2 次，所以 bad_args 從 2.3.0-ds.6 的 4 筆變 0 筆。`reminders`：64 筆是 1、2 筆是 2。同一份紀錄用 2.3.0-ds.6 的判法是 70 筆。讀全部 session 約 1 分 45 秒。
  - `inject`：掃了 42,317 個工具輸出，86 筆（override 2、role_rewrite 3、hidden 17、exfiltration 64），幾乎都是讀本 repo 的安全文件和測試樣本造成的誤報。
- 指示鏈（`memory_size_check.py --chain`，AGENTS 段落＋每輪必讀 docs/01、03、06、08，LF）：13,937 → 14,189 bytes（AGENTS 段落 2,974 → 3,147、docs/06 1,998 → 2,077），上限 65,536。`resume_inject.py` 每次恢復最多再加 2,048 bytes 的輸出（實測本工作的 RESUME_STATE 輸出 871 bytes；7,660 bytes 的檔截到 1,968 bytes）。
- fixture 全是合成資料，沒有真實紀錄的內容；假金鑰在測試執行時才組出來，不存在 repo 裡。

## 2.3.0-ds.6（2026-11-15）

對齊初衷：這一版當時沒寫這一行；3.0.0-ds.8 補記，當時的內容不追補。

WO-DS-011。產品改名為 **dsh-DIRECTOR-WORKER**（簡稱 **dshdw**；舊名 DIRECTOR-WORK DeepSeek 版（DW-DS）），並加上 DeepSeek 工作品質的事後偵測。DSH 沒有 PreToolUse hook，dshdw 不能即時攔截工具呼叫，所以這一版全部是**事後偵測＋規則**：從 session 紀錄找問題，在檢查點、閘門、狀態報告裡讓人看見。不做插件，用法不變（照樣貼啟動提示詞）。這一版和 2.3.0-ds.5 一起發布（ds.5 沒有單獨發布）。

### 新功能
- `dsh_audit.py loops`（不另寫新工具）：讀和 `build` 一樣的 DSH session，找出打轉的呼叫。
  - 類別：`repeat`（同一呼叫 20 次內出現 3 次）、`retry_same_error`（同一呼叫 20 次內又失敗、錯誤一樣，中間沒寫任何文字）、`ping_pong`（A、B 交替 3 輪結果不變）、`poll_no_progress`（讀取／查詢類連續 3 次結果一樣）、`bad_args`（DSH 紀錄的 `INVALID_ARGS`／`ToolArgsError`，或參數字串不是 JSON；次數、比例、前 5 名工具）。門檻都能設。
  - `child_error_unhandled`：在本機 103 個 DSH session 裡，子代理結束的事件是 `user/message`（`source.kind` = `subagent-settled`），`stopReason` 只看過 `completed`；沒看過失敗的子代理事件，所以這一類標 NOT_VERIFIED，只印 `~ NOT_VERIFIED`，不猜事件名。
  - 只印工具名和雜湊，不印參數、輸出或訊息內容。`wait_agent` 不算打轉（等子代理本來就要一直叫）。fork 出來的 session 帶著母 session 的事件，同一個發現只算一次（`copies=N`）。
  - `--json`；`--out FILE` 寫 JSON 給 `status_gen.py`；`--events FILE...` 讀合成 fixture（`tools/fixtures/loops/`）。exit 0 沒發現、1 有發現、2 讀不到。
- `status_gen.py` 新增 `"loops"` 段：讀 `loops --out` 的 JSON，有發現才多印一行 `LOOPS …`；沒發現不印；檔案不在印 MISSING。選 status_gen 不選 line_brief：loops 看的是整個專案所有 session，和 status_gen 的 AUDIT 段（動作紀錄）同一類；line_brief 只看一條工作線。沒有新增每輪必讀。
- `memory_size_check.py --chain FILE... [--max-bytes N]`：一條指示鏈一起量（每檔 bytes、有 CRLF 另列 LF bytes、~token），加總超過 `--max-bytes` 判 FAIL；列出各檔之間重複 3 行以上的段落（位置＋行數）。單檔和 `--kind resume` 的輸出不變。`docs/09` 的量法改成一條 `--chain` 指令。
- 規則（`templates/WORK_ORDER.md`、`templates/RESUME_STATE.md`、`docs/07` 各一句）：同一呼叫失敗兩次，先寫一行「為什麼失敗、下一步改什麼」再試；派出的子工作逾時沒結果或出錯，都要回報主管，不可靜默等待；宣告完成前，本輪跑過驗證指令並附 RAN 行。

### 改名
- README、BOOTSTRAP、DEEPSEEK-PORT、docs、templates、tools 的說明文字與 `--help`：產品名改為 dsh-DIRECTOR-WORKER／dshdw；README、BOOTSTRAP、DEEPSEEK-PORT、CHANGELOG、tools/README、DSH-TOOLS、docs/04、05、11、13 第一次出現時附「舊名 DIRECTOR-WORK DeepSeek 版（DW-DS）」。「DeepSeek 版」「DSH 版」「DSH edition」這類指本產品的說法一起改成 dshdw（「DSH 版本」指 DSH 的版本，不改）。
- 啟動提示詞只換名稱字樣：「（DeepSeek Harness 版。」→「（dsh-DIRECTOR-WORKER。」，其他逐位元組不變。
- `release.py` 和 `director_work.example.json` 的 Release 標題改為 `v{version} — dsh-DIRECTOR-WORKER`；`bootstrap_repo.py` 寫進專案 `.gitignore` 的註解行改為 `# dshdw bootstrap`。
- 不改：版本號格式（2.3.0-ds.N）、tag 名稱、工具檔名、設定鍵、CHANGELOG 舊段落、上游 DW 的名稱與網址、repo 網址、提示詞的用法。`PURPOSE.md` 沒有產品名字樣，沒有改。

### README 白話重寫
- 照 DW README 新版（白話、多圖）的結構重寫：最上面是要複製的啟動提示詞，接著「第一次用 AI agent？先看這裡」（AI agent 是什麼、怎麼在 DSH 開對話貼提示詞、詞彙比喻、git 怎麼走、為什麼分總監和 worker、DSH 不會事先擋只會事後查）、名詞小抄、圖解、常見問題、檔案地圖，再來是防護、已知限制、原則、授權。
- 10 張 mermaid 圖（flowchart、sequenceDiagram、stateDiagram-v2），中文標籤都加雙引號，不用 HTML；原本圖裡的 `<br/>` 拿掉。
- 換成 dshdw 的實際情況：沒有 PreToolUse，只能事後檢查；指示鏈上限 65536 bytes；待決用 `ask_user_question`＋`PO_PENDING.md`；`loops` 和 `--chain` 用白話說明。啟動提示詞和上面「改名」那一條一樣，只換名稱字樣。

### 一起發布的 2.3.0-ds.5（WO-DS-010；細節見下方 2.3.0-ds.5 段）
- 跟上上游 DW 2.3.0（tag v2.3.0）：新工具 `completion.py`、`sim_check.py`、`waiver.py`、`line_brief.py`、`pre_tr.py`、`pack_check.py`、`hash_check.py`、`flag_check.py`；`gate_check.py --feasibility` 與 `--verdict` 的自己查證證據；`dsh_doctor.py --licenses`；非 UTF-8 主控台的 `--help` 修正。
- DS 專屬：`dsh_session.py --cwd-check <工作區>`，lead 開工第一步先確認在對的資料夾。
- 安全閘門全部保留，不加回 OpenSpec／SDD。

### Credits（只借概念，程式用標準函式庫自己寫，沒有複製以下 repo 的程式碼）
- 打轉偵測（對工具、參數、結果做雜湊；generic_repeat、poll_no_progress、ping_pong）：OpenClaw loop detection，https://docs.openclaw.ai/tools/loop-detection ；zeptoclaw loop_guard，https://docs.rs/crate/zeptoclaw/0.8.0/source/src/agent/loop_guard.rs 。授權：NOT_VERIFIED（只讀說明，沒有讀程式碼）。
- 同錯重試先反思：cleverer-dsh，https://github.com/Classicoke/cleverer-dsh ，MIT。
- 工具參數 JSON 錯誤（只計數，不修復）：dsh-translate，https://github.com/PerryLink/dsh-translate ，Apache-2.0。
- 子工作失敗必須回報：dsh-subagent-watchdog，https://github.com/Lequait/dsh-subagent-watchdog ，MIT。它的 README 提到的事件名在本機紀錄裡沒看到，所以沒有用。
- 指示鏈 token 預算與重複段落：dsh-context-doctor，https://github.com/Zhenyu98/dsh-context-doctor ，BSD-3-Clause。
- 完成前先驗證：superpowers（verification-before-completion），https://github.com/obra/superpowers ，MIT。

### 驗證
- `selftest_ds.py`：2.3.0-ds.5 是 73 項，這一版 81 項；Python 3.11 和 3.9 各跑一次，都是 81/81、skip=0。
  - 新增 8 項：`loops_fixtures_236`（每類一個正例、一個反例，CLI 和程式內各跑一次；fork 的副本只算一次；20 次內才算重試；8 個 mutation）、`loops_privacy_236`（假的金鑰和標記文字不會出現在一般輸出、`--json`、`--out`；1 個 mutation）、`loops_real_236`（最新一個真實 DSH session）、`loops_status_236`（status_gen 的 `loops` 段；1 個 mutation）、`chain_236`（`--chain`；3 個 mutation）、`rename_236`（錯誤寫法 0 處、舊名只出現在該出現的地方、提示詞與 Release 標題）、`rules_236`（三條規則與 docs/09）、`readme_236`（README：提示詞排第一個、逐位元組和固定值相同；五個段落的順序；mermaid ≥ 6 張、只用 GitHub 會畫的三種、中文標籤在雙引號裡；沒有 HTML、沒有私人路徑；5 個 mutation）。
  - 每組 mutation 先確認沒改過的工具答對，再看 mutant 有沒有答錯。
  - 安全閘門的 11 項（`safety_*_225`、`spec_review_224`、`spec_fields_shared_225`、`order_oversize`、`order_limits_224`、`protected_*_224`）一項不少，內容沒改，都通過；`safety_gate.py` 和 `safety` 區塊沒改。
- `test_verify_dsh_run.py` 33 項（Python 3.11、3.9 都 OK）。
- 本機真實紀錄（只讀）：103 個 DSH session、42,319 次呼叫，`loops` 找到 70 個（repeat 32、retry_same_error 2、ping_pong 0、poll_no_progress 32、bad_args 4：edit 2、PowerShell 1、read 1）。呼叫數含 fork session 帶來的重複事件。
- fixture 全是合成資料（`tools/fixtures/loops/`），沒有真實紀錄的內容。
- 每輪必讀（docs/01、03、06、08，用 `--chain` 量，LF）：10,964 → 10,963 bytes（docs/08 的「DSH 版」改成「dshdw」）。
- README 的 10 張 mermaid 圖只用規則檢查語法（`readme_236`）；本機沒有實際畫出來（NOT_VERIFIED），推送後看 GitHub 頁面。

## 2.3.0-ds.5（2026-11-15）

對齊初衷：這一版當時沒寫這一行；3.0.0-ds.8 補記，當時的內容不追補。

未單獨發布，隨 2.3.0-ds.6 一起發布（沒有 v2.3.0-ds.5 tag）。

WO-DS-010。跟上上游 DW 2.3.0（tag v2.3.0，de08549），再加一項 DS 專屬的 lead 開工 cwd 檢查。上游原文附在 `CHANGELOG-upstream.md`。安全閘門（`safety` 區塊：tests_first、plan_gate、spec_review_for_standard、stop_after_rounds、order_limits、protected_tests、不得自行關閉）全部保留；不加回 OpenSpec／SDD 流程。ds 序號沒有加：這一版沒有新的 DS 試驗修正。

### 上游 DW 2.3.0 移植
- 做法：DW `v2.2.5` 和 `v2.3.0` 用 `git show` 讀出（DW repo 只讀），對本版每個檔做三方合併（`git merge-file`），衝突逐處處理；新檔原樣搬。
- 新工具，原樣搬：`completion.py`、`sim_check.py`、`waiver.py`、`line_brief.py`、`pre_tr.py`、`pack_check.py`、`hash_check.py`、`flag_check.py`；範本 `templates/CPU_REPRO.md`、`templates/pre_tr.json`、`templates/run_closing.py`。
- `gate_check.py`：`--feasibility`；`--verdict` 的自己查證證據（`verdict_self_check`，2.3.x 預設 `warn`）。本版的 `--config` 原本就給 `--order`／`--match` 的安全閘門用，所以沒有搬上游「`--config` 只能和 --resume／--order／--verdict 一起用」那條拒絕。
- `doctor.py --licenses` → `dsh_doctor.py --licenses`（本版沒有 `doctor.py`）：`--licenses-only` 的輸出和上游逐字相同；一般執行時每筆授權是一個 `licenses` 檢查。
- `verdict_self_check`：`dsh_setup_check.py` 認得這個鍵（不是 warn／fail 判問題，同上游 setup_check）；`bootstrap_repo.py --config` 印一行 `CONFIG verdict_self_check: warn|fail`，值不對印 WARN（gate_check 會用 warn）。`director_work.example.json` 加 `"verdict_self_check": "warn"` 和說明。
- `ran_line.py` 依作業系統引號；`round_check.py` 條件表 WARN；`status_gen.py` 認得 `"lines"`（給 `line_brief.py`；本版的鍵名照舊是 `po_pending`）。
- 非 UTF-8 主控台的 `--help`：上游修十支（DS 有的是 gate_check、metrics_report、report_vs_audit、resume_archive、scope_check、trace_report，加上新工具）；在 cp1252 下實測，DS 自己的 `bootstrap_repo`、`dsh_session`、`release`、`safety_gate`、`status_gen` 也會壞，一起修（輸出改 UTF-8 移到解析參數之前），`dsh_doctor` 也照改。修前 11 支壞，修後 0 支。
- 規則：`docs/02`（收尾範本、豁免、CPU_REPRO、送 TR 前檢查）、`docs/06b`（line_brief、授權到期，寫 `dsh_doctor.py`）、`docs/07`（條件表、放寬標準前盲測、同一組核對、可行性搜尋）、`templates/WORK_ORDER.md`、`GATE_VERDICT.md`、`RESUME_STATE.md`、`status_director.json` 的新段落。DSH 用語照本版（停止規則 1 輪、`send_message`）。
- 沒搬：`poll_hint.py`、`transcript_audit.py`、`usage_mix.py`、`setup_check.py` 的 `--help` 修正（本版沒有這幾支；對應的 `dsh_audit`、`dsh_usage`、`dsh_setup_check` 原本就不會壞）。

### lead 開工的 cwd 檢查（DS 專屬）
- 11-14 23:42 的教訓：lead 在錯的資料夾工作。`dsh_session.py --cwd-check <工作區>`：目前資料夾和工作區都經 realpath、normcase 比（Windows 不分大小寫）；不同資料夾或子資料夾印 `BLOCKED: cwd <實際> != <預期>` 和一行 NEXT，exit 1，什麼都不寫；相同印 `CWD: OK <路徑>`。
- 放在 `dsh_session.py`：它已經是 lead 開工用的工具（`--temp-env`、`--worker-worktree`、`--worktree-status`），開工第一步就會叫到它；`bootstrap_repo.py` 是對專案 repo 做機械步驟、要 `--repo`，第 10.5 步才跑，太晚。
- 寫進 BOOTSTRAP 第 0 步第 1 點（規則包還沒在本機時先用 `(Get-Location).Path` 比，取得後補跑）、`docs/11`「lead 開工第一步」，開 worker 的 prompt 也加一句「第一步跑 `--cwd-check <你的 worktree>`」。

### 其他
- `tools/README.md` 限制段還寫著「dsh_audit 最多記 500 字」，2.2.5-ds.5 起已經是整條記；改正。

### 驗證
- `selftest_ds.py`：2.2.5-ds.5 是 54 項，這一版 73 項；Python 3.11 和 3.9 各跑一次，都是 73/73、skip=0。
  - 上游 2.3.0 的 17 項（案例、預期輸出、mutation 字串和上游相同，只換測試框架）：`completion_230`、`feasibility_230`、`completion_visibility_230`、`sim_check_230`、`waiver_230`、`run_closing_230`、`doctor_licenses_230`（改跑 `dsh_doctor`）、`line_brief_230`、`pre_tr_230`、`pack_check_230`、`hash_check_230`、`flag_check_230`、`ran_line_posix_230`、`verdict_self_check_230`、`round_conditions_230`、`rules_docs_230`（上游 17 行在 DS 文件一字不差，另查 DS 的 3 行）、`help_any_console_230`（cp1252 包住 stdout／stderr，跑 32 支 `tools/*.py`，含全部 `dsh_*`）。
  - DS 新增 2 項：`cwd_check_230`（相同、大小寫不同、子資料夾、別的資料夾、不存在的資料夾，並確認沒寫任何檔；3 個 mutation）、`verdict_self_check_keys_230`（`dsh_setup_check` 和 `bootstrap_repo --config`；2 個 mutation）。上游 setup_check 的 4 個 `verdict_self_check` 案例搬到這一項。
  - 每組 mutation 先確認沒改過的工具答對，再看 mutant 有沒有答錯。上游 `round_conditions_230` 的 mutation 放在條件表已經寫好之後，改不改工具結果都一樣（空測）；本版移到「沒有條件表」那一步。
  - 安全閘門的 11 項（`safety_*_225`、`spec_review_224`、`spec_fields_shared_225`、`order_oversize`、`order_limits_224`、`protected_*_224`）一項不少，內容沒改，都通過。
- `test_verify_dsh_run.py` 33 項（Python 3.11、3.9 都 OK）。
- 上游 DW 2.3.0 的驗證樣本（36 個，含每支新工具的 `--help`）複製到工作資料夾，用本版工具重跑，結果和 DW 2.3.0 一致（只把樣本路徑、時鐘時間、檔案多久前改過、line_brief 的 `--repo` 換成代號再比）。
- 每輪必讀（docs/01、03、06、08）：10,964 → 10,964 bytes（這幾個檔沒改）。

## 2.2.5-ds.5（2026-11-15）

對齊初衷：這一版當時沒寫這一行；3.0.0-ds.8 補記，當時的內容不追補。

WO-DS-009 第 3 版。這一版處理 WO-DS-008 r2 試驗（滿分 113：Claude 110、DSH 開 SDD 97.5、DSH 關 SDD 95）裡歸 DW-DS 的項目。並移植上游 DW 2.2.5（DW commit ab1460f，B7），上游原文附在 `CHANGELOG-upstream.md`。

### 拿掉 OpenSpec，安全閘門保留（B1）
- 原因：OpenSpec 本身沒有量到正確性效益。r2 的 `openspec validate` 全過，隱藏測試卻是開 SDD 85/107、關 SDD 101/107。
  - 失分在兩處：拆成 8 個 change 後沒做整合驗收；規格裡自訂的限制擋掉真實資料，Traceback 外漏。這兩項改由最終端到端驗收（B7）和規格審查清單處理。
  - sdd 組的額度是 UNKNOWN，OpenSpec 的成本也無法證明划算。
  - 總監依評分判斷，PO 授權；PO 03:19 更正「不要全部拿掉sdd，該有的安全保護要有」。
  - ds.4 的程式在 tag `v2.2.4-ds.4`；日後重測若證明 OpenSpec 有用，從那裡拿回來。
- 拿掉：
  - openspec CLI 的尋找、安裝、`init`、`openspec_bin`、telemetry 設定。
  - `openspec validate`／`archive`、工單 `SPEC_CHANGE` 欄位、`openspec/changes/`、`skip_specs`、`require_spec_for_*`。
  - OD-00「安裝 openspec」提示、`templates/openspec_config.yaml`、`sdd_gate.py --which`。
  - `verify_dsh_run` 的 R14／R15。
- 保留，改名「安全閘門」：`tools/sdd_gate.py` 改名 `tools/safety_gate.py`（`git mv`），`docs/13_sdd_openspec.md` 改名 `docs/13_safety_gates.md` 並重寫。設定在 `director_work.json` 新的頂層 `"safety"`。
  - `tests_first`：Standard／Strict 要有 `TESTS_LOCKED`，雜湊不符判不過。
  - `plan_gate`：計畫檔改放 `<WORK_DIR>/<WO>/PLAN.md`，交件時要和 `PLAN_APPROVED` 的雜湊對得上、全部打勾；找不到 PLAN.md 判不過（原本只印 note）。
  - `spec_review_for_standard`、`stop_after_rounds`（1）、`prefer_auto`：照舊。`order_limits`、`protected_tests` 也照舊。
- 不得自行關閉：對 Standard／Strict 把 `tests_first`、`plan_gate`、`spec_review_for_standard` 設成 false，或把 `stop_after_rounds` 設成 0、調高到超過 1，要有 PO_PENDING 裡寫明該開關、已答覆的項目，否則 `gate_check --order` 判不過。這是 2.2.3-ds.3 對 `require_spec` 的規則，改套到安全開關。`prefer_auto` 只是提示，關掉只印 note（總監裁決）。
- 舊設定檔的 `"sdd"` 區塊照讀，不報錯：
  - 安全開關照讀，印「請搬到 safety」；`"safety"` 也有同一個鍵時以 `"safety"` 為準，印「被忽略」。
  - `openspec_bin`、`require_spec_*` 和其他鍵忽略，印「OpenSpec 已在 2.2.5-ds.5 移除，此鍵被忽略」。
  - 舊 `sdd.max_*_per_order` 照 2.2.4-ds.4 讀，印「請搬到 order_limits」。
  - 工單還有 `SPEC_CHANGE` 只印 note。
- 需求寫法：寫在工單 ACCEPTANCE 和 `templates/WORK_ORDER.md` E 節的邊界與壓力清單（「不當掉」至少一個極端輸入）。
- 文件：BOOTSTRAP 10.5、README、DEEPSEEK-PORT §11／§12、`docs/02`、`05`、`11`、`13`、範本、`tools/README.md`、`DSH-TOOLS.md` 同步。逐項處理（刪／留）見 WORK_DIR 的 `SDD_REMOVAL.md`。

### L-061（B3）
- `bootstrap_repo.py` 只做 `.memsearch/` exclude；`--config` 只讀。
- 舊 `sdd` 區塊（`openspec_bin` 為 null 或路徑不存在），即使 `OPENSPEC_BIN` 指到可執行的 CLI：
  - 不找 CLI、不 init、不寫設定；
  - 只印兩行 B1 的 WARN（OpenSpec 鍵忽略、安全開關請搬到 safety）；
  - exit 0。
- 同一份設定給 ds.4 的 `bootstrap_repo.py` 跑：會執行 CLI 的 `--version` 和 `init`，並建出 `openspec/`。

### dsh_usage `--out` 必跑（B2）
- BOOTSTRAP 新增「收尾」節，`templates/AGENTS_PROJECT_SECTION.md` 加收尾規則：最後一步跑 `dsh_usage.py --project-dir <WS> --out <WS>/DIRECTOR/usage.json`，再跑 `gate_check.py --final <WS>/DIRECTOR`。
- `gate_check.py --final DIRECTOR [--usage FILE]`：找不到、讀不了、或 `NO_DATA` 時印 `~ WARN USAGE`，exit 不變。r2 的 sdd 組 tokens 是 UNKNOWN，就是因為沒跑這一步。
- 最終端到端檢查由 B7 從 DW 2.2.5 移植，DS 不另做一套。

### 每個 worker 開真的 worktree（B4）
- `dsh_session.py --worker-worktree <REPO> --order <WO> [--branch B] [--base REF] [--root DIR]`：在 `<REPO>/../wt/<WO>` 開一個 git worktree 和一條分支。資料夾已存在就拒絕，不刪任何東西。
- `dsh_session.py --worktree-status <checkout>`：依 `git worktree list` 印「WORKTREE: 隔離 worktree …」或「WORKTREE: 共用 checkout …」。
- `gate_check.py --report-skeleton` 的 WORKTREE 行由同一個函式產生；`templates/TASK_REPORT.md` 加 WORKTREE 行；`templates/WORK_ORDER.md` 的 WORKTREE 預設改成自己的 worktree；`docs/11` 開 worker 流程加第 3 步。
- r2 的 sdd 組自稱「隔離 worktree」，實際是共用 checkout。

### 時間不得手填（B5）
- BOOTSTRAP「收尾」、`docs/02`、`templates/AGENTS_PROJECT_SECTION.md` 寫明：報告、裁決、DIRECTOR_LOG 的時間和 RAN 行由工具產生，不得手填。產生時間的工具由 B7 從 DW 2.2.5 移植。
- r2 的實際狀況：sdd 有 8 份驗收報告寫 01:32，實際是 01:17；nosdd 差約 1 小時。

### 遷移
- 舊 `director_work.json` 照樣能用。要清掉 WARN：把 `sdd` 裡的安全開關搬到頂層 `"safety"`，`max_*` 搬到 `order_limits`，再刪掉 `sdd` 區塊。
- 工單的計畫檔從 `openspec/changes/<名>/tasks.md` 改成 `<WORK_DIR>/<WO>/PLAN.md`；`PLAN_APPROVED` 的雜湊算法不變（`safety_gate.py --plan-hash`）。
- 呼叫 `sdd_gate.py` 的地方改成 `safety_gate.py`；`--which` 已移除。
- `verify_dsh_run` 設定的 `change`、`openspec_bin` 鍵已移除，寫了會被拒絕（未知鍵）。

### 驗證
- `selftest_ds.py`：ds.4 是 50 項（不設 OPENSPEC_BIN 50/50；設了 OPENSPEC_BIN 的基準見 TASK_REPORT），B1～B5 之後 46 項，B7 之後 54 項；Python 3.11 和 3.9 各跑一次，都是 54/54、skip=0。
  - 刪 8 項，都是 OpenSpec 專屬：`sdd_spec_ok`、`sdd_no_spec_change`、`sdd_validate_fails`、`sdd_no_cli`、`sdd_real_openspec`、`sdd_cli_lookup`、`sdd_cli_setup`、`sdd_which_off_224`。
  - 改名 4 項：`sdd_tests_locked` → `safety_tests_locked_225`、`sdd_plan_and_review` → `safety_plan_and_review_225`、`sdd_spec_off_gate` → `safety_switch_off_225`、`sdd_oversize` → `order_oversize`。
  - 新增 4 項：`safety_legacy_block_225`、`safety_mutations_225`（6 個 mutation）、`usage_final_225`（3 個 mutation）、`worker_worktree_225`（2 個 mutation）。
  - 改內容：`bootstrap_repo`（L-061）、`setup_shadow`、`report_skeleton`。
  - 安全閘門 selftest：ds.4 有 6 項，這一版有 8 項。
  - B7 新增 7 項（上游 2.2.5 的案例表、fixture、mutation 字串逐字相同，只換測試框架）：`report_vs_audit_225`（H1 的 10 個比對案例、18 次 CLI 執行、13 個 mutation，另查 `dsh_audit` 整條保留與 `--input-limit` 的 `input_cut`）、`weird_inputs_225`、`ran_line_225`（5 個 mutation；上游的 `browser_check` 那一項本版沒有這支工具，不搬）、`gate_order_225`（5 個）、`after_verdict_225`（1 個）、`final_225`（3 個）、`scope_shared_225`（4 個）。
  - B7 改內容：`after_verdict_224` 照上游 2.2.5 改成預設 FAIL（mutation 換成上游 2.2.5 的 5 個）；`worker_worktree_225` 改看上游格式的 WORKTREE 行；`usage_final_225` 加「沒有 E2E 就 `FAIL final`、exit 1」，usage 的檢查放在有 E2E 的情況下照舊。
  - Python 3.9：修正前在 3.9 上 selftest 有 47 項壞在 `write_text(newline=)`（修法見上「上游 DW 2.2.5 移植」的 Python 3.9 修正）。
  - 總監裁示後新增 `spec_fields_shared_225`（1 個 mutation：safety_gate 的 `review_fields_lacking` 改成什麼都不缺，`--match` 和 `--sequence` 的提示都要跟著消失）。
- `test_verify_dsh_run.py` 33 項（Python 3.11、3.9 都 OK）：D10、步驟「4 鎖定測試」「7 計畫閘門」留著，計畫檔改成 PLAN.md。
- 每輪必讀（docs/01、03、06、08）：10,964 → 10,964 bytes（這幾個檔沒改）。

### 上游 DW 2.2.5 移植（B7）
- 做法：DW `v2.2.4` 和 ab1460f 用 `git show` 讀出（DW checkout 只讀），對本版每個檔做三方合併（`git merge-file`），衝突逐處處理；DS 已有、DW 2.2.5 從 DS 搬回去的部分（ds.4 B2 `--shared`、B4 規格審查檔案查法），保留一份。
- 原樣搬：`tools/ran_line.py`（RAN 行和時間戳從時鐘來）、`templates/weird_inputs.py`、`templates/HANDOFF.md`、`evidence_record.py` 和 `release.py` 的 TEMP（設了 `WORK_DIR` 時暫存檔放 `WORK_DIR/tmp`）、`audit_log.summary(input, limit)`。
- `report_vs_audit.py`：上游 2.2.5 全部（H1 誤報修正、FAIL 類別、`time_mismatch=`／`not_run=`、`--lead`、`--tolerance-min` 預設 10、最上層攔例外）；和上游只差本版原有的 3 處（DSH 包殼說明、`pwsh` 註解、rebuild 提示寫出來源工具）。
- `dsh_audit.py`（本版對應上游 `transcript_audit.py`）：`build` 預設整條 input 都記，不再截 500 字；`--input-limit N` 截過的行標 `input_cut`（同上游 2.2.5）。
- `gate_check.py`：
  - 新增 `--sequence`（PLAN_APPROVED 早於 worker 第一個 commit、每張工單有自己的 SPEC_REVIEW、審查和裁決來自別的 session）。
  - `--after-verdict` 改成預設 FAIL，`--warn` 回到 WARN；`--strict` 照收。
  - `--final` 用上游的最終驗收（`evidence/E2E/` 沒有非空檔 FAIL；缺 `ENTRY_POINT:`、DD 沒「驗收案例」印 WARN），本版 B2 的 usage.json 行接在後面（`~ WARN USAGE`，不影響 exit）。原本 ds.5 的 `FINAL: OK|FAIL` 行拿掉，改用上游的 `OK|FAIL final <資料夾>`；`--final` 可以和其他模式一起跑（上游做法）。
  - 長路徑一行訊息、BASE_REF 括號當註解，改在本版原有的 `base_git`／`base_ref_problems`（本版放在檔案前段，合併放不進去，手動搬）。
- `scope_check.py`：BASE_REF 括號當註解、`WORKTREE:` 行、長路徑訊息、最上層 `NOT_RUN`。`--shared` 用本版 ds.4 B2 的那份（上游 2.2.5 搬回去的就是它，查的東西相同；本版另外算大小）。
- WORKTREE 行只留一份：`scope_check.worktree_line`（上游 2.2.5 B10）；`dsh_session.py --worktree-status` 和 `gate_check.py --report-skeleton` 都呼叫它。行的格式改成上游的 `WORKTREE: 隔離 worktree <路徑> (git worktree list: n)`／`WORKTREE: 共用 checkout（主 checkout） <路徑> (...)`。
- 範本與文件：`SPEC_REVIEW` 清單加上游第 10～14 項（本版編號 13～17）、LOG 行加 `session=`；`WORK_ORDER` 加 `WORKER_LIMIT` 和交接；`GATE_VERDICT` 加 `SESSION_ID:` 和 G 節最終驗收；`TASK_REPORT` 的 RAN 行用 `ran_line.py`；`DECISION_REGISTER` 加「驗收案例」欄；`DIRECTOR_FILES` 加 DIRECTOR_LOG 時間戳格式和 IDEAS.md；`docs/02` 加閘門順序、裁決後鎖程式碼、最終驗收、輪數上限、TEMP 更正；`BOOTSTRAP` 開 worker 提示加 TEMP 更正。DSH 用語照本版（`subagent`、`send_message`、停止規則 1 輪）。
- 規格審查的「有沒有審查」查了兩處：`--match`（`safety_gate.spec_review_problems`，本版 ds.4 B4，安全開關 `spec_review_for_standard` 管）和 `--sequence`（上游 2.2.5 B3，另查時間先後和 session）。兩處的輸入不同（`--match` 沒給 `--dispatch-log` 也會找 DIRECTOR_LOG）、查的東西不同，所以都留著（總監裁示：不算重複）；時間先後和 session 只在上游那份。兩處查 tokens／issues／adopted 三欄用同一個函式 `safety_gate.review_fields_lacking`，`gate_check.py` 不再自己定義 `REVIEW_FIELDS`（上游有）；差別寫在 docs/02「閘門順序」下的兩行。
- 上游 fa848c2（DW 2.2.5 merge 前的最後一個修正）：`ran_line_225` 執行模式的正則改成單、雙引號都接受（Linux 上 `shlex.join` 用單引號）。
- Python 3.9 修正（ds.4 起的舊問題，移植時發現）：`Path.write_text(newline=)` 要 3.10，工具 `verify_dsh_run.py` 寫報告的 `save` 在 3.9 會壞；改用 `open(..., newline=)`（和 `pause_ctl.py` 同寫法），`selftest_ds.py`、`test_verify_dsh_run.py` 的寫檔函式一起改。
- 沒搬：`browser_check.py`（本版本來就沒有）、上游 `selftest.py`（案例改寫進 `selftest_ds.py`，見「驗證」）、`transcript_audit.py`（本版是 `dsh_audit.py`，見上）。

## 2.2.4-ds.4（2026-11-14）

對齊初衷：這一版當時沒寫這一行；3.0.0-ds.8 補記，當時的內容不追補。

對應上游 2.2.4（DW commit 18d8ddb；5428682 之後另有 dad65a2 的 UNVERIFIED 和 18d8ddb 的 status 截寬與長路徑）。這一版處理 WO-DS-006 試驗（DSH 有／沒有 SDD 兩組，對照 Claude）比較表 §10 裡歸 DW-DS 的項目，並移植上游 2.2.4 的通用修正。ds 序號從 3 升到 4（總監待辦「ds 序號可以往下」）。

### 工單大小上限搬出 sdd（#8、S-P1）
- 上限不是 SDD 開關，SDD 關掉的專案也要用，所以搬到 `director_work.json` 頂層的 `order_limits`：`max_files_per_order` 3、`max_lines_per_order` 200、新的 `max_test_lines_per_order` 400。
- 測試檔（`test_*.py`、`*_test.py`、`tests/` 下）照算檔數，但行數另算，不吃掉 200 行（試驗：鎖定測試把 200 行吃掉，sdd 組只好把上限改成 600）。`scope_check.py` 的 `SIZE:` 行印 `files= lines= test_lines= limit=3/200/400`。
- 舊的 `sdd.max_files_per_order`／`sdd.max_lines_per_order` 照讀，`scope_check.py` 印 `NOTE: SHADOW WARN … 請搬到 order_limits`；兩邊都寫時以 `order_limits` 為準。`dsh_setup_check.py` 對舊位置印 shadow，並檢查 `order_limits` 的型別。`docs/13`、`sdd_gate.py` 說明、`director_work.example.json` 同步。

### 共用 checkout 的 scope_check（#2）
- DSH 的工人共用一個 checkout，舊版每張工單都把別人的檔算進來（試驗：`--match` 沒法自動過）。工單 `WORKTREE` 寫「共用」（或加 `--shared`）時，`scope_check.py` 只算 commit 訊息寫了本工單編號的 commit，加上 SCOPE 內還沒 commit 的檔；別人的檔印 `OTHER`，不算越界。本工單 commit 動到 SCOPE 外的檔照樣 `OUTSIDE`。`docs/11` 寫明 commit 訊息要帶工單編號。

### CHECKS 路徑（#3）
- `gate_check.py --order` 派工前就把反斜線路徑擋下，訊息指出第幾行、建議改正斜線。兩種都抓：`\w` 這種不合法的 JSON 跳脫，以及 `\t`、`\n` 這種會悄悄變成控制字元的。其他 CHECKS 錯誤也加上行號。`templates/WORK_ORDER.md` 寫明一律用正斜線。試驗的 WO-004 副本：`CHECKS line 97 (AC-5): backslash path … is not valid JSON; write the path with forward slashes`。

### 每張工單都要 SPEC_REVIEW（#4）
- 原本：只有給 `--dispatch-log` 才查 SPEC_REVIEW，沒給就完全不查，沒審過的工單照樣通過（試驗 WO-005／006）。現在：Standard／Strict 的 `--match` 一律查，沒給 log 就找工單所在 DIRECTOR 的 `DIRECTOR_LOG.md` 和 `reviews/` 下檔名有工單編號與 SPEC_REVIEW 的檔，找不到判不過。行裡缺 `tokens=`／`issues=`／`adopted=` 印 note。

### 受保護的測試只准新增（#7）
- TESTS_LOCKED 的檔和 `director_work.json` 頂層 `protected_tests` 列的檔，只能新增檔案或在檔尾加測試；改到原有內容或刪檔，`scope_check.py` 判 `PROTECTED` 越界（換行符號和檔尾空行不算改）。它也印 `PROTECTED_CHANGED:` 一行。
- `templates/TASK_REPORT.md` 加 `PROTECTED_CHANGED:`（逐檔列出改到的受保護檔，沒有寫 NONE）。`gate_check.py --match --repo` 拿它對 git：寫「無」卻有改、漏列、或改到原有內容都判不過（試驗：nosdd 的 PO 報告寫「兩支原測試沒改一行」，實際有改）。

### SDD 關閉時不提示 CLI（#9）
- `require_spec_for_strict` 和 `require_spec_for_standard` 都是 false 時，`sdd_gate.py --which` 只印一行「SDD 關閉，不檢查 CLI」，不找 CLI、不建議寫入 `openspec_bin`；`dsh_doctor.py` 印 OK 和同一句，`dsh_setup_check.py` 不再印寫入建議。找得到 CLI 時關掉 require_spec 仍要 PO 答覆。

### 範本建議（#10、#13）
- `templates/WORK_ORDER.md` 的邊界與壓力清單、`templates/SPEC_REVIEW.md` 第 7 項、`templates/openspec_config.yaml` 的 specs 規則各補兩行：巢狀深度含 JSON（不透出 RecursionError）；批次輸入有錯時預設輸出就列出是哪幾筆，問題物件用 dict 或中文名稱，不用 `XxxError` 類別名當使用者看到的字。原有清單文字和 DW 2.2.3 相同，只補這兩行。

### effort 一致（#14）
- `dsh_usage.py --effort-check <工單>`：找工單 PRIMARY_WORKER 的 session，印 `EFFORT_ACTUAL <WO> agent= effort= order=`，和工單 `MODEL / EFFORT` 不同印 shadow WARN（exit 0）。試驗資料實測：WO-004 的 w4 是 `effort=max order=high`。lead 把那行貼進 DIRECTOR_LOG；`gate_check.py --match --dispatch-log` 讀到不一致印 shadow WARN，沒有那行印 note。寫回 DIRECTOR_LOG 而不是工單，因為改工單會改掉派工雜湊。`docs/11`、`templates/WORK_ORDER.md` 寫明 `subagent` 的 `reasoning_effort` 一定要填工單的值。

### dsh_usage --out（#16）
- 原因：`--out` 只在有資料時才寫；篩選後沒有 session（`NO_DATA`）就在寫檔前 `return 2`，所以呼叫端看到 rc=2、沒有檔、也不知道為什麼。試驗的常見情況是 `--project-dir` 指到 repo 子資料夾（`…/ws/ledger`），但 session 記在啟動資料夾 `…/ws` 下。另一種 rc=2 是參數寫錯（`-o`、`--output`），那是 argparse 的用法錯誤。
- 修正：`NO_DATA` 時 `--out` 也寫 JSON（`status: NO_DATA`、`reason`、`hints`、`filters`），exit 仍是 2；`--project-dir` 在某個啟動資料夾底下時，印 `HINT` 指出該用的上層資料夾。

### DSH 啟動設 TEMP（對應上游 2.2.4 B3）
- `dsh_session.py` 多一個 CLI：`--temp-env <WORK_DIR>` 建 `WORK_DIR/tmp`，印出把 `TEMP`／`TMP`／`TMPDIR` 指過去的 PowerShell 與 bash 設定行。BOOTSTRAP 第 7 步、`docs/02`、`docs/11`、`templates/WORK_ORDER.md`、`templates/TASK_REPORT.md` 寫明開工先設；`gate_check.py --report-skeleton` 對有 WORK_DIR 的工單也印這一行。

### 上游 2.2.4 移植
- `report_vs_audit.py`（上游原樣搬，DS 只留自己的說明段和 rebuild 註記）：WO-DS-006 三組 20 份報告的誤判 FAIL 64 → 0、其中 18 條是 UNVERIFIED（claude 8 → 0／4、dsh-sdd 32 → 0／11、dsh-nosdd 24 → 0／3；64 條全是誤判，沒有真漏跑）。變數會展開（`$X`、`${X}`、`$env:X`、`%X%`、PowerShell `a + b`、here-string，同一 agent 前面設的延用到後面）；`git -C DIR x` 當 `cd DIR` 再 `git x`；字中 `...`／`…` 代表任意字；短 hex 對長 sha 開頭；主張的絕對路徑對紀錄的相對路徑；`at=HH:MM:SS` 和時間區間；`AC-1 .. AC-6`；選項換順序；全形 `；` 斷句；多段主張分在幾次呼叫跑也算；從 RAN: 外開的 ``` 在那裡結束（WO-01 的 ACCEPTANCE 表格不再當成指令）；主張可能在另一條主張對到的截斷呼叫被截掉的那段時，印新狀態 **UNVERIFIED**（in log cut part）：不算 OK、也不算 FAIL，最後一行另計 `unverified=n`（放在最後，原有欄位位置不變），exit code 不變，審查的人要自己看；在截斷呼叫留下來的那段就對得到的主張仍是 OK；PowerShell 這類從不回報 error 的工具 exit 對不上印 not checkable。沒人跑過的指令照樣 FAIL。
- `gate_check.py --after-verdict <裁決.md>... --repo <專案> [--orders <資料夾>] [--strict]`（shadow）：最後一份裁決的 `CANDIDATE_HEAD` 之後，改到該工單 SCOPE 外、又不是文件（`DIRECTOR/` 底下、`.md`／`.rst`／`.txt`）的 commit 印 `~ WARN LATE_COMMIT`，exit 不變；`--strict` 判 FAIL。候選解不出印 `NOT_CHECKED`。DS 的 `--strict` 原本只配 `--resume`，現在兩者都可以。
- `templates/WORK_ORDER.md` B 節：「不做（OUT OF SCOPE）」不可留空（沒有寫「無」）；新欄「可呼叫的入口」（交付物是函式庫或工具時寫一個測試可直接呼叫的公開函式）。`templates/SPEC_REVIEW.md` 第 12 項審這兩欄（上游是第 9 項，DS 編號不同）。
- `docs/05`「派工規劃」加三行：平行線切多大、能同時就同時派、派工前估時間。
- 暫存檔放 WORK_DIR/tmp：DS 在本版 B10 已做（`dsh_session.py --temp-env`、`docs/02`、BOOTSTRAP 第 7 步）；另照上游在 `docs/11` 開 worker 流程第 3 步的提示加一句。
- `status_gen.py`（上游 2.2.4，L-059，總監驗收時發現）：產生的 `status.py` 每行原本從行尾切到 `width`，TMP 一長，路徑後面的狀態字（OK、LOW、計數）就被切掉。現在一行超過 `width` 時頭尾都留，行內最長路徑（路徑太短就整行）的中段換成 `…`，寬度上限照舊。修前在 152 字的 TMP 下實測：DISK 行尾的 `OK`、LOG 行尾的 `ago)` 都被切掉；修後都留著。DS 原本的 selftest 抓不到（`status_gen_round_trip` 只看 STATUS 標頭），新增 `status_long_path_224`。
- selftest 長路徑（上游 2.2.4 同寫法）：`selftest_ds.py` 開頭給整個 process 設 `GIT_CONFIG_COUNT`／`GIT_CONFIG_KEY_n=core.longpaths`／`GIT_CONFIG_VALUE_n=true`（原本有就接在後面），它叫起來的工具裡的 git 也吃到；release、BASE_REF 測試建的 bare origin 另外在 repo 裡設 `core.longpaths`（本機 remote 那一側不繼承環境變數）。tools 不變。修前用 152 字的 TMP 跑 selftest_ds：49 項 FAIL 5（`release_state`、`release_execute`、`base_ref_fresh`、`release_scan` 的 git push「Filename too long」，`after_verdict_224` 的 commit 寫不進去），都不是 status 造成的。DS 沒有子模組測試，所以沒有上游 `test_submodule_ignore` 的 GIT_DIR SKIP；DS 的摘要行本來就分開算 `skip=n`，格式不變。

### 已知限制
- Windows 長路徑三點寫進 `tools/README.md`「已知限制」：git 超過 260 字要 `core.longpaths`；GIT_DIR 超過約 220 字 git 本身停止；本機 remote 那一側不繼承 `GIT_CONFIG_COUNT`。
- UNVERIFIED 的主張要人看：工具只能說「可能在截斷處」，不能判斷有沒有跑。

### 遷移
- 舊的 `director_work.json` 照樣能用：`sdd.max_files_per_order`／`sdd.max_lines_per_order` 照讀（印 shadow WARN，請搬到頂層 `order_limits`）。
- `report_vs_audit.py` 最後一行多了 `unverified=n`（放在最後，原有欄位位置不變），有程式讀這一行的照樣讀得到。
- 已經產生的 `status.py` 要用 `status_gen.py --force` 重新產生，才會換成頭尾都留的截寬。
- Standard／Strict 工單驗收時一定要有 SPEC_REVIEW 紀錄（DIRECTOR_LOG.md 或 `reviews/`），舊工單沒審過的會判不過。
- 舊工單沒有「不做」「可呼叫的入口」照樣通過 `gate_check`（由規格審查看）。

### 驗證
- `selftest_ds.py` 由 37 項增為 50 項，新增：`order_limits_224`、`scope_shared_224`、`protected_tests_224`、`spec_review_224`、`protected_report_224`、`sdd_which_off_224`、`checks_paths_224`、`dsh_usage_out_224`、`effort_check_224`、`temp_env_224`，以及上游 2.2.4 的 `report_vs_audit_224`（20 個比對案例、15 個 CLI 情境、26 個 mutation，含 UNVERIFIED 兩個情境與 4 個 mutation，案例表與上游逐字相同）、`after_verdict_224`（11 個 CLI 檢查、4 個階段、5 個 mutation）、`status_long_path_224`（150 字以上資料夾，2 個 mutation）。短 TMP 和剛好 140 字的長 TMP 各跑一次，都是 50/50、skip=0。`report_skeleton` 的 fixture 補一行 SPEC_REVIEW（B4 之後沒審過的 Standard 工單會被擋）。新增 `--only <名稱>` 方便單跑（摘要行標 ONLY，不會被當成全套）。
- 每輪必讀（docs/01、03、06、08）：10,964 → 10,964 bytes。

## 2.2.3-ds.3（2026-11-14）

對齊初衷：這一版當時沒寫這一行；3.0.0-ds.8 補記，當時的內容不追補。

對應上游 2.2.3（DW commit 4f6c9e6）。這一版要讓 OpenSpec 規格層下次一定會被用上，並帶入 WO-DS-004 試驗（DSH 和 Claude 同一需求各跑一次）學到的事。版本號是 PO 指定的：上游段從 2.2.2 升到 2.2.3，ds 序號維持 3；`release.py` 的版本規則因此改成比「(上游版本, ds 序號)」整組（總監裁定，見「工具修正」）。

### OpenSpec CLI 自動偵測（試驗：本機有 CLI，規格層卻被關掉）
- 試驗裡 req-only 專案的 `sdd.openspec_bin` 是 null，本機其實裝好了 openspec 1.16.0，DSH lead 以「無網路、不能裝」自己寫 DD 把 `require_spec_for_*` 關掉，規格層完全沒用上。
- `sdd_gate.py` 依序找 CLI：`OPENSPEC_BIN` → `sdd.openspec_bin`（`%VAR%`／`$VAR`／`~` 會展開）→ `%LOCALAPPDATA%/dw-ds-tools/openspec-*/node_modules/.bin/openspec.cmd`（多版取最新；非 Windows 是 `$XDG_DATA_HOME/dw-ds-tools/…/openspec`）→ PATH。`--which` 印用哪一個、第幾層、版本；設定是 null 時印建議寫入的值（`%LOCALAPPDATA%` 寫法，不寫死使用者路徑）。設了第 1、2 層卻指錯，會判不過，不會偷偷換成後面的層。`gate_check.py` 用同一個函式。
- **找得到 CLI 時，lead 不得關 `require_spec_*`**：`gate_check.py --order` 對 `require_spec_for_<治理>` 為 false 的工單判不過，除非 `PO_PENDING.md` 有寫 require_spec 的項目，而且 PO 已回答。找不到 CLI 時照舊放行（tests-first 保留），另印 note 要寫 PO_PENDING「安裝 openspec」。
- `dsh_setup_check.py` 報告 CLI 狀態（層級、版本）；設定是 null、找不到 CLI 又沒有安裝項目、或有 CLI 卻關了 require_spec 而 PO 沒答，各印一行 shadow（`--strict` 判不過）。`dsh_doctor.py` 多一項 `openspec`（`--config` 可給專案設定），必要工具清單加上 `sdd_gate.py`、`bootstrap_repo.py`。
- 新 `tools/bootstrap_repo.py`：BOOTSTRAP 10.5 的機械步驟。找到 CLI 就寫進 null 的 `sdd.openspec_bin`（只改那一個值）、專案沒有 `openspec/` 就跑 `openspec init --tools agents --language zh-TW --no-animation`、把 `.memsearch/` 加進 `.git/info/exclude`。做過的跳過，`--check` 只報告；找不到 CLI 就印 PO_PENDING「安裝 openspec」要寫什麼，不安裝任何東西。
- 文件：BOOTSTRAP 10.5 改成「先找本機已裝的」；`docs/13` 新增「誰能關」一節，程式會擋什麼的表格和「安裝」一節更新；`docs/02`、`docs/11`、`templates/WORK_ORDER.md`、`templates/DIRECTOR_FILES.md`、`director_work.example.json` 的說明同步；`templates/AGENTS_PROJECT_SECTION.md` 加「規格層」一行。
- 冒煙驗證（不是 DSH 試驗、不用額度）：全新的暫存專案、不設 `OPENSPEC_BIN`，照 BOOTSTRAP 跑 setup_check → bootstrap_repo（寫設定、init、exclude）→ 寫一個最小 change → `gate_check --order` 實際跑 `openspec validate --strict` 通過 → 拿掉 Scenario 後判不過 → 放回又通過，16 步全過。

### 試驗心得
- **邊界與壓力清單**（上游 2.2.3 L-048，文字照搬）：`templates/WORK_ORDER.md` E 節 8 行（深度、長度、重複符號、極大數字／溢位／除以零、非字串、Unicode／全形、錯誤訊息不漏原生或英文訊息；需求寫「不當掉」至少一條極端輸入的 AC），DS 多一行 OpenSpec 寫法：用得到的每一項在 `specs/` 寫成一個 `#### Scenario:`（WHEN 極端輸入，THEN 預期結果或錯誤訊息），需求寫「不當掉」至少一個 Scenario 用極端輸入。`templates/openspec_config.yaml` 的 specs 規則加同樣兩條（實測 openspec 1.16.0 `instructions specs` 會把它們交給 agent），`docs/13` 流程第 1 步同步。
- `templates/SPEC_REVIEW.md`：新第 7 項（上游第 7 項原文：清單沒涵蓋、需求寫「不當掉」卻沒有極端輸入的 AC 算 P1；DS 加一句 Scenario 也照算），原第 7～9 項改成第 8～10 項。第 11 項**逐一重算字面期望值**改成上游第 8 項的寫法：手算、不看被測程式，每個值一行「測試名｜期望值｜怎麼算的｜相符 / 不符 / 算不出」；DS 另外連 Scenario、AC 的寫死期望值一起算，「不符」是 P0（試驗：`2 + 3 * (4 - 1)` 被寫成 9，審查沒抓到）。總監第 2 步照上游第 3 步（L-049）：重算表寫進審查紀錄，有「不符」或「算不出」就不鎖。
- 工單改版同步：`gate_check.py --order` 對 REVISION ≥2 的工單提示同步 BRIEF.md、WORK_DIR/tasks.md、WORK_DIR/RESUME_STATE.md；WORK_DIR 裡比工單舊的那兩個檔印 `~ shadow: REVISION_SYNC`（不影響結果）。`docs/02`、`templates/WORK_ORDER.md` 同步（試驗：工單改到 rev2，tasks.md 還寫 9）。
- `.memsearch/`（DSH 的記憶索引）由 `bootstrap_repo.py` 自動排除（試驗裡 lead 要自己補 DD-11）。

### 上游 2.2.3 移植（L-052～L-055）
- `report_vs_audit.py` 照上游 2.2.3 三方合併（DS 只多保留 DSH 重建紀錄的說明和 note）：換行、`;`、`&&`、`||` 切段，多段主張對得到多行腳本；`RAN:` 下 ``` 包的一段算一個主張；`at=` 只取時間、全形備註不比；`AC-1/AC-2`、`AC-1/2`、`AC-1..AC-3` 每個編號各要一筆；省略的主張（`...`、`427fcef...`、「同上」）可跳過選項；被截的行 3 個詞對到行尾也算；顯示最接近 `at=` 的那筆；後面還跑了別段的印 `not checkable` 算 OK。兩種 shadow WARN（exit code 不變）：`RAN:` 一行沒有 `` `指令` ``；`SCOPE_CHECK: PASS` 但做事的 agent 最後一次 commit 之後沒再跑 `scope_check.py`。
  - 用 WO-DS-004 的封存輸入重跑（只讀，輸出在 WORK_DIR）：DSH 報告 FAIL 6 → PASS 11/11；Claude 報告 FAIL 2（剩下兩筆紀錄裡確實沒有），和 DW 2.2.3 的結果相同。
- `evidence_record.py` 和上游 2.2.3 逐位元相同：`verify --rerun` 的 CHECK 可以寫裸 `git`，只限唯讀子指令（diff、show、log、status、rev-parse、ls-files、cat-file）；子指令前的選項、其他子指令、會寫檔或執行程式的選項（縮寫也算）照樣 `NOT_RUN`、exit 2。在 `--repo` 頂層跑，關掉 replace 物件、fsmonitor、pager、optional locks、外部 diff、textconv，跑完照舊重讀 repo。
- `docs/02`：暫存檔放 WORK_DIR，不放 scratchpad 或系統暫存資料夾（L-053）；「AC 用 git」一段（唯讀 git，或改用 TESTS_LOCKED sha256）。`templates/TASK_REPORT.md` 的 RAN 段提醒一句。`tools/README.md`、`tools/DSH-TOOLS.md` 同步。
- 不搬：上游 `selftest.py` 的案例（DS 用自己的 `selftest_ds.py`，見「驗證」）。

### 工具修正
- `verify_dsh_run.py` D06：改看每個寫入動作的目標（cmdlet 路徑參數、重新導向、.NET File、node fs、rm／mv／cp，變數照腳本自己的字串展開），`tools.*(...)` 用括號配對剝除（跳過字串、樣板字串、regex、註解）；解不出目標時退回舊規則。ds.3 重跑原本誤判 FAIL，現在 34/34。
- `verify_dsh_run.py` D13：`is_write` 用同一個剝除（原本只「提到」檔名的 run_code 被算成改檔，返工 5 次 → 2 次、改工單 4 次 → 0 次）；步驟分界改成「第一個動作所在的那一輪」（`round_of`），第 8／9 步不再互相吃掉輪數。`calls_full.jsonl` 多存 `session`、`cwd`、`top`。
- 回歸測試：`tools/test_verify_dsh_run.py` 新增 8 項（D06 5、D13 3），共 33；fixture 是 ds.3 重跑的紀錄，放在 `tools/fixtures/`，使用者資料夾路徑換成 `%LOCALAPPDATA%`。
- `release.py` 版本規則（總監裁定 WO-DS-005 C）：「(上游版本, ds 序號)」整組要比遠端所有 tag 新、tag 還不存在；ds 序號不再單獨比。v2.2.2-ds.3 之後的 2.2.3-ds.3 可以，2.2.2-ds.2、2.2.2-ds.3 會停；沒有旗標可以跳過。`DEEPSEEK-PORT.md` 第 10 節、`docs/02`、`tools/README.md` 同步。

### token（只用 WO-DS-004 的現有紀錄，沒有新跑）
- DSH 一次 20.60M，lead 佔 14.39M（159 步，output 0.9%）。lead 的大項：自己的推理和呼叫重送 24.9%、系統提示 17.5%、規則包文件 10.9%、工具原始碼和 `--help` 8.5%、同一檔重讀 3.7%。
- 本版改了兩條規則：BOOTSTRAP 第 1 步「每支工具只讀一次，之後不重讀、不跑 `--help`，用法查 `tools/DSH-TOOLS.md`」（重讀加 `--help` 約 0.76M）；`docs/13`「省 token」第 8 條「讀過的檔不整份重讀」（其他檔重讀約 0.20M）。合計上限約 0.96M（lead 的 6.7%），要下次實機才知道實際省多少。
- 每輪必讀的 bytes：`docs/01`、`03`、`06`、`08` 合計 10,964，本版沒改（B3、B9 只改範本、`docs/02`、`docs/13`，寫工單、審規格、交件時才讀）；AGENTS 總監段落範本 2,360 → 2,601（＋241，「規格層」一行，估計約多 0.02%）。

### 下一版
- BOOTSTRAP 的讀檔清單分成「建置必讀」和「用到再讀」，或讓短上下文的子代理讀完回摘要：規則包文件佔 lead 的 10.9%，但會改變 lead 的讀法，要實機驗證不漏規則才改。
- 改檔用 `edit` 只送改的段落、不整份重寫：lead 自己的推理和呼叫重送佔 24.9%，其中有整份工單、初衷卡的內容，還沒量過。

### 驗證
- `selftest_ds.py` 30 → 37 項（新增 `sdd_cli_lookup`、`sdd_cli_setup`、`sdd_spec_off_gate`、`revision_sync`、`bootstrap_repo`；上游 2.2.3 移植的 `matching_223`（15 個比對案例、14 次 CLI 執行、16 個 mutation 都被抓到，案例取自上游 selftest）和 `evidence_git_223`（8 個允許、10 個拒跑、git_argv 的旗標、4 個 mutation）；`setup_shadow`、`report_skeleton`、`release_state` 更新），設與不設 `OPENSPEC_BIN` 各跑一次都全過；不設時 `sdd_real_openspec` 從第 3 層找到真的 CLI。
- `verify_dsh_run.py` 對 ds.3 重跑 34/34；`test_verify_dsh_run.py` 33/33。

## 2.2.2-ds.3（2026-11-14）

ds.3 對應上游 2.2.2，是工具版：發版一次到位、派工前確認 BASE_REF 是最新的、DSH 試跑驗證器通用化、根據 WO-101 實機紀錄的量測減少 DSH 的 token 用量，並移植上游 2.2.2 的 RESUME_STATE 大小檢查和原文搬移工具。工單格式沒有變；新的檢查預設只提示，不會讓舊工單判不過。

### 上游 2.2.2 移植：RESUME_STATE 大小（shadow）與 resume_archive.py
- 問題：RESUME_STATE 每次續接都整份讀進 context，DSH 每一步又重送整段對話；表頭 `Before:` 鏈越接越長。上游實測一份 115,026 bytes（約 57,513 token），最長一行 32,699 bytes。
- `memory_size_check.py --kind resume`：一次量多份（`--file` 多次、`--glob`、`--workstreams <ACTIVE_WORKSTREAMS.md>`），每檔一行（bytes、~token、最長行、可搬 bytes），最後一行 `SIZE: PASS|OVER|MISSING`；上限 20480 bytes、單行 4096（`director_work.json` 的 `resume.max_bytes`、`resume.max_line_bytes`）。只讀。單檔舊用法輸出不變，預設仍找最近的 `AGENTS.md`。
- `gate_check.py --resume`：超過時印 `~ shadow: RESUME_SIZE ...`，exit code 不變；`--strict` 才判不過；`--config` 讀上限。
- `dsh_setup_check.py`：RESUME_STATE 加大小檢查（shadow）；`director_work.json` 多查 `resume`、`base_ref`、`release` 區塊的型別；`sdd`／`resume`／`base_ref`／`release` 不再被誤報成「keys no tool reads」。
- 新 `tools/resume_archive.py`（上游原樣）：「壓縮」只代表原文搬到同資料夾 `RESUME_HISTORY_<YYYYMMDD>.md`，原處留索引（日期、歷史檔、sha256）。近期只看筆數（`resume.keep_recent`，預設 10），沒有 keep_days；四行表頭仍四行，`Before:` 鏈保留現況和最新 10 筆、只搬更舊的尾段；現況、保護標題（`resume.protect_headings`）、沒有完整日期的段落都不動；順序或筆數看不清就不搬並印 shadow。預設 dry-run；`--execute` 先寫 `.bak`，搬完驗 (a) 歷史檔逐字含搬走的內容 (b) 留下的部分 sha256 不變 (c) 放回去等於原檔，任一項不過就還原並 exit 1。
- `gate_check --order` 的 `base_ref` 讀法換成上游版：開關不是 true／false 會印 note 並用預設（以前靜默照用，字串 `"false"` 會被當成真）；設定檔先找工單資料夾再找上一層；BASE_REF 沒寫 commit 時不再印 note（和上游一樣，舊工單輸出不變）。
- `release.py` 從上游 2.2.2 帶回：`main(argv)`、公開掃描多擋 `CLAUDE.local.md`／`.claude/settings.local.json`／Claude session 紀錄。兩邊的工作樹與版本規則本來就一致。
- 文件：`docs/06` 的 gate_check 那一行加大小一句；細節在 `docs/06b`「RESUME_STATE 瘦身」和巡查第 4 步；`docs/02` 加「發版」一節；`templates/RESUME_STATE.md` 註明上限；`CHANGELOG-upstream.md` 附上游 2.2.2 段。逐檔差異和理由見 `DEEPSEEK-PORT.md` 第 12 節。
- 只由各工作線自己跑 resume_archive（總監巡查時用 memory_size_check 量），不是每輪步驟。

### 工具
- 新增 `tools/release.py`：發版一次跑完（fetch → 和遠端分支比落後／分岔 → VERSION＝CHANGELOG 最上面一段、版本比遠端所有 tag 新 → selftest → 公開掃描 → push → `ls-remote` 確認 → annotated tag → push tag → `ls-remote` 確認 → `gh release create --latest --verify-tag` → `gh release view`）。
  - 預設只演練；加 `--execute` 才動遠端。
  - `--merge`：分岔時開 `release/<版本>` 做 `merge --no-ff`，有衝突就停並列出檔案；演練時用 `git merge-tree` 先預測衝突。
  - 公開掃描範圍：金鑰與 token 格式（沿用 `secret_mask.py`）、`key = value` 形式的密碼、noreply 和 `*.invalid` 以外的 email、使用者資料夾路徑、`DIRECTOR/`、`_work/`、`AGENTS.local.md`、DSH session 檔、commit 訊息與作者 email。找到時不印出密碼本身；有 gitleaks 時一併跑。
  - 中途停掉後重跑，已完成的步驟會跳過。
  - VERSION 和 CHANGELOG 從 HEAD 讀（`git show HEAD:…`）；任何 tracked 檔有沒 commit 的改動就停（演練也一樣），避免 tag 名稱和 tag 裡的 VERSION 對不上（總監演練時抓到；DW 的 release.py 同樣修法）。
  - 版本檢查：整個版本號要比遠端所有 tag 新，而且 `-ds.N` 要比遠端所有 `-ds.*` tag 的 N 大（流水號不因上游換版本歸 1；規則寫在 `DEEPSEEK-PORT.md` 第 10 節）。
  - 選型：release-please 和 semantic-release 都要 CI 和 conventional commits，semver 也排不出 `2.2.1-ds.N`，所以不用；`gh release create` 已有 `--verify-tag`、`--notes-file`、`--latest`，直接用。
- `gate_check.py --order` 檢查 BASE_REF 是否最新：先自己 `git fetch`，再把 BASE_REF 的 commit 和遠端分支比。
  - 不存在或落後：印 `~ WARN BASE_REF`。
  - fetch 失敗或沒有遠端：明說「沒和遠端比」，不會靜默通過。
  - `--strict-base`：上面三種都改成判不過。
  - 開關在 `director_work.json` 的 `"base_ref"`。
- `gate_check.py --report-skeleton 工單 [--repo] [--evidence-dir] [--out]`：照工單產生 TASK REPORT 骨架，並印出錄證據（照 CHECKS）、scope_check、`--match` 的完整指令。
  - 已先填好：TASK_ID、worker、模型、BASE、ORDER、ORDER_SHA256，以及每條 AC 一列（附該類型可填的狀態）。
  - 骨架沒填完，`--report` 會判有 placeholder。
- 新增 `tools/verify_dsh_run.py`：DSH 試跑驗證器，由 ds.2 的 WO-101 `verify_run.py` 通用化。
  - R01–R21 看 repo，D01–D14 看 DSH session 紀錄。
  - 工單專屬的檔名、代理名、隱藏 oracle 寫在設定檔（`templates/VERIFY_DSH_RUN.json`）；CLI 參數優先於設定檔。
  - 用 WO-101 重跑：34/34 PASS，37 列結果和 ds.2 那次相同。
  - 修正兩個從 ds.2 帶來的錯：
    - 輪數表（D13）的「8 驗收」原本抓到規格審查期間的 `scope_check.py --help`；
    - 「9 裁決」「10 總結」原本永遠找不到。
- 新增 `tools/test_verify_dsh_run.py`（25 個單元測試：原本的 11 個 D08 案例，加設定、合成試跑和 D13 輪數表的步驟標記）。

### 省 token（先量測再改）
- 量測對象：WO-101 實機紀錄，共 829 萬 token、102 步。
  - 每步重送的固定部分約 46K token，佔 57%；所以步數是最大的成本。
  - worker 約 8 步在讀檢查器原始碼學報告格式；lead 約 13 步在試 provider、讀 `--help` 和解析程式。
- `docs/13` 新增「省 token（ds.3）」：7 條規則和一張指令表。
- 預估同一任務總 token 降 58%～60%（S 取 42K～49K、推理內容算或不算重送，都在這個範圍）。這是推算，還沒有 DSH 實機重跑；重跑列為 PO 選做步驟。
- `templates/TASK_REPORT.md`、`docs/02`：開工先跑 `--report-skeleton`。

### 文件
- `docs/02`：BASE_REF 新鮮度、`--report-skeleton`。
- `templates/WORK_ORDER.md`：BASE_REF 註明先 `git fetch`，格式 `<remote/branch @ commit>`。
- `docs/13`：省 token 一節、已知限制改指 `verify_dsh_run.py`。
- `BOOTSTRAP.md`：開線那一輪的 BASE_REF 提示，10.5 第 6 點（省 token、試跑驗證）。
- `DEEPSEEK-PORT.md` 第 10 節：發版用 `release.py`；版本號規則 `<上游版本>-ds.<N>`，N 一直往上加。
- `README.md`、`tools/README.md`、`tools/DSH-TOOLS.md`、`director_work.example.json`（`"release"`、`"base_ref"`、`"resume"` 三段）。
- `DEEPSEEK-PORT.md` 第 12 節：上游 2.2.2 逐檔比較與每個差異的理由。

### 驗證
- `selftest_ds.py` 30/30 PASS（OpenSpec 1.16.0 實機），新增 8 項：`release_state`、`release_execute`、`release_scan`、`base_ref_fresh`、`report_skeleton`、`verify_dsh_run_unit`、`resume_size`、`resume_archive`（後兩項是上游 2.2.2 的測試案例改寫，含 11 個突變都被抓到）。2.2.1-ds.2 是 22/22。
- `verify_dsh_run.py` 用 WO-101 設定：`VERIFY_DSH_RUN: PASS pass=34 fail=0 skip=0`。
- 上游 A5 的 115,026 bytes RESUME_STATE 複本：`gate_check --resume` 多一行 `~ shadow: RESUME_SIZE 115026 bytes ... ~57513 tokens, longest line 1: 32699 bytes`，exit code 和 2.2.1-ds.2 相同（都是 1，原因是檔裡原有的 placeholder，不是大小），`--strict` 時大小變成問題；`resume_archive --execute` 115,026 → 57,472 bytes（少 57,554 bytes，約 28,777 token），19 段 60,162 bytes 原文搬到歷史檔，(a)(b)(c) 都過，搬後的檔和上游 A5 結果逐 byte 相同（sha256 68efb13b…）。
- 每輪必讀：10,947 → 10,964 bytes（上限 11,000）。本版沒有新增每輪必讀的檔案或步驟：release.py 只在發版時跑，BASE_REF 只在派工時跑，resume_archive 只由各工作線自己跑。

對齊初衷：
1. 幫到誰：每次續接都整份讀 RESUME_STATE 的工作線（實測少讀一半）、派工的總監（從舊 commit 開工會先看到 WARN）、發版的人（從 HEAD 發、每步驗證）、DSH 的 worker（少讀原始碼、少走步）。依據：PO 2026-11-14 指示、WO-DS-003 REVISION 5、上游 WO-DW-222。
2. 平台：全是本機命令列工具，只用標準庫；release.py 需要 git 和 gh。
3. 服務：初衷 4（中斷不丟進度）：搬移是原文、可逐 byte 還原；初衷 5（成品要真的對）：發版從 HEAD；初衷 7（零成本）：額外花的少於省下的。
4. 核心：每輪必讀 10,964 bytes，仍在 11,000 以內；新檢查先 shadow／WARN。
5. 舊檔案和舊指令照樣能用；`memory_size_check` 單檔用法輸出不變。

## 2.2.1-ds.2（2026-11-14）

對齊初衷：這一版當時沒寫這一行；3.0.0-ds.8 補記，當時的內容不追補。

ds.2 SDD 建在 2.2.1-ds.1 之上：本版把 ds.2 分支（原本從 2.2.0-ds.1 開出，沒有單獨發佈）merge 進 2.2.1-ds.1。2.2.1-ds.1 從上游移植的工具改動全部保留，再加上 ds.2 的 SDD／OpenSpec。ds.2 分支上的小修正：`memory_size_check.py` 補 `import re`（上游沒有，帶進來）；`dsh_setup_check.py` 把 `CH-xx` 當完整條目的那一個不帶，改用 2.2.1-ds.1 已有的修法（`OD/ACT` 以外的 `ID:` 行跳過並提示，selftest `setup_shadow` 有測）。

規格先行（SDD）：DSH 上的 worker（deepseek-flash）判斷力較弱，所以規格、驗收測試和計畫在寫程式前寫死並鎖住。規格層採用現成的 OpenSpec（Fission-AI/OpenSpec，MIT，鎖 1.16.0），DW-DS 只寫膠水。完整說明見 `docs/13_sdd_openspec.md`。

### 規則（`director_work.json` 的 `"sdd"` 開關，預設全開）
- Standard／Strict 工單必填 `SPEC_CHANGE = openspec/changes/<名稱>`；`gate_check.py --order / --match` 會實際跑 `openspec validate <名稱> --strict --json`，找不到 CLI 判不過（不會靜默通過）。Strict 的變更不能 `skip_specs: true`。
- 規格審查從「只有 Strict」改成 Standard 也必做（`--match --dispatch-log` 查 `SPEC_REVIEW <WO>` 行）。
- 測試先寫：`TESTS_LOCKED:` 記驗收測試的 sha256（`sdd_gate.py --lock-tests` 產生）；被改就判不過。
- 計畫閘門：worker 先交 OpenSpec 的 `tasks.md`，總監核准後記 `PLAN_APPROVED <WO> sha=<64>`；交件時 tasks.md 只准比核准版多打勾，而且要全部勾完（勾選規則照 OpenSpec）。
- 工單大小：最後結果 ≤3 個檔、≤200 行（`openspec/` 不算），`scope_check.py` 超過印 `OVERSIZE`。
- STOP_RULES：同一根因 1 輪沒進展就停（原 2 輪）。
- 沒有 AUTO 驗收時提示（優先 AUTO）。

### 工具
- 新增 `tools/sdd_gate.py`：上述檢查的共用模組（`gate_check.py`、`scope_check.py` 載入），CLI `--lock-tests`、`--plan-hash`、`--which`。每段註明 OpenSpec 為什麼沒有這個功能。
- `gate_check.py`：`--order / --match` 接 SDD 檢查；`--repo` 可用在 `--order / --match`（專案 checkout）；新增 `--config`。
- `scope_check.py`：Standard／Strict 工單的大小上限（`SIZE:`／`OVERSIZE`）；新增 `--config`。
- `selftest_ds.py`：新增 8 個 `sdd_*` 測試（含「NONE 但 Standard」「validate 失敗」「找不到 CLI」三個負面案例，及改測試、停止規則、計畫被改、大小超過）；`sdd_real_openspec` 用真的 CLI（找不到就 SKIP）。

### 文件與範本
- 新增 `docs/13_sdd_openspec.md`（流程、開關、原生 vs 膠水、安裝、OpenSpec vs Spec Kit 選型、已知限制）。
- 更新 `docs/02`（規格先行一節、規格審查）、`docs/05`（SDD 時怎麼分 effort）、`docs/11`（OpenSpec 在 DSH 上的操作）、`BOOTSTRAP.md`（10.5 規格先行工具）、`README.md`、`DEEPSEEK-PORT.md` 第 11 節、`tools/README.md`。
- `templates/WORK_ORDER.md`：`SPEC_CHANGE`、`TESTS_LOCKED`、大小上限、計畫閘門、STOP_RULES 1 輪；`templates/SPEC_REVIEW.md`：Standard 必做、加審 OpenSpec 變更三題。
- 新增 `templates/openspec_config.yaml`（OpenSpec 原生 `rules:`／`operations:`）；`director_work.example.json` 附上完整的 `"sdd"` 物件（全開，`openspec_bin: null`），說明在 `docs/13`。
- `metrics_report.py`：「額度用量」列改指 DSH 版的 `dsh_usage.py`（原本指 Claude 版的 `usage_report.py`，本版已移除）。

### 升級注意
- 預設全開：舊的 Standard／Strict 工單沒有 `SPEC_CHANGE`／`TESTS_LOCKED`、STOP_RULES 寫 2 輪，`gate_check.py --order` 會判不過。舊工單用 `--warn`／`--since`，或在專案 `director_work.json` 把對應開關設成 `false`。
- 沒裝 OpenSpec 的專案：關掉 `require_spec_for_standard`／`require_spec_for_strict`（BOOTSTRAP 10.5 第 5 點）。

### 驗證
- `selftest_ds.py`：2.2.1-ds.1 的 14 項加 ds.2 的 8 個 `sdd_*` → 22/22 PASS（`OPENSPEC_BIN` 指到實機 OpenSpec 1.16.0）；不設時 21 PASS、1 SKIP（`sdd_real_openspec`）。ds.2 分支在 2.2.0-ds.1 上是 11/11 → 19/19。
- 試跑找到並已修進來：`validate --strict` 要求 Requirement 含英文 SHALL／MUST（改用原生 `init --language zh-TW`）；archive 後主規格 Purpose 要 ≥50 字元；`python -I -m unittest <模組>` 找不到 cwd 的測試（CHECKS 改 `discover -s .`）；交件時未勾的任務原本不查。
- 試跑：`_work/demo-project` 一張 Standard 工單走完 propose → 審查 → tasks 核准 → apply → 交件檢查 → archive，見 `_work/ds2-openspec/TRIAL.md`（Claude 模擬 worker）。DSH 實機（deepseek-flash）：PO 照 `_work/ds2-openspec/PO_RUN.md` 貼一段 prompt 跑完，總監照 `_work/ds2-openspec/VERIFY.md` 驗，34/34 PASS；踩到的注意事項寫在 `docs/13`「DSH 實機注意」。

## 2.2.1-ds.1（2026-11-14）

對應上游 2.2.1（`CHANGELOG-upstream.md` 已加上游 2.2.1 全文；上游 dw-221 commit 7a6091e）。上游 2.2.1 只改工具，沒有改規則文件；本版搬三項工具變更，另修 2.2.0-ds.1 的幾處說明錯誤。流程核心不變。

### 工具（對應上游 2.2.1）
- `report_vs_audit.py`：換成上游 2.2.1 版。被截在 500 字的紀錄行照 JSON 字串解回 `\"`、`\\`，長的 Windows／UNC／含引號指令對得上；沒被截的指令不再當成截斷（較長的主張不會靠前綴通過）；單字比對至少要 2 個不是 `...`／`<名稱>` 的字（只寫 `python -I -X utf8` 不再假通過）。DSH 的部分保留：`pwsh` 算 shell 工具、說明寫 PTC 包殼。讀到 `kind=rebuild` 的紀錄時印 `~ note: a log was rebuilt after the fact (dsh_audit.py) ...`（上游的字樣寫 transcript，DSH 改寫成重建來源）。
- `dsh_setup_check.py`：加上游 2.2.1 setup_check 的 shadow 檢查，印 `~ shadow: ...`，`--strict` 才算失敗：PO_PENDING 的 ID 重複（OD/ACT 以外的 `ID:` 行與缺 CREATED 只是提示）；RESUME_STATE 標頭四行有值、UPDATED 有日期（用 `gate_check.check_resume`，四行順序仍照舊算失敗）；director_work.json 的 `schema_version` 1、`mode`、三個 `*_pattern` 是合法正規式、`po_pending_files` 是字串清單；Claude 專用鍵（window、plugins_off、hooks……）和不認得的鍵只提示。DSH 原本就有的欄位、STATUS、答案、順序檢查不變。
- `dsh_setup_check.py` bug：OD/ACT 以外的 `ID:` 行（例如範例設定允許的 `CH-xx`）後面的欄位，原本會算到上一筆，誤報「STATUS 出現 2 次」。現在那一行之後不再算進上一筆。
- `dsh_audit.py`（build 版本 1 → 2）：建出的紀錄第 1 行是 `kind=rebuild`，`source` 記 `by: dsh_audit.py`、版本、讀了哪些 session 檔（檔名、sha256、大小）、行數、警告與略過數，和上游 `transcript_audit.py` 的第 1 行同格式；工具呼叫從 seq 2 起，`head_seq` 含這一行。串鏈抽成 `chain_lines()` 好測。
- 上游新工具 `transcript_audit.py` 不搬：它讀 Claude Code transcript，DSH 沒有這種檔；DSH 的事後重建本來就是 `dsh_audit.py`（記於 `DEEPSEEK-PORT.md` 第 7 節）。

### 說明更正（2.2.0-ds.1 寫了但沒做）
- `pause_ctl.py`：2.2.0-ds.1 的 CHANGELOG 與 `DEEPSEEK-PORT.md` 說「移除 hook 自動檢查假設」，實際檔案和上游一模一樣，說明仍寫 `hook_guard.py --pause-flag` 會擋每個工具呼叫。本版才改：DSH 沒有 hook，旗標要 worker 自己讀（`pause_ctl.py status` 或 `dsh_guard.py --pause-flag`），總監審查時核對；不看的 worker 照樣能動作。
- `status_gen.py`：說明與 `~ PENDING_METHOD_MISSING` 提示原本寫「worker 用 ask_user_question 問 PO」，和平台事實相反（子代理呼叫會被拒，DELEGATED_CALLER）。改成：總監（根 session）用 `ask_user_question`，worker 經「總監」。
- `dsh_session.py`：「REWRITE-GUIDE section 0」是本 repo 沒有的文件，改指 `docs/01_roles_authority.md`、`docs/11_dsh_operations.md`。
- `BOOTSTRAP.md`、`README.md`：上游版本改寫 v2.2.1。

### 遷移
- `dsh_audit.py` 新建的紀錄多一行第 1 行，seq 往後移 1；舊檔不受影響，舊的 AUDIT_RANGE／錨點照舊對舊檔。要比對新舊 build 時注意這一行。
- `dsh_setup_check.py` 新檢查是 shadow，exit code 不變；用 `--strict` 前，範本的範例條目（`ID: OD-01（要 PO 決定）或 ACT-01……`）與佔位會被提示。

### 驗證
- `selftest_ds.py`：11 項 → 14 項（新增 `matching_221`：21 個比對案例＋2 個 CLI＋6 個突變都被抓到；`setup_shadow`：7 種錯誤 shadow 不失敗、`--strict` 失敗，乾淨資料夾 `--strict` 通過，5 種提示；`audit_rebuild`：第 1 行、verify、改過的行被拒、report 的 note）。`dsh_audit_and_report` 改成檢查第 1 行是 rebuild，session_id 從後面的行取。紀錄：`<WS>/v221/selftest_ds_221.log`。
- 沒測到的（已知限制）：`dsh_audit build` 只在本機現有的 DSH session 紀錄上跑過（selftest 的 `dsh_audit_and_report`），沒在 DSH 裡實際跑一輪派工；比較報告 D 節列的沙箱、`git clone` 啟動流程仍未實測。

對齊初衷：
1. 幫到誰：DSH 版的總監（核對報告不再誤判或假通過、建置檢查多看三個檔案）、讀文件的人（暫停旗標與 PO 管道的說明和平台事實一致）。依據：DeepSeek 版與 2.2.0 的比較報告 A 節、A3。
2. 平台：全是本機命令列工具；DSH 沒有 hook，所以暫停與紀錄都寫明是自己讀、事後重建。
3. 服務：初衷 5（成品要真的對）：核對不假通過；初衷 7（零成本）：只用標準庫。
4. 核心：每輪必讀不變；新檢查先 shadow。
5. 舊檔案：照樣能讀；`report_vs_audit` 原本判錯的那幾類結果會變。

## 2.2.0-ds.1（2026-11-12）

對齊初衷：這一版當時沒寫這一行；3.0.0-ds.8 補記，當時的內容不追補。

第一個 DeepSeek Harness 版，對應上游 2.2.0。流程核心（角色、工單、gate、證據、續航、初衷卡）不變，平台層重寫。

### 文件
- `README.md`：啟動提示詞、流程說明、FAQ、檔案地圖改成 DeepSeek Harness 版；新增「Claude 版和 DeepSeek 版有什麼不同」與防護對照。
- `BOOTSTRAP.md`：0～14 步改寫。待決頁改成本機 `PO_PENDING.md`＋`ask_user_question`；壓縮門檻與 context_probe 改成 DSH 設定、子代理名額、指示載入確認與 `dsh_usage.py` 基準；開 worker 改成 `subagent`；外掛清單步驟改成「不移植、只列給 PO」。
- `docs/04_quota_efficiency.md`：改成 token 計價、1,048,576 上下文、KV cache、自動壓縮與 `dsh_usage.py` 量測。
- `docs/05_models_effort.md`：只有 `deepseek-flash`，effort 改成 `off/low/high/max`；子代理開工時選 effort、不能中途改。
- `docs/09_memory.md`：改成 AGENTS.md 指示鏈（每條 64 KiB）與 DIRECTOR 檔案，沒有 MEMORY.md。
- `docs/11_dsh_operations.md`（取代 `11_claude_desktop.md`）：能力→DSH 工具對照、開 worker 流程、限制清單。
- `docs/12_chat_to_product.md`：選擇頁改成聊天附圖＋`ask_user_question`，移除 Artifact 與 choice 帳本機制。
- 其餘 docs（01、02、03、06、06b、07、08、10）做平台名詞與工具替換；不自稱 DSH 沒有的能力。檔名對齊內容：`01_roles_authority.md`、`06_resume_lossless.md`、`06b_on_demand_procedures.md`、`08_safety_rules.md`；每輪必讀四份實測 10,947 bytes（上限 11,000，記於 `DEEPSEEK-PORT.md`）。
- `PURPOSE.md`：原文保留（只有 PO 能改）；其中「Claude Code／Claude Desktop」字樣屬歷史敘述，PO 可視需要自行更新。

### 範本
- `templates/AGENTS_PROJECT_SECTION.md`（取代 `CLAUDE_PROJECT_SECTION.md`）。
- `templates/PO_PENDING.md` 改成待決帳（`ask_user_question`＋本機帳）。
- `templates/RESUME_STATE.md` 的 session 欄位改子代理名稱。
- 移除 `templates/choice_page.html`、`templates/settings.runtime-guard.json`、`templates/guard_sessions.json`。
- 其餘工單／報告／裁決／測試申請／初衷卡／DIRECTOR 骨架照原版小幅替換。

### 工具
- 保留（平台中立）：`gate_check.py`、`scope_check.py`、`evidence_record.py`、`report_vs_audit.py`、`trace_report.py`、`round_check.py`、`status_gen.py`、`metrics_report.py`、`memory_size_check.py`、`secret_mask.py`、`pause_ctl.py`、`audit_log.py`（verify／head／cite／recover）、`vocabulary.json`；其中 `report_vs_audit.py`（DSH 包殼比對）、`status_gen.py`（吃 po_pending）、`memory_size_check.py`（預設 AGENTS.md）、`pause_ctl.py`（無 hook 自動檢查；更正：本版實際沒改，2.2.1-ds.1 才改）、`audit_log.py`（append 不用）做了小幅適配。
- 新增：`dsh_session.py`（共用庫：找 Node、解 session zstd、列 session、agent 名稱映射）、`dsh_usage.py`（token 用量與上下文）、`dsh_audit.py`（從 session 紀錄重建動作）、`dsh_doctor.py`（環境檢查）、`dsh_setup_check.py`（DIRECTOR 建置檢查）、`dsh_guard.py`（選用的風險指令自我提醒）、`selftest_ds.py`（冒煙測試）。
- 移除：`hook_guard.py`、`setup_project_settings.py`、`context_probe.py`、`usage_report.py`、`usage_mix.py`、`doctor.py`、`setup_check.py`、`choice_reconcile.py`、`browser_check.py`、`poll_hint.py`、`selftest.py`、`container/`。
- `director_work.example.json`：移除 Claude 專用欄位（window、plugins_off、hooks、protect_director、director_worktree）。

### 沒做（NOT_PORTED）
- PreToolUse hooks 與命令層自動阻擋（DSH 沒有 hook 機制）。
- Artifact 私人頁面、置頂、留言叫醒、choice 資料庫與收條。
- 容器 worker、WSL 隔離、網路出口管制。
- 專案級外掛開關、記憶索引 MEMORY.md、Monitor、notify_when_idle、session 封存、interrupt_agent、讀取他人 context 的工具。
- 輸出：`tools/selftest_ds.py` 只冒煙測試 DeepSeek 版工具，不重寫上游 527 KB 的 selftest。

### 驗證
- 端到端 demo：`_work/demo-project` 用 WO-001（加 multiply）派給子代理 w1，交件 HEAD `d675820dfc9a27638951cb00ebc22729a37d2fdb`；總監親跑 gate_check（--order/--hash/--match/--verdict）、scope_check、evidence_record verify --rerun、dsh_audit build+verify（141 筆）、report_vs_audit（8/8 PASS）全綠；裁決 PASS → ACCEPT_AND_CLOSE（NO MERGE / NO PUSH）。
- 工具鏈：`selftest_ds.py` PASS 11/11；`dsh_doctor.py` PASS 12/12；`dsh_setup_check.py` 對 demo DIRECTOR PASS；`dsh_usage.py --session w1` 讀到 effort/context%（10.8%）。
- 子代理平台：AGENTS.md 自動載入、可 send_message 回總監、可續談；worker 不能 ask_user_question（DELEGATED_CALLER）。
- 文件：必讀四份 10,947 bytes（上限 11,000）；`RAN` 截斷規則與 `--project-dir`/`--session` 語意已按實測修正。
- 完整實測指令與輸出見 `DEEPSEEK-PORT.md` 第 8 節。

### 升級
- 上游有新版時，先看 `CHANGELOG-upstream.md` 的該版變更，只把「規則與工單格式」的變更搬過來；平台層（docs/04、05、11、12、BOOTSTRAP 的 DSH 段落）以本版為準。