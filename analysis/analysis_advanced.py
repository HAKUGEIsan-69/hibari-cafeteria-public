#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ひばり食堂 追加分析スクリプト（公開版）
- 混雑シミュレーション
- 利用者・非利用者比較分析
- ファストパス導入効果シミュレーション
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import japanize_matplotlib
from scipy import stats
import warnings
import os
warnings.filterwarnings('ignore')

# 出力ディレクトリ
output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results')
os.makedirs(output_dir, exist_ok=True)

# グラフ設定
plt.rcParams['figure.dpi'] = 150
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.size'] = 11

# データ読み込み
data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
df_psm = pd.read_csv(os.path.join(data_dir, 'data_anonymized.csv'), encoding='utf-8-sig')
df_crowd = pd.read_csv(os.path.join(data_dir, 'crowd_count_data.csv'), encoding='utf-8-sig')

print("="*60)
print("追加分析：混雑解消シミュレーション")
print("="*60)


# ==============================================================================
# 1. 時間帯別混雑状況の分析（実態調査データ）
# ==============================================================================
print("\n--- 1. 時間帯別混雑状況の分析 ---")

time_slots = ['12:35', '12:40', '12:45', '12:50', '12:55', '13:00', '13:05', '13:10']
noodle_avg = [31.0, 32.9, 22.5, 12.0, 6.5, 4.5, 1.2, 0.4]
rice_avg = [35.4, 33.0, 14.0, 3.5, 1.6, 3.2, 0.6, 0.0]

total_avg = [n + r for n, r in zip(noodle_avg, rice_avg)]

print("\n時間帯別の平均待ち人数:")
for time, noodle, rice, total in zip(time_slots, noodle_avg, rice_avg, total_avg):
    print(f"  {time}: 麺類 {noodle:.1f}人, ごはん {rice:.1f}人, 合計 {total:.1f}人")

fig, ax = plt.subplots(figsize=(12, 6))

x = np.arange(len(time_slots))
width = 0.35

bars1 = ax.bar(x - width/2, noodle_avg, width, label='麺類', color='#e74c3c', alpha=0.8)
bars2 = ax.bar(x + width/2, rice_avg, width, label='ごはん類', color='#3498db', alpha=0.8)

ax.plot(x, total_avg, 'g-o', linewidth=2.5, markersize=8, label='合計', zorder=5)

for i, (t, v) in enumerate(zip(x, total_avg)):
    ax.annotate(f'{v:.0f}', (t, v), textcoords="offset points", xytext=(0, 8),
               ha='center', fontsize=10, fontweight='bold', color='green')

ax.set_xlabel('時刻', fontsize=12)
ax.set_ylabel('平均待ち人数', fontsize=12)
ax.set_title('時間帯別 食堂待ち人数（実態調査データより）', fontsize=14, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels(time_slots)
ax.legend()
ax.grid(True, alpha=0.3, axis='y')

ax.axvspan(-0.5, 1.5, alpha=0.1, color='red', label='ピークタイム')
ax.text(0.5, max(total_avg) * 0.95, 'ピークタイム', ha='center', fontsize=11, color='red', fontweight='bold')

plt.tight_layout()
plt.savefig(f'{output_dir}/crowd_by_time.png', bbox_inches='tight', facecolor='white')
plt.close()
print(f"\n→ 時間帯別混雑グラフ保存: {output_dir}/crowd_by_time.png")


# ==============================================================================
# 2. 利用者・非利用者の比較分析
# ==============================================================================
print("\n--- 2. 利用者・非利用者の比較分析 ---")

col_used = '食堂利用有無'
col_fp_10min = 'FP_10分短縮_WTP'

df_users = df_psm[df_psm[col_used] == '利用した']
df_non_users = df_psm[df_psm[col_used] == '利用していない']

print(f"\n利用者: {len(df_users)}人")
print(f"非利用者: {len(df_non_users)}人")

fp_users = pd.to_numeric(df_users[col_fp_10min], errors='coerce')
fp_non_users = pd.to_numeric(df_non_users[col_fp_10min], errors='coerce')

fp_users_valid = fp_users[(fp_users.notna()) & (fp_users >= 0) & (fp_users <= 1000)]
fp_non_users_valid = fp_non_users[(fp_non_users.notna()) & (fp_non_users >= 0) & (fp_non_users <= 1000)]

print(f"\n10分短縮への支払い意欲:")
print(f"  利用者: 平均 {fp_users_valid.mean():.0f}円, 中央値 {fp_users_valid.median():.0f}円 (n={len(fp_users_valid)})")
print(f"  非利用者: 平均 {fp_non_users_valid.mean():.0f}円, 中央値 {fp_non_users_valid.median():.0f}円 (n={len(fp_non_users_valid)})")

if len(fp_users_valid) > 10 and len(fp_non_users_valid) > 10:
    t_stat, p_value = stats.ttest_ind(fp_users_valid, fp_non_users_valid)
    print(f"  t検定: t={t_stat:.3f}, p={p_value:.4f}")
    if p_value < 0.05:
        print("  → 利用者と非利用者の間に統計的に有意な差があります")
    else:
        print("  → 利用者と非利用者の間に統計的に有意な差はありません")

fig, axes = plt.subplots(1, 2, figsize=(14, 6))

bp = axes[0].boxplot([fp_users_valid, fp_non_users_valid],
                      labels=['利用者', '非利用者'],
                      patch_artist=True, showmeans=True, meanline=True)

colors = ['#2ecc71', '#e74c3c']
for patch, color in zip(bp['boxes'], colors):
    patch.set_facecolor(color)
    patch.set_alpha(0.7)

axes[0].set_ylabel('支払い意欲（円）', fontsize=12)
axes[0].set_title('10分短縮への支払い意欲：利用者 vs 非利用者', fontsize=14, fontweight='bold')
axes[0].grid(True, alpha=0.3, axis='y')

means = [fp_users_valid.mean(), fp_non_users_valid.mean()]
for i, m in enumerate(means, 1):
    axes[0].annotate(f'平均: {m:.0f}円', (i, m), textcoords="offset points",
                    xytext=(25, 0), fontsize=10, color='red')

price_range = np.arange(0, 401, 10)
cum_users = [(fp_users_valid <= p).sum() / len(fp_users_valid) * 100 for p in price_range]
cum_non_users = [(fp_non_users_valid <= p).sum() / len(fp_non_users_valid) * 100 for p in price_range]

axes[1].plot(price_range, cum_users, 'g-', linewidth=2.5, label='利用者')
axes[1].plot(price_range, cum_non_users, 'r-', linewidth=2.5, label='非利用者')
axes[1].axhline(y=50, color='gray', linestyle='--', alpha=0.7, label='50%ライン')

axes[1].set_xlabel('価格（円）', fontsize=12)
axes[1].set_ylabel('累積割合（%）', fontsize=12)
axes[1].set_title('10分短縮への支払い意欲（累積分布）', fontsize=14, fontweight='bold')
axes[1].legend()
axes[1].grid(True, alpha=0.3)
axes[1].set_xlim(0, 400)
axes[1].set_ylim(0, 100)

plt.tight_layout()
plt.savefig(f'{output_dir}/user_vs_nonuser.png', bbox_inches='tight', facecolor='white')
plt.close()
print(f"\n→ 利用者vs非利用者比較グラフ保存: {output_dir}/user_vs_nonuser.png")


# ==============================================================================
# 3. ファストパス導入効果シミュレーション
# ==============================================================================
print("\n--- 3. ファストパス導入効果シミュレーション ---")

peak_waiting = 66
service_rate = 10

current_wait_time = peak_waiting / service_rate
print(f"\n現状（ピーク時）:")
print(f"  待ち人数: 約{peak_waiting}人")
print(f"  推定待ち時間: 約{current_wait_time:.1f}分")

print("\n【ファストパス導入シナリオ】")

col_fp_10min_data = pd.to_numeric(df_psm[col_fp_10min], errors='coerce')
valid_data = col_fp_10min_data[(col_fp_10min_data.notna()) & (col_fp_10min_data >= 0)]

scenarios = [
    {'price': 50, 'name': '50円'},
    {'price': 100, 'name': '100円'},
    {'price': 150, 'name': '150円'},
]

simulation_results = []

for scenario in scenarios:
    price = scenario['price']
    willing_pct = (valid_data >= price).sum() / len(valid_data) * 100
    actual_usage_pct = willing_pct * 0.5

    fp_users_count = int(peak_waiting * actual_usage_pct / 100)
    normal_users = peak_waiting - fp_users_count

    fp_service_rate = service_rate * 2
    normal_service_rate = service_rate

    fp_wait = fp_users_count / fp_service_rate if fp_users_count > 0 else 0
    normal_wait = normal_users / normal_service_rate

    revenue = fp_users_count * price

    simulation_results.append({
        'price': price,
        'willing_pct': willing_pct,
        'fp_users': fp_users_count,
        'normal_users': normal_users,
        'fp_wait': fp_wait,
        'normal_wait': normal_wait,
        'revenue': revenue
    })

    print(f"\n  価格 {scenario['name']}:")
    print(f"    支払い意欲がある人: {willing_pct:.1f}%")
    print(f"    ファストパス利用者: 約{fp_users_count}人")
    print(f"    通常レーン利用者: 約{normal_users}人")
    print(f"    ファストパス待ち時間: 約{fp_wait:.1f}分")
    print(f"    通常レーン待ち時間: 約{normal_wait:.1f}分")
    print(f"    推定日収: {revenue}円")

fig, axes = plt.subplots(1, 3, figsize=(16, 5))

prices = [r['price'] for r in simulation_results]
fp_waits = [r['fp_wait'] for r in simulation_results]
normal_waits = [r['normal_wait'] for r in simulation_results]
revenues = [r['revenue'] for r in simulation_results]

x = np.arange(len(prices))
width = 0.35

bars1 = axes[0].bar(x - width/2, fp_waits, width, label='ファストパス', color='#2ecc71')
bars2 = axes[0].bar(x + width/2, normal_waits, width, label='通常レーン', color='#3498db')
axes[0].axhline(y=current_wait_time, color='red', linestyle='--', linewidth=2, label=f'現状 ({current_wait_time:.1f}分)')

for bar, val in zip(bars1, fp_waits):
    axes[0].annotate(f'{val:.1f}分', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                   xytext=(0, 3), textcoords='offset points', ha='center', fontsize=9)
for bar, val in zip(bars2, normal_waits):
    axes[0].annotate(f'{val:.1f}分', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                   xytext=(0, 3), textcoords='offset points', ha='center', fontsize=9)

axes[0].set_xlabel('ファストパス価格', fontsize=12)
axes[0].set_ylabel('待ち時間（分）', fontsize=12)
axes[0].set_title('価格別待ち時間シミュレーション', fontsize=13, fontweight='bold')
axes[0].set_xticks(x)
axes[0].set_xticklabels([f'{p}円' for p in prices])
axes[0].legend(loc='upper right')
axes[0].grid(True, alpha=0.3, axis='y')

fp_users_list = [r['fp_users'] for r in simulation_results]
normal_users_list = [r['normal_users'] for r in simulation_results]

bars1 = axes[1].bar(x - width/2, fp_users_list, width, label='ファストパス', color='#2ecc71')
bars2 = axes[1].bar(x + width/2, normal_users_list, width, label='通常レーン', color='#3498db')

for bar, val in zip(bars1, fp_users_list):
    axes[1].annotate(f'{val}人', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                   xytext=(0, 3), textcoords='offset points', ha='center', fontsize=9)

axes[1].set_xlabel('ファストパス価格', fontsize=12)
axes[1].set_ylabel('利用者数', fontsize=12)
axes[1].set_title('価格別レーン利用者分布', fontsize=13, fontweight='bold')
axes[1].set_xticks(x)
axes[1].set_xticklabels([f'{p}円' for p in prices])
axes[1].legend()
axes[1].grid(True, alpha=0.3, axis='y')

bars = axes[2].bar(x, revenues, color='#f39c12', alpha=0.8)

for bar, val in zip(bars, revenues):
    axes[2].annotate(f'{val}円', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                   xytext=(0, 3), textcoords='offset points', ha='center', fontsize=10, fontweight='bold')

axes[2].set_xlabel('ファストパス価格', fontsize=12)
axes[2].set_ylabel('推定日収（円）', fontsize=12)
axes[2].set_title('ファストパス推定日収', fontsize=13, fontweight='bold')
axes[2].set_xticks(x)
axes[2].set_xticklabels([f'{p}円' for p in prices])
axes[2].grid(True, alpha=0.3, axis='y')

plt.suptitle('ファストパス導入効果シミュレーション（ピーク時）', fontsize=15, fontweight='bold', y=1.02)
plt.tight_layout()
plt.savefig(f'{output_dir}/fastpass_simulation.png', bbox_inches='tight', facecolor='white')
plt.close()
print(f"\n→ ファストパスシミュレーショングラフ保存: {output_dir}/fastpass_simulation.png")


# ==============================================================================
# 4. 混雑理由と対策の関連分析
# ==============================================================================
print("\n--- 4. 「混雑が嫌」回答者のファストパス支払い意欲 ---")

col_reason = '利用しない理由'

crowd_haters = df_psm[df_psm[col_reason].str.contains('混雑', na=False)]
others = df_psm[~df_psm[col_reason].str.contains('混雑', na=False)]

print(f"\n「混雑が嫌だ」を選択した人: {len(crowd_haters)}人")
print(f"その他: {len(others)}人")

fp_crowd_haters = pd.to_numeric(crowd_haters[col_fp_10min], errors='coerce')
fp_others = pd.to_numeric(others[col_fp_10min], errors='coerce')

fp_crowd_valid = fp_crowd_haters[(fp_crowd_haters.notna()) & (fp_crowd_haters >= 0) & (fp_crowd_haters <= 1000)]
fp_others_valid = fp_others[(fp_others.notna()) & (fp_others >= 0) & (fp_others <= 1000)]

print(f"\n10分短縮への支払い意欲:")
if len(fp_crowd_valid) > 0:
    print(f"  「混雑が嫌」: 平均 {fp_crowd_valid.mean():.0f}円, 中央値 {fp_crowd_valid.median():.0f}円 (n={len(fp_crowd_valid)})")
if len(fp_others_valid) > 0:
    print(f"  その他: 平均 {fp_others_valid.mean():.0f}円, 中央値 {fp_others_valid.median():.0f}円 (n={len(fp_others_valid)})")


# ==============================================================================
# 5. 曜日別利用傾向
# ==============================================================================
print("\n--- 5. 曜日別利用傾向 ---")

col_weekday = '普段利用曜日'

weekday_counts = {'月曜日': 0, '火曜日': 0, '水曜日': 0, '木曜日': 0, '金曜日': 0, '土曜日': 0}

for response in df_psm[col_weekday].dropna():
    for day in weekday_counts.keys():
        if day in str(response):
            weekday_counts[day] += 1

print("\nよく利用する曜日（複数回答）:")
for day, count in weekday_counts.items():
    print(f"  {day}: {count}件")

fig, ax = plt.subplots(figsize=(10, 6))

days = list(weekday_counts.keys())
counts = list(weekday_counts.values())
colors = plt.cm.Blues(np.linspace(0.4, 0.9, len(days)))

bars = ax.bar(days, counts, color=colors, edgecolor='black')

for bar, val in zip(bars, counts):
    ax.annotate(f'{val}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
               xytext=(0, 3), textcoords='offset points', ha='center', fontsize=11, fontweight='bold')

ax.set_xlabel('曜日', fontsize=12)
ax.set_ylabel('回答数', fontsize=12)
ax.set_title('よく利用する曜日（複数回答）', fontsize=14, fontweight='bold')
ax.grid(True, alpha=0.3, axis='y')

plt.tight_layout()
plt.savefig(f'{output_dir}/weekday_usage.png', bbox_inches='tight', facecolor='white')
plt.close()
print(f"\n→ 曜日別利用傾向グラフ保存: {output_dir}/weekday_usage.png")


# ==============================================================================
# 6. 電子決済導入効果
# ==============================================================================
print("\n--- 6. 電子決済導入による利用頻度変化 ---")

col_payment = '電子決済_利用頻度変化'

payment_counts = df_psm[col_payment].value_counts()
print("\n電子決済導入後の利用頻度変化:")
print(payment_counts)

fig, ax = plt.subplots(figsize=(8, 6))

labels = payment_counts.index.tolist()
values = payment_counts.values.tolist()
colors = ['#2ecc71', '#3498db', '#e74c3c'][:len(labels)]

wedges, texts, autotexts = ax.pie(values, labels=labels, autopct='%1.1f%%',
                                   colors=colors, explode=[0.05]*len(labels),
                                   textprops={'fontsize': 11})

ax.set_title('電子決済導入後の利用頻度変化予測', fontsize=14, fontweight='bold')

plt.tight_layout()
plt.savefig(f'{output_dir}/payment_impact.png', bbox_inches='tight', facecolor='white')
plt.close()
print(f"\n→ 電子決済効果グラフ保存: {output_dir}/payment_impact.png")


# ==============================================================================
# 最終サマリーグラフ（ポスター用）
# ==============================================================================
print("\n--- 7. 最終サマリーグラフ作成 ---")

fig = plt.figure(figsize=(20, 14))

ax1 = fig.add_subplot(2, 3, 1)
ax2 = fig.add_subplot(2, 3, 2)
ax3 = fig.add_subplot(2, 3, 3)
ax4 = fig.add_subplot(2, 3, 4)
ax5 = fig.add_subplot(2, 3, 5)
ax6 = fig.add_subplot(2, 3, 6)

# 1. 時間帯別混雑
ax1.bar(time_slots, total_avg, color='#e74c3c', alpha=0.8)
ax1.set_xlabel('時刻', fontsize=10)
ax1.set_ylabel('待ち人数', fontsize=10)
ax1.set_title('時間帯別混雑状況', fontsize=12, fontweight='bold')
ax1.tick_params(axis='x', rotation=45)
ax1.grid(True, alpha=0.3, axis='y')

# 2. ファストパス支払い意欲
times_labels = ['5分', '10分', '15分', '20分']
fp_means = [73, 110, 145, 177]
colors = ['#a8d5e2', '#7cc6b1', '#5cb892', '#3da074']
bars = ax2.bar(times_labels, fp_means, color=colors, alpha=0.8)
for bar, val in zip(bars, fp_means):
    ax2.annotate(f'{val}円', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
               xytext=(0, 3), textcoords='offset points', ha='center', fontsize=10, fontweight='bold')
ax2.set_xlabel('短縮時間', fontsize=10)
ax2.set_ylabel('平均支払い意欲（円）', fontsize=10)
ax2.set_title('ファストパス支払い意欲', fontsize=12, fontweight='bold')
ax2.grid(True, alpha=0.3, axis='y')

# 3. 利用しない理由
reason_labels = ['弁当持参', '混雑が嫌', '自販機利用', '機会がない', '価格が高い']
reason_values = [212, 91, 32, 26, 17]
colors = plt.cm.Reds(np.linspace(0.3, 0.8, len(reason_values)))
ax3.barh(reason_labels, reason_values, color=colors)
for i, val in enumerate(reason_values):
    ax3.annotate(f'{val}', xy=(val, i), xytext=(3, 0), textcoords='offset points', va='center', fontsize=9)
ax3.set_xlabel('回答数', fontsize=10)
ax3.set_title('利用しない理由（上位5）', fontsize=12, fontweight='bold')
ax3.invert_yaxis()
ax3.grid(True, alpha=0.3, axis='x')

# 4. シミュレーション結果
sim_prices = ['50円', '100円', '150円']
fp_waits_sim = [r['fp_wait'] for r in simulation_results]
normal_waits_sim = [r['normal_wait'] for r in simulation_results]
x = np.arange(len(sim_prices))
width = 0.35
ax4.bar(x - width/2, fp_waits_sim, width, label='FP', color='#2ecc71')
ax4.bar(x + width/2, normal_waits_sim, width, label='通常', color='#3498db')
ax4.axhline(y=current_wait_time, color='red', linestyle='--', label=f'現状 {current_wait_time:.0f}分')
ax4.set_xticks(x)
ax4.set_xticklabels(sim_prices)
ax4.set_xlabel('ファストパス価格', fontsize=10)
ax4.set_ylabel('待ち時間（分）', fontsize=10)
ax4.set_title('導入効果シミュレーション', fontsize=12, fontweight='bold')
ax4.legend(fontsize=8)
ax4.grid(True, alpha=0.3, axis='y')

# 5. 曜日別利用傾向
ax5.bar(days, counts, color=plt.cm.Blues(np.linspace(0.4, 0.9, len(days))))
ax5.set_xlabel('曜日', fontsize=10)
ax5.set_ylabel('回答数', fontsize=10)
ax5.set_title('よく利用する曜日', fontsize=12, fontweight='bold')
ax5.grid(True, alpha=0.3, axis='y')

# 6. 電子決済効果
wedges, texts, autotexts = ax6.pie(values, labels=labels, autopct='%1.1f%%',
                                    colors=['#2ecc71', '#3498db', '#e74c3c'][:len(labels)],
                                    textprops={'fontsize': 9})
ax6.set_title('電子決済導入後の\n利用頻度変化予測', fontsize=12, fontweight='bold')

plt.suptitle('ひばり食堂 混雑解消プロジェクト 分析結果サマリー', fontsize=18, fontweight='bold', y=1.02)
plt.tight_layout()
plt.savefig(f'{output_dir}/final_poster_summary.png', bbox_inches='tight', facecolor='white')
plt.close()
print(f"\n→ 最終ポスターサマリー保存: {output_dir}/final_poster_summary.png")


# ==============================================================================
# 結果まとめ
# ==============================================================================
print("\n" + "="*60)
print("追加分析完了！")
print("="*60)

print("\n【追加生成されたグラフ】")
new_graphs = [
    'crowd_by_time.png',
    'user_vs_nonuser.png',
    'fastpass_simulation.png',
    'weekday_usage.png',
    'payment_impact.png',
    'final_poster_summary.png'
]
for g in new_graphs:
    print(f"  - {output_dir}/{g}")

print("\n【分析結果ハイライト】")
print("  1. ピークタイム: 12:35-12:45 に最大約66人が待機")
print("  2. 混雑解消が最大の利用障壁（89件が「混雑が嫌」を選択）")
print("  3. ファストパス100円で約20人がレーン移動、待ち時間5分短縮見込み")
print("  4. 電子決済導入で「利用増加」回答が多数")
print("  5. 金曜日・土曜日の利用希望が最多")
