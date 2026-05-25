"""
步骤3: 机型库 — 所有风电机组的 PyWake WindTurbine 对象

数据来源:
  - 嘉兴1号: 技术协议 + 可研报告 (ρ=1.219 kg/m³)
  - 嵊泗2号: SCADA反推功率曲线
  - 其余机型: CubePowerSimpleCt 按额定功率自动生成

曲线类型:
  - PowerCtTabular(ws, power, ct): 有实测功率+Ct (XE148-4000, SWT-4.0-146)
  - CubePowerSimpleCt: 其余12种 (解析功率曲线 + 恒定Ct=8/9)
"""
import numpy as np

WS = np.arange(3.0, 25.5, 0.5)  # 45点: 3, 3.5, ..., 25 m/s

# ============================================================
# 嘉兴1号: 有实测功率+Ct的2种机型
# ============================================================

def make_XE148_4000():
    """湘电 XE148-4000, 4.0MW, D=149.6m, H=96.2m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular

    power = np.array([115.42, 198.12, 307.72, 451.58, 623.47, 832.16,
                      1081.48, 1374.03, 1718.24, 2111.60, 2565.60, 3064.66,
                      3535.95, 3841.58, 3975.28, 4000.00, 4000.00, 4000.00,
                      4000.00, 4000.00, 4000.00, 4000.00, 4000.00, 4000.00,
                      4000.00, 4000.00, 4000.00, 4000.00, 4000.00, 4000.00,
                      4000.00, 4000.00, 4000.00, 4000.00, 4000.00, 4000.00,
                      4000.00, 4000.00, 4000.00, 4000.00, 4000.00, 4000.00,
                      4000.00, 4000.00, 4000.00])
    ct = np.array([1.18199, 1.04171, 0.93896, 0.85802, 0.79067, 0.74915,
                    0.74949, 0.74916, 0.74947, 0.74953, 0.74938, 0.74975,
                    0.73162, 0.69564, 0.55072, 0.45030, 0.37934, 0.32486,
                    0.28179, 0.24673, 0.21772, 0.19342, 0.17282, 0.15523,
                    0.14011, 0.12701, 0.11559, 0.10561, 0.09677, 0.08896,
                    0.08203, 0.07587, 0.07035, 0.06540, 0.06091, 0.05688,
                    0.05322, 0.04989, 0.04686, 0.04409, 0.04156, 0.03924,
                    0.03711, 0.03515, 0.03335])
    return WindTurbine(
        name='XE148-4000', diameter=149.6, hub_height=96.2,
        powerCtFunction=PowerCtTabular(WS, power, 'kW', ct)
    )


def make_SWT_4_0_146():
    """上海电气 SWT-4.0-146, 4.0MW, D~146m, H~90m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular

    power = np.array([72, 143, 248, 381, 548, 754, 996, 1282, 1615, 1991,
                      2412, 2871, 3324, 3700, 3913, 3979, 4000, 4000, 4000,
                      4000, 4000, 4000, 4000, 4000, 4000, 4000, 4000, 4000,
                      4000, 4000, 4000, 4000, 4000, 4000, 4000, 4000, 4000,
                      4000, 4000, 4000, 4000, 4000, 4000, 4000, 4000])
    ct = np.array([1.120, 0.983, 0.878, 0.808, 0.808, 0.808, 0.808, 0.808,
                    0.808, 0.808, 0.808, 0.784, 0.742, 0.703, 0.666, 0.632,
                    0.556, 0.462, 0.394, 0.342, 0.300, 0.266, 0.237, 0.212,
                    0.191, 0.173, 0.157, 0.144, 0.132, 0.121, 0.112, 0.103,
                    0.096, 0.089, 0.083, 0.077, 0.073, 0.068, 0.064, 0.060,
                    0.057, 0.054, 0.051, 0.048, 0.046])
    return WindTurbine(
        name='SWT-4.0-146', diameter=146.0, hub_height=90.0,
        powerCtFunction=PowerCtTabular(WS, power, 'kW', ct)
    )


# ============================================================
# 嵊泗2号 — 2种机型 (功率+Ct从技术手册提取, 已升级为等级A)
# ============================================================

def _load_sheet_power_ct(sheet_name, ws_col, pwr_col, ct_col):
    """从风机类型.xlsx的指定sheet中提取功率和Ct数据, Pchip插值到标准WS网格"""
    import pandas as pd
    from scipy.interpolate import PchipInterpolator
    df = pd.read_excel('data/processed/WT_tbl/风机类型.xlsx', sheet_name=sheet_name)
    ws_raw = pd.to_numeric(df.iloc[:, ws_col], errors='coerce')
    power_raw = pd.to_numeric(df.iloc[:, pwr_col], errors='coerce')
    ct_raw = pd.to_numeric(df.iloc[:, ct_col], errors='coerce')
    data = pd.DataFrame({'ws': ws_raw, 'power': power_raw, 'ct': ct_raw}).dropna()
    # Pchip插值到标准WS网格 (45点: 3~25 m/s, 步长0.5)
    return (PchipInterpolator(data['ws'], data['power'])(WS),
            PchipInterpolator(data['ws'], data['ct'])(WS))


def make_WD_6_25_172():
    """运达 WD-SWT-6.25-172, 6.25MW, D=172m, H=110m — 功率✅ Ct✅"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    power, ct = _load_sheet_power_ct('WD-SWT-6.25-172', ws_col=4, pwr_col=5, ct_col=8)
    return WindTurbine(
        name='WD-SWT-6.25-172', diameter=172.0, hub_height=110.0,
        powerCtFunction=PowerCtTabular(WS, power, 'kW', ct)
    )


def make_MySE6_45_180():
    """明阳 MySE6.45-180, 6.45MW, D=178m, H=111m — 功率✅ Ct✅"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    power, ct = _load_sheet_power_ct('MySE6.45-180', ws_col=5, pwr_col=6, ct_col=7)
    return WindTurbine(
        name='MySE6.45-180', diameter=178.0, hub_height=111.0,
        powerCtFunction=PowerCtTabular(WS, power, 'kW', ct)
    )


# ============================================================
# 其余10种机型: CubePowerSimpleCt (解析功率曲线 + 恒定Ct=8/9)
# ============================================================

def _make_simple(name, rated_kw, diameter, hub_height, ws_rated=12.0):
    """CubePowerSimpleCt: 立方功率曲线 + 运行段Ct=8/9"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import CubePowerSimpleCt
    return WindTurbine(
        name=name, diameter=diameter, hub_height=hub_height,
        powerCtFunction=CubePowerSimpleCt(
            ws_cutin=3, ws_cutout=25, ws_rated=ws_rated,
            power_rated=rated_kw, power_unit='kW'
        )
    )


# ============================================================
# 注册表
# ============================================================

def build_registry():
    """构建完整机型注册表, 返回 dict[name] -> WindTurbine"""
    r = {}

    # --- 有实测功率+Ct (4种: 嘉兴2种 + 嵊泗2种) ---
    r['XE148-4000'] = make_XE148_4000()
    r['SWT-4.0-146'] = make_SWT_4_0_146()
    r['WD-SWT-6.25-172'] = make_WD_6_25_172()
    r['MySE6.45-180'] = make_MySE6_45_180()

    # --- 有实测功率, 缺Ct → CubePowerSimpleCt (2种) ---
    r['DF-7MW'] = _make_simple('DF-7MW', 7000, 186.0, 98.0, ws_rated=10.5)
    r['H171-6.2MW'] = _make_simple('H171-6.2MW', 6200, 171.0, 105.0, ws_rated=10.5)

    # --- 完全Generic (8种) ---
    r['GWH230-8.5MW'] = _make_simple('GWH230-8.5MW', 8500, 230.0, 120.0)
    r['Generic-12MW-211'] = _make_simple('Generic-12MW-211', 12000, 211.0, 130.0)
    r['XD140-4MW'] = _make_simple('XD140-4MW', 4000, 140.0, 95.0)
    r['GW184-6.45MW'] = _make_simple('GW184-6.45MW', 6450, 184.0, 105.0)
    r['SL3000/90'] = _make_simple('SL3000/90', 3000, 90.0, 80.0)
    r['SL5000/155'] = _make_simple('SL5000/155', 5000, 155.0, 90.0)
    r['W6.5F-185'] = _make_simple('W6.5F-185', 6500, 185.0, 105.0)
    r['SWT-6.25-175'] = _make_simple('SWT-6.25-175', 6250, 175.0, 105.0)

    return r


TURBINE_REGISTRY = build_registry()

# 数据来源标注
SOURCES = {
    'XE148-4000':       '技术协议 (功率+Ct实测)',
    'SWT-4.0-146':      '技术协议 (功率+Ct实测)',
    'DF-7MW':           '技术协议功率 + CubePowerSimpleCt',
    'H171-6.2MW':       '技术协议功率 + CubePowerSimpleCt',
    'WD-SWT-6.25-172':  '技术手册 (功率+Ct实测, H=110m)',
    'MySE6.45-180':     '技术手册 (功率+Ct实测, D=178m, H=111m)',
    'GWH230-8.5MW':     'CubePowerSimpleCt',
    'Generic-12MW-211': 'CubePowerSimpleCt',
    'XD140-4MW':        'CubePowerSimpleCt',
    'GW184-6.45MW':     'CubePowerSimpleCt',
    'SL3000/90':        'CubePowerSimpleCt',
    'SL5000/155':       'CubePowerSimpleCt',
    'W6.5F-185':        'CubePowerSimpleCt',
    'SWT-6.25-175':     'CubePowerSimpleCt',
}


def print_summary():
    print(f"{'机型':<20} {'额定':>8} {'直径(m)':>8} {'轮毂(m)':>8}  {'数据来源'}")
    print("-" * 88)
    for name, wt in TURBINE_REGISTRY.items():
        rated = wt.power(25.0).max()
        src = SOURCES.get(name, '?')
        print(f"{name:<20} {rated:>6.0f} kW  {wt.diameter():>8.1f}  {wt.hub_height():>8.1f}  {src}")

    n_real = sum(1 for s in SOURCES.values() if 'Ct实测' in s)
    n_power_only = sum(1 for s in SOURCES.values() if 'CubePowerSimpleCt' in s and '技术协议' in s)
    n_auto = sum(1 for s in SOURCES.values() if s == 'CubePowerSimpleCt')
    print(f"\n共 {len(TURBINE_REGISTRY)} 种机型")
    print(f"  功率+Ct实测:   {n_real} 种")
    print(f"  功率实测+Ct估: {n_power_only} 种")
    print(f"  全自动生成:    {n_auto} 种")


if __name__ == '__main__':
    print("构建机型库...\n")
    print_summary()

    print("\n--- 抽样验证 (ws=8 m/s) ---")
    for name in sorted(TURBINE_REGISTRY.keys()):
        wt = TURBINE_REGISTRY[name]
        p = wt.power(8.0)
        c = wt.ct(8.0)
        print(f"  {name:<20}  P={p:>8.0f} kW  Ct={c:.4f}")
