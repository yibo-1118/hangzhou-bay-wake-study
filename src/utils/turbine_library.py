"""
步骤3: 机型库 - 所有风电机组的 PyWake WindTurbine 对象

数据来源: data/processed/WT_tbl/最终风机类型.xlsx
功率/Ct曲线从各sheet提取, Pchip插值到标准WS=3.0~25.0m/s(步长0.5)
"""
import numpy as np

WS = np.arange(3.0, 25.5, 0.5)  # 45点标准风速网格

def _make_H_5_0_97_151():
    """H-5.0-97-151, D=97.0m, H=151.0m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    from scipy.interpolate import PchipInterpolator
    ws_raw = np.array([3.5, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 10.5, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    power_raw = np.array([125.708, 222.398, 504.765, 921.208, 1516.01, 2315.15, 3288.65, 4796.18, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64, 5027.64])
    ct_raw = np.array([0.981, 0.881, 0.815, 0.815, 0.815, 0.814, 0.755, 0.685, 0.649, 0.522, 0.378, 0.288, 0.228, 0.184, 0.152, 0.128, 0.109, 0.093, 0.081, 0.071, 0.063, 0.056, 0.05, 0.05])
    power = PchipInterpolator(ws_raw, power_raw)(WS)
    ct = PchipInterpolator(ws_raw, ct_raw)(WS)
    return WindTurbine(
        name="H-5.0-97-151",
        diameter=97.0, hub_height=151.0,
        powerCtFunction=PowerCtTabular(WS, power, "kW", ct)
    )

def _make_H171_6_2MW():
    """H171-6.2MW, D=171.0m, H=105.0m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    from scipy.interpolate import PchipInterpolator
    ws_raw = np.array([3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 11.5, 12.0, 12.5, 13.0, 13.5, 14.0, 14.5, 15.0, 15.5, 16.0, 16.5, 17.0, 17.5, 18.0, 18.5, 19.0, 19.5, 20.0, 20.5, 21.0, 21.5, 22.0, 22.5, 23.0, 23.5, 24.0, 24.5, 25.0])
    power_raw = np.array([129.0, 245.0, 393.0, 594.0, 849.0, 1168.0, 1548.0, 1997.0, 2525.0, 3119.0, 3782.0, 4509.0, 5222.0, 5868.0, 6427.0, 6775.0, 6925.0, 6998.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0, 7000.0])
    ct_raw = np.array([0.877, 0.793, 0.791, 0.793, 0.793, 0.793, 0.793, 0.793, 0.793, 0.793, 0.792, 0.753, 0.719, 0.684, 0.649, 0.617, 0.552, 0.461, 0.393, 0.341, 0.3, 0.265, 0.237, 0.211, 0.192, 0.172, 0.157, 0.144, 0.133, 0.122, 0.111, 0.1, 0.094, 0.087, 0.085, 0.076, 0.072, 0.065, 0.061, 0.059, 0.054, 0.05, 0.048, 0.048, 0.046])
    power = PchipInterpolator(ws_raw, power_raw)(WS)
    ct = PchipInterpolator(ws_raw, ct_raw)(WS)
    return WindTurbine(
        name="H171-6.2MW",
        diameter=171.0, hub_height=105.0,
        powerCtFunction=PowerCtTabular(WS, power, "kW", ct)
    )

def _make_H176_6_25MW():
    """H176-6.25MW, D=176.0m, H=110.0m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    from scipy.interpolate import PchipInterpolator
    ws_raw = np.array([3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 11.5, 12.0, 12.5, 13.0, 13.5, 14.0, 14.5, 15.0, 15.5, 16.0, 16.5, 17.0, 17.5, 18.0, 18.5, 19.0, 19.5, 20.0, 20.5, 21.0, 21.5, 22.0, 22.5, 23.0, 23.5, 24.0, 24.5, 25.0])
    power_raw = np.array([247.0, 402.0, 595.0, 836.0, 1124.0, 1474.0, 1882.0, 2350.0, 2891.0, 3497.0, 4105.0, 4729.0, 5305.0, 5773.0, 6060.0, 6188.0, 6234.0, 6248.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 5535.0, 4924.0, 4443.0, 3936.0, 3448.0, 2986.0])
    ct_raw = np.array([0.835, 0.79, 0.781, 0.781, 0.781, 0.781, 0.78, 0.779, 0.77, 0.743, 0.706, 0.663, 0.617, 0.559, 0.49, 0.422, 0.361, 0.311, 0.271, 0.239, 0.211, 0.189, 0.169, 0.153, 0.139, 0.126, 0.115, 0.106, 0.097, 0.09, 0.083, 0.077, 0.072, 0.067, 0.063, 0.059, 0.055, 0.052, 0.048, 0.045, 0.041, 0.038, 0.035, 0.033])
    power = PchipInterpolator(ws_raw, power_raw)(WS)
    ct = PchipInterpolator(ws_raw, ct_raw)(WS)
    return WindTurbine(
        name="H176-6.25MW",
        diameter=176.0, hub_height=110.0,
        powerCtFunction=PowerCtTabular(WS, power, "kW", ct)
    )

def _make_H220_8_35MW():
    """H220-8.35MW, D=220.0m, H=126.0m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    from scipy.interpolate import PchipInterpolator
    ws_raw = np.array([3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 11.5, 12.0, 12.5, 13.0, 13.5, 14.0, 14.5, 15.0, 15.5, 16.0, 16.5, 17.0, 17.5, 18.0, 18.5, 19.0, 19.5, 20.0, 20.5, 21.0, 21.5, 22.0, 22.5, 23.0, 23.5, 24.0, 24.5, 25.0])
    power_raw = np.array([416.0, 657.0, 980.0, 1372.0, 1839.0, 2399.0, 3062.0, 3833.0, 4705.0, 5649.0, 6558.0, 7331.0, 7860.0, 8149.0, 8278.0, 8327.0, 8344.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0, 8350.0])
    ct_raw = np.array([0.822, 0.785, 0.786, 0.786, 0.787, 0.787, 0.788, 0.775, 0.736, 0.699, 0.664, 0.63, 0.598, 0.568, 0.465, 0.396, 0.343, 0.3, 0.265, 0.236, 0.212, 0.19, 0.172, 0.157, 0.143, 0.131, 0.12, 0.111, 0.102, 0.095, 0.088, 0.082, 0.076, 0.071, 0.067, 0.063, 0.059, 0.056, 0.053, 0.05, 0.047, 0.045, 0.042, 0.04])
    power = PchipInterpolator(ws_raw, power_raw)(WS)
    ct = PchipInterpolator(ws_raw, ct_raw)(WS)
    return WindTurbine(
        name="H220-8.35MW",
        diameter=220.0, hub_height=126.0,
        powerCtFunction=PowerCtTabular(WS, power, "kW", ct)
    )

def _make_MYSE_3_0_85_125():
    """MYSE-3.0-85-125, D=85.0m, H=125.0m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    from scipy.interpolate import PchipInterpolator
    ws_raw = np.array([2.5, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    power_raw = np.array([51.0, 88.0, 233.0, 488.0, 867.0, 1384.0, 2028.0, 2695.0, 2933.0, 2986.0, 2995.0, 3000.0, 3000.0, 3000.0, 3000.0, 3000.0, 3000.0, 3000.0, 3000.0])
    ct_raw = np.array([0.813, 0.813, 0.813, 0.813, 0.813, 0.813, 0.813, 0.813, 0.717, 0.46, 0.338, 0.259, 0.205, 0.166, 0.137, 0.115, 0.097, 0.084, 0.073])
    power = PchipInterpolator(ws_raw, power_raw)(WS)
    ct = PchipInterpolator(ws_raw, ct_raw)(WS)
    return WindTurbine(
        name="MYSE-3.0-85-125",
        diameter=85.0, hub_height=125.0,
        powerCtFunction=PowerCtTabular(WS, power, "kW", ct)
    )

def _make_MYSE_6_5_112_178():
    """MYSE-6.5-112-178, D=112.0m, H=178.0m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    from scipy.interpolate import PchipInterpolator
    ws_raw = np.array([3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 11.5, 12.0, 12.5, 13.0, 13.5, 14.0, 14.5, 15.0, 15.5, 16.0, 16.5, 17.0, 17.5, 18.0, 18.5, 19.0, 19.5, 20.0, 20.5, 21.0, 21.5, 22.0, 22.5, 23.0, 23.5, 24.0, 24.5, 25.0])
    power_raw = np.array([117.0, 225.0, 360.0, 534.0, 779.0, 1071.0, 1431.0, 1819.0, 2311.0, 2884.0, 3539.0, 4274.0, 5011.0, 5796.0, 6320.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0, 6500.0])
    ct_raw = np.array([0.807, 0.755, 0.758, 0.76, 0.761, 0.761, 0.762, 0.762, 0.762, 0.762, 0.762, 0.75, 0.713, 0.678, 0.645, 0.543, 0.452, 0.385, 0.332, 0.29, 0.255, 0.226, 0.202, 0.181, 0.164, 0.148, 0.135, 0.123, 0.113, 0.104, 0.096, 0.089, 0.082, 0.076, 0.071, 0.066, 0.062, 0.058, 0.055, 0.051, 0.049, 0.046, 0.043, 0.041, 0.039])
    power = PchipInterpolator(ws_raw, power_raw)(WS)
    ct = PchipInterpolator(ws_raw, ct_raw)(WS)
    return WindTurbine(
        name="MYSE-6.5-112-178",
        diameter=112.0, hub_height=178.0,
        powerCtFunction=PowerCtTabular(WS, power, "kW", ct)
    )

def _make_MySE6_45_180():
    """MySE6.45-180, D=178.0m, H=111.0m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    from scipy.interpolate import PchipInterpolator
    ws_raw = np.array([3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 11.5, 12.0, 12.5, 13.0, 13.5, 14.0, 14.5, 15.0, 15.5, 16.0, 16.5, 17.0, 17.5, 18.0, 18.5, 19.0, 19.5, 20.0, 20.5, 21.0, 21.5, 22.0, 22.5, 23.0, 23.5, 24.0, 24.5, 25.0])
    power_raw = np.array([117.0, 225.0, 360.0, 534.0, 779.0, 1071.0, 1431.0, 1819.0, 2311.0, 2884.0, 3539.0, 4274.0, 5011.0, 5796.0, 6320.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0, 6450.0])
    ct_raw = np.array([0.807, 0.755, 0.758, 0.76, 0.761, 0.761, 0.762, 0.762, 0.762, 0.762, 0.762, 0.75, 0.713, 0.678, 0.645, 0.543, 0.452, 0.385, 0.332, 0.29, 0.255, 0.226, 0.202, 0.181, 0.164, 0.148, 0.135, 0.123, 0.113, 0.104, 0.096, 0.089, 0.082, 0.076, 0.071, 0.066, 0.062, 0.058, 0.055, 0.051, 0.049, 0.046, 0.043, 0.041, 0.039])
    power = PchipInterpolator(ws_raw, power_raw)(WS)
    ct = PchipInterpolator(ws_raw, ct_raw)(WS)
    return WindTurbine(
        name="MySE6.45-180",
        diameter=178.0, hub_height=111.0,
        powerCtFunction=PowerCtTabular(WS, power, "kW", ct)
    )

def _make_SWT_4_0_146():
    """SWT-4.0-146, D=146.0m, H=90.0m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    from scipy.interpolate import PchipInterpolator
    ws_raw = np.array([3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 11.5, 12.0, 12.5, 13.0, 13.5, 14.0, 14.5, 15.0, 15.5, 16.0, 16.5, 17.0, 17.5, 18.0, 18.5, 19.0, 19.5, 20.0, 20.5, 21.0, 21.5, 22.0, 22.5, 23.0, 23.5, 24.0, 24.5, 25.0])
    power_raw = np.array([72.0, 143.0, 248.0, 381.0, 548.0, 754.0, 996.0, 1282.0, 1615.0, 1991.0, 2412.0, 2871.0, 3324.0, 3700.0, 3913.0, 3979.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0])
    ct_raw = np.array([1.12, 0.983, 0.878, 0.808, 0.808, 0.808, 0.808, 0.808, 0.808, 0.808, 0.808, 0.784, 0.742, 0.703, 0.666, 0.632, 0.556, 0.462, 0.394, 0.342, 0.3, 0.266, 0.237, 0.212, 0.191, 0.173, 0.157, 0.144, 0.132, 0.121, 0.112, 0.103, 0.096, 0.089, 0.083, 0.077, 0.073, 0.068, 0.064, 0.06, 0.057, 0.054, 0.051, 0.048, 0.046])
    power = PchipInterpolator(ws_raw, power_raw)(WS)
    ct = PchipInterpolator(ws_raw, ct_raw)(WS)
    return WindTurbine(
        name="SWT-4.0-146",
        diameter=146.0, hub_height=90.0,
        powerCtFunction=PowerCtTabular(WS, power, "kW", ct)
    )

def _make_SWT_6_0_110_172():
    """SWT-6.0-110-172, D=110.0m, H=172.0m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    from scipy.interpolate import PchipInterpolator
    ws_raw = np.array([3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 11.5, 12.0, 12.5, 13.0, 13.5, 14.0, 14.5, 15.0, 15.5, 16.0, 16.5, 17.0, 17.5, 18.0, 18.5, 19.0, 19.5, 20.0, 20.5, 21.0, 21.5, 22.0, 22.5, 23.0, 23.5, 24.0, 24.5, 25.0])
    power_raw = np.array([85.0, 191.1, 327.2, 501.7, 726.6, 1003.2, 1335.2, 1726.0, 2181.5, 2704.6, 3298.4, 3950.6, 4623.3, 5278.3, 5817.4, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0, 6000.0])
    ct_raw = np.array([0.877, 0.793, 0.791, 0.793, 0.793, 0.793, 0.793, 0.793, 0.793, 0.793, 0.792, 0.753, 0.719, 0.684, 0.649, 0.617, 0.552, 0.461, 0.393, 0.341, 0.3, 0.265, 0.237, 0.211, 0.192, 0.172, 0.157, 0.144, 0.133, 0.122, 0.111, 0.1, 0.094, 0.087, 0.085, 0.076, 0.072, 0.065, 0.061, 0.059, 0.054, 0.05, 0.048, 0.048, 0.046])
    power = PchipInterpolator(ws_raw, power_raw)(WS)
    ct = PchipInterpolator(ws_raw, ct_raw)(WS)
    return WindTurbine(
        name="SWT-6.0-110-172",
        diameter=110.0, hub_height=172.0,
        powerCtFunction=PowerCtTabular(WS, power, "kW", ct)
    )

def _make_WD_SWT_6_25_172():
    """WD-SWT-6.25-172, D=172.0m, H=110.0m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    from scipy.interpolate import PchipInterpolator
    ws_raw = np.array([3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 11.5, 12.0, 12.5, 13.0, 13.5, 14.0, 14.5, 15.0, 15.5, 16.0, 16.5, 17.0, 17.5, 18.0, 18.5, 19.0, 19.5, 20.0, 20.5, 21.0, 21.5, 22.0, 22.5, 23.0, 23.5, 24.0, 24.5, 25.0])
    power_raw = np.array([85.0, 191.1, 327.2, 501.7, 726.6, 1003.2, 1335.2, 1726.0, 2181.5, 2704.6, 3298.4, 3950.6, 4623.3, 5278.3, 5817.4, 6143.7, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0, 6250.0])
    ct_raw = np.array([0.87338, 0.79092, 0.79092, 0.79092, 0.79092, 0.79092, 0.79092, 0.79092, 0.79092, 0.79092, 0.79092, 0.75291, 0.71634, 0.68408, 0.64751, 0.61488, 0.54999, 0.46, 0.39331, 0.34169, 0.29579, 0.26317, 0.23628, 0.20975, 0.19039, 0.16959, 0.15597, 0.1427, 0.13302, 0.1237, 0.11008, 0.10076, 0.09287, 0.08534, 0.08534, 0.07566, 0.07387, 0.06813, 0.06239, 0.06024, 0.05666, 0.05092, 0.04877, 0.04698, 0.04518])
    power = PchipInterpolator(ws_raw, power_raw)(WS)
    ct = PchipInterpolator(ws_raw, ct_raw)(WS)
    return WindTurbine(
        name="WD-SWT-6.25-172",
        diameter=172.0, hub_height=110.0,
        powerCtFunction=PowerCtTabular(WS, power, "kW", ct)
    )

def _make_XE148_4000():
    """XE148-4000, D=149.6m, H=96.2m"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
    from scipy.interpolate import PchipInterpolator
    ws_raw = np.array([3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 11.5, 12.0, 12.5, 13.0, 13.5, 14.0, 14.5, 15.0, 15.5, 16.0, 16.5, 17.0, 17.5, 18.0, 18.5, 19.0, 19.5, 20.0, 20.5, 21.0, 21.5, 22.0, 22.5, 23.0, 23.5, 24.0, 24.5, 25.0])
    power_raw = np.array([115.42, 198.12, 307.72, 451.58, 623.47, 832.16, 1081.48, 1374.03, 1718.24, 2111.6, 2565.6, 3064.66, 3535.95, 3841.58, 3975.28, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0, 4000.0])
    ct_raw = np.array([1.18199, 1.04171, 0.93896, 0.85802, 0.79067, 0.74915, 0.74949, 0.74916, 0.74947, 0.74953, 0.74938, 0.74975, 0.73162, 0.69564, 0.55072, 0.4503, 0.37934, 0.32486, 0.28179, 0.24673, 0.21772, 0.19342, 0.17282, 0.15523, 0.14011, 0.12701, 0.11559, 0.10561, 0.09677, 0.08896, 0.08203, 0.07587, 0.07035, 0.0654, 0.06091, 0.05688, 0.05322, 0.04989, 0.04686, 0.04409, 0.04156, 0.03924, 0.03711, 0.03515, 0.03335])
    power = PchipInterpolator(ws_raw, power_raw)(WS)
    ct = PchipInterpolator(ws_raw, ct_raw)(WS)
    return WindTurbine(
        name="XE148-4000",
        diameter=149.6, hub_height=96.2,
        powerCtFunction=PowerCtTabular(WS, power, "kW", ct)
    )

def _make_W3600_122_90():
    """W3600-122-90, 3.6MW, D=122m, H=90m - CubePowerSimpleCt自动生成"""
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import CubePowerSimpleCt
    return WindTurbine(
        name="W3600-122-90", diameter=122.0, hub_height=90.0,
        powerCtFunction=CubePowerSimpleCt(
            ws_cutin=3, ws_cutout=25, ws_rated=11.0,
            power_rated=3600, power_unit="kW"
        )
    )

def build_registry():
    """构建完整机型注册表"""
    r = {}

    r["H-5.0-97-151"] = _make_H_5_0_97_151()
    r["H171-6.2MW"] = _make_H171_6_2MW()
    r["H176-6.25MW"] = _make_H176_6_25MW()
    r["H220-8.35MW"] = _make_H220_8_35MW()
    r["MYSE-3.0-85-125"] = _make_MYSE_3_0_85_125()
    r["MYSE-6.5-112-178"] = _make_MYSE_6_5_112_178()
    r["MySE6.45-180"] = _make_MySE6_45_180()
    r["SWT-4.0-146"] = _make_SWT_4_0_146()
    r["SWT-6.0-110-172"] = _make_SWT_6_0_110_172()
    r["WD-SWT-6.25-172"] = _make_WD_SWT_6_25_172()
    r["XE148-4000"] = _make_XE148_4000()
    r["W3600-122-90"] = _make_W3600_122_90()

    return r

TURBINE_REGISTRY = build_registry()

SOURCES = {
    "H-5.0-97-151": "最终风机类型.xlsx (功率+Ct实测)",
    "H171-6.2MW": "最终风机类型.xlsx (功率+Ct实测)",
    "H176-6.25MW": "最终风机类型.xlsx (功率+Ct实测)",
    "H220-8.35MW": "最终风机类型.xlsx (功率+Ct实测)",
    "MYSE-3.0-85-125": "最终风机类型.xlsx (功率+Ct实测)",
    "MYSE-6.5-112-178": "最终风机类型.xlsx (功率+Ct实测)",
    "MySE6.45-180": "最终风机类型.xlsx (功率+Ct实测)",
    "SWT-4.0-146": "最终风机类型.xlsx (功率+Ct实测)",
    "SWT-6.0-110-172": "最终风机类型.xlsx (功率+Ct实测)",
    "WD-SWT-6.25-172": "最终风机类型.xlsx (功率+Ct实测)",
    "XE148-4000": "最终风机类型.xlsx (功率+Ct实测)",
    "W3600-122-90": "CubePowerSimpleCt (无实测数据, 自动生成)",
}

def print_summary():
    print("=" * 55)
    for name, wt in sorted(TURBINE_REGISTRY.items()):
        rated = wt.power(25.0).max() / 1000
        d = wt.diameter()
        h = wt.hub_height()
        print(f"{name:<22} {rated:>6.0f} kW  D={d:.0f}m  H={h:.0f}m")
    print("=" * 55)
    print(f"共 {len(TURBINE_REGISTRY)} 种机型")

if __name__ == "__main__":
    print("构建机型库...")
    print_summary()