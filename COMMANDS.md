# 実行コマンド一覧（ローカル PC）

- **最終更新**：2026-12-24
- リポジトリのフォルダ（`graduationResearch2/`）で、仮想環境を有効にしてから実行する。準備の手順は [`docs/setup.md`](docs/setup.md)、実行の順番と確かめることは [`docs/procedure.md`](docs/procedure.md) にある。
- Colab では、同じ内容をノートブック `notebooks/01_download_data.ipynb` で実行する。

## 一覧

| 番号 | プログラム | 目的 | 追加日 |
|---|---|---|---|
| 1 | （準備）`pip install -e ".[dev]"` | パッケージ `gradresearch2` と依存ライブラリのインストール | 2026-12-06 |
| 2 | `python -m pytest -q` | テスト（ネットワークを使わない） | 2026-12-06 |
| 3 | `scripts/download_data.py` | 公式配布ファイル 3 つの取得と照合 | 2026-12-06 |
| 4 | `python -m gradresearch2.data.annotations` | アノテーションから最終ラベル・BBox・読影者の数を取り出せるかの確認（件数を表示するだけ。ファイルは作らない） | 2026-12-08 |
| 5 | `python -m gradresearch2.data.mapping` | 対応表から患者 ID を取り出せるかの確認（件数を表示するだけ。ファイルは作らない） | 2026-12-24 |

---

## 1. 準備（最初の 1 回だけ）

仮想環境の作成と有効化（Linux / macOS）：

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

Windows（PowerShell）の場合は `py -3 -m venv .venv` と `.venv\Scripts\Activate.ps1` を使う。

インストール：

```bash
pip install -e ".[dev]"
```

## 2. テスト

プログラムを変更したら必ず実行する。

```bash
python -m pytest -q
```

## 3. データの取得：`scripts/download_data.py`

取得するファイルの一覧を表示する：

```bash
python scripts/download_data.py --list
```

3 つのファイル（約 4.05 GB）をすべて取得する。途中で切れたら、同じコマンドで続きから再開する：

```bash
python scripts/download_data.py
```

小さい JSON の 2 ファイル（約 70 MB）だけを取得する：

```bash
python scripts/download_data.py --keys annotations mapping
```

既にあるファイル（別の PC や graduationResearch から写したものなど）の SHA-256 も照合する：

```bash
python scripts/download_data.py --verify
```

保存先を変える（`raw/` はその下に作られる）：

```bash
python scripts/download_data.py --data-dir /mnt/data/graduationResearch2/data
```

画像 ZIP の全ファイルの検査を省く（通常は不要。検査は十数秒〜数分）：

```bash
python scripts/download_data.py --no-zip-test
```

ダウンロード前の空き容量の確認を省く（ネットワークドライブなどで空き容量が正しく表示されず、`not enough free space` で止まってしまう場合だけ使う）：

```bash
python scripts/download_data.py --no-space-check
```

## 4. アノテーションの確認：`src/gradresearch2/data/annotations.py`

データセットを作るプログラムの部品。単独で実行すると、件数を表示する（ファイルは作らない）。段階 1 のダウンロードが終わっている必要がある。

```bash
python -m gradresearch2.data.annotations
```

## 5. 対応表の確認：`src/gradresearch2/data/mapping.py`

データセットを作るプログラムの部品。単独で実行すると、行数・患者の数・1 人の患者の画像の最大枚数を表示する（ファイルは作らない）。段階 1 のダウンロードが終わっている必要がある。

```bash
python -m gradresearch2.data.mapping
```
