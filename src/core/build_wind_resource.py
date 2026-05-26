"""
步骤4: 从嵊泗2号激光雷达数据构建风资源分布

输入:
  - 1-12月激光雷达风速.csv  (15分钟分辨率, 测风塔2风速)
  - 1-11月激光雷达风向.xlsx  (15分钟分辨率, 测风塔2风向)

处理:
  1. 读取+清洗两套数据
  2. 按(日期, 时间)合并, 得到配对的(风速, 风向)
  3. 构建联合频率分布: 72扇区(步长5°) × 23风速bin(3~25 m/s, 步长1 m/s)
  4. 拟合Weibull参数 (A=scale, k=shape)
  5. 输出PyWake可用的WaspSite .tab文件 + 风频矩阵CSV

输出:
  - data/processed/wind_resource/wind_freq_72x23.csv   (联合频率矩阵)
  - data/processed/wind_resource/weibull_params.json   (Weibull参数)
"""
import pandas as pd
import numpy as np
import os, json

# ====== 1. 读取风速数据 ======
ws_file = 'data/raw/chengsierhao_data/测风塔数据/嵊泗2号激光雷达风速/1-12月激光雷达风速.csv'
df_ws = pd.read_csv(ws_file, encoding='gbk')
# 清理列名 (去除制表符)
df_ws.columns = [c.replace('\t', '').strip() for c in df_ws.columns]
print(f"风速数据: {len(df_ws)} 行")

# 解析日期时间
df_ws['datetime'] = pd.to_datetime(
    df_ws['日期'].astype(str) + ' ' + df_ws['时间'].astype(str),
    format='%Y/%m/%d %H:%M:%S', errors='coerce'
)
ws_col = '测风塔2风速(m/s)'
df_ws = df_ws[['datetime', ws_col]].copy()
df_ws = df_ws.dropna(subset=['datetime', ws_col])
# 过滤异常值
df_ws = df_ws[(df_ws[ws_col] >= 0) & (df_ws[ws_col] <= 50)]
print(f"风速有效数据: {len(df_ws)} 条, 范围: {df_ws[ws_col].min():.1f} ~ {df_ws[ws_col].max():.1f} m/s")

# ====== 2. 读取风向数据 ======
wd_file = 'data/raw/chengsierhao_data/测风塔数据/嵊泗2号激光雷达风向/1-11月激光雷达风向.xlsx'
df_wd = pd.read_excel(wd_file)
print(f"风向数据: {len(df_wd)} 行")

# 解析日期时间
df_wd['datetime'] = pd.to_datetime(
    df_wd['日期'].astype(str) + ' ' + df_wd['时间'].astype(str),
    format='%Y-%m-%d %H:%M', errors='coerce'
)
wd_col = '测风塔2风向(°)'
df_wd = df_wd[['datetime', wd_col]].copy()
df_wd = df_wd.dropna(subset=['datetime', wd_col])
# 强制转为数值 (少量'--'会被转为NaN)
df_wd[wd_col] = pd.to_numeric(df_wd[wd_col], errors='coerce')
df_wd = df_wd.dropna(subset=[wd_col])
df_wd = df_wd[(df_wd[wd_col] >= 0) & (df_wd[wd_col] <= 360)]
print(f"风向有效数据: {len(df_wd)} 条, 范围: {df_wd[wd_col].min():.1f} ~ {df_wd[wd_col].max():.1f} deg")

# ====== 3. 合并风速和风向 (inner join on datetime) ======
df = pd.merge(df_ws, df_wd, on='datetime', how='inner')
df = df.rename(columns={ws_col: 'ws', wd_col: 'wd'})
print(f"合并后配对数据: {len(df)} 条")
print(f"时间范围: {df['datetime'].min()} ~ {df['datetime'].max()}")

# ====== 4. 构建联合频率分布 ======
# 风向bins: 0, 5, 10, ..., 355 (72个扇区, 每个5°)
wd_bins = np.arange(0, 361, 5)       # 73个边界, 72个扇区
# 风速bins: 3, 4, 5, ..., 25 (23个bin)
ws_bins = np.arange(3, 27, 1)        # 24个边界, 23个bin: 3~4, 4~5, ..., 25~26

hist, _, _ = np.histogram2d(df['wd'], df['ws'], bins=[wd_bins, ws_bins])
# 归一化为频率 (总和=1)
freq = hist / hist.sum()

print(f"\n联合频率矩阵: {freq.shape} (72风向 × 23风速)")
print(f"频率总和: {freq.sum():.6f}")
print(f"非零元素: {(freq > 0).sum()} / {freq.size}")

# ====== 5. 计算边缘分布和Weibull拟合 ======
from scipy import stats

# 风向频率 (每5°扇区)
wd_freq = hist.sum(axis=1) / hist.sum()

# 风速Weibull拟合 (用所有有效风速)
ws_all = df['ws'].values
ws_all = ws_all[(ws_all >= 3) & (ws_all <= 25)]  # 只拟合发电区间
# 方法: 用scipy的weibull_min做MLE拟合
shape, loc, scale = stats.weibull_min.fit(ws_all, floc=0)
A = scale       # Weibull scale (m/s)
k = shape       # Weibull shape
mean_ws = ws_all.mean()

print(f"\nWeibull拟合: A={A:.2f} m/s, k={k:.2f}")
print(f"实测平均风速: {mean_ws:.2f} m/s")
print(f"参考值 (嘉兴1号可研报告90m): 7.32 m/s")

# ====== 6. 主导风向 ======
wd_center = (wd_bins[:-1] + wd_bins[1:]) / 2  # 每个扇区中心角度
wd_labels = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE',
             'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW']
top5_idx = np.argsort(wd_freq)[-5:][::-1]
print("\n主导风向:")
for i in top5_idx:
    label = wd_labels[int(wd_center[i] // 22.5) % 16]
    print(f"  {label} ({wd_center[i]:.0f}°): {wd_freq[i]*100:.1f}%")

# ====== 7. 保存输出 ======
output_dir = 'data/processed/wind_resource'
os.makedirs(output_dir, exist_ok=True)

# 频率矩阵
freq_df = pd.DataFrame(freq)
freq_df.index = [f'{int(c)}°' for c in wd_center]
freq_df.columns = [f'{ws_bins[i]}-{ws_bins[i+1]}m/s' for i in range(len(ws_bins)-1)]
freq_df.to_csv(f'{output_dir}/wind_freq_72x23.csv', encoding='utf-8-sig')
print(f"\n已保存: {output_dir}/wind_freq_72x23.csv")

# Weibull参数
weibull_info = {
    'A': round(float(A), 2),
    'k': round(float(k), 2),
    'mean_ws': round(float(mean_ws), 2),
    'height_m': 70,
    'measurement': 'LiDAR 测风塔2',
    'period': f'{df["datetime"].min().date()} ~ {df["datetime"].max().date()}',
    'n_samples': len(df),
}
with open(f'{output_dir}/weibull_params.json', 'w', encoding='utf-8') as f:
    json.dump(weibull_info, f, ensure_ascii=False, indent=2)
print(f"已保存: {output_dir}/weibull_params.json")

# 风向频率
wd_df = pd.DataFrame({'sector_deg': wd_center, 'freq': wd_freq})
wd_df.to_csv(f'{output_dir}/wd_freq_72.csv', index=False, encoding='utf-8-sig')
print(f"已保存: {output_dir}/wd_freq_72.csv")
