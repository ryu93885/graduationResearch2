# 実行手順

- **最終更新**：2026-12-06
- 各段階の「前提」「実行すること」「確かめること（期待される出力や数値）」をまとめる。コマンドの一覧は [`COMMANDS.md`](../COMMANDS.md)、環境の準備は [`setup.md`](setup.md) にある。
- 現在あるのは、**データの取得（段階 1）だけ**である。その後の処理（ZIP の扱い、表の作成、データ分割、⓪・modelA・modelB）は【未定】で、相談して決めてから追加する。

## 全体の順番

| 段階 | 内容 | プログラム | 状態 |
|---|---|---|---|
| 0 | 環境の準備とテスト | `pip install -e ".[dev]"`、`python -m pytest -q` | 作成済み |
| 1 | 公式配布ファイルの取得と照合 | `scripts/download_data.py`（Colab では `notebooks/01_download_data.ipynb`） | 作成済み |
| 2 以降 | ZIP の扱い、表の作成、患者単位の分割、⓪ ルールベース、modelA、modelB、判断根拠の分析 | — | 【未定】（相談して決める） |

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
