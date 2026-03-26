#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
曜日理由カラムから自由入力テキストを除去するスクリプト

処理内容:
  - 4つの理由カラムについて、ホワイトリストに一致する選択肢のみ残す
  - 一致しない自由入力テキストは除去
  - 結果は data/data_anonymized.csv を上書き
"""

import csv
import os

# === ホワイトリスト（公式選択肢一覧） ===

# 先週利用曜日理由（過去形）
PAST_TENSE_SELECTIONS = {
    "お弁当を持ってこなかったから",
    "友だち・先輩・後輩と一緒に食べたかったから",
    "好きなメニュー／限定メニューがあったから",
    "前後に休日があったから",
    "前後に行事・イベントがあったから",
    "前後に、テスト等があったから",
    "部活・委員会などで昼休みが短かった／早く食べたかったから",
    "その曜日は授業コマの並びがゆるく、移動の余裕があったから",
    "自分の学年の教室が食堂に近く、移動がラクだったから",
    "自分の学年の教室が食堂から遠いが、時間に余裕があったから",
    "混雑が少なそうだったから",
    "なんとなく",
}

# 普段利用曜日理由 / よく利用する曜日理由（現在形）
PRESENT_TENSE_SELECTIONS = {
    "お弁当を持ってこないから",
    "友だち・先輩・後輩と一緒に食べたいから",
    "好きなメニュー／限定メニューがあるから",
    "前後に休日があるから",
    "前後に行事・イベントがあるから",
    "前後に、テスト等があるから",
    "部活・委員会などで昼休みが短かい／早く食べたいから",
    "その曜日は授業コマの並びがゆるく、移動の余裕があるから",
    "自分の学年の教室が食堂に近く、移動がラクだから",
    "自分の学年の教室が食堂から遠いが、時間に余裕があるから",
    "混雑が少なそうだから",
    "美味しいから",
    "普段、食堂を利用しない",
}

# 利用しない理由
NON_USE_SELECTIONS = {
    "弁当を持参",
    "セブン自販機・パンの自販機で購入",
    "価格が高い",
    "混雑が嫌だ",
    "利用機会がない",
    "味が好みでない",
    "普段、食堂を利用しない",
}

# カラムごとのホワイトリスト対応
COLUMN_WHITELIST = {
    "先週利用曜日理由": PAST_TENSE_SELECTIONS,
    "普段利用曜日理由": PRESENT_TENSE_SELECTIONS,
    "よく利用する曜日理由": PRESENT_TENSE_SELECTIONS,
    "利用しない理由": NON_USE_SELECTIONS,
}


def sanitize_reason_column(value, whitelist):
    """カンマ区切りの値からホワイトリストに一致するもののみ残す"""
    if not value or not value.strip():
        return value, []

    parts = value.split(", ")
    kept = []
    removed = []

    for part in parts:
        p = part.strip()
        p_clean = p.rstrip(", ")
        if p_clean in whitelist:
            kept.append(p_clean)
        elif p_clean:
            removed.append(p_clean)

    return ", ".join(kept), removed


def main():
    data_csv = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data", "data_anonymized.csv"
    )

    # 読み込み
    with open(data_csv, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        rows = list(reader)

    print(f"データ読み込み: {len(rows)}行")

    total_removed = 0
    removed_examples = []

    for row in rows:
        for col, whitelist in COLUMN_WHITELIST.items():
            original = row.get(col, "")
            if original:
                sanitized, removed = sanitize_reason_column(original, whitelist)
                row[col] = sanitized
                if removed:
                    total_removed += len(removed)
                    for r in removed:
                        removed_examples.append((col, r))

    # 書き出し
    with open(data_csv, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n除去された自由入力テキスト: {total_removed}件")
    print("\n除去例（最大20件）:")
    for col, text in removed_examples[:20]:
        print(f"  [{col}] {text[:60]}")

    if len(removed_examples) > 20:
        print(f"  ... 他 {len(removed_examples) - 20}件")

    print(f"\n出力: {data_csv}")


if __name__ == "__main__":
    main()
