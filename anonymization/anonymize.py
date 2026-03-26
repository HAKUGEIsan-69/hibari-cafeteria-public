#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ひばり食堂 アンケートデータ匿名化スクリプト

処理内容:
  1. タイムスタンプ、所属委員会、自由記述欄（3列）を削除
  2. 学年を「中学生/高校生/教員」に粗分類
  3. 所属クラブを「運動部/文化部/なし」に粗分類
  4. 行をランダムシャッフル（seed=42）
  5. カラム名を簡潔にリネーム
  6. UTF-8 BOM付きで出力
"""

import csv
import random
import os

# === 設定 ===
SEED = 42
INPUT_CSV = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "..", "Hibari-Cafeteria", "Hibari-Cafeteria",
    "【訂正版】ひばり食堂_PSM分析（回答） - フォームの回答 1.csv",
)
OUTPUT_CSV = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "data_anonymized.csv",
)

# 混雑カウントデータ（リネームのみ）
CROWD_INPUT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "..", "Hibari-Cafeteria", "Hibari-Cafeteria",
    "食堂混雑　実態調査　人数カウント - シート1.csv",
)
CROWD_OUTPUT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "crowd_count_data.csv",
)

# === 削除するカラムのインデックス ===
DROP_INDICES = {
    0,   # タイムスタンプ
    4,   # 所属委員会
    48,  # Q18: 自由記述（改善アイデア・感想）
    49,  # Q19: 自由記述（課題・困りごと）
    50,  # Q20: 自由記述（解決策）
}

# === 残すカラムのインデックスと新しいカラム名 ===
COLUMN_MAP = {
    1:  "学年",
    2:  "性別",
    3:  "所属クラブ",
    5:  "昼食予算",
    6:  "食堂利用有無",
    7:  "先週利用日",
    8:  "先週利用曜日理由",
    9:  "普段利用曜日",
    10: "普段利用曜日理由",
    11: "よく利用する曜日",
    12: "よく利用する曜日理由",
    13: "利用しない理由",
    14: "PSM_一般_高すぎる",
    15: "PSM_一般_安すぎる",
    16: "PSM_一般_やや高い",
    17: "PSM_一般_安い",
    18: "PSM_メニュー別_高すぎる",
    19: "PSM_メニュー別_安すぎる",
    20: "PSM_メニュー別_やや高い",
    21: "PSM_メニュー別_安い",
    22: "FP_5分短縮_WTP",
    23: "FP_10分短縮_WTP",
    24: "FP_15分短縮_WTP",
    25: "Q8_簡単時短",
    26: "Q8_価格手ごろ",
    27: "Q8_料理おいしい",
    28: "Q8_友達と食べやすい",
    29: "Q8_弁当負担_親",
    30: "Q8_弁当負担_自分",
    31: "よく買うメニュー",
    32: "平均支払価格",
    33: "PSM_よく買う_高すぎる",
    34: "PSM_よく買う_安すぎる",
    35: "PSM_よく買う_やや高い",
    36: "PSM_よく買う_安い",
    37: "PSM_よく買う2_高すぎる",
    38: "PSM_よく買う2_安すぎる",
    39: "PSM_よく買う2_やや高い",
    40: "PSM_よく買う2_安い",
    41: "平均待ち時間",
    42: "最大待ち時間",
    43: "FP_メニュー別_5分短縮_WTP",
    44: "FP_メニュー別_10分短縮_WTP",
    45: "FP_メニュー別_15分短縮_WTP",
    46: "電子決済_利用頻度変化",
    47: "気温天気の影響",
    51: "FP_20分短縮_WTP",
    52: "FP_メニュー別_20分短縮_WTP",
}

# === 運動部リスト ===
SPORTS_CLUBS = {
    "陸上競技部", "サッカー部", "硬式野球部", "軟式野球部（中学）",
    "男子硬式テニス部", "女子硬式テニス部",
    "男子ソフトテニス部", "女子ソフトテニス部",
    "男子バスケットボール部", "女子バスケットボール部",
    "男子バレーボール部", "女子バレーボール部",
    "水泳部", "柔道部", "剣道部", "ダンス部",
}

# === 文化部リスト ===
CULTURE_CLUBS = {
    "吹奏楽部", "ギター・マンドリン部", "合唱部", "演劇部",
    "美術部", "写真部", "放送部", "科学部", "鉄道研究部",
    "囲碁・将棋部", "ESS部（英語）", "華道部", "茶道部",
    "書道部", "箏曲部", "ボランティア部",
}


def anonymize_grade(value: str) -> str:
    """学年を粗分類"""
    if not value:
        return value
    if "中学" in value:
        return "中学生"
    elif "高校" in value:
        return "高校生"
    elif "教員" in value:
        return "教員"
    return value


def anonymize_club(value: str) -> str:
    """クラブを粗分類"""
    if not value:
        return value
    value = value.strip()
    if value in SPORTS_CLUBS:
        return "運動部"
    elif value in CULTURE_CLUBS:
        return "文化部"
    elif value == "所属していない":
        return "なし"
    return value  # 万が一マッチしない場合はそのまま


def main():
    # --- アンケートCSV匿名化 ---
    print("=== アンケートデータ匿名化 ===")

    with open(INPUT_CSV, encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        headers = next(reader)
        rows = list(reader)

    print(f"元データ: {len(rows)}行 × {len(headers)}列")

    # 残すカラムのインデックス（順序を保持）
    keep_indices = sorted(COLUMN_MAP.keys())
    new_headers = [COLUMN_MAP[i] for i in keep_indices]

    # 匿名化処理
    anonymized_rows = []
    dropped_kanonymity = 0
    for row in rows:
        # k-匿名性確保のため、教員（5名）と性別「答えたくない」（8名）を除外
        grade_val = row[1] if len(row) > 1 else ""
        gender_val = row[2] if len(row) > 2 else ""
        if "教員" in grade_val:
            dropped_kanonymity += 1
            continue
        if gender_val.strip() == "答えたくない":
            dropped_kanonymity += 1
            continue

        new_row = []
        for idx in keep_indices:
            val = row[idx] if idx < len(row) else ""
            # 学年の粗分類
            if idx == 1:
                val = anonymize_grade(val)
            # クラブの粗分類
            elif idx == 3:
                val = anonymize_club(val)
            new_row.append(val)
        anonymized_rows.append(new_row)

    # ランダムシャッフル
    random.seed(SEED)
    random.shuffle(anonymized_rows)

    # 出力
    os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
    with open(OUTPUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(new_headers)
        writer.writerows(anonymized_rows)

    print(f"匿名化済みデータ: {len(anonymized_rows)}行 × {len(new_headers)}列")
    print(f"k-匿名性確保のため除外: {dropped_kanonymity}行（教員・性別「答えたくない」）")
    print(f"削除カラム: タイムスタンプ, 所属委員会, 自由記述×3")
    print(f"粗分類: 学年(中学生/高校生), クラブ(運動部/文化部/なし)")
    print(f"シャッフル: seed={SEED}")
    print(f"出力: {OUTPUT_CSV}")

    # --- 混雑カウントCSVのコピー ---
    print("\n=== 混雑カウントデータ ===")
    with open(CROWD_INPUT, encoding="utf-8-sig", newline="") as f:
        content = f.read()
    with open(CROWD_OUTPUT, "w", encoding="utf-8-sig", newline="") as f:
        f.write(content)
    print(f"コピー完了: {CROWD_OUTPUT}")

    print("\n=== 匿名化完了 ===")


if __name__ == "__main__":
    main()
