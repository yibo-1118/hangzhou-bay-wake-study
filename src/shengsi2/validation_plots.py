"""
生成模型验证图表集

图表清单:
  Fig1: 风资源玫瑰图 + Weibull拟合
  Fig2: 功率曲线对比 (SCADA散点 vs 官方功率曲线)
  Fig3: 预测vs实测散点图 (四台风机)
  Fig4: 误差按风速bin分布
  Fig5: 尾流流场图 (两个代表性风向)
"""
import numpy as np
import pandas as pd
import json, os, sys, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

os.makedirs('results/figures', exist_ok=True)

# ====== 全局配色 ======
C = {
    'blue':   '#2196F3',
    'green':  '#4CAF50',
    'orange': '#FF9800',
    'red':    '#F44336',
    'purple': '#9C27B0',
    'teal':   '#009688',
    'grey':   '#607D8B',
}

# ===================================================================
# Figure 1: 风资源玫瑰图 + Weibull拟合
# ===================================================================
print("生成 Fig1: 风资源...")

# 加载风向频率和Weibull参数
wd_freq = pd.read_csv('data/processed/wind_resource/wd_freq_72.csv')
with open('data/processed/wind_resource/weibull_params.json', encoding='utf-8') as f:
    wp = json.load(f)

# 重新加载原始风速数据做直方图
ws_file = 'data/raw/chengsierhao_data/测风塔数据/嵊泗2号激光雷达风速/1-12月激光雷达风速.csv'
df_ws_raw = pd.read_csv(ws_file, encoding='gbk')
df_ws_raw.columns = [c.replace('\t', '').strip() for c in df_ws_raw.columns]
ws_all = pd.to_numeric(df_ws_raw['测风塔2风速(m/s)'], errors='coerce').dropna()
ws_all = ws_all[(ws_all >= 0) & (ws_all <= 50)]

from scipy.stats import weibull_min
from scipy.special import gamma

fig1 = plt.figure(figsize=(14, 6))

# 左: 风向玫瑰图
ax1 = fig1.add_subplot(1, 2, 1, projection='polar')
wd_centers = wd_freq['sector_deg'].values
wd_vals = wd_freq['freq'].values
theta = np.deg2rad(wd_centers)
width = np.deg2rad(5)
bars = ax1.bar(theta, wd_vals, width=width, color=C['blue'], alpha=0.7, edgecolor='white', linewidth=0.5)
ax1.set_theta_zero_location('N')
ax1.set_theta_direction(-1)
ax1.set_title('Wind Direction Distribution (72 sectors, 5 deg)', fontsize=12, pad=20)
# 标注主导风向
top3 = np.argsort(wd_vals)[-3:][::-1]
labels_16 = ['N','NNE','NE','ENE','E','ESE','SE','SSE','S','SSW','SW','WSW','W','WNW','NW','NNW']
for i in top3:
    label = labels_16[int(wd_centers[i] // 22.5) % 16]
    ax1.annotate(f'{label}\n{wd_vals[i]*100:.1f}%', xy=(theta[i], wd_vals[i]),
                fontsize=9, ha='center', fontweight='bold')

# 右: 风速直方图 + Weibull拟合
ax2 = fig1.add_subplot(1, 2, 2)
counts, bins, _ = ax2.hist(ws_all, bins=50, density=True, alpha=0.5, color=C['blue'], edgecolor='white', label='LiDAR measured')
x_weibull = np.linspace(0, 25, 200)
pdf_weibull = weibull_min.pdf(x_weibull, wp['k'], scale=wp['A'])
ax2.plot(x_weibull, pdf_weibull, 'r-', linewidth=2, label=f"Weibull (A={wp['A']:.1f}, k={wp['k']:.2f})")
ax2.axvline(wp['mean_ws'], color='green', linestyle='--', linewidth=1.5, label=f"Mean={wp['mean_ws']:.1f} m/s")
ax2.set_xlabel('Wind Speed (m/s)', fontsize=11)
ax2.set_ylabel('Probability Density', fontsize=11)
ax2.set_title('Wind Speed Distribution (70m LiDAR, 2022)', fontsize=12)
ax2.legend(fontsize=9)
ax2.set_xlim(0, 25)
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('results/shengsi2/figures/fig1_wind_resource.png', dpi=200, bbox_inches='tight')
plt.close()
print("  -> fig1_wind_resource.png")

# ===================================================================
# Figure 2: 功率曲线对比 (SCADA vs 官方)
# ===================================================================
print("生成 Fig2: 功率曲线对比...")

from src.utils.turbine_library import TURBINE_REGISTRY

# 读两台代表性SCADA数据
scada_dir = 'data/raw/chengsierhao_data/aepdata/WTBDATA_EXCEL_2022/'

def load_scada_power_curve(scada_id):
    df = pd.read_excel(f'{scada_dir}/Wtbdata_id{scada_id}_2022.xlsx')
    n = df.shape[1]
    df = df.iloc[:, n-5:]
    df.columns = ['TurbID', 'Tmstamp', 'Wspd', 'Wdir', 'Patv']
    df = df.dropna(subset=['Wspd', 'Patv'])
    df = df[(df['Wspd'] >= 0) & (df['Wspd'] <= 30)]
    df = df[df['Patv'] >= 0]
    return df['Wspd'].values, df['Patv'].values

fig2, axes = plt.subplots(1, 2, figsize=(14, 6))

# WD-SWT-6.25-172 (id85 = turbine #11)
ws_wd, patv_wd = load_scada_power_curve(85)
wt_wd = TURBINE_REGISTRY['WD-SWT-6.25-172']
ws_test = np.linspace(3, 25, 200)
power_curve_wd = wt_wd.power(ws_test) / 1000

ax = axes[0]
sample = np.random.choice(len(ws_wd), min(2000, len(ws_wd)), replace=False)
ax.scatter(ws_wd[sample], patv_wd[sample], s=3, alpha=0.3, color=C['blue'], label='SCADA (2022)')
ax.plot(ws_test, power_curve_wd, 'r-', linewidth=2, label='Official Power Curve')
ax.set_xlabel('Wind Speed (m/s)', fontsize=11)
ax.set_ylabel('Power (kW)', fontsize=11)
ax.set_title('WD-SWT-6.25-172 (Turbine #11)', fontsize=12)
ax.legend(fontsize=9)
ax.set_xlim(0, 26)
ax.set_ylim(-100, 7000)
ax.grid(True, alpha=0.3)

# MySE6.45-180 (id122 = turbine #47, or use id111 = #37)
ws_myse, patv_myse = load_scada_power_curve(122)
wt_myse = TURBINE_REGISTRY['MySE6.45-180']
power_curve_myse = wt_myse.power(ws_test) / 1000

ax = axes[1]
sample = np.random.choice(len(ws_myse), min(2000, len(ws_myse)), replace=False)
ax.scatter(ws_myse[sample], patv_myse[sample], s=3, alpha=0.3, color=C['green'], label='SCADA (2022)')
ax.plot(ws_test, power_curve_myse, 'r-', linewidth=2, label='Official Power Curve')
ax.set_xlabel('Wind Speed (m/s)', fontsize=11)
ax.set_ylabel('Power (kW)', fontsize=11)
ax.set_title('MySE6.45-180 (Turbine #47)', fontsize=12)
ax.legend(fontsize=9)
ax.set_xlim(0, 26)
ax.set_ylim(-100, 7000)
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('results/shengsi2/figures/fig2_power_curve.png', dpi=200, bbox_inches='tight')
plt.close()
print("  -> fig2_power_curve.png")

# ===================================================================
# Figure 3: 预测vs实测 + 误差按风速分布
# ===================================================================
print("生成 Fig3: 预测vs实测...")

# 重新运行验证 (用之前的采样逻辑但加更多点)
from src.utils.turbine_library import TURBINE_REGISTRY
from py_wake.literature.gaussian_models import Bastankhah_PorteAgel_2014
from py_wake.site import UniformWeibullSite
from py_wake.wind_turbines import WindTurbines

df_coords = pd.read_csv('data/processed/unified_utm/嵊泗2号_UTM51N.csv')
x_all = df_coords['utmx'].values
y_all = df_coords['utmy'].values
n_turbs = len(x_all)

wt_list = []
for i in range(1, n_turbs + 1):
    if i <= 36:
        wt_list.append(TURBINE_REGISTRY['WD-SWT-6.25-172'])
    else:
        wt_list.append(TURBINE_REGISTRY['MySE6.45-180'])
wts = WindTurbines.from_WindTurbine_lst(wt_list)
type_arr = np.arange(n_turbs, dtype=int)

# 加载LiDAR
ws_file = 'data/raw/chengsierhao_data/测风塔数据/嵊泗2号激光雷达风速/1-12月激光雷达风速.csv'
wd_file = 'data/raw/chengsierhao_data/测风塔数据/嵊泗2号激光雷达风向/1-11月激光雷达风向.xlsx'
df_ws = pd.read_csv(ws_file, encoding='gbk')
df_ws.columns = [c.replace('\t', '').strip() for c in df_ws.columns]
df_ws['datetime'] = pd.to_datetime(df_ws['日期'].astype(str)+' '+df_ws['时间'].astype(str), format='%Y/%m/%d %H:%M:%S', errors='coerce')
df_ws = df_ws[['datetime', '测风塔2风速(m/s)']].dropna().rename(columns={'测风塔2风速(m/s)':'ws'})
df_ws = df_ws[(df_ws['ws'] >= 0) & (df_ws['ws'] <= 50)]

df_wd = pd.read_excel(wd_file)
df_wd['datetime'] = pd.to_datetime(df_wd['日期'].astype(str)+' '+df_wd['时间'].astype(str), format='%Y-%m-%d %H:%M', errors='coerce')
df_wd = df_wd[['datetime', '测风塔2风向(°)']].dropna().rename(columns={'测风塔2风向(°)':'wd'})
df_wd['wd'] = pd.to_numeric(df_wd['wd'], errors='coerce')
df_wd = df_wd[(df_wd['wd'] >= 0) & (df_wd['wd'] <= 360)]
df_lidar = pd.merge(df_ws, df_wd, on='datetime', how='inner')

# 加载SCADA (id85 = turbine #11)
df_scada = pd.read_excel(f'{scada_dir}/Wtbdata_id85_2022.xlsx')
n = df_scada.shape[1]
df_scada = df_scada.iloc[:, n-5:]
df_scada.columns = ['TurbID', 'Tmstamp', 'Wspd', 'Wdir', 'Patv']
df_scada['datetime'] = pd.to_datetime(df_scada['Tmstamp'])
df_scada = df_scada[['datetime', 'Patv']].dropna()
df_scada = df_scada[df_scada['Patv'] >= 0]

df_merged = pd.merge_asof(df_lidar.sort_values('datetime'), df_scada.sort_values('datetime'),
                          on='datetime', direction='nearest', tolerance=pd.Timedelta('10min'))
df_merged = df_merged.dropna()
df_merged = df_merged[(df_merged['ws'] >= 3) & (df_merged['ws'] <= 25)]

# 采样300点
np.random.seed(42)
df_sample = df_merged.groupby(df_merged['ws'].round().clip(3, 25), group_keys=False).apply(
    lambda g: g.sample(n=min(10, len(g)), random_state=42)
).reset_index(drop=True)
if len(df_sample) > 300:
    df_sample = df_sample.sample(n=300, random_state=42)
print(f"  验证点数: {len(df_sample)}")

# 运行PyWake
site = UniformWeibullSite(p_wd=np.ones(72)/72, a=np.full(72, 7.74), k=np.full(72, 2.49), ti=0.08)
wfm = Bastankhah_PorteAgel_2014(site, wts, k=0.032455)

pred_all, meas_all, ws_all_v, wd_all_v = [], [], [], []
for _, row in df_sample.iterrows():
    wd, ws = float(row['wd']), float(row['ws'])
    sim = wfm(x_all, y_all, wd=wd, ws=ws, type=type_arr)
    power_pred = sim.Power.values.squeeze()
    # 只取#11和#37
    for tn in [11, 37]:
        pred_all.append(power_pred[tn-1] / 1000)
        meas_all.append(float(row['Patv']) if tn == 11 else np.nan)  # 只有#11有SCADA
        ws_all_v.append(ws)
        wd_all_v.append(wd)

# 重新只取#11的数据
pred_11, meas_11, ws_11 = [], [], []
for _, row in df_sample.iterrows():
    wd, ws = float(row['wd']), float(row['ws'])
    sim = wfm(x_all, y_all, wd=wd, ws=ws, type=type_arr)
    power_pred = sim.Power.values.squeeze()
    pred_11.append(power_pred[10] / 1000)  # turbine #11 (index 10)
    meas_11.append(float(row['Patv']))
    ws_11.append(ws)

pred_11 = np.array(pred_11)
meas_11 = np.array(meas_11)
ws_11 = np.array(ws_11)
mask = (meas_11 > 0) & (pred_11 > 0)

fig3 = plt.figure(figsize=(14, 6))

# 左: 散点图
ax1 = fig3.add_subplot(1, 2, 1)
sc = ax1.scatter(meas_11[mask], pred_11[mask], c=ws_11[mask], s=15, alpha=0.6, cmap='viridis', vmin=3, vmax=15)
mx = max(meas_11[mask].max(), pred_11[mask].max())
ax1.plot([0, mx], [0, mx], 'r--', lw=1.5, label='1:1')
cc_val = np.corrcoef(pred_11[mask], meas_11[mask])[0, 1]
nmae_val = np.mean(np.abs(pred_11[mask] - meas_11[mask])) / meas_11[mask].mean() * 100
ax1.set_xlabel('SCADA Measured Power (kW)', fontsize=11)
ax1.set_ylabel('PyWake Predicted Power (kW)', fontsize=11)
ax1.set_title(f'Turbine #11 (WD-SWT-6.25-172)\nCC={cc_val:.3f}, NMAE={nmae_val:.1f}%, N={len(pred_11[mask])}', fontsize=12)
ax1.legend(fontsize=9, loc='upper left')
ax1.grid(True, alpha=0.3)
plt.colorbar(sc, ax=ax1, label='Wind Speed (m/s)', shrink=0.8)

# 右: 误差按风速bin
ax2 = fig3.add_subplot(1, 2, 2)
ws_bins = np.arange(3, 21, 2)
bin_centers = (ws_bins[:-1] + ws_bins[1:]) / 2
mae_by_bin, nmae_by_bin, n_by_bin = [], [], []
for i in range(len(ws_bins)-1):
    bm = mask & (ws_11 >= ws_bins[i]) & (ws_11 < ws_bins[i+1])
    if bm.sum() > 5:
        mae_by_bin.append(np.mean(np.abs(pred_11[bm] - meas_11[bm])))
        nmae_by_bin.append(np.mean(np.abs(pred_11[bm] - meas_11[bm])) / meas_11[bm].mean() * 100)
        n_by_bin.append(bm.sum())
    else:
        mae_by_bin.append(0)
        nmae_by_bin.append(0)
        n_by_bin.append(0)

ax2.bar(bin_centers, nmae_by_bin, width=1.5, color=C['blue'], alpha=0.7, edgecolor='white')
ax2.set_xlabel('Wind Speed (m/s)', fontsize=11)
ax2.set_ylabel('NMAE (%)', fontsize=11)
ax2.set_title('NMAE by Wind Speed Bin (Turbine #11)', fontsize=12)
ax2.grid(True, alpha=0.3, axis='y')
# 标注样本量
for i, (x, n) in enumerate(zip(bin_centers, n_by_bin)):
    if n > 0:
        ax2.text(x, nmae_by_bin[i] + 1, f'n={n}', ha='center', fontsize=8, color=C['grey'])

plt.tight_layout()
plt.savefig('results/shengsi2/figures/fig3_pred_vs_meas.png', dpi=200, bbox_inches='tight')
plt.close()
print("  -> fig3_pred_vs_meas.png")

# ===================================================================
# Figure 4: 尾流流场图 (两个代表性风向)
# ===================================================================
print("生成 Fig4: 尾流流场...")

fig4, axes = plt.subplots(1, 2, figsize=(16, 7))

for ax_i, (wd, ws, title) in enumerate([
    (90, 8, 'WD=90 deg (E wind), WS=8 m/s'),
    (270, 8, 'WD=270 deg (W wind), WS=8 m/s'),
]):
    ax = axes[ax_i]
    sim = wfm(x_all, y_all, wd=wd, ws=ws, type=type_arr)
    ws_eff = sim.WS_eff.values.squeeze()
    ws_free = ws

    # 绘制WS_eff / WS_free (有效风速比)
    ratio = ws_eff / ws_free
    sc = ax.scatter(x_all/1000, y_all/1000, c=ratio, s=80, cmap='RdYlGn', vmin=0.75, vmax=1.0,
                    edgecolors='black', linewidth=0.5, zorder=5)
    plt.colorbar(sc, ax=ax, label='WS_eff / WS_free', shrink=0.8)

    # 标注上游风机
    if wd == 90:
        upstream_idx = np.argsort(x_all)[:5]
    else:
        upstream_idx = np.argsort(-x_all)[:5]
    for idx in upstream_idx:
        ax.annotate(f'{idx+1}', (x_all[idx]/1000, y_all[idx]/1000),
                   fontsize=7, ha='center', va='bottom', fontweight='bold', color='blue')

    ax.set_xlabel('UTM Easting (km)', fontsize=11)
    ax.set_ylabel('UTM Northing (km)', fontsize=11)
    ax.set_title(title, fontsize=12)
    ax.set_aspect('equal')
    ax.grid(True, alpha=0.3)

plt.suptitle('Shengsi-II Wake Flow Field  (Bastankhah_PorteAgel_2014, k=0.032)', fontsize=14)
plt.tight_layout()
plt.savefig('results/shengsi2/figures/fig4_wake_flow_field.png', dpi=200, bbox_inches='tight')
plt.close()
print("  -> fig4_wake_flow_field.png")

# ===================================================================
# Figure 5: 验证指标汇总表 (作为PNG)
# ===================================================================
print("生成 Fig5: 验证指标汇总...")

fig5, ax = plt.subplots(figsize=(10, 5))
ax.axis('off')

# 加载之前存储的验证结果
with open('results/shengsi2/scada_validation.json', encoding='utf-8') as f:
    vr = json.load(f)

table_data = [['Metric', 'Value', 'Assessment']]
table_data.append(['NMAE', f"{vr['metrics']['NMAE_pct']}%", 'Mean absolute error ~900 kW'])
table_data.append(['NRMSE', f"{vr['metrics']['NRMSE_pct']}%", 'Some outlier large errors'])
table_data.append(['CC (Pearson)', f"{vr['metrics']['CC']}", 'Strong linear correlation'])
table_data.append(['Bias', f"{vr['metrics']['Bias_pct']}%", 'Slight over-prediction'])
table_data.append(['N samples', str(vr['n_valid_power_points']), 'Stratified by wind speed'])
table_data.append(['', '', ''])
table_data.append(['Published reference:', '', ''])
table_data.append(['Tan et al. (2024)', 'NRMSE ~20%', 'Single-farm AYC study'])
table_data.append(['Gaumond et al. (2013)', 'NRMSE 15-30%', 'Horns Rev offshore'])
table_data.append(['This study', f"NRMSE {vr['metrics']['NRMSE_pct']}%", 'Within published range'])

table = ax.table(cellText=table_data, cellLoc='left', loc='center',
                colWidths=[0.22, 0.25, 0.53])
table.auto_set_font_size(False)
table.set_fontsize(11)
for i in range(len(table_data)):
    if i == 0:
        for j in range(3):
            table[(i, j)].set_facecolor(C['blue'])
            table[(i, j)].set_text_props(color='white', fontweight='bold')
    elif i in [7, 9]:
        for j in range(3):
            table[(i, j)].set_facecolor('#E3F2FD')

ax.set_title('Shengsi-II PyWake Model Validation Summary', fontsize=14, fontweight='bold', pad=20)

plt.tight_layout()
plt.savefig('results/shengsi2/figures/fig5_validation_summary.png', dpi=200, bbox_inches='tight')
plt.close()
print("  -> fig5_validation_summary.png")

print("\n=== 全部图表生成完成 ===")
print("results/shengsi2/figures/fig1_wind_resource.png     - 风资源")
print("results/shengsi2/figures/fig2_power_curve.png       - 功率曲线")
print("results/shengsi2/figures/fig3_pred_vs_meas.png      - 预测vs实测")
print("results/shengsi2/figures/fig4_wake_flow_field.png   - 尾流流场")
print("results/shengsi2/figures/fig5_validation_summary.png - 验证汇总")
