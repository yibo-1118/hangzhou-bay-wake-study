"""
步骤10: S0 全风况 AEP 仿真
72风向 × 23风速 = 876个非零风况, 显式扫参+手动风频加权
"""
import numpy as np
import pandas as pd
import json, os, sys, glob, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.core.turbine_library import TURBINE_REGISTRY
from py_wake.literature.gaussian_models import Bastankhah_PorteAgel_2014
from py_wake.site import UniformWeibullSite
from py_wake.wind_turbines import WindTurbines

os.makedirs('results/cluster_s0', exist_ok=True)
t0_total = time.time()

# ====== 1. 加载集群 ======
utm_dir = 'data/processed/unified_utm'
with open('data/processed/WT_tbl/farm_turbine_map.json', encoding='utf-8') as f:
    fm = json.load(f)

all_x, all_y, all_farm, all_wt = [], [], [], []
farm_names = []
farm_start = {}  # {farm: start_idx}

for fpath in sorted(glob.glob(f'{utm_dir}/*_UTM51N.csv')):
    df = pd.read_csv(fpath)
    farm = os.path.basename(fpath).replace('_UTM51N.csv', '')
    farm_names.append(farm)
    farm_start[farm] = len(all_x)
    info = fm[farm]
    lookup = {}
    for tname, rng, cnt in info['types']:
        if '~' in rng:
            s, e = rng.split('~')
            for tid in range(int(s), int(e)+1): lookup[tid] = tname
        else: lookup[int(rng)] = tname
    for i in range(len(df)):
        all_x.append(df['utmx'].iloc[i])
        all_y.append(df['utmy'].iloc[i])
        all_farm.append(farm)
        all_wt.append(TURBINE_REGISTRY[lookup[i+1]])

x_all = np.array(all_x); y_all = np.array(all_y)
farm_arr = np.array(all_farm)
n_total = len(x_all)
print(f"集群: {n_total}台, {len(farm_names)}风场")

wts = WindTurbines.from_WindTurbine_lst(all_wt)
type_arr = np.arange(n_total, dtype=int)

# ====== 2. 风资源 ======
with open('data/processed/wind_resource/weibull_params.json', encoding='utf-8') as f:
    wp = json.load(f)
site = UniformWeibullSite(p_wd=np.ones(72)/72, a=np.full(72, wp['A']), k=np.full(72, wp['k']), ti=0.08)
wfm = Bastankhah_PorteAgel_2014(site, wts, k=0.032455)

freq_df = pd.read_csv('data/processed/wind_resource/wind_freq_72x23.csv', index_col=0)
freq = freq_df.values
ws_c = np.array([float(c.split('-')[0])+0.5 for c in freq_df.columns])
wd_c = np.array([float(l.replace('°','')) for l in freq_df.index])

# ====== 3. 全风况扫参 ======
nonzero = freq > 0
idx_list = np.argwhere(nonzero)
n_cond = len(idx_list)
print(f"风况数: {n_cond}")

aep_per_turbine = np.zeros(n_total)
aep_per_farm = {f: 0.0 for f in farm_names}
total_ideal = 0.0
total_waked = 0.0

t_start = time.time()
for cond_i, (i_wd, i_ws) in enumerate(idx_list):
    wd_i = float(wd_c[i_wd])
    ws_i = float(ws_c[i_ws])
    prob = float(freq[i_wd, i_ws])

    sim = wfm(x_all, y_all, wd=wd_i, ws=ws_i, type=type_arr)
    power = sim.Power.values.squeeze()
    ideal = np.array([wt.power(ws_i) for wt in all_wt])

    aep_per_turbine += power * prob * 8760
    total_ideal += ideal.sum() * prob
    total_waked += power.sum() * prob

    # 按风场累加
    for fname in farm_names:
        mask = farm_arr == fname
        aep_per_farm[fname] += power[mask].sum() * prob * 8760

    if (cond_i + 1) % 200 == 0:
        elapsed = time.time() - t_start
        eta = elapsed / (cond_i + 1) * (n_cond - cond_i - 1)
        print(f"  进度: {cond_i+1}/{n_cond} ({elapsed:.0f}s, ETA {eta:.0f}s)")

elapsed = time.time() - t_start
print(f"  仿真完成! 耗时: {elapsed:.0f}s ({elapsed/60:.1f} min)")

# ====== 4. 结果汇总 ======
aep_gwh = aep_per_turbine.sum() / 1e9
wake_eff = total_waked / total_ideal * 100
total_ideal_gwh = total_ideal * 8760 / 1e9

print(f"\n===== S0 集群 AEP =====")
print(f"  集群 AEP: {aep_gwh:.2f} GWh")
print(f"  理想 AEP (无尾流): {total_ideal_gwh:.1f} GWh")
print(f"  尾流效率: {wake_eff:.1f}%")
print(f"  尾流损失: {100-wake_eff:.1f}%")

# 按风场
print(f"\n  各风场 AEP (GWh):")
for fname in farm_names:
    aep_f = aep_per_farm[fname] / 1e9
    n_f = (farm_arr == fname).sum()
    # 理想AEP: 用装机容量粗略估算
    rated_mw = sum(all_wt[i].power(25.0) for i in range(n_total) if farm_arr[i] == fname) / 1e6
    print(f"    {fname}: {aep_f:.1f} GWh ({n_f}台, 装机{rated_mw:.0f}MW)")

# 排名
sorted_farms = sorted(farm_names, key=lambda f: aep_per_farm[f], reverse=True)
print(f"\n  AEP 排名:")
for i, fname in enumerate(sorted_farms):
    print(f"    {i+1}. {fname}: {aep_per_farm[fname]/1e9:.1f} GWh")

# ====== 5. 保存 ======
results = {
    'farm': 'S0集群',
    'n_turbines': n_total,
    'n_farms': len(farm_names),
    'n_conditions': n_cond,
    'aep_gwh': round(aep_gwh, 2),
    'ideal_aep_gwh': round(total_ideal_gwh, 1),
    'wake_efficiency_pct': round(wake_eff, 1),
    'wake_loss_pct': round(100 - wake_eff, 1),
    'elapsed_seconds': round(elapsed, 0),
    'per_farm_aep_gwh': {f: round(aep_per_farm[f]/1e9, 2) for f in farm_names},
}
with open('results/cluster_s0/s0_aep.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print(f"\n结果已保存: results/cluster_s0/s0_aep.json")
print(f"总耗时: {time.time()-t0_total:.0f}s")
