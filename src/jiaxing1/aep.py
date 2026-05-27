"""
步骤8: 嘉兴1号单场 AEP 验证

74台风机, 4种机型混合(SWT-4.0-146, H171-6.2MW, XE148-4000)
缺自由来流时间序列(LiDAR), 仅做AEP汇总对比
风资源: 复用嵊泗2号风频矩阵(同在杭州湾, ~30km距离)
"""
import numpy as np
import pandas as pd
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.core.turbine_library import TURBINE_REGISTRY
from py_wake.literature.gaussian_models import Bastankhah_PorteAgel_2014
from py_wake.site import UniformWeibullSite
from py_wake.wind_turbines import WindTurbines

os.makedirs('results/jiaxing1', exist_ok=True)
t0 = time.time()

# ====== 1. 加载坐标和机型 ======
df = pd.read_csv('data/processed/unified_utm/嘉兴1号_UTM51N.csv')
x = df['utmx'].values; y = df['utmy'].values
n = len(x)

# 机型分配 (来自farm_turbine_map.json)
with open('data/processed/WT_tbl/farm_turbine_map.json', encoding='utf-8') as f:
    fm = json.load(f)
info = fm['嘉兴1号']
lookup = {}
for tname, rng, cnt in info['types']:
    if '~' in rng:
        s, e = rng.split('~')
        for tid in range(int(s), int(e)+1): lookup[tid] = tname
    else: lookup[int(rng)] = tname

wt_list = [TURBINE_REGISTRY[lookup[i+1]] for i in range(n)]
wts = WindTurbines.from_WindTurbine_lst(wt_list)
type_arr = np.arange(n, dtype=int)

# 统计
from collections import Counter
tc = Counter(lookup.values())
print(f"嘉兴1号: {n}台, 机型: {dict(tc)}")

# ====== 2. 风资源 (复用嵊泗2号) ======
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

aep_per_turbine = np.zeros(n)
aep_per_type = {t: 0.0 for t in tc}
total_ideal = 0.0; total_waked = 0.0

for cond_i, (i_wd, i_ws) in enumerate(idx_list):
    wd_i = float(wd_c[i_wd]); ws_i = float(ws_c[i_ws])
    prob = float(freq[i_wd, i_ws])

    sim = wfm(x, y, wd=wd_i, ws=ws_i, type=type_arr)
    power = sim.Power.values.squeeze()
    ideal = np.array([wt.power(ws_i) for wt in wt_list])

    aep_per_turbine += power * prob * 8760
    total_ideal += ideal.sum() * prob
    total_waked += power.sum() * prob

    # 按机型累加
    for i in range(n):
        aep_per_type[lookup[i+1]] += power[i] * prob * 8760

    if (cond_i + 1) % 300 == 0:
        elapsed = time.time() - t0
        eta = elapsed / (cond_i + 1) * (n_cond - cond_i - 1)
        print(f"  进度: {cond_i+1}/{n_cond} ({elapsed:.0f}s, ETA {eta:.0f}s)")

# ====== 4. 结果 ======
aep_gwh = aep_per_turbine.sum() / 1e9
wake_eff = total_waked / total_ideal * 100
rated_mw = sum(wt.power(25.0) for tname in tc for _ in range(tc[tname]) for wt in [TURBINE_REGISTRY[tname]]) / 1e6
# Actually compute rated from the actual turbine types
rated_mw_real = 34*4.0 + 2*6.2 + 38*4.0  # 300 MW per documentation eflh = aep_gwh * 1000 / rated_mw_real

print(f"\n===== 嘉兴1号 AEP =====")
print(f"  AEP: {aep_gwh:.2f} GWh")
print(f"  尾流效率: {wake_eff:.1f}%")
print(f"  尾流损失: {100-wake_eff:.1f}%")
print(f"  装机: {rated_mw_real:.0f} MW (34×4.0 + 2×6.2 + 38×4.0)")
print(f"  等效满发: {aep_gwh*1000/rated_mw_real:.0f} h")

print(f"\n  各机型 AEP:")
for tname in ['SWT-4.0-146', 'H171-6.2MW', 'XE148-4000']:
    if tname in aep_per_type:
        n_t = tc[tname]
        aep_t = aep_per_type[tname] / 1e9
        print(f"    {tname}: {aep_t:.1f} GWh ({n_t}台, {aep_t/n_t*1000:.0f} MWh/台)")

# ====== 5. 与嵊泗2号对比 ======
print(f"\n  与嵊泗2号对比:")
print(f"    嵊泗2号: 装机399MW, AEP=1165.33 GWh, EFLH=2920h")
print(f"    嘉兴1号: 装机300MW, AEP={aep_gwh:.1f} GWh, EFLH={aep_gwh*1000/rated_mw_real:.0f}h")

# ====== 6. 保存 ======
results = {
    'farm': '嘉兴1号',
    'n_turbines': n,
    'rated_mw': rated_mw_real,
    'aep_gwh': round(aep_gwh, 2),
    'wake_efficiency_pct': round(wake_eff, 1),
    'wake_loss_pct': round(100 - wake_eff, 1),
    'eflh': round(aep_gwh * 1000 / rated_mw_real, 0),
    'per_type_aep_gwh': {t: round(aep_per_type[t]/1e9, 2) for t in aep_per_type},
    'wind_source': '嵊泗2号LiDAR风频矩阵',
    'note': '缺自由来流时间序列, 仅AEP汇总对比',
}
with open('results/jiaxing1/aep.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print(f"\n结果已保存: results/jiaxing1/aep.json")
print(f"耗时: {time.time()-t0:.0f}s")
