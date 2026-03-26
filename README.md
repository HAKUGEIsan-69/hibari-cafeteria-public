# Hibari Cafeteria Congestion Analysis
# ひばり食堂 混雑解消プロジェクト

## Overview / 概要

本校食堂の混雑問題をデータに基づき分析し、**ファストパス制度**の導入を提案した研究です。
PSM分析（Price Sensitivity Meter; van Westendorp, 1976）および待ち行列シミュレーションを用いた定量的アプローチにより、最適価格帯と導入効果を算出しました。

This study analyzes cafeteria congestion at our school using data-driven methods, proposing a **Fast Pass system** to reduce wait times. We employed PSM analysis (van Westendorp, 1976) and queuing simulations for quantitative evaluation.

## Ethics Statement / 研究倫理

- 本データは全校アンケート（n=523）から取得
- 公開にあたり以下の匿名化処理を実施:
  - タイムスタンプの削除
  - 所属委員会の削除
  - 自由記述欄の削除（3列）
  - 学年の2分類化（中学生/高校生）
  - 所属クラブの3分類化（運動部/文化部/なし）
  - 教員回答（5名）・性別「答えたくない」回答（9名）をk-匿名性確保のため除外
  - 曜日理由カラムの自由入力テキスト除去（選択肢回答のみ保持）
  - 行のランダムシャッフル（seed=42）
- k-匿名性（k=8 ≧ 5）を確認済み
- 匿名化スクリプトも公開し、処理の透明性を確保

## Repository Structure / リポジトリ構成

```
hibari-cafeteria-public/
├── README.md                        # 本ファイル
├── LICENSE                          # MIT License
├── data/
│   ├── data_anonymized.csv          # 匿名化済みアンケートデータ (n=509)
│   ├── crowd_count_data.csv         # 混雑カウントデータ
│   └── DATA_DESCRIPTION.md          # 各カラムの説明（コードブック）
├── analysis/
│   ├── analysis.py                  # メイン分析（PSM分析・ファストパス分析）
│   ├── analysis_advanced.py         # 追加分析（混雑シミュレーション等）
│   └── requirements.txt             # 必要ライブラリ
├── anonymization/
│   ├── anonymize.py                 # 匿名化スクリプト
│   ├── sanitize_freetext.py         # 自由入力テキスト除去スクリプト
│   └── verify_anonymity.py          # 匿名化検証スクリプト
├── results/                         # グラフ画像出力先
└── docs/
    ├── poster_script.md             # 発表スクリプト
    └── analysis_summary.md          # 分析結果サマリー
```

## How to Reproduce / 再現方法

```bash
# 1. リポジトリをクローン
git clone https://github.com/HAKUGEIsan-69/hibari-cafeteria-public.git
cd hibari-cafeteria-public

# 2. 依存ライブラリをインストール
pip install -r analysis/requirements.txt

# 3. メイン分析を実行
python analysis/analysis.py

# 4. 追加分析を実行
python analysis/analysis_advanced.py
```

グラフは `results/` ディレクトリに出力されます。

## Key Findings / 主な発見

| 指標 | 値 | 説明 |
|------|-----|------|
| OPP（最適価格） | **307円** | PSM分析による食堂メニューの最適価格帯 |
| IPP（妥協価格） | 約340円 | 消費者が妥協できる価格 |
| 10分短縮WTP | **平均111円** | ファストパスへの支払い意欲（10分短縮の場合） |
| 混雑が嫌 | **89件** | 食堂を利用しない理由として「混雑」を挙げた回答数 |
| ピーク人数 | 約66人 | 12:35-12:40のピーク時待ち人数 |

## Methods / 手法

1. **PSM分析** (Price Sensitivity Meter): 4つの価格感度曲線の交点から最適価格・許容価格帯を算出
2. **WTP分析** (Willingness To Pay): ファストパス制度に対する待ち時間短縮別の支払い意欲を調査
3. **待ち行列シミュレーション**: 実態調査データに基づくピーク時混雑の定量化とファストパス導入効果の試算
4. **属性別分析**: 学年・性別によるPSM・WTPの差異を検証

## License

MIT License - see [LICENSE](LICENSE)

## Author

**Kota Murakami / 村上幸太**
Hibarigaoka Gakuen Junior & Senior High School / 雲雀丘学園中学校・高等学校

---

*人工知能学会 AI・DSコンペ 発表資料*
