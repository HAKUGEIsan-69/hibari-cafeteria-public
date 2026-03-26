#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ひばり食堂 匿名化検証スクリプト

検証内容:
  1. k-匿名性チェック（学年グループ × 性別 × クラブ分類, k≧5）
  2. 個人情報残留チェック（人名・電話番号・メールアドレスパターン）
  3. 分析再現性チェック（OPP≈307円, 10分短縮WTP平均≈110円, 混雑が嫌=91件）
  4. 削除カラム確認（タイムスタンプ・委員会・自由記述が含まれていないこと）
  5. 匿名化処理の確認（学年・クラブの値チェック）
  6. 自由入力テキスト残留チェック（理由カラムにホワイトリスト外テキストがないこと）
"""

import csv
import re
import os
from collections import Counter

DATA_CSV = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "data_anonymized.csv",
)

PASS = "✓ PASS"
FAIL = "✗ FAIL"


def load_data(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    return rows


def check_k_anonymity(rows, k_threshold=5):
    """k-匿名性チェック: 学年 × 性別 × クラブの全組み合わせで最小グループサイズを確認"""
    print("\n=== 1. k-匿名性チェック ===")
    combos = Counter()
    for row in rows:
        key = (row.get("学年", ""), row.get("性別", ""), row.get("所属クラブ", ""))
        combos[key] += 1

    min_k = min(combos.values())
    min_combo = [k for k, v in combos.items() if v == min_k]

    print(f"  準識別子: 学年 × 性別 × 所属クラブ")
    print(f"  組み合わせ数: {len(combos)}")
    print(f"  最小グループサイズ (k): {min_k}")
    print(f"  最小グループ: {min_combo[:3]}")

    if min_k >= k_threshold:
        print(f"  {PASS} k={min_k} ≧ {k_threshold}")
        return True
    else:
        print(f"  {FAIL} k={min_k} < {k_threshold}")
        print("  各組み合わせの件数:")
        for combo, count in sorted(combos.items(), key=lambda x: x[1]):
            print(f"    {combo}: {count}")
        return False


def check_pii_residual(rows):
    """個人情報残留チェック"""
    print("\n=== 2. 個人情報残留チェック ===")

    # パターン定義
    email_pattern = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+')
    phone_pattern = re.compile(r'0\d{1,4}[-\s]?\d{1,4}[-\s]?\d{3,4}')
    # 日本人名パターン（姓名の間にスペース）
    name_pattern = re.compile(r'[一-龥ぁ-んァ-ヶ]{1,4}\s[一-龥ぁ-んァ-ヶ]{1,4}')

    issues = []
    for i, row in enumerate(rows):
        for col, val in row.items():
            if not val:
                continue
            if email_pattern.search(val):
                issues.append(f"  行{i+1}, {col}: メールアドレス検出")
            if phone_pattern.search(val):
                # 価格データ（数字のみ）を除外
                if not val.strip().isdigit():
                    issues.append(f"  行{i+1}, {col}: 電話番号パターン検出")
            if name_pattern.search(val):
                issues.append(f"  行{i+1}, {col}: 人名パターン検出: {val[:30]}")

    if issues:
        print(f"  {FAIL} {len(issues)}件の疑わしいパターンを検出:")
        for issue in issues[:20]:
            print(f"    {issue}")
    else:
        print(f"  {PASS} 個人情報パターンは検出されませんでした")
    return len(issues) == 0


def check_deleted_columns(rows):
    """削除カラムの確認"""
    print("\n=== 3. 削除カラム確認 ===")
    if not rows:
        print(f"  {FAIL} データが空です")
        return False

    headers = list(rows[0].keys())
    forbidden_keywords = ["タイムスタンプ", "委員会", "自由", "改善アイデア", "困っていること", "解決策"]

    found = []
    for h in headers:
        for kw in forbidden_keywords:
            if kw in h:
                found.append(h)

    if found:
        print(f"  {FAIL} 削除されるべきカラムが残っています: {found}")
        return False
    else:
        print(f"  {PASS} タイムスタンプ・委員会・自由記述は含まれていません")
        print(f"  カラム数: {len(headers)}")
        return True


def check_reproducibility(rows):
    """分析再現性チェック"""
    print("\n=== 4. 分析再現性チェック ===")
    all_pass = True

    # --- OPP ≈ 307円 の再現 ---
    print("\n  [4-1] PSM分析 OPP (最適価格) の再現")

    too_expensive_vals = []
    too_cheap_vals = []

    for row in rows:
        te = row.get("PSM_一般_高すぎる", "")
        tc = row.get("PSM_一般_安すぎる", "")
        try:
            te_num = float(te)
            tc_num = float(tc)
            too_expensive_vals.append(te_num)
            too_cheap_vals.append(tc_num)
        except (ValueError, TypeError):
            pass

    n_valid = len(too_expensive_vals)
    print(f"  有効サンプル数: {n_valid}")

    if n_valid > 0:
        # 簡易的にOPPを計算（累積分布の交点）
        prices = list(range(0, 1201, 10))
        opp = None
        for i in range(len(prices) - 1):
            p = prices[i]
            p_next = prices[i + 1]
            # 高すぎる: この価格以下で高すぎると答えた人の割合
            cum_te = sum(1 for v in too_expensive_vals if v <= p) / n_valid * 100
            cum_te_next = sum(1 for v in too_expensive_vals if v <= p_next) / n_valid * 100
            # 安すぎる: この価格以上で安すぎると答えた人の割合
            cum_tc = sum(1 for v in too_cheap_vals if v >= p) / n_valid * 100
            cum_tc_next = sum(1 for v in too_cheap_vals if v >= p_next) / n_valid * 100

            diff = cum_tc - cum_te
            diff_next = cum_tc_next - cum_te_next

            if diff * diff_next <= 0 and diff != diff_next:
                ratio = diff / (diff - diff_next)
                opp = p + ratio * (p_next - p)
                break

        if opp is not None:
            print(f"  算出されたOPP: {opp:.0f}円")
            if 290 <= opp <= 320:
                print(f"  {PASS} OPP={opp:.0f}円 ≈ 307円 (許容範囲: 290-320円)")
            else:
                print(f"  {FAIL} OPP={opp:.0f}円 は期待値307円から大きく乖離")
                all_pass = False
        else:
            print(f"  {FAIL} OPPを算出できませんでした")
            all_pass = False

    # --- 10分短縮WTP平均 ≈ 110円 ---
    print("\n  [4-2] 10分短縮WTP平均 ≈ 110円")
    wtp_vals = []
    for row in rows:
        val = row.get("FP_10分短縮_WTP", "")
        try:
            v = float(val)
            if 0 <= v <= 1000:
                wtp_vals.append(v)
        except (ValueError, TypeError):
            pass

    if wtp_vals:
        wtp_mean = sum(wtp_vals) / len(wtp_vals)
        print(f"  平均WTP: {wtp_mean:.0f}円 (n={len(wtp_vals)})")
        if 95 <= wtp_mean <= 125:
            print(f"  {PASS} WTP平均={wtp_mean:.0f}円 ≈ 110円 (許容範囲: 95-125円)")
        else:
            print(f"  {FAIL} WTP平均={wtp_mean:.0f}円 は期待値110円から乖離")
            all_pass = False

    # --- 「混雑が嫌」= 91件 ---
    print("\n  [4-3] 「混雑が嫌」回答数 = 91件")
    crowd_count = 0
    for row in rows:
        reason = row.get("利用しない理由", "")
        if "混雑" in reason:
            crowd_count += 1

    print(f"  「混雑」を含む回答数: {crowd_count}件")
    if crowd_count == 91:
        print(f"  {PASS} 混雑が嫌 = {crowd_count}件 = 91件")
    elif abs(crowd_count - 91) <= 3:
        print(f"  {PASS} 混雑が嫌 = {crowd_count}件 ≈ 91件 (誤差{abs(crowd_count-91)}件)")
    else:
        print(f"  {FAIL} 混雑が嫌 = {crowd_count}件 ≠ 91件")
        all_pass = False

    return all_pass


def check_anonymization_values(rows):
    """匿名化処理の確認"""
    print("\n=== 5. 匿名化処理の確認 ===")
    all_pass = True

    # 学年の値チェック
    grades = set(row.get("学年", "") for row in rows if row.get("学年", ""))
    print(f"  学年の値: {grades}")
    expected_grades = {"中学生", "高校生", "教員"}
    if grades <= expected_grades:
        print(f"  {PASS} 学年は正しく粗分類されています")
    else:
        unexpected = grades - expected_grades
        print(f"  {FAIL} 予期しない学年値: {unexpected}")
        all_pass = False

    # クラブの値チェック
    clubs = set(row.get("所属クラブ", "") for row in rows if row.get("所属クラブ", ""))
    print(f"  クラブの値: {clubs}")
    expected_clubs = {"運動部", "文化部", "なし"}
    if clubs <= expected_clubs:
        print(f"  {PASS} クラブは正しく粗分類されています")
    else:
        unexpected = clubs - expected_clubs
        print(f"  {FAIL} 予期しないクラブ値: {unexpected}")
        all_pass = False

    return all_pass


def check_freetext_residual(rows):
    """理由カラムの自由入力テキスト残留チェック"""
    print("\n=== 6. 自由入力テキスト残留チェック ===")

    # ホワイトリスト（sanitize_freetext.py と同一）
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
    NON_USE_SELECTIONS = {
        "弁当を持参",
        "セブン自販機・パンの自販機で購入",
        "価格が高い",
        "混雑が嫌だ",
        "利用機会がない",
        "味が好みでない",
        "普段、食堂を利用しない",
    }

    column_whitelist = {
        "先週利用曜日理由": PAST_TENSE_SELECTIONS,
        "普段利用曜日理由": PRESENT_TENSE_SELECTIONS,
        "よく利用する曜日理由": PRESENT_TENSE_SELECTIONS,
        "利用しない理由": NON_USE_SELECTIONS,
    }

    issues = []
    for i, row in enumerate(rows):
        for col, whitelist in column_whitelist.items():
            val = row.get(col, "")
            if not val:
                continue
            parts = val.split(", ")
            for part in parts:
                p = part.strip().rstrip(", ")
                if p and p not in whitelist:
                    issues.append(f"行{i+1}, {col}: {p[:50]}")

    if issues:
        print(f"  {FAIL} {len(issues)}件の非選択肢テキストを検出")
        for issue in issues[:10]:
            print(f"    {issue}")
    else:
        print(f"  {PASS} 理由カラムに非選択肢テキストは残っていません")

    return len(issues) == 0


def main():
    print("=" * 60)
    print("ひばり食堂 匿名化データ検証レポート")
    print("=" * 60)

    rows = load_data(DATA_CSV)
    print(f"\nデータ: {len(rows)}行")

    results = []
    results.append(("k-匿名性", check_k_anonymity(rows, k_threshold=5)))
    results.append(("個人情報残留", check_pii_residual(rows)))
    results.append(("削除カラム", check_deleted_columns(rows)))
    results.append(("分析再現性", check_reproducibility(rows)))
    results.append(("匿名化処理", check_anonymization_values(rows)))
    results.append(("自由入力テキスト残留", check_freetext_residual(rows)))

    print("\n" + "=" * 60)
    print("検証結果サマリー")
    print("=" * 60)
    all_pass = True
    for name, passed in results:
        status = PASS if passed else FAIL
        print(f"  {status} {name}")
        if not passed:
            all_pass = False

    if all_pass:
        print(f"\n{PASS} 全ての検証に合格しました。データは公開可能です。")
    else:
        print(f"\n{FAIL} 一部の検証に失敗しました。修正が必要です。")

    return all_pass


if __name__ == "__main__":
    main()
