# 中文閱讀理解資料 · zh_mrc

準備**繁體中文**閱讀理解，先用 [DRCD 開發集](drcd/DRCD_dev.json)。在這個目錄執行以下指令，只需要 Python 3.8 以上，無須安裝套件或連線。

```sh
python3 inspect_mrc.py --dataset drcd --split dev --strict
```

這份檔案有 **383 篇、1,000 段、3,524 題、7,048 筆答案**。每題可能有多筆參考答案。`matched=7048`、`mismatched=0`，全部答案都能按位置從原文切出。這項檢查只驗證字串位置，無法判斷答案在語意上是否正確。

[資料檢查工具](inspect_mrc.py) · [檢查規則測試](test_inspect_mrc.py)

## 選擇資料

| 資料夾 | 文字與範圍 | 訓練 train | 開發 dev | 測試 test |
| --- | --- | --- | --- | --- |
| [drcd](drcd/) | 繁體中文，百科 | DRCD_training.json | DRCD_dev.json | DRCD_test.json |
| [cmrc2018](cmrc2018/) | 簡體中文，另有 trial.json | train.json | dev.json | test.json |
| [cail](cail/) | 簡體中文，法律文書，包含是非和無答案標記 | big_train_data.json | dev_ground_truth.json | test_ground_truth.json |

欄位示意（合成內容）。文章在 `data[]`，每一段 `paragraphs[]` 內有 `context` 和 `qas[]`，每題的 `answers[]` 各有 `text` 和 `answer_start`。

```python
context = "小禾讀了三本書。"
answer = {"text": "三本", "answer_start": 4}
start = answer["answer_start"]
assert start >= 0 and context[start:start + len(answer["text"])] == answer["text"]
```

起點從 0 算，單位是 Python 字串的 Unicode 碼點。先在原文檢查，繁簡轉換、移除空白、正規化或分詞都可能改變位置。勿把負數當成從字串尾端開始的索引。

## 其他資料可以直接拿來做片段抽取嗎？

```sh
python3 inspect_mrc.py                             # 十份資料逐檔彙總
python3 inspect_mrc.py --split dev --json         # 三個開發集，JSON 陣列
python3 inspect_mrc.py --path drcd/DRCD_dev.json --strict --json
python3 inspect_mrc.py --path cail/dev_ground_truth.json --dataset cail
```

- 三份 DRCD 都通過本版的 `--strict`。
- CMRC2018 的 train、dev、trial 各有 21、7、5 筆非負位置取出的文字不符。trial 另有 2 題空白問題。dev 有 193 筆、test 的 6,000 筆全部標成 `-1`（`unlocated`）。請勿將這些筆數算作已驗證的位置。
- CAIL 訓練集有 1,234 題的答案陣列為空（`empty_answers`），另有 5,108 筆 `-1` 是非標記（`yes_no`）。開發和測試集也有 `-1` 配空字串的標註（`no_span`）。逐筆統計，不從其中一個標註推定整題是否可回答。自備 CAIL 檔案請搭配 `--dataset cail`。
- `matched` 和 `mismatched` 計算非負位置的非空答案。`invalid` 表示欄位型別錯誤、位置小於 -1 或非負位置配空字串。`duplicate_ids` 計算同一檔內重複出現的題號次數。

預設能讀取並檢查就回傳 0。加 `--strict` 時，每題必須有非空問題和答案、題號不重複、每筆答案都有吻合位置，否則 `extractive_ready=false` 並回傳 1。檔案無法讀取、結構不符、空資料或參數錯誤回傳 2。輸出只有檔名和統計，保留原始檔。

資料背景與使用條件請分別參考 [DRCD](https://github.com/DRCKnowledgeTeam/DRCD)、[CMRC 2018](https://github.com/ymcui/cmrc2018) 和 [CAIL 2019](https://github.com/china-ai-law-challenge/CAIL2019)。本頁數字以這個倉庫的檔案為準。
