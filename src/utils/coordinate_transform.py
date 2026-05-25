"""
步骤2: 统一坐标系 — WGS84 转 UTM 51N
输入: data/processed/windturbine_location/统一WGS84坐标/*_WGS84.csv
输出: data/processed/unified_utm/*_UTM51N.csv
"""
import pandas as pd
import pyproj
import glob
import os

# 杭州湾位于 ~121-122E，属于 UTM Zone 51N (EPSG:32651)
transformer = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32651", always_xy=True)

input_dir = 'data/processed/windturbine_location/统一WGS84坐标'
output_dir = 'data/processed/unified_utm'
os.makedirs(output_dir, exist_ok=True)

csv_files = sorted(glob.glob(os.path.join(input_dir, '*_WGS84.csv')))
print(f"找到 {len(csv_files)} 个WGS84坐标文件\n")

total_turbines = 0

for csv_file in csv_files:
    farm_name = os.path.basename(csv_file).replace('_WGS84.csv', '')

    # 读取CSV — 文件编码不统一(UTF-8/GBK混用), 容错读取
    try:
        df = pd.read_csv(csv_file, encoding='utf-8')
    except UnicodeDecodeError:
        df = pd.read_csv(csv_file, encoding='gbk')

    # 确定列名 (去除可能的BOM字符)
    cols = [c.replace('﻿', '').strip() for c in df.columns.tolist()]
    n_cols = len(cols)
    print(f"{farm_name}: {len(df)}台, 列数={n_cols}, 列名={cols}")

    # 重命名列为标准名
    if n_cols == 3:
        # 有序号列 (部分文件有BOM导致第一列乱码)
        df.columns = ['turbine_id', 'longitude', 'latitude']
    elif n_cols == 2:
        df.columns = ['longitude', 'latitude']
    else:
        print(f"  WARNING: 未知列数 {n_cols}, 跳过")
        continue

    # 转UTM
    utmx, utmy = transformer.transform(
        df['longitude'].values, df['latitude'].values
    )

    df['utmx'] = utmx
    df['utmy'] = utmy
    df['farm'] = farm_name

    # 保存
    output_file = os.path.join(output_dir, f'{farm_name}_UTM51N.csv')
    df.to_csv(output_file, index=False, encoding='utf-8-sig')

    print(f"  -> UTM: x=[{utmx.min():.0f}, {utmx.max():.0f}], y=[{utmy.min():.0f}, {utmy.max():.0f}]")
    total_turbines += len(df)

print(f"\n总计: {total_turbines} 台风机, 12 个风场")
print(f"输出目录: {output_dir}/")
