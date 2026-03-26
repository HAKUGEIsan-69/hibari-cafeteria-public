#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ひばり食堂 PSM分析・ファストパス分析スクリプト（公開版）
匿名化済みデータ (data_anonymized.csv) を使用
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import japanize_matplotlib
from scipy import interpolate
from scipy.interpolate import interp1d
import warnings
import os
warnings.filterwarnings('ignore')

# 出力ディレクトリ
output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results')
os.makedirs(output_dir, exist_ok=True)

# グラフの基本設定
plt.rcParams['figure.dpi'] = 150
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.size'] = 11
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['axes.labelsize'] = 12

# データ読み込み
data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
df = pd.read_csv(os.path.join(data_dir, 'data_anonymized.csv'), encoding='utf-8-sig')

print(f"=== ひばり食堂 データ分析 ===")
print(f"総回答数: {len(df)}")

# カラム名（匿名化済み）
col_grade = '学年'
col_gender = '性別'
col_club = '所属クラブ'

# PSM分析用カラム（一般的な食事）
col_too_expensive = 'PSM_一般_高すぎる'
col_too_cheap = 'PSM_一般_安すぎる'
col_bit_expensive = 'PSM_一般_やや高い'
col_cheap = 'PSM_一般_安い'

# ファストパス用カラム
col_fp_5min = 'FP_5分短縮_WTP'
col_fp_10min = 'FP_10分短縮_WTP'
col_fp_15min = 'FP_15分短縮_WTP'
col_fp_20min = 'FP_20分短縮_WTP'

print(f"\n学年分布:")
print(df[col_grade].value_counts())

print(f"\n性別分布:")
print(df[col_gender].value_counts())


# ==============================================================================
# PSM分析関数
# ==============================================================================
def perform_psm_analysis(data, title_suffix="", save_name="psm"):
    """
    PSM分析を実行し、グラフを生成する

    PSM分析の4つの曲線:
    - 高すぎる (Too Expensive): 累積分布（上から）
    - 安すぎる (Too Cheap): 累積分布（下から）
    - 高い (Expensive): 累積分布（上から）
    - 安い (Cheap): 累積分布（下から）

    4つの重要ポイント:
    - PMC (Point of Marginal Cheapness): 下限価格
    - PME (Point of Marginal Expensiveness): 上限価格
    - OPP (Optimum Pricing Point): 最適価格
    - IPP (Indifference Price Point): 妥協価格
    """

    too_expensive = pd.to_numeric(data[col_too_expensive], errors='coerce')
    too_cheap = pd.to_numeric(data[col_too_cheap], errors='coerce')
    bit_expensive = pd.to_numeric(data[col_bit_expensive], errors='coerce')
    cheap = pd.to_numeric(data[col_cheap], errors='coerce')

    valid_mask = ~(too_expensive.isna() | too_cheap.isna() | bit_expensive.isna() | cheap.isna())
    too_expensive = too_expensive[valid_mask]
    too_cheap = too_cheap[valid_mask]
    bit_expensive = bit_expensive[valid_mask]
    cheap = cheap[valid_mask]

    n_valid = len(too_expensive)
    if n_valid < 10:
        print(f"  警告: 有効サンプル数が少なすぎます ({n_valid})")
        return None

    print(f"\n  有効サンプル数: {n_valid}")

    all_prices = pd.concat([too_expensive, too_cheap, bit_expensive, cheap])
    price_min = max(0, all_prices.min() - 50)
    price_max = all_prices.max() + 50
    prices = np.arange(price_min, price_max + 1, 10)

    cum_too_expensive = np.array([(too_expensive <= p).sum() / n_valid * 100 for p in prices])
    cum_too_cheap = np.array([(too_cheap >= p).sum() / n_valid * 100 for p in prices])
    cum_expensive = np.array([(bit_expensive <= p).sum() / n_valid * 100 for p in prices])
    cum_cheap = np.array([(cheap >= p).sum() / n_valid * 100 for p in prices])

    def find_intersection(x, y1, y2):
        diff = y1 - y2
        for i in range(len(diff) - 1):
            if diff[i] * diff[i+1] <= 0:
                if diff[i] != diff[i+1]:
                    ratio = diff[i] / (diff[i] - diff[i+1])
                    x_intersect = x[i] + ratio * (x[i+1] - x[i])
                    y_intersect = y1[i] + ratio * (y1[i+1] - y1[i])
                    return x_intersect, y_intersect
        return None, None

    pmc_x, pmc_y = find_intersection(prices, cum_cheap, cum_too_cheap)
    pme_x, pme_y = find_intersection(prices, cum_expensive, cum_too_expensive)
    opp_x, opp_y = find_intersection(prices, cum_too_cheap, cum_too_expensive)
    ipp_x, ipp_y = find_intersection(prices, cum_cheap, cum_expensive)

    print(f"  【PSM分析結果{title_suffix}】")
    print(f"    PMC (下限価格): {pmc_x:.0f}円" if pmc_x else "    PMC: 算出不可")
    print(f"    PME (上限価格): {pme_x:.0f}円" if pme_x else "    PME: 算出不可")
    print(f"    OPP (最適価格): {opp_x:.0f}円" if opp_x else "    OPP: 算出不可")
    print(f"    IPP (妥協価格): {ipp_x:.0f}円" if ipp_x else "    IPP: 算出不可")

    fig, ax = plt.subplots(figsize=(10, 7))

    ax.plot(prices, cum_too_expensive, 'r-', linewidth=2.5, label='高すぎる（買わない）')
    ax.plot(prices, cum_too_cheap, 'b-', linewidth=2.5, label='安すぎる（品質不安）')
    ax.plot(prices, cum_expensive, 'r--', linewidth=2, label='高い（ギリギリ買える）')
    ax.plot(prices, cum_cheap, 'b--', linewidth=2, label='安い（品質OK）')

    markers = []
    if opp_x:
        ax.scatter([opp_x], [opp_y], color='green', s=150, zorder=5, marker='*')
        markers.append(f'★ OPP（最適価格）: {opp_x:.0f}円')
    if ipp_x:
        ax.scatter([ipp_x], [ipp_y], color='purple', s=150, zorder=5, marker='D')
        markers.append(f'◆ IPP（妥協価格）: {ipp_x:.0f}円')
    if pmc_x:
        ax.scatter([pmc_x], [pmc_y], color='blue', s=100, zorder=5, marker='o')
        markers.append(f'● PMC（下限価格）: {pmc_x:.0f}円')
    if pme_x:
        ax.scatter([pme_x], [pme_y], color='red', s=100, zorder=5, marker='s')
        markers.append(f'■ PME（上限価格）: {pme_x:.0f}円')

    if pmc_x and pme_x:
        ax.axvspan(pmc_x, pme_x, alpha=0.15, color='green', label='許容価格帯')

    ax.set_xlabel('価格（円）', fontsize=13)
    ax.set_ylabel('回答者の割合（%）', fontsize=13)
    ax.set_title(f'PSM分析：食堂メニューの価格感度{title_suffix}\n(n={n_valid})', fontsize=15, fontweight='bold')
    ax.set_xlim(price_min, min(price_max, 1200))
    ax.set_ylim(0, 100)
    ax.grid(True, alpha=0.3)
    ax.legend(loc='upper right', fontsize=10)

    textstr = '\n'.join(markers)
    props = dict(boxstyle='round', facecolor='wheat', alpha=0.8)
    ax.text(0.02, 0.98, textstr, transform=ax.transAxes, fontsize=11,
            verticalalignment='top', bbox=props)

    plt.tight_layout()
    plt.savefig(f'{output_dir}/{save_name}.png', bbox_inches='tight', facecolor='white')
    plt.close()

    print(f"  → グラフ保存: {output_dir}/{save_name}.png")

    return {
        'PMC': pmc_x,
        'PME': pme_x,
        'OPP': opp_x,
        'IPP': ipp_x,
        'n': n_valid
    }


# ==============================================================================
# ファストパス分析関数
# ==============================================================================
def analyze_fastpass(data, title_suffix="", save_name="fastpass"):
    """ファストパス（優先レーン）の支払い意欲分析"""

    fp_5 = pd.to_numeric(data[col_fp_5min], errors='coerce')
    fp_10 = pd.to_numeric(data[col_fp_10min], errors='coerce')
    fp_15 = pd.to_numeric(data[col_fp_15min], errors='coerce')
    fp_20 = pd.to_numeric(data[col_fp_20min], errors='coerce')

    results = {}
    valid_data = {}

    for name, fp_data in [('5分', fp_5), ('10分', fp_10), ('15分', fp_15), ('20分', fp_20)]:
        valid = fp_data[(fp_data.notna()) & (fp_data >= 0) & (fp_data <= 1000)]
        valid_data[name] = valid
        results[name] = {
            'mean': valid.mean(),
            'median': valid.median(),
            'std': valid.std(),
            'n': len(valid),
            'zero_pct': (valid == 0).sum() / len(valid) * 100 if len(valid) > 0 else 0,
            'q25': valid.quantile(0.25),
            'q75': valid.quantile(0.75)
        }

    print(f"\n  【ファストパス支払い意欲{title_suffix}】")
    for name, r in results.items():
        print(f"    {name}短縮: 平均{r['mean']:.0f}円, 中央値{r['median']:.0f}円 (0円回答: {r['zero_pct']:.1f}%, n={r['n']})")

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    box_data = [valid_data['5分'], valid_data['10分'], valid_data['15分'], valid_data['20分']]
    bp = axes[0].boxplot(box_data, labels=['5分', '10分', '15分', '20分'],
                         patch_artist=True, showmeans=True, meanline=True)

    colors = ['#a8d5e2', '#95d0c8', '#7cc6b1', '#5cb892']
    for patch, color in zip(bp['boxes'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)

    means = [r['mean'] for r in results.values()]
    axes[0].plot(range(1, 5), means, 'r--o', markersize=8, label=f'平均値')

    for i, (name, r) in enumerate(results.items(), 1):
        axes[0].annotate(f'{r["mean"]:.0f}円', (i, r['mean']),
                        textcoords="offset points", xytext=(15, 5), fontsize=10, color='red')

    axes[0].set_xlabel('待ち時間短縮', fontsize=12)
    axes[0].set_ylabel('支払い意欲（円）', fontsize=12)
    axes[0].set_title(f'ファストパス支払い意欲（箱ひげ図）{title_suffix}', fontsize=14, fontweight='bold')
    axes[0].grid(True, alpha=0.3, axis='y')
    axes[0].legend()

    price_range = np.arange(0, 401, 10)
    for name, color in zip(['5分', '10分', '15分', '20分'], colors):
        cum_pct = [(valid_data[name] <= p).sum() / len(valid_data[name]) * 100 for p in price_range]
        axes[1].plot(price_range, cum_pct, linewidth=2.5, label=f'{name}短縮', color=color)

    axes[1].axhline(y=50, color='gray', linestyle='--', alpha=0.7, label='50%ライン')

    axes[1].set_xlabel('価格（円）', fontsize=12)
    axes[1].set_ylabel('累積割合（%）', fontsize=12)
    axes[1].set_title(f'ファストパス支払い意欲（累積分布）{title_suffix}', fontsize=14, fontweight='bold')
    axes[1].grid(True, alpha=0.3)
    axes[1].legend(loc='lower right')
    axes[1].set_xlim(0, 400)
    axes[1].set_ylim(0, 100)

    plt.tight_layout()
    plt.savefig(f'{output_dir}/{save_name}.png', bbox_inches='tight', facecolor='white')
    plt.close()

    print(f"  → グラフ保存: {output_dir}/{save_name}.png")

    return results


# ==============================================================================
# メイン分析実行
# ==============================================================================
print("\n" + "="*60)
print("1. 全体PSM分析")
print("="*60)
psm_all = perform_psm_analysis(df, "", "psm_all")

print("\n" + "="*60)
print("2. 全体ファストパス分析")
print("="*60)
fp_all = analyze_fastpass(df, "", "fastpass_all")


# ==============================================================================
# 属性別分析
# ==============================================================================
print("\n" + "="*60)
print("3. 学年別分析")
print("="*60)

psm_by_grade = {}
for grade in ['中学生', '高校生']:
    grade_data = df[df[col_grade] == grade]
    print(f"\n--- {grade} (n={len(grade_data)}) ---")
    result = perform_psm_analysis(grade_data, f" - {grade}", f"psm_{grade}")
    if result:
        psm_by_grade[grade] = result

fp_by_grade = {}
for grade in ['中学生', '高校生']:
    grade_data = df[df[col_grade] == grade]
    print(f"\n--- {grade} ファストパス ---")
    result = analyze_fastpass(grade_data, f" - {grade}", f"fastpass_{grade}")
    fp_by_grade[grade] = result


print("\n" + "="*60)
print("4. 性別別分析")
print("="*60)

psm_by_gender = {}
for gender in ['男性', '女性']:
    gender_data = df[df[col_gender] == gender]
    print(f"\n--- {gender} (n={len(gender_data)}) ---")
    result = perform_psm_analysis(gender_data, f" - {gender}", f"psm_{gender}")
    if result:
        psm_by_gender[gender] = result

fp_by_gender = {}
for gender in ['男性', '女性']:
    gender_data = df[df[col_gender] == gender]
    print(f"\n--- {gender} ファストパス ---")
    result = analyze_fastpass(gender_data, f" - {gender}", f"fastpass_{gender}")
    fp_by_gender[gender] = result


# ==============================================================================
# 比較グラフ作成
# ==============================================================================
print("\n" + "="*60)
print("5. 比較グラフ作成")
print("="*60)

# 学年別PSM比較
fig, ax = plt.subplots(figsize=(10, 6))

grades = list(psm_by_grade.keys())
x = np.arange(len(grades))
width = 0.2

metrics = ['PMC', 'IPP', 'OPP', 'PME']
colors = ['#3498db', '#9b59b6', '#2ecc71', '#e74c3c']
labels = ['下限価格(PMC)', '妥協価格(IPP)', '最適価格(OPP)', '上限価格(PME)']

for i, (metric, color, label) in enumerate(zip(metrics, colors, labels)):
    values = [psm_by_grade[g][metric] if psm_by_grade[g][metric] else 0 for g in grades]
    bars = ax.bar(x + i*width, values, width, label=label, color=color, alpha=0.8)
    for bar, val in zip(bars, values):
        if val > 0:
            ax.annotate(f'{val:.0f}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                       xytext=(0, 3), textcoords='offset points', ha='center', fontsize=9)

ax.set_xlabel('学年', fontsize=12)
ax.set_ylabel('価格（円）', fontsize=12)
ax.set_title('学年別PSM分析比較', fontsize=14, fontweight='bold')
ax.set_xticks(x + width*1.5)
ax.set_xticklabels(grades)
ax.legend(loc='upper right')
ax.grid(True, alpha=0.3, axis='y')

plt.tight_layout()
plt.savefig(f'{output_dir}/psm_grade_comparison.png', bbox_inches='tight', facecolor='white')
plt.close()
print(f"  → 学年別PSM比較グラフ保存: {output_dir}/psm_grade_comparison.png")


# 学年別ファストパス比較
fig, ax = plt.subplots(figsize=(10, 6))

times = ['5分', '10分', '15分', '20分']
x = np.arange(len(times))
width = 0.35

for i, grade in enumerate(grades):
    means = [fp_by_grade[grade][t]['mean'] for t in times]
    bars = ax.bar(x + i*width, means, width, label=grade, alpha=0.8)
    for bar, val in zip(bars, means):
        ax.annotate(f'{val:.0f}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                   xytext=(0, 3), textcoords='offset points', ha='center', fontsize=9)

ax.set_xlabel('短縮時間', fontsize=12)
ax.set_ylabel('平均支払い意欲（円）', fontsize=12)
ax.set_title('学年別ファストパス支払い意欲比較', fontsize=14, fontweight='bold')
ax.set_xticks(x + width/2)
ax.set_xticklabels(times)
ax.legend()
ax.grid(True, alpha=0.3, axis='y')

plt.tight_layout()
plt.savefig(f'{output_dir}/fastpass_grade_comparison.png', bbox_inches='tight', facecolor='white')
plt.close()
print(f"  → 学年別ファストパス比較グラフ保存: {output_dir}/fastpass_grade_comparison.png")


# 性別別比較
fig, axes = plt.subplots(1, 2, figsize=(14, 6))

genders = list(psm_by_gender.keys())
x_gender = np.arange(len(genders))
for i, (metric, color, label) in enumerate(zip(metrics, colors, labels)):
    values = [psm_by_gender[g][metric] if psm_by_gender[g][metric] else 0 for g in genders]
    bars = axes[0].bar(x_gender + i*width, values, width, label=label, color=color, alpha=0.8)
    for bar, val in zip(bars, values):
        if val > 0:
            axes[0].annotate(f'{val:.0f}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                           xytext=(0, 3), textcoords='offset points', ha='center', fontsize=9)

axes[0].set_xlabel('性別', fontsize=12)
axes[0].set_ylabel('価格（円）', fontsize=12)
axes[0].set_title('性別別PSM分析比較', fontsize=14, fontweight='bold')
axes[0].set_xticks(x_gender + width*1.5)
axes[0].set_xticklabels(genders)
axes[0].legend(loc='upper right', fontsize=9)
axes[0].grid(True, alpha=0.3, axis='y')

x_fp = np.arange(len(times))
for i, gender in enumerate(genders):
    means = [fp_by_gender[gender][t]['mean'] for t in times]
    bars = axes[1].bar(x_fp + i*width, means, width, label=gender, alpha=0.8)
    for bar, val in zip(bars, means):
        axes[1].annotate(f'{val:.0f}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                       xytext=(0, 3), textcoords='offset points', ha='center', fontsize=9)

axes[1].set_xlabel('短縮時間', fontsize=12)
axes[1].set_ylabel('平均支払い意欲（円）', fontsize=12)
axes[1].set_title('性別別ファストパス支払い意欲比較', fontsize=14, fontweight='bold')
axes[1].set_xticks(x_fp + width/2)
axes[1].set_xticklabels(times)
axes[1].legend()
axes[1].grid(True, alpha=0.3, axis='y')

plt.tight_layout()
plt.savefig(f'{output_dir}/gender_comparison.png', bbox_inches='tight', facecolor='white')
plt.close()
print(f"  → 性別別比較グラフ保存: {output_dir}/gender_comparison.png")


# ==============================================================================
# 追加分析：待ち時間と支払い意欲の関係
# ==============================================================================
print("\n" + "="*60)
print("6. 追加分析：待ち時間体験と支払い意欲の関係")
print("="*60)

wait_time_col = '平均待ち時間'

def parse_wait_time(text):
    if pd.isna(text):
        return None
    text = str(text)
    if '0分' in text or '待ち時間 0' in text:
        return 0
    elif '5分' in text:
        return 5
    elif '10分' in text:
        return 10
    elif '15分' in text:
        return 15
    elif '20分' in text:
        return 20
    elif '25分' in text:
        return 25
    elif '30分' in text:
        return 30
    return None

df['平均待ち時間_数値'] = df[wait_time_col].apply(parse_wait_time)

wait_groups = {
    '短い (0-5分)': df[df['平均待ち時間_数値'] <= 5],
    '中程度 (10-15分)': df[(df['平均待ち時間_数値'] >= 10) & (df['平均待ち時間_数値'] <= 15)],
    '長い (20分以上)': df[df['平均待ち時間_数値'] >= 20]
}

fp_by_wait = {}
for wait_label, group_data in wait_groups.items():
    if len(group_data) >= 10:
        print(f"\n--- 待ち時間: {wait_label} (n={len(group_data)}) ---")

        fp_10_data = pd.to_numeric(group_data[col_fp_10min], errors='coerce')
        valid = fp_10_data[(fp_10_data.notna()) & (fp_10_data >= 0) & (fp_10_data <= 1000)]

        fp_by_wait[wait_label] = {
            'mean': valid.mean(),
            'median': valid.median(),
            'n': len(valid)
        }
        print(f"  10分短縮への支払い意欲: 平均{valid.mean():.0f}円, 中央値{valid.median():.0f}円")

if len(fp_by_wait) >= 2:
    fig, ax = plt.subplots(figsize=(10, 6))

    labels = list(fp_by_wait.keys())
    means = [fp_by_wait[l]['mean'] for l in labels]
    ns = [fp_by_wait[l]['n'] for l in labels]

    colors = ['#3498db', '#f1c40f', '#e74c3c']
    bars = ax.bar(labels, means, color=colors[:len(labels)], alpha=0.8, edgecolor='black')

    for bar, val, n in zip(bars, means, ns):
        ax.annotate(f'{val:.0f}円\n(n={n})', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                   xytext=(0, 5), textcoords='offset points', ha='center', fontsize=11, fontweight='bold')

    ax.set_xlabel('普段の待ち時間', fontsize=12)
    ax.set_ylabel('10分短縮への平均支払い意欲（円）', fontsize=12)
    ax.set_title('待ち時間体験とファストパス支払い意欲の関係', fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    plt.savefig(f'{output_dir}/wait_time_vs_willingness.png', bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"  → 待ち時間vs支払い意欲グラフ保存: {output_dir}/wait_time_vs_willingness.png")


# ==============================================================================
# 混雑要因分析
# ==============================================================================
print("\n" + "="*60)
print("7. 食堂を利用しない理由の分析")
print("="*60)

reason_col = '利用しない理由'
reasons = df[reason_col].dropna()

reason_counts = {}
for r in reasons:
    parts = str(r).split(',')
    for p in parts:
        p = p.strip()
        if p:
            reason_counts[p] = reason_counts.get(p, 0) + 1

sorted_reasons = sorted(reason_counts.items(), key=lambda x: -x[1])
print("\n  利用しない理由（上位）:")
for reason, count in sorted_reasons[:10]:
    print(f"    {reason}: {count}件")

if sorted_reasons:
    fig, ax = plt.subplots(figsize=(12, 6))

    top_reasons = sorted_reasons[:8]
    labels = [r[0][:20] + '...' if len(r[0]) > 20 else r[0] for r in top_reasons]
    values = [r[1] for r in top_reasons]

    colors = plt.cm.Reds(np.linspace(0.3, 0.8, len(values)))
    bars = ax.barh(labels, values, color=colors)

    for bar, val in zip(bars, values):
        ax.annotate(f'{val}', xy=(val, bar.get_y() + bar.get_height()/2),
                   xytext=(5, 0), textcoords='offset points', va='center', fontsize=10)

    ax.set_xlabel('回答数', fontsize=12)
    ax.set_title('食堂を利用しない理由（上位8項目）', fontsize=14, fontweight='bold')
    ax.invert_yaxis()
    ax.grid(True, alpha=0.3, axis='x')

    plt.tight_layout()
    plt.savefig(f'{output_dir}/non_usage_reasons.png', bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"  → 利用しない理由グラフ保存: {output_dir}/non_usage_reasons.png")


# ==============================================================================
# ポスター用サマリーグラフ
# ==============================================================================
print("\n" + "="*60)
print("8. ポスター用サマリーグラフ作成")
print("="*60)

fig = plt.figure(figsize=(16, 12))

ax1 = fig.add_subplot(2, 2, 1)
ax2 = fig.add_subplot(2, 2, 2)
ax3 = fig.add_subplot(2, 2, 3)
ax4 = fig.add_subplot(2, 2, 4)

# 1. PSM分析サマリー
if psm_all:
    labels = ['下限価格\n(PMC)', '妥協価格\n(IPP)', '最適価格\n(OPP)', '上限価格\n(PME)']
    values = [psm_all['PMC'] or 0, psm_all['IPP'] or 0, psm_all['OPP'] or 0, psm_all['PME'] or 0]
    colors = ['#3498db', '#9b59b6', '#2ecc71', '#e74c3c']

    bars = ax1.bar(labels, values, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    for bar, val in zip(bars, values):
        if val > 0:
            ax1.annotate(f'{val:.0f}円', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                       xytext=(0, 5), textcoords='offset points', ha='center', fontsize=12, fontweight='bold')

    ax1.set_ylabel('価格（円）', fontsize=12)
    ax1.set_title(f'PSM分析結果（全体 n={psm_all["n"]}）', fontsize=14, fontweight='bold')
    ax1.grid(True, alpha=0.3, axis='y')

# 2. ファストパス支払い意欲サマリー
times_labels = ['5分\n短縮', '10分\n短縮', '15分\n短縮', '20分\n短縮']
fp_means = [fp_all['5分']['mean'], fp_all['10分']['mean'], fp_all['15分']['mean'], fp_all['20分']['mean']]
colors = ['#a8d5e2', '#7cc6b1', '#5cb892', '#3da074']

bars = ax2.bar(times_labels, fp_means, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
for bar, val in zip(bars, fp_means):
    ax2.annotate(f'{val:.0f}円', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
               xytext=(0, 5), textcoords='offset points', ha='center', fontsize=12, fontweight='bold')

ax2.set_ylabel('平均支払い意欲（円）', fontsize=12)
ax2.set_title('ファストパス支払い意欲（全体）', fontsize=14, fontweight='bold')
ax2.grid(True, alpha=0.3, axis='y')

# 3. 学年別比較
if fp_by_grade:
    x = np.arange(4)
    width = 0.35

    for i, grade in enumerate(['中学生', '高校生']):
        if grade in fp_by_grade:
            means = [fp_by_grade[grade][t]['mean'] for t in ['5分', '10分', '15分', '20分']]
            ax3.bar(x + i*width, means, width, label=grade, alpha=0.8)

    ax3.set_xticks(x + width/2)
    ax3.set_xticklabels(['5分', '10分', '15分', '20分'])
    ax3.set_xlabel('短縮時間', fontsize=12)
    ax3.set_ylabel('平均支払い意欲（円）', fontsize=12)
    ax3.set_title('学年別ファストパス支払い意欲', fontsize=14, fontweight='bold')
    ax3.legend()
    ax3.grid(True, alpha=0.3, axis='y')

# 4. 利用しない理由
if sorted_reasons:
    top5 = sorted_reasons[:5]
    labels = [r[0][:12] + '...' if len(r[0]) > 12 else r[0] for r in top5]
    values = [r[1] for r in top5]
    colors = plt.cm.Reds(np.linspace(0.3, 0.8, len(values)))

    bars = ax4.barh(labels, values, color=colors)
    for bar, val in zip(bars, values):
        ax4.annotate(f'{val}', xy=(val, bar.get_y() + bar.get_height()/2),
                   xytext=(3, 0), textcoords='offset points', va='center', fontsize=10)

    ax4.set_xlabel('回答数', fontsize=12)
    ax4.set_title('食堂を利用しない理由（上位5項目）', fontsize=14, fontweight='bold')
    ax4.invert_yaxis()
    ax4.grid(True, alpha=0.3, axis='x')

plt.suptitle('ひばり食堂 混雑解消のための分析結果', fontsize=18, fontweight='bold', y=1.02)
plt.tight_layout()
plt.savefig(f'{output_dir}/poster_summary.png', bbox_inches='tight', facecolor='white')
plt.close()
print(f"  → ポスター用サマリーグラフ保存: {output_dir}/poster_summary.png")


# ==============================================================================
# 最終サマリー出力
# ==============================================================================
print("\n" + "="*60)
print("分析完了！")
print("="*60)

print(f"\n【生成されたグラフ一覧】")
for f in sorted(os.listdir(output_dir)):
    if f.endswith('.png'):
        print(f"  - {output_dir}/{f}")

print(f"\n【PSM分析 重要ポイント】")
print(f"  ・最適価格 (OPP): {psm_all['OPP']:.0f}円" if psm_all and psm_all['OPP'] else "  ・最適価格: 算出不可")
print(f"  ・妥協価格 (IPP): {psm_all['IPP']:.0f}円" if psm_all and psm_all['IPP'] else "  ・妥協価格: 算出不可")
print(f"  ・許容価格帯: {psm_all['PMC']:.0f}円 〜 {psm_all['PME']:.0f}円" if psm_all and psm_all['PMC'] and psm_all['PME'] else "  ・許容価格帯: 算出不可")

print(f"\n【ファストパス 推奨価格帯】")
print(f"  ・5分短縮: {fp_all['5分']['mean']:.0f}円（中央値: {fp_all['5分']['median']:.0f}円）")
print(f"  ・10分短縮: {fp_all['10分']['mean']:.0f}円（中央値: {fp_all['10分']['median']:.0f}円）")
print(f"  ・15分短縮: {fp_all['15分']['mean']:.0f}円（中央値: {fp_all['15分']['median']:.0f}円）")
print(f"  ・20分短縮: {fp_all['20分']['mean']:.0f}円（中央値: {fp_all['20分']['median']:.0f}円）")
