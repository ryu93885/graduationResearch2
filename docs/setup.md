# 実行環境の準備と使い方

- **最終更新**：2026-12-06
- **対象**：データの取得（`scripts/download_data.py`、`notebooks/01_download_data.ipynb`）

プログラムは次の2つの環境で同じように動く。

| 環境 | 使う場面 | 実行方法 | データの保存先（既定） |
|---|---|---|---|
| Google Colab | 自宅での研究 | ノートブック `notebooks/01_download_data.ipynb` | Google Drive の `MyDrive/graduationResearch2/data/raw` |
| ローカル GPU PC | 研究室で PC が使えるとき | コマンドライン（`COMMANDS.md`）、または同じノートブック | リポジトリ内の `data/raw`（git の管理外） |

保存先は、環境変数 `GR2_DATA_DIR` か、コマンドの `--data-dir` で変えられる。どちらも、指定したフォルダの下の `raw/` にファイルを保存する。

## 取得するファイル

| キー | ファイル | 大きさ | 研究での使い道 |
|---|---|---|---|
| `annotations` | `pneumonia-challenge-annotations-adjudicated-kaggle_2018.json` | 52.0 MB | 最終ラベル（3クラス）と医師の BBox。読影者ごとの判定（1人読影か3人読影かの区別） |
| `mapping` | `pneumonia-challenge-dataset-mappings_2018.json` | 17.6 MB | 各画像の NIH 患者 ID（患者単位のデータ分割に使う） |
| `images` | `pneumonia-challenge-dataset-adjudicated-kaggle_2018.zip` | 3.98 GB | 30,000 枚の画像（DICOM）。撮影方向（AP/PA）・性別・年齢などの DICOM タグ |

公式配布ページにある Kaggle stage 1 のファイル（`*-original_2018`）は、画像が `images` の一部で、ラベルが2値だけなので取得しない。

## 必要な容量と時間の目安

| 項目 | 容量 | 時間の目安（2026-12-06 にクラウド環境で計測。回線は毎秒 16〜17 MB 程度） |
|---|---|---|
| ダウンロード（3 ファイル） | 約 4.05 GB | 約 4 分（3 分 52 秒） |
| ZIP の検査（全ファイルの CRC） | — | 12 秒 |
| 既にあるファイルの照合（`--verify`、SHA-256） | — | 4.5 秒 |

自宅の回線速度によって、ダウンロードの時間は大きく変わる（毎秒 5 MB なら約 14 分）。ZIP の検査と照合は、ディスクが遅い PC や Google Drive 上では数分かかることがある。途中で切れても、同じコマンドをもう一度実行すれば続きから再開する。ダウンロードの前に空き容量を確かめ、足りなければその旨を表示して止まる（空きが十分にあるのに止まる場合は `--no-space-check` で確認を省ける）。

---

## A. Google Colab（自宅）

1. Colab で「ファイル → ノートブックを開く → GitHub」を選び、`ryu93885/graduationResearch2` を入力する。ブランチ `claude/great-babbage-7k1yb4` を選び、`notebooks/01_download_data.ipynb` を開く。
2. ランタイムは CPU のままでよい。
3. 上から順にセルを実行する。
   - 最初のコードのセルで Google Drive のマウントを許可する。
   - リポジトリは `/content/graduationResearch2` に取得される。データは Drive に保存されるので、次回からダウンロードは不要である。
4. Google Drive に **約 4.5 GB の空き**が必要である。

**注意**

- ノートブックの `BRANCH` は作業ブランチ名になっている。`main` を作ってマージした後は `"main"` に変える。
- リポジトリが非公開の場合、`git clone` で GitHub の認証を求められる。その場合は、GitHub の個人用アクセストークンを使うか、リポジトリを ZIP でダウンロードして Drive に置く。
- 以前に graduationResearch で同じファイルを Drive（`MyDrive/graduationResearch/data/raw`）に保存している場合は、ノートブックの「2.（任意）以前に取得したファイルを使う」で `REUSE = True` にすると、ダウンロードせずに写して照合できる。

## B. ローカル GPU PC（研究室）

Python 3.10 以上と git が必要である。空き容量は 5 GB 以上を目安にする。

### 1. 取得とインストール（最初の 1 回だけ）

Linux / macOS：

```bash
git clone -b claude/great-babbage-7k1yb4 https://github.com/ryu93885/graduationResearch2.git
```

```bash
cd graduationResearch2
```

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -e ".[dev]"
```

Windows（PowerShell）では、仮想環境の作成と有効化を次のように行う。その他のコマンドは同じである。

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. 動作の確認（テスト）

```bash
python -m pytest -q
```

ネットワークを使わずに数秒で終わり、すべて `passed` になれば準備は完了である。

### 3. データの取得

```bash
python scripts/download_data.py
```

データを別のドライブに置く場合は、`--data-dir` で指定する（`raw/` はその下に作られる）。

```bash
python scripts/download_data.py --data-dir /mnt/data/graduationResearch2/data
```

PowerShell の場合：`python scripts/download_data.py --data-dir D:\graduationResearch2\data`

以前に graduationResearch で取得したファイルがある場合は、`data/raw/` に写してから `--verify` を付けて実行すると、ダウンロードせずに照合だけを行う。

```bash
python scripts/download_data.py --verify
```

### 4. GPU（PyTorch）について

データの取得では使わない。モデルの学習に進むときに、PC の CUDA のバージョン（`nvidia-smi` で確認）に合った PyTorch のインストール手順を追加する。

---

## 出力されるファイル

| 場所 | ファイル | 内容 |
|---|---|---|
| `data/raw/` | 公式配布ファイル 3 つ | 配布されたままの形で保存する（展開しない） |
| | `MANIFEST.json` | ファイルごとの URL・サイズ・SHA-256・取得方法（`downloaded` または `existing file verified`）・日時・Python と requests のバージョン。画像 ZIP は中のファイル数（`zip_files`）と展開後の合計の大きさ |
| | `*.part` | ダウンロードの途中のファイル。次の実行で続きから再開する。完了すると元の名前に変わる |

`data/` は `.gitignore` で除外しているので、git にはコミットされない。
