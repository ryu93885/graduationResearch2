# 修正レポート（検討・相談の記録）

- **対象**：研究の構成（[`docs/design/2026-11-18_research_structure.md`](design/2026-11-18_research_structure.md)）と、それにもとづくコード
- **作成日**：2026-11-19

このファイルには、チャットで出た指摘・相談・決定事項を日付ごとに記録する。新しい内容は**末尾に追記**する。

## 記録のルール

- 各エントリは `## YYYY-MM-DD 見出し` で始める。過去のエントリは書き換えず、状態が変わったときは新しいエントリに書く。
- 指摘事項には通し番号 `R-xx`、ユーザーへの確認事項には `Q-xx` を付ける。後のエントリでは番号で参照する。
- 状態は次のいずれかとする：`未決定`（提案のみ）／`採用`／`不採用`／`対応中`／`対応済`／`保留`／`対象外`
- **番号は graduationResearch からの続き番号とする。** この研究の指摘は R-28、確認事項は Q-18 から始まる。R-01〜R-27、Q-01〜Q-17 は graduationResearch（以前の設計）の番号で、このリポジトリでは使わない。graduationResearch の番号を参照するときは「graduationResearch の R-03」のように書く。

---

## 2026-11-19 研究の開始と構成の検討（R-28〜R-35、Q-18〜Q-23）

### 経緯

- 2026-11-18：ユーザーが研究の構成（docx）を作成した。graduationResearch のチャットで内容を把握し、指摘 R-28〜R-35 と確認事項 Q-18〜Q-23 を整理した。
- 2026-11-19：ユーザーが graduationResearch2（このリポジトリ）を作成した。graduationResearch とは**独立した研究**として進める。構成と、2026-11-18 の指摘・確認事項をこのリポジトリに移し、ユーザーの回答を受けて決定した。

### 実施したこと

- 作業ルール `CLAUDE.md` を作った。graduationResearch のルールを引き継ぎ、次の2つを加えた。
  - 研究の構成（`docs/design/`）を、コードのレビューの基準にする。
  - 目標値・評価指標・手法の設定は、参考にした論文の値を最優先し、次に一般的な値を使う（今回のユーザーの指示）。
- `.gitignore`（データ・学習済み重み・実験出力を除外）を graduationResearch から写した。
- 構成の原本（docx）と Markdown 版を `docs/design/2026-11-18_research_structure.{docx,md}` に置き、誤記とパラメータ数を直した（R-29）。
- 最終レポートの草案 `docs/final_report_draft.md` を作り、R-32・R-33・R-34・Q-19・Q-22 の決定を書き入れた。

### 構成の要約

| 段階 | 内容 | モデル・設定 | 目標の判定に使う値 |
|---|---|---|---|
| ⓪ | ルールベースで分類・検出する。深層学習の有用性を確かめる基準 | ルールの中身は未定（Q-20） | 未定 |
| ① | 3クラス分類（Lung Opacity / No Lung Opacity・Not Normal / Normal） | modelA：ResNet-101（ImageNet の IMAGENET1K_V2）、全層を学習、512×512、交差エントロピー、SGD | 検証用データのマクロ平均 ROC-AUC |
| ② | Lung Opacity の BBox 検出 | modelB：Faster R-CNN + ResNet-101-FPN、conv1 と layer1 は固定、512×512、SGD | 検証用データの mAP（IoU 0.5） |
| ③ | テストデータで Grad-CAM を出し、医師の BBox と整合するかを調べる。整合しない根拠は、ほかの画像と比べて確からしいかを調べる | ①②のモデル | R-33 の指標 |

### パラメータ数の検算

torchvision と同じ構造で、層ごとの式から数えた（この作業環境には PyTorch を入れられなかったため）。

| 項目 | 構成の値（修正前） | 検算の値 | 判定 |
|---|---|---|---|
| ResNet-101（fc を除く） | 4250160 | 42,500,160 | 誤記（0 が1つ抜けていた）→ 修正済み |
| 新しい fc（2048→3） | 6147 | 6,147 | 一致 |
| modelA の合計 | — | 42,506,307 | — |
| modelB（クラス数 2：背景＋Lung Opacity） | 60239065 | 60,239,065 | 一致 |
| modelB のうち学習する部分（conv1・layer1 を固定） | — | 60,016,665 | — |

- modelB の値は、torchvision の既定どおり BN を固定（`FrozenBatchNorm2d`。BN の重みをパラメータに数えない）にしたときの値である。BN を学習可能にすると 60,344,409、元の COCO 用 91 クラスのままなら 60,695,190 になる。
- 内訳：FPN 3,344,384、RPN 593,935、全結合層（TwoMLPHead）13,895,680、予測層 10,250。

### 指摘事項一覧

| 番号 | 区分 | 指摘 | 優先度 | 状態 |
|---|---|---|---|---|
| R-28 | 記述 | 新しい modelA/modelB と、graduationResearch の旧設計の Model A/B/C の名前が重なる | 中 | **対象外**（独立したリポジトリになり、旧設計の名前と混ざらないため） |
| R-29 | 記述 | 構成表の誤記（パラメータ数、予測層、全結合層、RoI など） | 低 | **対応済**（下記） |
| R-30 | 実装 | Faster R-CNN は内部で画像を 800 px に拡大し、正規化もする。BBox の座標の変換と陰性画像の扱いも決める | 高 | **保留**（modelB のプログラムを作るときに説明する。ユーザーの指示） |
| R-31 | 評価 | ⓪・modelA・modelB を比べる共通の軸（Lung Opacity か否かの ROC-AUC）を置く。modelB の閾値は val で決める | 中 | 未決定 |
| R-32 | 評価 | 目標値を決める。再学習は val だけで判断し、テストは最後に1回だけ使う | 高 | **採用・決定**（下記） |
| R-33 | 評価 | Grad-CAM と医師の BBox の比べ方を決める | 高 | **採用・決定**（下記） |
| R-34 | 評価 | 「医師と異なる根拠」は、ショートカットと付け忘れを先に疑って除いてから判断する | 高 | **採用**（最終レポート草案の 4.9 節に追記した） |
| R-35 | 実装 | データ拡張の記載がない。使う場合は BBox も同じ変換をし、左右反転は避ける | 低 | 未決定 |

### 指摘事項の詳細

#### R-29 構成表の誤記（対応済）

原本（docx）と Markdown 版の両方を直した。直した箇所は [`docs/design/2026-11-18_research_structure.md`](design/2026-11-18_research_structure.md) の「修正の記録」にある。主なものは次のとおりである。

- パラメータ数：4250160 → 42,500,160
- 予測層：「1024->2から2024->8」→「分類用は 1024->91 から 1024->2 に、BOX 回帰用は 1024->364 から 1024->8 に」
- 全結合層：12,544->1024->->1024->1024 → 12,544->1024->1024
- 用語：RolHead → RoI Heads、RolAlign → RoIAlign、画像検証 → 画像検出、交差円トロぴー → 交差エントロピー、制度 → 精度、継続学習 → 追加学習、「使用する機械学習モデル」→「使用する機械学習モデルと手法」
- 事前学習の重み（modelB）：「FPNとRPNは新規学習」→「FPN・RPN・RoI Headsは新規学習」。RoI Heads（全結合層と予測層）も ImageNet の重みを持たないためである。
- 「継続学習」は、保存した重みから学習を続ける意味と解釈して「追加学習」とした。意味が違う場合は戻す。

#### R-30 Faster R-CNN の実装上の注意（保留）

modelB のプログラムを作るときに、次の点を説明する（2026-11-18 の整理の要点）。

1. 入力の大きさ（内部で短辺 800 に拡大される。`min_size=512, max_size=512` を指定する）
2. 正規化（内部で行うので、データセット側ではしない）
3. BBox の座標（1024 px の (x, y, w, h) を 1/2 にして (x1, y1, x2, y2) に変える。Lung Opacity = 1）
4. 陰性画像（空の BBox として学習と評価に入れる）
5. バックボーンの作り方（キーワード引数、`trainable_layers=3`、BN は固定）
6. 学習率（画像1枚あたり 0.001 → バッチ 4 で 0.004、8 で 0.008）

#### R-32 目標値（決定）

ユーザーの指示により、「参考にした論文 → 一般的な値」の順に根拠を探して決めた。

**1. 参考にした論文**：構成の参考文献（He et al. 2016、Ren et al. 2015、Lin et al. 2017）と、データセット・Grad-CAM の原論文（Shih et al. 2019、Selvaraju et al. 2017）を確認した。He・Ren・Lin の性能は ImageNet・PASCAL VOC・COCO での値で、胸部X線とは課題が違う。Shih et al. (2019) はデータセットの論文で、モデルの性能を報告していない。Selvaraju et al. (2017) は説明手法の論文である。したがって、**参考にした論文からは目標値を決められない。**

**2. 一般的な値**：

| モデル | 根拠 | 決定した目標値 |
|---|---|---|
| modelA | AUC の評価の目安（Hosmer, Lemeshow & Sturdivant, *Applied Logistic Regression*）：0.7〜0.8 は acceptable、0.8〜0.9 は excellent、0.9 以上は outstanding。RSNA の3クラス分類のマクロ平均 AUC を報告した論文は、検索では見つからなかった | **検証用データのマクロ平均 ROC-AUC 0.80 以上**（excellent の下限） |
| modelB | RSNA での検出の報告値：改良した Faster R-CNN で mAP 39.23%（Yao et al. 2021）。FPAENet の論文の比較表では RetinaNet（ResNet-101）46.93%、EfficientDet（ResNet-50）46.38%、FPAENet 45.17〜49.51%。これらは改良した手法の値なので、改良していない Faster R-CNN は下の方の値になると考えた | **検証用データの mAP（IoU 0.5）0.40 以上** |

- 【要確認】modelB の根拠の論文は、この作業環境から本文にアクセスできず、検索結果の抜粋で値を確かめた。IoU の閾値や、陰性画像を評価に含めているかは本文で確認する。陰性画像を含めて評価すると、誤検出が増えて値が下がる。
- **学習のやり直しの規則**：目標値に届かないときは、構成の4章①②どおり、損失関数・最適化手法・学習率などを見直して学習をやり直す。この判断は検証用データ（val）の値だけで行う。テストデータは、モデルと閾値を固定したあとに1回だけ使う。

#### R-33 Grad-CAM と医師の BBox の比べ方（決定）

**1. 参考にした論文（Selvaraju et al. 2017、Grad-CAM の原論文）**から、次の2つを主な指標にする。

| 指標 | 定義 | 原論文での使い方 |
|---|---|---|
| 局在の正解率 | CAM を最大値の 15% で二値化し、最も大きい連結領域を囲む BOX を作る。この BOX と医師の BOX のいずれかの IoU が 0.5 以上なら「正解」 | ImageNet での弱教師あり局在（ILSVRC の局在誤差）の評価 |
| Pointing game の的中率 | CAM の最大値の位置が、医師の BOX のいずれかの中にあれば「的中」 | Grad-CAM で 70.58%（c-MWP は 60.30%） |

- **層**：原論文にならい、最後の畳み込み層（ResNet-101 の `layer4`）を使う。512 px 入力では 16×16 になるので、512 に拡大して比べる。
- **スコア**：原論文にならい、softmax をかける前のスコア（Lung Opacity クラスのロジット）の勾配を使う。

**2. 一般的な指標（Saporta et al. 2022、胸部X線での説明手法の比較）**から、次を補助の指標にする。

- **mIoU**：二値化した CAM と、医師の BOX を塗った領域（複数の BOX は和集合）の IoU を、画像で平均した値。二値化の閾値は、検証用データで mIoU が最大になる値を探して決める（Saporta et al. の方法）。
- Saporta et al. の hit rate は pointing game と同じ定義なので、上の的中率で代える。

**3. 判定と報告の方法**

- **画像ごとの判定**：局在の正解（IoU 0.5 以上）を満たす画像を、「判断根拠が医師のアノテーションと整合する」とみなす。
- **対象の画像**：医師の BOX があるのは Lung Opacity の画像だけなので、テストデータの Lung Opacity の画像で評価する。モデルが正しく判定した画像と、判定しなかった画像を分けて報告する。
- **偶然の水準**：pointing game の偶然の的中率は、BOX が画像に占める面積の割合に等しい。これを併せて報告し、的中率がこれを上回るかを見る。
- **ばらつき**：割合には、患者単位のブートストラップによる 95% 信頼区間を付ける。

#### R-34 「医師と異なる根拠」の検証の順番（採用）

最終レポート草案の 4.9 節に追記した。要点は次のとおりである。

1. 撮影条件（AP/PA）によるショートカットを、AP・PA に分けた評価で確かめる。
2. 写り込み（文字マーカー、チューブ類、電極など）を目視で確かめる。
3. BBox の付け忘れを、3人読影の画像で同じ傾向が出るかで確かめる。

これらで説明できない反応が、多くの画像で同じ解剖学的な位置に繰り返し出るときに、「確からしい根拠」の候補とする。最終的な判断には、指導教員や専門医の意見を聞く。

### 確認事項

| 番号 | 内容 | 状態 |
|---|---|---|
| Q-18 | 旧設計の「BBox を隠す実験」（旧 Model C など）を、新しい構成に置き換えるか | **回答済み（解釈）**：graduationResearch とは独立した研究として進めるため、この研究には旧設計の実験を含めない |
| Q-19 | データの分け方 | **回答済み**：まず1回の分割で行う。患者単位で train 70% / val 10% / test 20% に分ける |
| Q-20 | ⓪ ルールベースの中身：何の規則で分類し、どう BBox を出すか | 未回答 |
| Q-21 | modelB の事前学習の重み「modelAと同じ」は、ImageNet の重み（IMAGENET1K_V2）か、学習済みの modelA の重みか | 未回答 |
| Q-22 | Grad-CAM を modelB にも使うか。使うなら何の値をどの層で可視化するか | **回答済み**：「参考にした論文 → 一般的な値」の順で決める。決定は下記 |
| Q-23 | `docs/` と `COMMANDS.md` を graduationResearch の `archive/` から戻すか | **対象外**：新しいリポジトリで作り直す。`docs/setup.md`、`docs/procedure.md`、`COMMANDS.md` は、最初のプログラムを追加するときに作る |

#### Q-22 modelB の Grad-CAM（決定）

**1. 参考にした論文（Selvaraju et al. 2017）**：Grad-CAM は、構造を変えずにどの CNN にも使える手法で、「説明したい出力のスコア」の、最後の畳み込み層の特徴マップに対する勾配を使う。これを modelB に当てはめ、次のように決めた。

- **対象のスコア**：画像の中で確信度が最も高い検出 BOX について、その BOX の Lung Opacity の softmax 前のスコア（RoI Heads の分類の出力）。確信度の閾値（R-31）によらず、最も高い BOX を使う。
- **層**：バックボーンの ResNet-101 の `layer4`（modelA と同じ層）。modelA と同じ 16×16 の解像度で比べられる。FPN を通して、どの大きさの BOX からも `layer4` まで勾配が届く。
- **評価**：R-33 と同じ指標で、modelA と並べて報告する。

**2. 一般的な方法（pytorch-grad-cam。Gildenblat ほか）**：検出モデル向けの例では、検出 BOX と IoU で対応づけた出力のスコアを対象にし（`FasterRCNNBoxScoreTarget`）、勾配を使わない EigenCAM・AblationCAM を勧めている。

- 【案】Grad-CAM の結果が崩れる場合（画像全体がほぼ一様になるなど）に、比較として EigenCAM を使う。

### 現時点で未回答・保留の項目

| 番号 | 内容 | 状態 |
|---|---|---|
| R-30 | Faster R-CNN の実装上の注意 | 保留（modelB のプログラムを作るときに説明する） |
| R-31 | 共通の比較軸と modelB の閾値 | 未決定 |
| R-35 | データ拡張 | 未決定 |
| Q-20 | ⓪ ルールベースの中身 | 未回答 |
| Q-21 | modelB の事前学習の重み | 未回答 |

### 参照した資料

この作業環境からは論文の本文（arXiv、PubMed Central など）にアクセスできなかったため、検索結果の抜粋で値を確かめた。最終レポートに載せる前に原典で確認する。

- Selvaraju RR, et al. "Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization." ICCV 2017.（arXiv:1610.02391）
- Saporta A, et al. "Benchmarking saliency methods for chest X-ray interpretation." *Nature Machine Intelligence* 4, 867–878 (2022).
- Hosmer DW, Lemeshow S, Sturdivant RX. *Applied Logistic Regression*, 3rd ed. Wiley, 2013.
- Yao S, et al. "Pneumonia Detection Using an Improved Algorithm Based on Faster R-CNN." 2021.（PMC8081632）【要確認：著者・掲載誌】
- "FPAENet: Pneumonia Detection Network Based on Feature Pyramid Attention Enhancement." arXiv:2011.08706, 2020.【要確認：著者・掲載先】
- Shih G, et al. "Augmenting the National Institutes of Health Chest Radiograph Dataset with Expert Annotations of Possible Pneumonia." *Radiology: Artificial Intelligence* 1(1), e180041 (2019).
- Gildenblat J, et al. pytorch-grad-cam（GitHub）、検出モデル向けの例（Faster R-CNN）。

---

## 2026-11-19 教授の指摘への回答と、未解決の確認事項（Q-24〜Q-34）

### 教授の指摘（原文）とユーザーの回答

| 番号 | 教授の指摘（原文） | ユーザーの回答 |
|---|---|---|
| 1 | I am not a big fan of xAI (in my opinion there is lots of bad science being done under that label), but I can see that you are interested in it, go for it.. | 十分な研究がされていないからこそ魅力があり興味があるので、続けたいと思っている |
| 2 | I am not sure what a rules-based system means in the context of your application. If you mean some sort of classical computer vision algorithm, it will likely take lots of effort and yield little results, please explain with more detail.. | これから画像の特徴を分析し、アルゴリズムを設計し分類に使用する。（例えば、白いピクセルが多い画像は肺炎の画像にみられる特徴である、や、白いピクセルの密度が関係しているなど、基本的には、いくつかの特徴を組み合わせて簡易的なルールベースモデルを作成する） |
| 3 | Resnet 101 is a decent model but I would start with resenet50 which is faster and often gets similar results. I would evaluate the training based on accuracy first and then use the confusion matrix (more than precision and recall) to get a more detailed idea of where the model makes the mistakes. Here I am not sure what you mean by "retraining and continued training". You should train for a fixed number of epochs with preset patience, be careful of data leaks and properly define training/validataion/testing sets. For this type of problem probably 10 epochs are enough but we can try up to 50 initially (I would set patience as 5 and 10). We can have a look at possible failed training settings but in general I would not waste too much time on this, decide on a standard set and try a couple of alternative settings to make sure. I would only change the loss function if we want to bias the training towards better results for one particular class.. | 要検討 |
| 4 | Similar comments for the object detection part. Here I would start YOLO (easy to implement) or MaskRCNN (you already have code). Again, I am not sure ROC is going to help much. | ResNet と同じ構造で評価しやすい Faster R-CNN を使用する予定。ただし要検討 |
| 5 | Grad CAM may be interesting and is always good to learn but I think it is mostly indicated for the classification task, object detectors already output the boxes that tell you at what parts they are looking. Actually as most object detector networks start with a classifier, I am not sure if we will get anything new. I would drop initially drop grad cam as we are already getting the information of where the networks are looking with the bounding boxes. | （回答なし） |

### 解決した事項

- **XAI を続けるか（指摘1）**：続ける（ユーザーの回答）。教授の「XAI には質の低い研究が多い」という懸念には、評価の方法を結果を見る前に決めておくこと（R-33）、偶然の水準と比べること（R-33）、ショートカットを先に疑うこと（R-34）で応える。健全性チェックを加えるかは Q-34。
- **データのリークと分割（指摘3）**：Q-19 で、患者単位で train 70% / val 10% / test 20% に分けると決めている。⓪・modelA・modelB で同じ分割を使い、テストデータは最後に1回だけ使う（R-32）。
- **Q-20（⓪ の中身）**：一部回答済み。「白いピクセルの量や密度などの画像の特徴をいくつか組み合わせ、分類に使う簡易的なルールベースモデル」とする。残る点は Q-25〜Q-27。

### 指摘で状態が変わる既存の項目

| 番号 | 内容 | 状態 |
|---|---|---|
| Q-20 | ⓪ の中身 | 一部回答済み → 残りは Q-25〜Q-27 |
| Q-21 | modelB の事前学習の重み | 未回答（Q-28・Q-32 の回答とあわせて決める） |
| Q-22 | modelB の Grad-CAM | **再検討**（2026-11-19 の決定は、Q-24 の回答で取り消す可能性がある） |
| R-31 | 共通の比較軸（ROC-AUC） | **再検討**（指摘4で ROC の有用性に疑問。Q-33 で決める） |
| R-32 | 目標値と学習のやり直しの規則 | **再検討**（指摘3で「再学習・追加学習」の考え方を変える可能性がある。Q-29・Q-30 で決める） |
| R-35 | データ拡張 | 未決定のまま（modelA のプログラムを作るときに決める） |

### 確認事項（追加）

★は、最初のプログラム（データの分割と modelA）を書く前に決めたいもの。

| 番号 | 関係する指摘 | 内容 | 選択肢 | 推奨 |
|---|---|---|---|---|
| Q-24 ★ | 5 | Grad-CAM をどのモデルに使うか | (a) modelA だけに使う。modelB は、検出した BOX を「見ている場所」として医師の BOX と比べる／(b) 当面はどちらにも使わず、モデルができてから考える／(c) 両方に使う（2026-11-19 の Q-22 の決定のまま） | (a) |
| Q-25 | 2 | ⓪ で行う範囲 | (a) 2値分類（Lung Opacity か否か）だけ／(b) 3クラス分類／(c) 分類と BBox の検出 | (a) |
| Q-26 | 2 | ⓪ で特徴を計算する範囲 | (a) 画像全体（明るさを画像ごとにそろえてから）／(b) 画像の中央など、あらかじめ決めた範囲／(c) 肺野（肺野を切り出す処理が別に必要） | (a) から始める |
| Q-27 | 2 | ⓪ のルール（閾値と組み合わせ）の決め方と、かける期間 | (a) train の特徴の分布を見て、閾値を手で決める／(b) train から浅い決定木などで自動で決める。期間の上限も決める | (a)、上限 1 週間 |
| Q-28 ★ | 3 | バックボーンを ResNet-50 にするか | (a) modelA・modelB とも ResNet-50 にする／(b) ResNet-101 のまま／(c) modelA だけ ResNet-50 | (a) |
| Q-29 ★ | 3 | 学習の進め方を教授の方法にするか | (a) 教授の方法にする：最大 50 epoch、patience 5 と 10、「標準の設定」と「別の設定 2〜3 個」を学習して val で選ぶ。構成の「精度が担保されるまで再学習・追加学習」は削除する／(b) 今の構成のまま | (a) |
| Q-30 ★ | 3 | 学習の評価（epoch の打ち切りとモデルの選択）に使う指標と、目標値の扱い | (a) val の正解率で判断し、誤りの分析は混同行列で行う。マクロ平均 ROC-AUC は補助にする。目標値は「届くまで学習をやり直す基準」ではなく「結果を見る参考値」にする／(b) 今のまま（val のマクロ平均 ROC-AUC、目標値 0.80） | (a) |
| Q-31 | 3 | 損失関数 | (a) 標準の交差エントロピーのまま／(b) Lung Opacity を重視するよう重みを付ける | (a) |
| Q-32 ★ | 4 | 検出モデル | (a) 手元の Mask R-CNN のコードから、マスクを予測する部分を外して Faster R-CNN として使う／(b) Faster R-CNN を新しく書く／(c) YOLO | (a)（既存のコードの中身を見てから確定） |
| Q-33 | 4 | modelB の評価から ROC を外すか | (a) 外す。BOX 単位は適合率・再現率・F値・mAP（IoU 0.5）、画像単位は正解率と混同行列（陽性・陰性）にする。⓪・modelA・modelB の比較（R-31）も、画像単位の正解率と混同行列で行う／(b) ROC を残す | (a) |
| Q-34 | 1 | Grad-CAM の健全性チェックを加えるか | (a) 加える：モデルの重みをランダムにしたときに CAM が変わることを確かめる（Adebayo et al. 2018）／(b) 加えない | (a) |

### 確認事項の補足

- **Q-24**：教授の指摘のとおり、検出モデルは BOX そのものが「どこを見て判定したか」を示す。modelB の BOX と医師の BOX の一致は、BOX 単位の評価（IoU、mAP）でそのまま測れる。(a) の場合、modelB については「確信度が高いのに医師の BOX と重ならない検出」を「医師と異なる根拠」の候補とし、R-34 の手順で調べる。研究の主題（判断根拠の可視化）は modelA の Grad-CAM で扱う。
- **Q-25〜Q-27**：教授は「古典的な画像処理は手間のわりに成果が小さい」と指摘している。白いピクセルの量は、陰影だけでなく骨・心臓・チューブ類・文字や、撮影条件（AP/PA）による明るさの違いでも変わる。そのため、範囲を2値分類に絞り、期間の上限を決めて、「深層学習との比較の基準」という役割に限るのがよい。肺野の切り出し（Q-26 の (c)）は、それ自体が大きな作業になる。
- **Q-28**：パラメータ数は、modelA が 42,506,307 → 23,514,179、modelB（BN 固定・2クラス）が 60,239,065 → 41,299,161 になる（torchvision と同じ構造で計算。ResNet-50 の Faster R-CNN を 91 クラスで数えると 41,755,286 で、torchvision の公表値と一致した）。ResNet-50 なら、torchvision に COCO で学習済みの Faster R-CNN の重みがあり、Q-21 の選択肢が増える。
- **Q-29**：(a) の場合、「標準の設定」と「別の設定」の中身は、作業ルールに従い「参考にした論文 → 一般的な値」の順で決めて記録する。教授の方法では「目標に届くまで学習をやり直す」ことをしないので、R-32 の「学習のやり直しの規則」は「標準の設定と別の設定の中から val で選ぶ」に置き換わる。
- **Q-30**：クラスの割合は、Lung Opacity・Not Normal・Normal でおよそ 24%・43%・33% で（graduationResearch での確認。本研究のデータで再確認する）、大きな偏りはないので、正解率で判断しても大きな問題はない。(a) の場合、R-32 で決めた目標値（AUC 0.80、mAP 0.40）は参考値として残す。
- **Q-32**：RSNA には BBox しかなく、マスク（陰影の輪郭）の正解がない。そのため、Mask R-CNN のマスクを予測する部分は学習できない。torchvision の Mask R-CNN は、Faster R-CNN にマスクを予測する部分を加えたものなので、手元のコードからその部分を外せば Faster R-CNN として使える。これで「既存のコードを使う」（教授）と「Faster R-CNN を使う」（ユーザー）の両方を満たせる。確定には、手元のコードを添付してもらう必要がある。
- **Q-21（継続）**：Q-28 と Q-32 の回答のあとに決める。意図がはっきりしない場合は、作業ルールに従い、参考にした論文（Ren et al. 2015、Lin et al. 2017）と同じ ImageNet の重みにする。

### 現時点で未回答・保留の項目

| 番号 | 内容 | 状態 |
|---|---|---|
| Q-21 | modelB の事前学習の重み | 未回答 |
| Q-24〜Q-34 | 上記 | 未回答 |
| R-30 | Faster R-CNN の実装上の注意 | 保留（modelB のプログラムを作るときに説明する） |
| R-35 | データ拡張 | 未決定 |

---

## 2026-11-19 確認事項への回答（Q-24、Q-25、Q-27、Q-33）

### 回答と決定

| 番号 | 内容 | 回答 | 決定したこと |
|---|---|---|---|
| Q-24 | Grad-CAM をどのモデルに使うか | **(a)** | Grad-CAM は modelA だけに使う。modelB は、検出した BOX そのものを「見ている場所」として医師の BOX と比べる。2026-11-19 の Q-22 の決定（modelB の Grad-CAM）は**取り消す** |
| Q-25 | ⓪ で行う範囲 | **(a)**。やってみて可能であれば (b) に拡張する可能性あり | ⓪ はまず2値分類（Lung Opacity か否か）を行う。BBox の検出は行わない。うまくいけば3クラス分類に広げることを検討する |
| Q-27 | ⓪ のルールの決め方 | **(a)** | train の特徴の分布を見て、閾値と組み合わせを手で決める。val で確かめ、test は最後に1回だけ使う |
| Q-33 | modelB の評価から ROC を外すか | **(a)** | modelB の評価から ROC を外す。BOX 単位は適合率・再現率・F値・mAP（IoU 0.5）、画像単位は正解率と混同行列にする。⓪・modelA・modelB の比較（R-31）も、画像単位の正解率と混同行列で行う |

### 決定に伴って変わる項目

| 番号 | 内容 | 状態 |
|---|---|---|
| Q-20 | ⓪ の中身 | **回答済み**（Q-25・Q-27 とあわせて）。特徴を計算する範囲（Q-26）だけが残る |
| Q-22 | modelB の Grad-CAM | **取り消し**（Q-24） |
| R-31 | ⓪・modelA・modelB の共通の比較軸 | **採用・決定**：「Lung Opacity か否か」の画像単位の正解率と混同行列で比べる（Q-33）。ROC-AUC は使わない |

### R-31 の共通の比較のしかた（決定の具体化）

3つの方法を、同じ test の画像で、「Lung Opacity か否か」の2値の判定に直して比べる。

| 方法 | 画像を「陽性（Lung Opacity）」とする条件 |
|---|---|
| ⓪ ルールベース | ルールが陽性と判定した |
| modelA | 3クラスの確率が最も高いクラスが Lung Opacity だった |
| modelB | 確信度が閾値以上の BOX が1つ以上ある。閾値は val で決めて固定する |

比べる値は、正解率と混同行列（真陽性・偽陽性・偽陰性・真陰性）である。

### modelB の「医師と異なる根拠」の候補（Q-24 の (a) による。【案】）

modelB は Grad-CAM を使わないので、検出した BOX を次のように分けて報告する。

| 区分 | 定義 | 扱い |
|---|---|---|
| 一致 | 医師の BOX のいずれかと IoU 0.5 以上 | BOX 単位の評価の正解 |
| 位置のずれ | 医師の BOX と重なるが、IoU が 0.5 未満 | 位置の誤差として数える |
| 医師と異なる根拠の候補 | 確信度が閾値以上で、どの医師の BOX とも重ならない（IoU = 0）。医師の BOX がない陰性画像の検出も含む | R-34 の手順（撮影条件、写り込み、BBox の付け忘れ）で調べる |

- 【案】「重ならない」を IoU = 0 としたのは、少しでも重なる検出は、同じ陰影を指していて位置がずれているだけの可能性が高いためである。

### まだ決まっていない項目

| 番号 | 内容 | 状態 |
|---|---|---|
| Q-21、Q-32 | modelB の事前学習の重み、検出モデル | **保留**：本日（2026-11-19）の教授とのミーティングで相談してから決める |
| Q-28〜Q-31 | modelA のバックボーン、学習の進め方、評価の指標、損失関数 | **保留**：本日の教授とのミーティングで相談してから決める |
| Q-26 | ⓪ で特徴を計算する範囲（画像全体／決まった範囲／肺野） | 未回答 |
| Q-27 の一部 | ⓪ にかける期間の上限 | 未回答 |
| Q-34 | Grad-CAM（modelA）の健全性チェックを加えるか | 未回答 |
| R-30 | Faster R-CNN の実装上の注意 | 保留（modelB のプログラムを作るときに説明する） |
| R-35 | データ拡張 | 未決定 |

### その他

- 研究の構成（`docs/design/2026-11-18_research_structure.{docx,md}`）は、今回の決定（⓪ を2値分類に絞る、modelB の評価から ROC を外す）と、本日のミーティングで決まる modelA・modelB の内容をまとめて直す。直すまでは、このレポートの決定を優先する。

---

## 2026-11-19 modelB の BOX の3区分の採用と、進捗報告書（英語）の作成

### 決定事項

| 内容 | 決定 |
|---|---|
| modelB の検出 BOX の3区分（前のエントリの【案】） | **採用**：「一致」（IoU 0.5 以上）、「位置のずれ」（重なるが IoU 0.5 未満）、「医師と異なる根拠の候補」（どの医師の BOX とも重ならない。IoU = 0。陰性画像の検出も含む）の閾値で進める |
| 決まっていない項目の表記 | 文書では、まだ決まっていない項目を「未定」、指導教員と相談している項目を「協議中」と明記する。日本語の文書では【未定】【協議中】、英語の文書では “TBD” と “Under discussion” とする。作業ルール（`CLAUDE.md`）の表記の一覧を【未実施】【未定】【協議中】【案】【要確認】に改めた（【未確定】は【未定】に置き換えた） |

### 実施したこと

- **進捗報告書（英語）を作成した**：`docs/reports/2026-11-19_Graduation_Research_Progress_Report_RSNA_Pneumonia_EN.docx`（と、pandoc で変換した Markdown 版）。2026-11-05 版の進捗報告書（graduationResearch の `archive/docs/reports/`）に合わせて、次の点をそろえた。
  - 構成：表紙、Document Information、Central research question の囲み、Abstract、Contents、第1〜7章、References、Document Note
  - 書式：A4、余白、フォント（Liberation Sans）、見出しと表の色、表の見出し行と縞模様、囲み枠、ヘッダーとフッター、章ごとの改ページ
  - 文体：英語、慎重な言い方（結果が出るまで仮説を事実として扱わない）
- 進捗報告書で 2026-11-05 版から加えたもの：各項目の状態（Decided / Under discussion / TBD）、2026-11-05 版からの変更点（5.2 節）、指導教員の指摘への回答（5.3 節）、予備的なデータ確認の結果（2.2 節。graduationResearch で得た値で、本研究のデータで再確認すると明記）。
- 進捗報告書では、2026-11-05 版の Model A/B/C と、本研究の Model A（分類）・Model B（検出）が別物であることを明記した（3.2 節）。
- 最終レポートの草案（日本語）を全体として書き直した。進捗報告書と同じ時点の内容にし、modelA・modelB の設定表に状態の列を加え、BOX の3区分を決定として書いた。

### 確認したこと

- 進捗報告書の docx は検証スクリプトをすべて通過した。PDF に変換して全 17 ページを目で確かめ、表の行や囲み枠がページの境目で分かれないことを確認した。

### 現時点で未回答・保留の項目

| 番号 | 内容 | 状態 |
|---|---|---|
| Q-21、Q-28〜Q-32 | modelA・modelB の設定 | 協議中（本日の教授とのミーティングで相談する） |
| Q-26 | ⓪ で特徴を計算する範囲 | 未定 |
| Q-27 の一部 | ⓪ にかける期間の上限 | 未定 |
| Q-34 | Grad-CAM の健全性チェック | 未定 |
| R-30 | Faster R-CNN の実装上の注意 | 保留（modelB のプログラムを作るときに説明する） |
| R-35 | データ拡張 | 未定 |

---

## 2026-12-06 データ取得プログラムの作成（R-36）

ユーザーの依頼で、「研究に必要な情報を取得するだけ」のプログラムを作った。取得したあとの処理（ZIP の扱い、表の作成、分割など）は、あとで相談して決める。

### 作ったもの

| 種類 | ファイル | 内容 |
|---|---|---|
| プログラム | `scripts/download_data.py` | 公式配布ファイル 3 つの取得と照合。展開や表の作成はしない |
| ノートブック | `notebooks/01_download_data.ipynb` | Colab（とローカルの Jupyter）で同じことを行う。以前に Drive に保存したファイルを写して照合する任意のセルつき |
| パッケージ | `src/gradresearch2/paths.py` | データの置き場所（`GR2_DATA_DIR`、Colab では `MyDrive/graduationResearch2/data`、ローカルではリポジトリ内の `data/`） |
| | `src/gradresearch2/data/sources.py` | 取得するファイルの一覧（URL、大きさ、SHA-256、研究での使い道） |
| | `src/gradresearch2/data/download.py` | 再開・再試行・空き容量の確認・照合・記録つきのダウンロード |
| テスト | `tests/`（24 件） | ローカルの HTTP サーバーを相手に、ネットワークなしで数秒で終わる |
| 設定・文書 | `pyproject.toml`、`docs/setup.md`、`docs/procedure.md`、`COMMANDS.md`、`README.md` | CLAUDE.md のルールどおりに作成・更新した |

- パッケージ名は、graduationResearch と同じ環境に入れても衝突しないよう `gradresearch2`、環境変数は `GR2_DATA_DIR` とした。
- 依存ライブラリは `requests` と `tqdm` だけにした（取得だけなので、pandas や pydicom は使わない）。

### 取得するファイル（研究に必要なものだけ）

| キー | ファイル | 大きさ | 研究での使い道 |
|---|---|---|---|
| `annotations` | `pneumonia-challenge-annotations-adjudicated-kaggle_2018.json` | 52,003,071 バイト | 最終ラベル（3クラス）と医師の BBox。読影者ごとの判定（R-33・R-34 の1人読影／3人読影の区別） |
| `mapping` | `pneumonia-challenge-dataset-mappings_2018.json` | 17,587,143 バイト | 各画像の NIH 患者 ID（Q-19 の患者単位の分割） |
| `images` | `pneumonia-challenge-dataset-adjudicated-kaggle_2018.zip` | 3,978,753,654 バイト | 30,000 枚の DICOM 画像。撮影方向（AP/PA）などの DICOM タグ（R-34） |

公式配布ページにある Kaggle stage 1 のファイル（`*-original_2018`。JSON 19.6 MB と画像 ZIP 3.4 GB）は、画像が `images` の一部で、ラベルが2値だけなので取得しない（graduationResearch では Kaggle stage 1 の目印を付けるためだけに使っていた）。

### graduationResearch のプログラムとの関係

2026-11-19 の進捗報告書で「再利用するかは未定」としていた。今回、graduationResearch のダウンロード処理（2026-11-12 に実データで確認済み）をもとに、次のように作り直した。graduationResearch のコードを import するのではなく、このリポジトリに写して独立させた。

| 変更点 | 理由 |
|---|---|
| 取得するファイルを3つに絞った | 研究に必要な情報だけを取得するため |
| HTTP 429 と 5xx（サーバーの一時的なエラー）も再試行する | 以前は接続の切断と時間切れだけを再試行していた |
| 404 などの再試行しても直らないエラーは、分かりやすいメッセージで止め、ほかのファイルの取得は続ける | 以前は Python のエラー表示（traceback）で止まっていた |
| ダウンロードの前に空き容量を確かめる（`--no-space-check` で省ける） | Colab の Drive（15 GB）などで、途中で容量が尽きるのを防ぐ |
| 既にあるファイルを `--verify` で照合したとき、`MANIFEST.json` に記録を残す | 以前に取得したファイルを写して使う場合にも、取得の記録が残るようにする |
| 最後に結果の一覧（`summary`）を表示する | 成功したかを一目で確かめられるようにする |

### 確認したこと

- `python -m pytest -q`：**24 件すべて成功**した。
- この作業環境（クラウド）で、実際に公式サーバーから 3 ファイルを取得した。
  - サーバー上の大きさは、2026-11-12 の記録と同じだった。
  - 3 ファイルとも SHA-256 が 2026-11-12 の記録と一致した。
  - 画像 ZIP の全ファイルの CRC 検査に合格した。ZIP の中のファイル数は 30,000、展開後の合計は 3,992,178,864 バイトだった。
  - 所要時間は、ダウンロードが 3 分 52 秒（毎秒 16〜17 MB 程度）、照合と ZIP の検査を含む全体で 4 分 14 秒だった。既にあるファイルの照合（`--verify`）は 4.5 秒、ZIP の検査だけなら 12 秒だった。
- 取得を途中で強制的に止めてから同じコマンドを実行し、続きから再開することを、実際のサーバーで確かめた（画像 ZIP を 5 秒で止めると 117 MB、再実行して 5 秒で止めると 226 MB になり、その中身はサーバー上の同じ範囲と一致した）。
- 取得した画像などのデータは、このリポジトリにはコミットしていない（作業環境の一時的な場所に保存した）。

### 指摘事項（追加）

| 番号 | 区分 | 指摘 | 優先度 | 状態 |
|---|---|---|---|---|
| R-36 | 実装 | 研究に必要な公式配布ファイル 3 つだけを取得し、照合と記録を行うプログラムを作る | 高 | **対応済** |

### 次に相談すること（取得したあとの処理）

ユーザーの希望により、取得したあとの処理は、あとで相談して決める。相談のときに決める必要があるのは、次のような点である。

- 画像 ZIP を展開するか、ZIP のまま読むか。
- アノテーション（JSON）から、どの情報を表にするか（最終ラベル、BBox、読影者ごとの判定など）。
- 患者単位の分割（Q-19）の作り方（クラスの比率をそろえるか、など）。
- 1024 px の画像を 512 px に縮小した画像を、前もって作って保存するか。

### 現時点で未回答・保留の項目

前のエントリ（2026-11-19）から変わらない。

| 番号 | 内容 | 状態 |
|---|---|---|
| Q-21、Q-28〜Q-32 | modelA・modelB の設定 | 協議中 |
| Q-26 | ⓪ で特徴を計算する範囲 | 未定 |
| Q-27 の一部 | ⓪ にかける期間の上限 | 未定 |
| Q-34 | Grad-CAM の健全性チェック | 未定 |
| R-30 | Faster R-CNN の実装上の注意 | 保留（modelB のプログラムを作るときに説明する） |
| R-35 | データ拡張 | 未定 |

---

## 2026-12-07 データセットを作るプログラムの方針（Q-35〜Q-37）

ダウンロードが終わったので、データセットを作るプログラムに進む。

| 番号 | 内容 | 回答 |
|---|---|---|
| Q-35 | 何を作るか | **512×512 に縮小した PNG と表を作る**。ZIP の DICOM は一度だけ読み、学習では PNG と表を使う |
| Q-36 | 患者単位の 70% / 10% / 20% の分割で、比率をそろえるか | **最終ラベル（3クラス）と撮影方向（AP/PA）の両方でそろえる**。同じ患者の画像は同じ分割に入れる。3.3 節の【未定】（層化するか）はこれで決まった |
| Q-37 | プログラムを誰が書くか | **ユーザーが設計して書き、このチャットで手直しする**。先に、必要なライブラリと使い方を説明した |

### 実データで確かめた構造（説明の根拠）

- アノテーション（JSON）：`labelGroups` にラベルの定義、`datasets[0]["annotations"]` に 83,809 件の注釈がある。最終ラベルは `Calculated` グループで、29,684 画像・33,968 件（Lung Opacity 11,390 件は BBox。1 画像に複数ある）。BBox は `data` に `x, y, width, height`（1024 px 基準、小数）。
- 対応表（JSON）：30,000 件のリスト。`img_id`（NIH のファイル名。先頭 8 桁が患者 ID）と `StudyInstanceUID` などを持つ。
- 画像 ZIP：`.../<StudyInstanceUID>/<SeriesInstanceUID>/<SOPInstanceUID>.dcm`。DICOM は JPEG Baseline 圧縮（読み込みに Pillow が必要）、1024×1024、8 ビット、MONOCHROME2。`ViewPosition`、`PatientSex`、`PatientAge`、`PixelSpacing` のタグがある。

---

## 2026-12-08 annotations.py の手直し（R-37〜R-41）

ユーザーが書いた `src/gradresearch2/data/annotations.py` を手直しした。手直しの前の版は、そのままの形で先にコミットした（`git log` で差分を見られる）。

### 実データでの確認（手直しの前の版）

最終ラベル・BBox の取り出しは正しく動いた。画像 29,684 枚（Lung Opacity 7,106、No Lung Opacity / Not Normal 12,788、Normal 9,790）、BBox 11,390 個、1 枚あたりの BBox の数（0 個 22,578、1 個 3,030、2 個 3,892、3 個 160、4 個 24）は、事前に確かめた値と一致した。

### 指摘事項と対応

| 番号 | 区分 | 指摘 | 対応 |
|---|---|---|---|
| R-37 | バグ | `creage_table` は列名を `study_id` と書いており（正しくは `study_uid`）、呼ぶと KeyError で止まる。中身も `final_labels` と重複している | **対応済**：関数を削除した |
| R-38 | 記述 | 型ヒントが戻り値と合っていない（`load_project` は `tuple[dict,dict]` だが dict を返す、`final_labels` は `dict` だが DataFrame 2 つを返す）。docstring の return が空 | **対応済**：型ヒントと docstring（列名と単位）を直した |
| R-39 | 整理 | 使っていない変数（`label_names` の `annotations`、`final_labels` の `info_image`）と、import の前の不要なコメントがある | **対応済**：削除した |
| R-40 | 堅牢性 | 1 枚の画像に 2 種類の最終ラベルがあっても気づけない。最終ラベルが 0 件だと列のない表になり、後の処理で止まる | **対応済**：複数の最終ラベルがあれば ValueError で止める（実データでは 0 件）。0 件でも列名のある空の表を返す |
| R-41 | 機能 | 1 人読影か複数人読影かを区別する情報（R-33、R-34 の層別に必要）を取り出す関数がない | **対応済**：`reader_counts` を加えた（Team 1 / 2 / 2a の注釈を付けた人の数） |

そのほかの変更：

- 定数（`FINAL_GROUP = "Calculated"` など）を先頭にまとめた。
- `if __name__ == "__main__":` を、件数を表示する確認用にした（`python -m gradresearch2.data.annotations`）。
- テスト `tests/test_annotations.py`（6 件）を加えた。実データと同じ形の作り物の JSON（4 画像）を使う。
- `pyproject.toml` の依存ライブラリに `pandas` を加えた。`COMMANDS.md` と `docs/procedure.md` に確認用のコマンドと期待される値を加えた。

### 確認したこと

- `python -m pytest -q`：**30 件すべて成功**した。
- 実データでの確認用の出力：注釈 83,809 件、画像 29,684 枚、BBox 11,390 個（手直しの前と同じ）。読影者の人数は 1 人 24,401 枚、2 人 667 枚、3 人 4,602 枚、4 人 14 枚だった。

### 確認事項（追加）

| 番号 | 内容 | 状態 |
|---|---|---|
| Q-38 | 「3 人読影」をどう定義するか。読影者が 3 人以上の画像は 4,616 枚で、公式の説明の「4,527 例」と少し違う（2 人の画像も 667 枚ある）。tables.py で、読影者の人数をそのまま列にするか、「複数人読影（2 人以上）」とまとめるかを決める | 未定（tables.py を作るときに決める） |

---

## 2026-12-12 読影者の人数の扱い（Q-38 の回答）

| 番号 | 内容 | 回答 |
|---|---|---|
| Q-38 | 「3 人読影」をどう定義するか | **回答済み**：tables.py では、読影者の人数（`n_readers`）をそのまま列にする。モデルの出力との差をなるべく小さくするため、人数をまとめる（例：1 人／複数人）のは、テンソルに変換する前の段階で行う |

- 人数をそのまま残すので、評価の層の定義をあとで変えても、表を作り直す必要はない。
- 人数をまとめる基準（2 人以上か 3 人以上か）は、テンソルに変換する段階を作るときに決める。

---

## 2026-12-23 tables.py の手直し（R-42〜R-46、Q-39）

ユーザーが別のチャット（「卒業研究コード質問」）で書いた `src/gradresearch2/data/tables.py` を手直しした。手直しの前の版は、そのままの形で先にコミットした。

### 指摘事項と対応

| 番号 | 区分 | 指摘 | 対応 |
|---|---|---|---|
| R-42 | バグ | `merge_and_mark_table` の中で、BBox の表を画像の表（座標の列がない）から作ろうとしており、実行すると KeyError `'x'` で必ず止まる。BBox の表（annotations.final_labels の 2 つ目）を受け取る引数がなく、作った BBox の表も返していない | **対応済**：`merge_and_mark_table` は画像の表だけを作るようにした。`make_boxes_table` は BBox の表を受け取るようにした。両方を作って突き合わせる `build_tables` を加えた |
| R-43 | 確認 | `check_boxes` が処理の中で呼ばれていない。確認に `assert` を使っており、`python -O` で実行すると確認が消える | **対応済**：`build_tables` で必ず呼ぶ。`assert` を、理由を書いた ValueError に変えた。画像ごとの BBox の数の一致も確かめるようにした |
| R-44 | 整理 | 中身のない `process_exception`、使っていない `paths` の import、コメントアウトした行が残っている。保存先の `paths.processed_dir()` がない | **対応済**：削除した。`paths.py` に `processed_dir()`（`<データフォルダ>/processed`）を加えた |
| R-45 | テスト | `__main__` の確認は、2 つ目の呼び出しで止まるため、3 つ目が実行されない | **対応済**：3 つの確認をテスト（`tests/test_tables.py`）に移し、それぞれ確かめるようにした |
| R-46 | データ | 年齢に外れ値がある（100 歳を超える画像が 6 枚、最大 412）。今は数値に直すだけで、そのまま残っている | **未決定**（Q-39） |

関数の分け方と名前（`merge_and_mark_table`、`organization_table`、`mark_table`、`sort_table`、`rescale_boxes`、`make_boxes_table`、`check_rows_n`、`check_boxes`、`save_as_csv`）は、ユーザーの設計のまま残した。

### 入力の表の約束（mapping.py と images.py を作るときに守ること）

| 入力 | 必要な列 |
|---|---|
| mapping.py の出力 | `study_uid`、`patient_id`（NIH のファイル名 `img_id` の先頭 8 桁）。30,000 行で、`study_uid` が重複しない |
| images.py の出力（DICOM タグ） | `study_uid`、`view`（`ViewPosition`）、`sex`（`PatientSex`）、`age`（`PatientAge`。文字列のままでよい）。`study_uid` が重複しない |

### 確認したこと

- `python -m pytest -q`：**39 件すべて成功**した（tables.py のテストは 9 件）。
- 実データで最後まで通した（mapping.py と images.py はまだないので、確認用のスクリプトで最小限の代わりを用意した。DICOM のヘッダ 30,000 枚の読み取りは 30 秒）。

| 項目 | 結果 |
|---|---|
| images.csv | 30,000 行（`has_final_label` が True 29,684、False 316） |
| boxes.csv | 11,390 行（`n_boxes` の合計と一致。512 px の座標は 1.15〜512.0） |
| 患者の数 | 12,274 |
| 列の型 | `n_boxes`・`n_readers`・`age` は整数、`target` は空を許す整数（`Int64`）、`has_final_label` は真偽値 |
| 撮影方向 × 最終ラベル | AP：Lung Opacity 5,492、Not Normal 6,268、Normal 1,795、ラベルなし 197／PA：1,614、6,520、7,995、119 |
| 年齢 | 1〜412 歳。100 歳を超える画像が 6 枚。数値にできない値はない |

### 確認事項（追加）

| 番号 | 内容 | 状態 |
|---|---|---|
| Q-39 | 年齢の外れ値（100 歳を超える 6 枚、最大 412）をどうするか。(a) 120 歳を超える値を空（NaN）にする、(b) そのまま残し、年齢を使う段階で決める | 未回答。年齢は分割の層化にもモデルの入力にも使わないので、急ぎではない |

---

## 2026-12-23 年齢の外れ値の扱い（Q-39 の回答、R-46 の対応）

| 番号 | 内容 | 回答・対応 |
|---|---|---|
| Q-39 | 年齢の外れ値をどうするか | **回答済み：(a)**。120 歳を超える年齢は誤りとみなして空（`<NA>`）にする |
| R-46 | 年齢の外れ値が残っている | **対応済**：`tables.py` に `MAX_AGE = 120` と `clean_age` を加え、`organization_table` から呼ぶようにした。年齢の列は空を許す整数（`Int64`）になる |

- 実データでは、100 歳を超える年齢は 148、150、151、153、155、412 歳の 6 件で、すべて 120 歳を超えていた。それ以外の最高齢は 92 歳だった。したがって、空になるのはこの 6 件だけである（実データで確認した）。
- テストを 1 件加えた（120 歳は残す、121 歳・412 歳・数値にできない値は空）。`python -m pytest -q` は **40 件すべて成功**した。

---

## 2026-12-23 手元で書き直した tables.py の確認（R-47）

ユーザーが手元の tables.py に、前回の手直し（R-42〜R-46）を手で書き写した版を確認した。テスト（`tests/test_tables.py`）に通すと 10 件中 8 件が失敗した。原因は次の 6 か所の書き写しの誤りで、これらを直すと 40 件すべて成功した。リポジトリの tables.py は正しいので変更していない。

| 番号 | 行 | 誤り | 正しくは | 起きること |
|---|---|---|---|---|
| R-47 | 64 | `table_in_func.clumns` | `.columns` | AttributeError（表を作ると必ず止まる） |
| | 71 | `errors = "cerce"` | `"coerce"` | ValueError |
| | 72 | `age . MAX_AGE` | `age > MAX_AGE` | 比較になっていない |
| | 6〜9 | `MAX_AGE` の定義がない | `MAX_AGE = 120` を加える | NameError |
| | 84 | `table[Key]` | `table[KEY]` | NameError |
| | 101 | `tabel = merge_and_mark_table(...)` | `table = ...` | `build_tables` で `table` が定義されず止まる |

- 101 行目は、静的検査（pyflakes）では「未定義」と出なかった。ファイルの最後の `__main__` の中で `table` という変数を作っているためである。`python tables.py` として実行したときは、その `table` が使われ、誤りに気づけない。
- 前回削除した部分（中身のない `process_exception`、使っていない `paths` の import、2 つ目で止まる `__main__` の確認、重複した `return`）が残っている。動作には影響しない。
- 状態：**対応不要**（リポジトリの版は正しい。手元の版は `git pull` で最新にする）。

---

## 2026-12-23 手元の tables.py の再確認（R-47 の対応）

ユーザーが R-47 の 6 か所を手で直した版を確認した。

- `python -m pytest -q`：**40 件すべて成功**した。
- 実データでの結果は、リポジトリの版と同じだった（images 30,000 行、最終ラベルあり 29,684、BBox 11,390、患者 12,274、空の年齢 6 件、最高齢 92 歳）。
- 動作に影響しない残り：使っていない `paths` の import、中身のない `process_exception`、重複した `return`、`__main__` の確認、コメントアウトした行。
- 状態：**対応済**。リポジトリの tables.py は、動作が同じで不要な部分を除いた版のままにする。

次は mapping.py を作る（方針は下のエントリ）。

---

## 2026-12-23 mapping.py の作成方針

| 項目 | 方針 |
|---|---|
| 役割 | 対応表の JSON（`pneumonia-challenge-dataset-mappings_2018.json`）から、画像ごとの NIH 患者 ID を取り出す |
| 出力 | 1 行 1 画像の DataFrame。列は `study_uid`、`patient_id`（`img_id` の先頭 8 桁）、`nih_img_id`（`img_id` そのもの） |
| 使うライブラリ | `json`、`pathlib`、`pandas`（`re` は任意） |
| 確かめること | 30,000 行、`study_uid` の重複なし、`img_id` が `8 桁の数字_3 桁の数字.png` の形、患者 12,274 人 |
| 使わない情報 | `subset_img_id`、`subset_group`、`subset_init_label`、`orig_labels`（NIH のラベル）、`SeriesInstanceUID` など。本研究の分割と評価には使わない |

---

## 2026-12-24 mapping.py の確認と手直し（R-48〜R-50）

ユーザーが書いた `src/gradresearch2/data/mapping.py` を確認した。手直しの前の版は、そのままの形で先にコミットした。ユーザーは「卒業研究コード質問」のチャットで、実データの結果（30,000 行、患者 12,274 人、1 人の最大 75 枚）と、`check_mapping` が止まる 3 つの場合を確認済みだった。

### 指摘事項と対応

| 番号 | 区分 | 指摘 | 対応 |
|---|---|---|---|
| R-48 | 互換性 | 添付された版の `__main__` の f-string（50〜51 行目）は、`{}` の中で `"` を使っている（`f"患者の数:{df["patient_id"].nunique()}"`）。Python 3.12 より前では、ファイル全体が SyntaxError で読み込めず、`import` するだけで止まる（Python 3.10・3.11 で確認した）。ユーザーは `'` に直したとのことだったが、添付の版は直す前のものだった | **対応済**：`{}` の中を `'` にした。全 15 ファイルが Python 3.10 で読み込めることを確かめた |
| R-49 | 確認 | `check_mapping` の 3 つ目のメッセージが、`{}` のない f-string になっている。また、`img_id` が空（None）だと判定が NA になり、`.all()` が NA を飛ばすため、崩れていても通ってしまう | **対応済**：崩れた件数と例をメッセージに入れた。空の `img_id` も崩れているものとして数える |
| R-50 | 記述 | docstring と型ヒント（`list` → `list[dict]`）がない。ループの中に空行が多い | **対応済**：annotations.py と同じ形の docstring を加えた |

関数の分け方と名前（`load_mapping`、`create_dataframe`、`check_mapping`）、エラーメッセージの文言は、ユーザーの設計のまま残した。

### 加えたもの

- テスト `tests/test_mapping.py`（10 件）：読み込み、リスト以外の拒否、患者 ID が文字列のまま（先頭の 0 が残る）、空のリスト、止まる 3 つの場合、空の `img_id`、tables.py に渡せること。
- `COMMANDS.md` と `docs/procedure.md` に、確認用のコマンド（`python -m gradresearch2.data.mapping`）と期待される値を加えた。

### 確認したこと

- `python -m pytest -q`：**50 件すべて成功**した。
- 実データ：行数 30,000、患者 12,274 人、1 人の最大 75 枚、画像が 2 枚以上ある患者 4,810 人。`patient_id` は文字列のまま。

### 次の作業

images.py（ZIP の DICOM から、512 px の PNG と DICOM タグの表を作る）。

---

## 2026-12-24 images.py の作成方針

| 項目 | 方針 |
|---|---|
| 役割 | 画像 ZIP の DICOM を 1 枚ずつ読み、(1) 512×512 の PNG を保存し、(2) DICOM タグの表（tables.py の `tags_df`）を作る |
| 出力 | PNG：`processed/images_512/<study_uid>.png`（8 ビットのグレースケール）。表：1 行 1 画像。列は `study_uid`、`view`（ViewPosition）、`sex`（PatientSex）、`age`（PatientAge。文字列のまま） |
| 対象 | 30,000 枚すべて（最終ラベルのない 316 枚も作る。除くのは tables.py の `has_final_label` で行う） |
| 使うライブラリ | `zipfile`、`io`、`pathlib`（標準）、`pydicom`、`Pillow`、`numpy`、`pandas`、`tqdm` |
| 縮小の方法 | Pillow の `Image.resize((512, 512), Image.BILINEAR)` |

### 縮小の方法を決めた根拠（参考にした論文 → 一般的な値の順）

- 参考にした論文（He et al. 2016、Ren et al. 2015、Lin et al. 2017）は、縮小の補間方法を指定していない。
- 一般的な値として、学習で使う torchvision の `transforms.Resize` の既定（双線形補間、縮小時はアンチエイリアスあり）に合わせる。Pillow の `BILINEAR` は、縮小の倍率に合わせてフィルタを広げるので、同じ考え方の処理になる。
- 実データの 1 枚で比べると、補間方法による画素の平均の差は 0.5 未満（NEAREST 131.41、BILINEAR 131.58、LANCZOS 131.45、BOX 131.87）で、結果への影響は小さい。

### 実データで確かめたこと（30,000 枚のヘッダ）

| 項目 | 値 |
|---|---|
| ZIP の中 | 30,000 ファイル、すべて `.dcm`。パスは `<フォルダ>/<StudyInstanceUID>/<SeriesInstanceUID>/<SOPInstanceUID>.dcm` で、パスの StudyInstanceUID とタグの値は 30,000 枚すべて一致 |
| 画像の形 | すべて 1024×1024、8 ビット、1 チャンネル、MONOCHROME2（白黒の反転なし） |
| 圧縮 | すべて JPEG Baseline（Pillow がないと画素を読めない） |
| 撮影方向 | PA 16,248、AP 13,752 |
| 性別 | M 17,078、F 12,922 |
| 年齢 | すべて数字の文字列（外れ値は tables.py の `clean_age` で空にする） |
| 時間と容量 | 300 枚で 13.1 秒 → 30,000 枚で約 22 分（1 プロセス）。PNG は平均 93 KB → 合計約 2.9 GB。ヘッダだけを読むなら 30,000 枚で約 2 分 |
