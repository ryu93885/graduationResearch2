# graduationResearch2

胸部X線画像（RSNA Pneumonia Detection Challenge 2018）で、肺炎の所見（Lung Opacity）を判定する分類モデル（ResNet）と検出モデル（Faster R-CNN。種類は協議中）を作り、その判断根拠（分類モデルは Grad-CAM、検出モデルは検出した BBox）が医師のアノテーション（BBox）と整合するかを検証する卒業研究のリポジトリ。

graduationResearch とは独立した研究として進める（2026-11-19）。

## 文書

| ファイル | 内容 |
|---|---|
| [`docs/design/2026-11-18_research_structure.md`](docs/design/2026-11-18_research_structure.md) | 研究の構成（原本は同じフォルダの docx）。コードのレビューの基準 |
| [`docs/revision_report.md`](docs/revision_report.md) | チャットでの指摘・相談・決定事項の記録（追記形式） |
| [`docs/final_report_draft.md`](docs/final_report_draft.md) | 最終レポートの草案（上書き形式） |
| [`docs/reports/`](docs/reports/) | 指導教員に提出する英語の進捗報告書（docx と Markdown 版） |
| [`CLAUDE.md`](CLAUDE.md) | このリポジトリでの作業ルール |

## プログラム

| ファイル | 内容 |
|---|---|
| [`scripts/download_data.py`](scripts/download_data.py) | 研究に必要な公式配布ファイル 3 つ（アノテーション、NIH との対応表、画像 ZIP。約 4.05 GB）の取得と照合。展開や表の作成は行わない |
| [`notebooks/01_download_data.ipynb`](notebooks/01_download_data.ipynb) | 上と同じことを Colab（またはローカルの Jupyter）で行うノートブック |
| [`src/gradresearch2/`](src/gradresearch2/) | パッケージ本体（データの置き場所、取得するファイルの一覧、ダウンロード処理） |
| [`tests/`](tests/) | テスト（`python -m pytest -q`。ネットワークを使わない） |

準備の手順は [`docs/setup.md`](docs/setup.md)、実行の順番と確かめることは [`docs/procedure.md`](docs/procedure.md)、ローカル PC で実行するコマンドは [`COMMANDS.md`](COMMANDS.md) にある。

## データについて

画像データ・アノテーションファイル・学習済み重みはコミットしない（`.gitignore` 参照）。
