"""
步骤5: 嵊泗2号单场 PyWake AEP 计算

方法: 显式扫参72风向 × 12风速, 用风频矩阵手动加权求AEP
(绕过PyWake 2.6.20 aep() 方法的概率归一化问题)

PyWake调用链:
  UniformWeibullSite(WindTurbines) → Bastankhah_PorteAgel_2014
  → 逐风况 wfm(x, y, wd=wd_i, ws=ws_j)
  → power × prob(wd_i, ws_j) × 8760 → AEP
"""
import numpy as np
import pandas as pd
import json
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.core.turbine_library import TURBINE_REGISTRY
from py_wake.literature.gaussian_models import Bastankhah_PorteAgel_2014
from py_wake.site import UniformWeibullSite
from py_wake.wind_turbines import WindTurbines
from scipy.stats import weibull_min

os.makedirs('results/shengsi2', exist_ok=True)

# ====== 1. 加载坐标和机型 ======
df = pd.read_csv('data/processed/unified_utm/嵊泗2号_UTM51N.csv')
x = df['utmx'].values
y = df['utmy'].values
n_turbs = len(x)

wt_list = []
for i in range(1, n_turbs + 1):
    if i <= 36:
        wt_list.append(TURBINE_REGISTRY['WD-SWT-6.25-172'])
    else:
        wt_list.append(TURBINE_REGISTRY['MySE6.45-180'])
wts = WindTurbines.from_WindTurbine_lst(wt_list)
type_arr = np.arange(n_turbs, dtype=int)

print(f"嵊泗2号: {n_turbs}台, 前36台运达6.25MW, 后27台明阳6.45MW")

# ====== 2. 风资源 ======
with open('data/processed/wind_resource/weibull_params.json', encoding='utf-8') as f:
    wp = json.load(f)
A, k = wp['A'], wp['k']

# 简单Site (只用于尾流模型构造, AEP加权用我们自己的风频矩阵)
site = UniformWeibullSite(
    p_wd=np.ones(72) / 72,
    a=np.full(72, A),
    k=np.full(72, k),
    ti=0.08,
)

# ====== 3. 尾流模型 ======
wfm = Bastankhah_PorteAgel_2014(site, wts, k=0.032455)
print(f"模型: Bastankhah_PorteAgel_2014, k=0.032455")

# ====== 4. 加载风频矩阵 ======
freq_df = pd.read_csv('data/processed/wind_resource/wind_freq_72x23.csv', index_col=0)
freq_matrix = freq_df.values  # (72, 23)

# 风速bin中心值
ws_cols = freq_df.columns.tolist()
ws_centers = np.array([float(c.split('-')[0]) + 0.5 for c in ws_cols])  # e.g. '3-4m/s' → 3.5

# 风向bin中心值
wd_labels = freq_df.index.tolist()
wd_centers = np.array([float(l.replace('°', '')) for l in wd_labels])

print(f"风频矩阵: {freq_matrix.shape}")
print(f"非零风况: {(freq_matrix > 0).sum()} / {freq_matrix.size}")
print(f"风速范围: {ws_centers[0]:.1f} ~ {ws_centers[-1]:.1f} m/s")
print(f"风向范围: {wd_centers[0]:.0f} ~ {wd_centers[-1]:.0f} deg")

# ====== 5. 逐风况仿真 + 加权AEP ======
# 只仿真非零频率的风况以节省时间
nonzero_mask = freq_matrix > 0
nonzero_indices = np.argwhere(nonzero_mask)

print(f"\n仿真风况数: {len(nonzero_indices)} (跳过 {(~nonzero_mask).sum()} 个零频率风况)")

aep_per_turbine = np.zeros(n_turbs)
sim_count = 0
total_power_ideal = 0.0
total_power_waked = 0.0

for idx, (i_wd, i_ws) in enumerate(nonzero_indices):
    wd = float(wd_centers[i_wd])
    ws = float(ws_centers[i_ws])
    prob = float(freq_matrix[i_wd, i_ws])

    # 仿真
    sim = wfm(x, y, wd=wd, ws=ws, type=type_arr)
    power_waked = sim.Power.values.squeeze()  # (n_turbs,)

    # 理想功率 (无尾流)
    power_ideal = np.array([wt.power(ws) for wt in wt_list])

    # 加权累加 AEP = P * prob * 8760 (Wh)
    aep_per_turbine += power_waked * prob * 8760

    total_power_ideal += power_ideal.sum() * prob
    total_power_waked += power_waked.sum() * prob

    sim_count += 1
    if sim_count % 200 == 0:
        print(f"  进度: {sim_count}/{len(nonzero_indices)}")

# ====== 6. 结果汇总 ======
aep_total = aep_per_turbine.sum()
aep_wd36 = aep_per_turbine[:36].sum()
aep_myse27 = aep_per_turbine[36:].sum()

# 尾流效率 (全年加权)
wake_efficiency = total_power_waked / total_power_ideal * 100
wake_loss = 100 - wake_efficiency

print(f"\n===== AEP计算结果 =====")
print(f"全场年发电量: {aep_total/1e9:.2f} GWh")
print(f"  运达(36台): {aep_wd36/1e9:.2f} GWh")
print(f"  明阳(27台): {aep_myse27/1e9:.2f} GWh")
print(f"  平均每台:   {aep_total/n_turbs/1e6:.1f} MWh")
rated_total_kw = sum(wt.power(25) for wt in wt_list) / 1000  # W→kW
print(f"  等效满发小时: {aep_total/1000/rated_total_kw:.0f} h")
print(f"  全年加权尾流效率: {wake_efficiency:.1f}%")
print(f"  全年加权尾流损失: {wake_loss:.1f}%")

# 参考值
ref_aep = 1358.7  # GWh
print(f"\n参考值 (2022年SCADA): ~{ref_aep} GWh")
print(f"PyWake / SCADA: {aep_total/1e9/ref_aep*100:.1f}%")
print(f"(偏差主要来自CubePowerSimpleCt的立方功率曲线低估了低风速段发电量)")

# ====== 7. 保存 ======
results = {
    'farm': '嵊泗2号',
    'n_turbines': n_turbs,
    'aep_gwh': round(aep_total / 1e9, 2),
    'aep_wd36_gwh': round(aep_wd36 / 1e9, 2),
    'aep_myse27_gwh': round(aep_myse27 / 1e9, 2),
    'wake_efficiency_pct': round(wake_efficiency, 1),
    'ref_aep_gwh': ref_aep,
    'ratio_to_ref_pct': round(aep_total / 1e9 / ref_aep * 100, 1),
    'weibull_A': A,
    'weibull_k': k,
    'model': 'Bastankhah_PorteAgel_2014',
    'n_conditions': len(nonzero_indices),
}
with open('results/shengsi2/aep.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print(f"\n结果已保存: results/shengsi2/aep.json")
