# 実行手順

- **最終更新**：2026-12-24
- 各段階の「前提」「実行すること」「確かめること（期待される出力や数値）」をまとめる。コマンドの一覧は [`COMMANDS.md`](../COMMANDS.md)、環境の準備は [`setup.md`](setup.md) にある。
- 現在あるのは、データの取得（段階 1）と、データセットを作るプログラムの部品の一部（段階 2 のアノテーションの読み取り）である。データセットは「512 px の PNG と表」を作り、患者単位で 70% / 10% / 20% に、最終ラベルと撮影方向の比率をそろえて分ける（Q-35、Q-36）。プログラムはユーザーが設計して書き、このチャットで手直しする（Q-37）。

## 全体の順番

| 段階 | 内容 | プログラム | 状態 |
|---|---|---|---|
| 0 | 環境の準備とテスト | `pip install -e ".[dev]"`、`python -m pytest -q` | 作成済み |
| 1 | 公式配布ファイルの取得と照合 | `scripts/download_data.py`（Colab では `notebooks/01_download_data.ipynb`） | 作成済み |
| 2 | データセットの作成（512 px の PNG、表、患者単位の分割） | `annotations.py`・`tables.py`・`mapping.py`（作成済み）、`images.py`・`splits.py`・`scripts/build_dataset.py`（作成中） | 作成中 |
| 3 以降 | ⓪ ルールベース、modelA、modelB、判断根拠の分析 | — | 【未定】 |

---

## 段階 0：環境の準備とテスト

**前提**：Python 3.10 以上と git がある（Colab では不要）。

**実行すること**：[`setup.md`](setup.md) の手順でリポジトリを取得し、`pip install -e ".[dev]"` を実行する。続けて `python -m pytest -q` を実行する。

**確かめること**：

- テストがすべて `passed` になる（2026-12-06 の時点で 24 件。ネットワークを使わず、数秒で終わる）。

## 段階 1：公式配布ファイルの取得と照合

**前提**：段階 0 が終わっている。保存先に **約 4.5 GB の空き**がある（Colab では Google Drive）。

**実行すること**：

1. `python scripts/download_data.py --list` で、取得する 3 つのファイルを確かめる。
2. `python scripts/download_data.py` で取得する。途中で切れたら、同じコマンドをもう一度実行する（続きから再開する）。
3. 以前に取得したファイルを写して使う場合は、`data/raw/` に置いてから `python scripts/download_data.py --verify` を実行する。

**確かめること**：

- 最後の `summary` で、3 つのファイルがすべて `downloaded`・`verified`・`skipped` のいずれかになっている。`failed` があれば、同じコマンドをもう一度実行する。
- `[error]` が出ていない。サイズや SHA-256 が記録の値と違うと、`[error]` が出て、そのファイルは保存されない。
- 保存先 `raw/` に次のファイルがある。

| ファイル | 大きさ（バイト） | SHA-256 の先頭 16 文字 |
|---|---|---|
| `pneumonia-challenge-annotations-adjudicated-kaggle_2018.json` | 52,003,071 | `f8f5c54bae158fc0` |
| `pneumonia-challenge-dataset-mappings_2018.json` | 17,587,143 | `803ce79e3bc9c66d` |
| `pneumonia-challenge-dataset-adjudicated-kaggle_2018.zip` | 3,978,753,654 | `96b97d81eb042c65` |
| `MANIFEST.json` | — | 取得の記録 |

- `MANIFEST.json` の画像 ZIP の記録で、`zip_files` が **30000**、`zip_uncompressed_bytes` が **3992178864** になっている（新しくダウンロードした場合。`--verify` で照合だけをした場合は記録されない）。
- 所要時間の目安（2026-12-06 にクラウド環境で計測）：ダウンロードは毎秒 16〜17 MB 程度の回線で約 4 分、SHA-256 の照合と ZIP の検査は合わせて十数秒。自宅の回線や Google Drive 上では、これより長くかかる。

**うまくいかないとき**：

| 表示 | 原因と対処 |
|---|---|
| `not enough free space` | 保存先の空きが足りない。空きを作るか、`--data-dir` で別のドライブを指定する。空きが十分にあるのに出る場合（ネットワークドライブなど）は `--no-space-check` を付ける |
| `[retry] ...` | 回線が一時的に切れた。自動で再試行する（最大 5 回）。それでも失敗したら、同じコマンドをもう一度実行する |
| `SHA-256 ... does not match` | ファイルが壊れたか、サーバー上のファイルが変わった。表示された `.part` ファイルを消して、もう一度実行する。続く場合は相談する |
| `HTTP 403` / `HTTP 404` | URL が変わったか、ネットワークの設定で接続できない。公式配布ページを確認して相談する |

## 段階 2：データセットの作成（作成中）

### 2-1 アノテーションの確認：`python -m gradresearch2.data.annotations`

**前提**：段階 1 が終わり、`raw/` にアノテーションの JSON がある。

**確かめること**（2026-12-08 に実データで確認した値）：

| 表示 | 期待される値 |
|---|---|
| 注釈の件数 | 83,809 |
| 最終ラベルのある画像 | 29,684（No Lung Opacity / Not Normal 12,788、Normal 9,790、Lung Opacity 7,106） |
| BBox | 11,390 |
| 1 枚あたりの BBox の数 | `{0: 22578, 1: 3030, 2: 3892, 3: 160, 4: 24}` |
| 読影者の人数 | `{1: 24401, 2: 667, 3: 4602, 4: 14}` |

### 2-2 表の作成：`src/gradresearch2/data/tables.py`（作成済み。単独では実行しない）

mapping.py と images.py ができたら、`scripts/build_dataset.py` から呼び出す。2026-12-23 に、確認用のスクリプトで実データを通したときの値は次のとおりである。`scripts/build_dataset.py` ができたら、同じ値になることを確かめる。

| 確かめること | 期待される値 |
|---|---|
| `images.csv` の行数 | 30,000（`has_final_label` が True 29,684、False 316） |
| `boxes.csv` の行数 | 11,390（`images.csv` の `n_boxes` の合計と同じ） |
| 患者の数（`patient_id` の種類） | 12,274 |
| 撮影方向（`view`） | AP 13,752、PA 16,248 |
| 年齢（`age`） | 1〜92。空（`<NA>`）が 6 件（120 歳を超える誤った値を空にしたもの。Q-39） |

### 2-3 対応表の確認：`python -m gradresearch2.data.mapping`

**前提**：段階 1 が終わり、`raw/` に対応表の JSON がある。

**確かめること**（2026-12-24 に実データで確認した値）：

| 表示 | 期待される値 |
|---|---|
| 行数 | 30000 |
| 患者の数 | 12274 |
| 1人の患者の画像の最大枚数 | 75 |

途中で `ValueError`（「データが空」「study_uidが…個重複している。」「nih_img_idが崩れている。」）が出た場合は、対応表のファイルが壊れているか、別のファイルを読んでいる。`python scripts/download_data.py --verify` でファイルを照合する。
