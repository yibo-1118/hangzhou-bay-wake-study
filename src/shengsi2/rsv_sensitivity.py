"""
RSW 风轮等效风速 对比测试
对比: RotorCenter(当前) vs WSPowerRotorAvg(CGIRotorAvg(7), alpha=3)
在嵊泗2号单场上, 比较WS_eff、功率和AEP的差异
"""
import numpy as np
import pandas as pd
import json, sys, os, warnings, time
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.core.turbine_library import TURBINE_REGISTRY
from py_wake.literature.gaussian_models import Bastankhah_PorteAgel_2014
from py_wake.site import UniformWeibullSite
from py_wake.wind_turbines import WindTurbines
from py_wake.rotor_avg_models.rotor_avg_model import WSPowerRotorAvg, CGIRotorAvg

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

# ====== 2. 风资源 ======
with open('data/processed/wind_resource/weibull_params.json', encoding='utf-8') as f:
    wp = json.load(f)
A, k = wp['A'], wp['k']

site = UniformWeibullSite(p_wd=np.ones(72)/72, a=np.full(72, A), k=np.full(72, k), ti=0.08)

# ====== 3. 两个模型 ======
wfm_center = Bastankhah_PorteAgel_2014(site, wts, k=0.032455)
wfm_rsv = Bastankhah_PorteAgel_2014(
    site, wts, k=0.032455,
    rotorAvgModel=WSPowerRotorAvg(CGIRotorAvg(7))
)

# ====== 4. 加载风频矩阵 ======
freq_df = pd.read_csv('data/processed/wind_resource/wind_freq_72x23.csv', index_col=0)
freq_matrix = freq_df.values
ws_cols = freq_df.columns.tolist()
ws_centers = np.array([float(c.split('-')[0]) + 0.5 for c in ws_cols])
wd_labels = freq_df.index.tolist()
wd_centers = np.array([float(l.replace('°', '')) for l in wd_labels])

# ====== 5. 选几个代表性风况做详细对比 ======
test_cases = [
    # (wd, ws, 描述)
    (0,   8.5,  'N风, 中速, 尾流影响中等'),
    (90,  8.5,  'E风, 中速, 尾流影响中等'),
    (180, 8.5,  'S风, 中速, 尾流影响中等'),
    (270, 8.5,  'W风, 中速, 尾流影响中等'),
    (270, 5.5,  'W风, 低速'),
    (270, 12.5, 'W风, 高速(近额定)'),
]

print("=" * 70)
print("RSW 对比测试: RotorCenter vs WSPowerRotorAvg(CGIRotorAvg(7))")
print(f"测试场: 嵊泗2号 ({n_turbs}台)")
print(f"尾流模型: Bastankhah_PorteAgel_2014, k=0.032455")
print("=" * 70)

# ====== 6. 单风况详细对比 ======
for wd, ws, desc in test_cases:
    print(f"\n{'='*70}")
    print(f"风况: wd={wd}°, ws={ws} m/s ({desc})")
    print(f"{'='*70}")

    t0 = time.time()
    sim_c = wfm_center(x, y, wd=wd, ws=ws, type=type_arr)
    t_center = time.time() - t0

    t0 = time.time()
    sim_r = wfm_rsv(x, y, wd=wd, ws=ws, type=type_arr)
    t_rsv = time.time() - t0

    ws_eff_c = sim_c.WS_eff.values.squeeze()
    ws_eff_r = sim_r.WS_eff.values.squeeze()
    power_c = sim_c.Power.values.squeeze() / 1000  # W -> kW
    power_r = sim_r.Power.values.squeeze() / 1000

    # 全场汇总
    ws_diff = ws_eff_r - ws_eff_c
    power_diff = power_r - power_c
    power_diff_pct = (power_r.sum() - power_c.sum()) / power_c.sum() * 100

    print(f"\n  全场汇总:")
    print(f"    总功率 (RotorCenter): {power_c.sum():.0f} kW")
    print(f"    总功率 (RSW):         {power_r.sum():.0f} kW")
    print(f"    差异:                 {power_r.sum() - power_c.sum():+.0f} kW ({power_diff_pct:+.2f}%)")
    print(f"  计算时间: RotorCenter={t_center:.3f}s, RSW={t_rsv:.3f}s (ratio={t_rsv/t_center:.1f}x)")

    # 前10台风机明细
    print(f"\n  前10台风机逐台对比 (kW):")
    print(f"  {'#':>4} {'RotorCenter':>12} {'RSW':>12} {'Diff':>10} {'Diff%':>8}")
    print(f"  {'-'*50}")
    for i in range(min(10, n_turbs)):
        print(f"  {i+1:>4} {power_c[i]:>12.0f} {power_r[i]:>12.0f} {power_diff[i]:>+10.0f} {power_diff[i]/power_c[i]*100 if power_c[i]>0 else 0:>+7.1f}%")

    # WS_eff 差异分布
    print(f"\n  WS_eff 差异分布 (全{len(ws_diff)}台):")
    print(f"    均值:  {ws_diff.mean():+.4f} m/s")
    print(f"    最大:  {ws_diff.max():+.4f} m/s")
    print(f"    最小:  {ws_diff.min():+.4f} m/s")
    print(f"    WS_eff>0的台数中差异>0.01 m/s: {(np.abs(ws_diff)>0.01).sum()} 台")

# ====== 7. 高分辨率的尾流流场切面对比 (选一个风向) ======
print(f"\n{'='*70}")
print("尾流流场横截面: x=2000m 处 WS_eff 垂向分布")
print(f"{'='*70}")

wd_test, ws_test = 270, 8.5
from py_wake.flow_map import HorizontalGrid

# 在 x=2000m 处沿 y 方向取点
sim_c = wfm_center(x, y, wd=wd_test, ws=ws_test, type=type_arr)
sim_r = wfm_rsv(x, y, wd=wd_test, ws=ws_test, type=type_arr)

fm_c = sim_c.flow_map(HorizontalGrid(x=np.linspace(x.min()-500, x.max()+500, 200),
                                       y=np.linspace(y.min()-1000, y.max()+1000, 200)))
fm_r = sim_r.flow_map(HorizontalGrid(x=np.linspace(x.min()-500, x.max()+500, 200),
                                       y=np.linspace(y.min()-1000, y.max()+1000, 200)))
ws_field_c = fm_c.WS_eff_xylk.values
ws_field_r = fm_r.WS_eff_xylk.values

print(f"  流场 WS_eff 均值: RotorCenter={ws_field_c.mean():.4f}, RSW={ws_field_r.mean():.4f}")
print(f"  流场 WS_eff 差异: {(ws_field_r - ws_field_c).mean():+.4f} m/s")
print(f"  流场最大差异点:   {(ws_field_r - ws_field_c).max():+.4f} m/s")

# ====== 8. 全年AEP对比 (用部分风况子集加速) ======
print(f"\n{'='*70}")
print("AEP 对比 (876个非零风况):")
print(f"{'='*70}")

nonzero_mask = freq_matrix > 0
nonzero_indices = np.argwhere(nonzero_mask)
print(f"风况数: {len(nonzero_indices)}")

aep_center = np.zeros(n_turbs)
aep_rsv = np.zeros(n_turbs)
total_power_ideal = 0.0
total_power_center = 0.0
total_power_rsv = 0.0

t_start = time.time()
for idx, (i_wd, i_ws) in enumerate(nonzero_indices):
    wd = float(wd_centers[i_wd])
    ws = float(ws_centers[i_ws])
    prob = float(freq_matrix[i_wd, i_ws])

    sim_c = wfm_center(x, y, wd=wd, ws=ws, type=type_arr)
    sim_r = wfm_rsv(x, y, wd=wd, ws=ws, type=type_arr)

    power_c = sim_c.Power.values.squeeze()
    power_r = sim_r.Power.values.squeeze()
    power_ideal = np.array([wt.power(ws) for wt in wt_list])

    aep_center += power_c * prob * 8760
    aep_rsv += power_r * prob * 8760
    total_power_ideal += power_ideal.sum() * prob
    total_power_center += power_c.sum() * prob
    total_power_rsv += power_r.sum() * prob

    if (idx + 1) % 300 == 0:
        elapsed = time.time() - t_start
        eta = elapsed / (idx + 1) * (len(nonzero_indices) - idx - 1)
        print(f"  进度: {idx+1}/{len(nonzero_indices)} (剩余 ~{eta:.0f}s)")

elapsed = time.time() - t_start
print(f"  完成! 总耗时: {elapsed:.0f}s ({elapsed/60:.1f} min)")

aep_c_total = aep_center.sum() / 1e9
aep_r_total = aep_rsv.sum() / 1e9
wake_eff_c = total_power_center / total_power_ideal * 100
wake_eff_r = total_power_rsv / total_power_ideal * 100

print(f"\n  {'指标':<25} {'RotorCenter':>15} {'RSW':>15} {'差异':>15}")
print(f"  {'-'*70}")
print(f"  {'AEP (GWh)':<25} {aep_c_total:>15.2f} {aep_r_total:>15.2f} {aep_r_total-aep_c_total:>+15.2f}")
print(f"  {'AEP 差异 (%)':<25} {'':>15} {'':>15} {(aep_r_total/aep_c_total-1)*100:>+15.2f}%")
print(f"  {'尾流效率 (%)':<25} {wake_eff_c:>15.1f} {wake_eff_r:>15.1f} {wake_eff_r-wake_eff_c:>+15.1f}")
print(f"  {'尾流损失 (%)':<25} {100-wake_eff_c:>15.1f} {100-wake_eff_r:>15.1f} {wake_eff_c-wake_eff_r:>+15.1f}")
print(f"  {'vs SCADA (%)':<25} {aep_c_total/1.3587*100:>15.1f} {aep_r_total/1.3587*100:>15.1f} {(aep_r_total-aep_c_total)/1.3587*100:>+15.2f}%")

# 分风机 AEP 差异最大的几台
aep_diff_per_turbine = (aep_rsv - aep_center) / 1e6  # MWh
top_diff_idx = np.argsort(np.abs(aep_diff_per_turbine))[::-1][:10]
print(f"\n  AEP 差异最大的10台风机 (MWh/年):")
print(f"  {'风机#':>5} {'RotorCenter':>12} {'RSW':>12} {'Diff':>10}")
print(f"  {'-'*45}")
for i in top_diff_idx:
    print(f"  {i+1:>5} {aep_center[i]/1e6:>12.1f} {aep_rsv[i]/1e6:>12.1f} {aep_diff_per_turbine[i]:>+10.1f}")

# ====== 9. 保存 ======
results = {
    'model': 'Bastankhah_PorteAgel_2014',
    'rsv_model': 'WSPowerRotorAvg(CGIRotorAvg(7), alpha=3)',
    'aep_center_gwh': round(aep_c_total, 2),
    'aep_rsv_gwh': round(aep_r_total, 2),
    'aep_diff_gwh': round(aep_r_total - aep_c_total, 2),
    'aep_diff_pct': round((aep_r_total / aep_c_total - 1) * 100, 4),
    'wake_efficiency_center_pct': round(wake_eff_c, 1),
    'wake_efficiency_rsv_pct': round(wake_eff_r, 1),
    'wake_loss_center_pct': round(100 - wake_eff_c, 1),
    'wake_loss_rsv_pct': round(100 - wake_eff_r, 1),
    'elapsed_seconds': round(elapsed, 0),
    'n_conditions': len(nonzero_indices),
}
with open('results/shengsi2/rsv_comparison.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print(f"\n结果已保存: results/shengsi2/rsv_comparison.json")
print("=" * 70)
