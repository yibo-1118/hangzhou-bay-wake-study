"""
步骤6: 嵊泗2号 PyWake-SCADA 模型验证

方法:
  1. 加载LiDAR风速+风向时间序列 (自由来流)
  2. 加载SCADA数据 (选取4台代表性风机)
  3. 按时间戳合并
  4. 对合并后的每个时间点, 用LiDAR(wd,ws)作为来流运行PyWake
  5. 对比PyWake预测功率 vs SCADA实测功率
  6. 计算 NMAE, NRMSE, CC

注意:
  - SCADA的Wspd是机舱风速计数据(已受尾流影响), 不能作为来流
  - 必须使用LiDAR测风作为PyWake的入流条件
"""
import numpy as np
import pandas as pd
import json, sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.core.turbine_library import TURBINE_REGISTRY
from py_wake.literature.gaussian_models import Bastankhah_PorteAgel_2014
from py_wake.site import UniformWeibullSite
from py_wake.wind_turbines import WindTurbines

os.makedirs('results/shengsi2/figures', exist_ok=True)
os.makedirs('results/shengsi2', exist_ok=True)

# ====== 1. 加载嵊泗2号坐标和机型 ======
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

# ====== 2. 选取代表性风机 (SCADA文件ID对应关系) ======
# 参照数据使用说明: 风机编号 → SCADA ID 映射
# 11号风机 → id85 (前中场), 37号 → id111 (明阳区), 1号 → id75, 63号 → id137
# 选4台: 1号(前缘), 11号(前中场), 37号(后方明阳), 63号(末端)
selected = {
    1:  {'scada_id': 75,  'label': '#1 (front, WD)'},
    11: {'scada_id': 85,  'label': '#11 (mid, WD)'},
    37: {'scada_id': 111, 'label': '#37 (rear, MySE)'},
    63: {'scada_id': 137, 'label': '#63 (end, MySE)'},
}
print("选取风机:")
for tn, info in selected.items():
    print(f"  风机{info['label']}: SCADA id{info['scada_id']}")

# ====== 3. 加载LiDAR时间序列 ======
ws_file = 'data/raw/chengsierhao_data/测风塔数据/嵊泗2号激光雷达风速/1-12月激光雷达风速.csv'
wd_file = 'data/raw/chengsierhao_data/测风塔数据/嵊泗2号激光雷达风向/1-11月激光雷达风向.xlsx'

df_ws = pd.read_csv(ws_file, encoding='gbk')
df_ws.columns = [c.replace('\t', '').strip() for c in df_ws.columns]
df_ws['datetime'] = pd.to_datetime(
    df_ws['日期'].astype(str) + ' ' + df_ws['时间'].astype(str),
    format='%Y/%m/%d %H:%M:%S', errors='coerce')
df_ws = df_ws[['datetime', '测风塔2风速(m/s)']].dropna()
df_ws = df_ws.rename(columns={'测风塔2风速(m/s)': 'ws_lidar'})
df_ws = df_ws[(df_ws['ws_lidar'] >= 0) & (df_ws['ws_lidar'] <= 50)]

df_wd = pd.read_excel(wd_file)
df_wd['datetime'] = pd.to_datetime(
    df_wd['日期'].astype(str) + ' ' + df_wd['时间'].astype(str),
    format='%Y-%m-%d %H:%M', errors='coerce')
df_wd = df_wd[['datetime', '测风塔2风向(°)']].dropna()
df_wd = df_wd.rename(columns={'测风塔2风向(°)': 'wd_lidar'})
df_wd['wd_lidar'] = pd.to_numeric(df_wd['wd_lidar'], errors='coerce')
df_wd = df_wd[(df_wd['wd_lidar'] >= 0) & (df_wd['wd_lidar'] <= 360)]

# 合并LiDAR
df_lidar = pd.merge(df_ws, df_wd, on='datetime', how='inner')
print(f"\nLiDAR配对数据: {len(df_lidar)} 条")
print(f"时间: {df_lidar['datetime'].min()} ~ {df_lidar['datetime'].max()}")

# ====== 4. 加载SCADA数据 ======
scada_dir = 'data/raw/chengsierhao_data/aepdata/WTBDATA_EXCEL_2022/'
scada_data = {}

for tn, info in selected.items():
    sid = info['scada_id']
    fpath = f'{scada_dir}/Wtbdata_id{sid}_2022.xlsx'
    df = pd.read_excel(fpath)
    # SCADA文件列数不统一(6-9列), 但最后5列始终是 TurbID, Tmstamp, Wspd, Wdir, Patv
    n = df.shape[1]
    df = df.iloc[:, n-5:]  # 取最后5列
    df.columns = ['TurbID', 'Tmstamp', 'Wspd', 'Wdir', 'Patv']
    df['datetime'] = pd.to_datetime(df['Tmstamp'])
    df = df[['datetime', 'Patv']].copy()
    df = df.rename(columns={'Patv': f'P_scada_{tn}'})
    # 清洗
    df = df.dropna()
    df = df[df[f'P_scada_{tn}'] >= 0]  # 去除负功率(停机/故障)
    scada_data[tn] = df
    print(f"SCADA id{sid}: {len(df)} 有效记录")

# ====== 5. 合并 LiDAR + SCADA ======
# LiDAR是15min, SCADA是10min — 用nearest合并
df_valid = df_lidar.copy()
for tn in selected:
    df_valid = pd.merge_asof(
        df_valid.sort_values('datetime'),
        scada_data[tn].sort_values('datetime'),
        on='datetime', direction='nearest', tolerance=pd.Timedelta('10min')
    )

df_valid = df_valid.dropna()
print(f"\nLiDAR+SCADA合并: {len(df_valid)} 条")

# 只保留发电区间 (3-25 m/s)
df_valid = df_valid[(df_valid['ws_lidar'] >= 3) & (df_valid['ws_lidar'] <= 25)]
print(f"发电区间 (3-25 m/s): {len(df_valid)} 条")

# ====== 6. 采样验证点 ======
# 按风速分层随机采样500个点 (保证各风速段都有代表)
np.random.seed(42)
n_samples = min(500, len(df_valid))

# 分层: 按1 m/s bin分层
df_valid['ws_bin'] = df_valid['ws_lidar'].round().clip(3, 25)
samples_per_bin = max(1, n_samples // len(df_valid['ws_bin'].unique()))
sampled = []
for ws_bin, group in df_valid.groupby('ws_bin'):
    n = min(samples_per_bin, len(group))
    sampled.append(group.sample(n=n, random_state=42))
df_sample = pd.concat(sampled)
if len(df_sample) > n_samples:
    df_sample = df_sample.sample(n=n_samples, random_state=42)
df_sample = df_sample.sort_values('datetime')

print(f"\n采样 {len(df_sample)} 个验证点")
print(f"风速分布: {df_sample['ws_lidar'].min():.1f} ~ {df_sample['ws_lidar'].max():.1f} m/s")

# ====== 7. 构建PyWake模型 ======
site = UniformWeibullSite(p_wd=np.ones(72)/72, a=np.full(72, 7.74),
                          k=np.full(72, 2.49), ti=0.08)
wfm = Bastankhah_PorteAgel_2014(site, wts, k=0.032455)

# ====== 8. 逐点验证 ======
print(f"\n运行PyWake验证 ({len(df_sample)} 个时间点)...")

results = {tn: {'pred': [], 'meas': [], 'ws': [], 'wd': []} for tn in selected}

for idx, (_, row) in enumerate(df_sample.iterrows()):
    wd = float(row['wd_lidar'])
    ws = float(row['ws_lidar'])

    sim = wfm(x_all, y_all, wd=wd, ws=ws, type=type_arr)
    power_pred = sim.Power.values.squeeze()  # (63,) array, 单位W

    for tn in selected:
        # PyWake预测功率 (W → kW)
        p_pred = power_pred[tn - 1] / 1000  # 风机编号从1开始, 数组索引从0
        p_meas = float(row[f'P_scada_{tn}'])
        results[tn]['pred'].append(p_pred)
        results[tn]['meas'].append(p_meas)
        results[tn]['ws'].append(ws)
        results[tn]['wd'].append(wd)

    if (idx + 1) % 100 == 0:
        print(f"  进度: {idx+1}/{len(df_sample)}")

# ====== 9. 计算验证指标 ======
print(f"\n===== 验证结果 =====")
print(f"{'风机':<20} {'NMAE':>8} {'NRMSE':>8} {'CC':>8} {'Bias':>8} {'Mean Pred':>10} {'Mean Meas':>10}")
print("-" * 78)

all_pred = []
all_meas = []

for tn, info in selected.items():
    pred = np.array(results[tn]['pred'])
    meas = np.array(results[tn]['meas'])

    # 只算有发电的时段 (功率>0)
    mask = (meas > 0) & (pred > 0)
    p, m = pred[mask], meas[mask]

    mae = np.mean(np.abs(p - m))
    rmse = np.sqrt(np.mean((p - m)**2))
    nmae = mae / m.mean() * 100       # Normalized MAE (%)
    nrmse = rmse / m.mean() * 100     # Normalized RMSE (%)
    cc = np.corrcoef(p, m)[0, 1]      # Pearson CC
    bias = np.mean(p - m) / m.mean() * 100  # Bias (%)

    print(f"{info['label']:<20} {nmae:>7.1f}% {nrmse:>7.1f}% {cc:>7.3f} {bias:>7.1f}% {p.mean():>9.0f} kW {m.mean():>9.0f} kW")

    all_pred.extend(p)
    all_meas.extend(m)

# 全场汇总
all_pred = np.array(all_pred)
all_meas = np.array(all_meas)
mae_all = np.mean(np.abs(all_pred - all_meas))
rmse_all = np.sqrt(np.mean((all_pred - all_meas)**2))
nmae_all = mae_all / all_meas.mean() * 100
nrmse_all = rmse_all / all_meas.mean() * 100
cc_all = np.corrcoef(all_pred, all_meas)[0, 1]
bias_all = np.mean(all_pred - all_meas) / all_meas.mean() * 100

print("-" * 78)
print(f"{'ALL (4 turbines)':<20} {nmae_all:>7.1f}% {nrmse_all:>7.1f}% {cc_all:>7.3f} {bias_all:>7.1f}%")
print(f"\nN_valid_points: {len(all_pred)}")

# ====== 10. 散点图 ======
import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False
import matplotlib.pyplot as plt

fig, axes = plt.subplots(2, 2, figsize=(12, 11))
colors = ['#2196F3', '#4CAF50', '#FF9800', '#F44336']

for ax_i, (tn, info) in enumerate(selected.items()):
    ax = axes[ax_i // 2][ax_i % 2]
    pred = np.array(results[tn]['pred'])
    meas = np.array(results[tn]['meas'])
    mask = (meas > 0) & (pred > 0)
    p, m = pred[mask], meas[mask]
    ws_arr = np.array(results[tn]['ws'])[mask]

    scatter = ax.scatter(m, p, c=ws_arr, s=8, alpha=0.5, cmap='viridis', vmin=3, vmax=15)
    ax.plot([0, max(m.max(), p.max())], [0, max(m.max(), p.max())], 'r--', lw=1, label='1:1')
    ax.set_xlabel('SCADA Power (kW)')
    ax.set_ylabel('PyWake Power (kW)')
    ax.set_title(f"Turbine {info['label']}")
    ax.legend(loc='upper left', fontsize=8)
    ax.grid(True, alpha=0.3)

plt.colorbar(scatter, ax=axes, label='Wind Speed (m/s)', shrink=0.6)
plt.suptitle(f'Shengsi-II: PyWake vs SCADA\nNMAE={nmae_all:.1f}%, NRMSE={nrmse_all:.1f}%, CC={cc_all:.3f}',
             fontsize=14)
plt.tight_layout()
plt.savefig('results/shengsi2/figures/scada_validation_scatter.png', dpi=200)
print("\n散点图已保存: results/shengsi2/figures/scada_validation_scatter.png")

# ====== 11. 保存结果 ======
validation_results = {
    'n_samples': len(df_sample),
    'n_valid_power_points': int(len(all_pred)),
    'metrics': {
        'NMAE_pct': round(nmae_all, 1),
        'NRMSE_pct': round(nrmse_all, 1),
        'CC': round(cc_all, 3),
        'Bias_pct': round(bias_all, 1),
    },
    'per_turbine': {}
}
for tn, info in selected.items():
    pred = np.array(results[tn]['pred'])
    meas = np.array(results[tn]['meas'])
    mask = (meas > 0) & (pred > 0)
    p, m = pred[mask], meas[mask]
    validation_results['per_turbine'][str(tn)] = {
        'label': info['label'],
        'NMAE_pct': round(float(np.mean(np.abs(p - m)) / m.mean() * 100), 1),
        'NRMSE_pct': round(float(np.sqrt(np.mean((p - m)**2)) / m.mean() * 100), 1),
        'CC': round(float(np.corrcoef(p, m)[0, 1]), 3),
        'Bias_pct': round(float(np.mean(p - m) / m.mean() * 100), 1),
    }

with open('results/shengsi2/scada_validation.json', 'w', encoding='utf-8') as f:
    json.dump(validation_results, f, ensure_ascii=False, indent=2)
print("结果已保存: results/shengsi2/scada_validation.json")
