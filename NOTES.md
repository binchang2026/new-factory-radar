# 維護筆記：新工廠雷達 New Factory Radar
每月新登記工廠名單，依縣市與行業查：https://binchang2026.github.io/new-factory-radar/

台灣有幾家工廠，各縣市 × 各行業，附 CSV：https://binchang2026.github.io/new-factory-radar/factory-count.html

資料來源：經濟部產業發展署「登記工廠名錄」，依[政府資料開放授權條款第 1 版](https://data.gov.tw/license)使用。只列工廠名稱、縣市區、行業、產品、核准日期。

工廠登記試算與機器配置圖：https://binchang2026.github.io/new-factory-radar/factory-registration.html （法規數字在 build.py 的 REG_DAY、LIM、FAQ、STEP，改法規時一起改查閱日）

`python build.py` 產生網站到 `_site/`，每天自動檢查官方檔案有沒有更新。

Bin Chang

特定工廠年費與期限：`special-factory.html`，`src/` 裡有 fee.json、spec.js、spec.css 三個檔才會產生。各縣市減免在 `src/fee.json`（改了要改 day），年費和期限的算法在 `src/spec.js`，出處是特定工廠登記辦法、用地變更審查辦法。

全部免費工具：https://binchang2026.github.io/zh.html
