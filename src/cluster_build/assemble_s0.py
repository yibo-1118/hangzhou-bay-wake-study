"""
步骤7: 组装14风场完整集群布局 S0

1. 加载14个UTM坐标文件, 拼接为统一 (x_all, y_all) 数组
2. 根据 farm_turbine_map.json 逐台分配机型
3. 验证布局无坐标重叠
4. 跑通单风况最小算例
"""
import numpy as np
import pandas as pd
import json, os, sys, glob
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.core.turbine_library import TURBINE_REGISTRY
from py_wake.literature.gaussian_models import Bastankhah_PorteAgel_2014
from py_wake.site import UniformWeibullSite
from py_wake.wind_turbines import WindTurbines

os.makedirs('results/cluster_s0', exist_ok=True)

# ====== 1. 加载所有风场坐标 ======
utm_dir = 'data/processed/unified_utm'
coord_files = sorted(glob.glob(os.path.join(utm_dir, '*_UTM51N.csv')))

all_x, all_y, all_farm_labels = [], [], []
farm_info = {}  # {farm_name: {'x': [...], 'y': [...], 'n': int}}

for fpath in coord_files:
    df = pd.read_csv(fpath)
    farm_name = os.path.basename(fpath).replace('_UTM51N.csv', '')
    x = df['utmx'].values
    y = df['utmy'].values
    all_x.extend(x)
    all_y.extend(y)
    all_farm_labels.extend([farm_name] * len(x))
    farm_info[farm_name] = {'x': x, 'y': y, 'n': len(x)}
    print(f"  {farm_name}: {len(x)}台, "
          f"x=[{x.min()/1000:.1f}, {x.max()/1000:.1f}]km, "
          f"y=[{y.min()/1000:.1f}, {y.max()/1000:.1f}]km")

x_all = np.array(all_x)
y_all = np.array(all_y)
farm_labels = np.array(all_farm_labels)
n_total = len(x_all)

print(f"\n集群总计: {n_total}台风机, {len(farm_info)}个风场")
print(f"空间范围: x=[{x_all.min()/1000:.1f}, {x_all.max()/1000:.1f}]km, "
      f"y=[{y_all.min()/1000:.1f}, {y_all.max()/1000:.1f}]km")

# ====== 2. 加载机型映射 ======
with open('data/processed/WT_tbl/farm_turbine_map.json', encoding='utf-8') as f:
    type_map = json.load(f)

# ====== 3. 逐台分配机型 ======
# farm_turbine_map.json中编号 = CSV中从上到下的行序 (turbine_id从1开始)

# 先为每个风场建立 "turbine_id -> type_name" 的查找表
farm_type_lookup = {}
for farm_name, info in type_map.items():
    lookup = {}
    for type_name, id_range, count in info['types']:
        if '~' in id_range:
            start, end = id_range.split('~')
            for tid in range(int(start), int(end) + 1):
                lookup[tid] = type_name
        else:
            lookup[int(id_range)] = type_name
    farm_type_lookup[farm_name] = lookup

# 逐台分配, 同时记录每台在当前风场内的编号
wt_list = []
type_stats = {}  # 统计各机型使用次数
farm_turbine_counter = {}  # 每个风场当前读到第几台

for i in range(n_total):
    farm = all_farm_labels[i]
    # 该风机在此风场内的编号 (从1开始)
    if farm not in farm_turbine_counter:
        farm_turbine_counter[farm] = 0
    farm_turbine_counter[farm] += 1
    tid = farm_turbine_counter[farm]

    lookup = farm_type_lookup.get(farm, {})
    type_name = lookup.get(tid)

    if type_name is None:
        print(f"  [WARN] {farm} #{tid}: 无机型映射!")
        type_name = 'SWT-4.0-146'  # fallback

    if type_name not in TURBINE_REGISTRY:
        print(f"  [ERROR] {farm} #{tid}: 机型 '{type_name}' 不在TURBINE_REGISTRY中!")
        raise KeyError(f"Missing turbine type: {type_name}")

    wt_list.append(TURBINE_REGISTRY[type_name])
    type_stats[type_name] = type_stats.get(type_name, 0) + 1

wts = WindTurbines.from_WindTurbine_lst(wt_list)

# from_WindTurbine_lst 为每台风机创建一个独立类型槽位
# type=i 即使用第 i 台风机的功率曲线
type_arr = np.arange(n_total, dtype=int)

print(f"\n机型分配完成 ({len(type_stats)}种):")
for tname, count in sorted(type_stats.items(), key=lambda x: -x[1]):
    print(f"  {tname}: {count}台")

# ====== 4. 检查坐标重叠 ======
# 检查是否有风机间距过近 (< 2*D_min ≈ 150m)
from scipy.spatial import KDTree
tree = KDTree(np.column_stack([x_all, y_all]))
min_dists, _ = tree.query(np.column_stack([x_all, y_all]), k=2)
min_dists = min_dists[:, 1]  # 排除自身

too_close = min_dists < 100  # 100m以内算异常
if too_close.any():
    print(f"\n[WARN] {too_close.sum()} 对风机间距 < 100m:")
    for i in np.where(too_close)[0][:5]:
        print(f"  {farm_labels[i]} #{i}: 最近距离 = {min_dists[i]:.0f}m")
else:
    print(f"\n坐标检查: 最近风机间距 {min_dists.min():.0f}m, 无重叠 [OK]")

# ====== 5. 风资源和模型 ======
with open('data/processed/wind_resource/weibull_params.json', encoding='utf-8') as f:
    wp = json.load(f)
A, k = wp['A'], wp['k']

site = UniformWeibullSite(p_wd=np.ones(72)/72, a=np.full(72, A), k=np.full(72, k), ti=0.08)
wfm = Bastankhah_PorteAgel_2014(site, wts, k=0.032455)

# ====== 6. 单风况测试 ======
print(f"\n===== 单风况测试 =====")
test_wd, test_ws = 270, 8.5
sim = wfm(x_all, y_all, wd=test_wd, ws=test_ws, type=type_arr)
power = sim.Power.values.squeeze() / 1e6  # W -> MW
ws_eff = sim.WS_eff.values.squeeze()

print(f"  风况: wd={test_wd}deg, ws={test_ws}m/s")
print(f"  集群总功率: {power.sum():.1f} MW")
print(f"  平均WS_eff: {ws_eff.mean():.2f} m/s")
print(f"  尾流效率: {ws_eff.mean()/test_ws*100:.1f}%")

# 理想功率 (无尾流)
power_ideal = np.array([wt.power(test_ws) for wt in wt_list]) / 1e6
print(f"  理想总功率: {power_ideal.sum():.1f} MW")
print(f"  尾流损失: {(1 - power.sum()/power_ideal.sum())*100:.1f}%")

# 按风场汇总
print(f"\n  各风场功率 (MW):")
farm_powers = {}
for i in range(n_total):
    f = farm_labels[i]
    farm_powers[f] = farm_powers.get(f, 0) + power[i]
for fname in sorted(farm_powers.keys()):
    n = farm_info[fname]['n']
    print(f"    {fname}: {farm_powers[fname]:.1f} MW ({n}台)")

# ====== 7. 保存集群布局摘要 ======
summary = {
    'n_turbines': n_total,
    'n_farms': len(farm_info),
    'farms': {k: {'n': v['n'], 'x_range': [float(v['x'].min()), float(v['x'].max())],
                  'y_range': [float(v['y'].min()), float(v['y'].max())]}
              for k, v in farm_info.items()},
    'turbine_types': type_stats,
    'spatial_extent_km': {
        'x': [float(x_all.min()/1000), float(x_all.max()/1000)],
        'y': [float(y_all.min()/1000), float(y_all.max()/1000)],
    },
    'test_case': {'wd': test_wd, 'ws': test_ws,
                  'power_mw': float(power.sum()),
                  'wake_efficiency_pct': float(ws_eff.mean()/test_ws*100)},
}
with open('results/cluster_s0/layout_summary.json', 'w', encoding='utf-8') as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)
print(f"\n布局摘要已保存: results/cluster_s0/layout_summary.json")
print("步骤7 集群S0组装完成!")
