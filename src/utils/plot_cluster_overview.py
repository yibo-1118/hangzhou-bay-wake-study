"""
生成杭州湾风电场集群布局总览图
"""
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')

# ====== 配置中文字体 ======
matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Noto Sans SC']
matplotlib.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

import glob
import os

output_dir = 'data/processed/unified_utm'
files = sorted(glob.glob(os.path.join(output_dir, '*_UTM51N.csv')))

fig, ax = plt.subplots(figsize=(15, 11))
colors = plt.cm.tab20.colors

for i, f in enumerate(files):
    df = pd.read_csv(f)
    farm_name = df['farm'].iloc[0]
    color = colors[i % len(colors)]
    ax.scatter(df['utmx'] / 1000, df['utmy'] / 1000,
               s=12, color=color,
               label=f"{farm_name} ({len(df)}台)",
               edgecolors='black', linewidth=0.2)

ax.set_xlabel('UTM Easting (km)', fontsize=12)
ax.set_ylabel('UTM Northing (km)', fontsize=12)
ax.set_title('杭州湾风电场集群布局总览 (12风场, 513台风机)', fontsize=14)
ax.legend(bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=9)
ax.set_aspect('equal')
ax.grid(True, alpha=0.3)
plt.tight_layout()

os.makedirs('results/figures', exist_ok=True)
plt.savefig('results/figures/cluster_overview.png', dpi=200, bbox_inches='tight')
print("布局图已保存: results/figures/cluster_overview.png")

# 打印坐标表
print(f"\n{'风场':<12} {'台数':>5}  {'UTM X范围 (km)':>24}  {'UTM Y范围 (km)':>24}")
print("-" * 75)
for f in sorted(files):
    df = pd.read_csv(f)
    name = df['farm'].iloc[0]
    xr = f"{df['utmx'].min()/1000:.1f} - {df['utmx'].max()/1000:.1f}"
    yr = f"{df['utmy'].min()/1000:.1f} - {df['utmy'].max()/1000:.1f}"
    print(f"{name:<12} {len(df):>5}  {xr:>24}  {yr:>24}")
