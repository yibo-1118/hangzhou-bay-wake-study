"""
步骤1: 修复 WT_tbl 编码并整理机型-风场对应表
输出: data/processed/WT_tbl/风机类型_utf8.csv
      data/processed/WT_tbl/farm_turbine_map.json
"""
import pandas as pd
import os, json

tbl_path = 'data/processed/WT_tbl/风机类型.xlsx'
df = pd.read_excel(tbl_path, engine='openpyxl')
df.columns = ['turbine_type', 'index_ref', 'farm_note']

print("=" * 60)
print("一、机型索引表 (rows 0-8) — 已从GBK解码")
print("=" * 60)
for i in range(9):
    row = df.iloc[i]
    print(f"  [{i}] {row['turbine_type']} | idx={row['index_ref']} | {row['farm_note']}")

print()
print("=" * 60)
print("二、逐台风机-机型对应 (rows 15-26)")
print("=" * 60)
for i in range(15, 26):
    row = df.iloc[i]
    print(f"  [{i}] {row['turbine_type']} | {row['index_ref']} | {row['farm_note']}")

# ====== 构建机型对照字典 ======
# 根据UTF-8 CSV解码后修正的对应关系
#
# 注意: Row 1 ("H171-6.2MW -> 嘉兴1号全场") 与逐台明细矛盾
#   逐台明细(嘉兴1号风机编号与机型对应表.md)是权威来源:
#   嘉兴1号有4种机型, 仅2台H171-6.2MW
#   Row 1的"全用"可能是指嘉兴2号, 此处以逐台明细为准

farm_turbine_map = {
    # === 有逐台对应表的(权威) ===
    '嵊泗2号': {
        'total': 63, 'confidence': 'confirmed',
        'types': [
            ('WD-SWT-6.25-172', '1~36', 36),
            ('MySE6.45-180', '37~63', 27),
        ]
    },
    '嘉兴1号': {
        'total': 75, 'confidence': 'confirmed',
        'types': [
            ('SWT-4.0-146', '1~30', 30),
            ('H171-6.2MW', '31~32', 2),
            ('SWT-4.0-146', '33~36', 4),
            ('XE148-4000', '37~74', 38),
            ('DF-7MW', '75', 1),
        ]
    },
    # === 从WT_tbl索引表推断的 ===
    '金山1号': {
        'total': 35, 'confidence': 'inferred',
        'types': [('GWH230-8.5MW', '全部', 35)]
    },
    '岱山4号': {
        'total': 54, 'confidence': 'inferred',
        'types': [('XD140-4MW', '全部', 54)]
    },
    '奉贤1期': {
        'total': 32, 'confidence': 'inferred',
        'types': [('GW184-6.45MW', '全部', 32)]
    },
    '东海大桥1期': {
        'total': 34, 'confidence': 'inferred',
        'types': [('SL3000/90', '全部(注:WT_tbl标"部分")', 34)]
    },
    '东海大桥2期': {
        'total': 29, 'confidence': 'inferred',
        'types': [('SL5000/155', '全部(注:WT_tbl标"部分")', 29)]
    },
    '东海大桥扩容': {
        'total': 6, 'confidence': 'inferred',
        'types': [('W6.5F-185', '全部', 6)]
    },
    '嵊泗5&6': {
        'total': 45, 'confidence': 'inferred',
        'types': [('SWT-6.25-175', '全部', 45)]
    },
}

# 待确认的风场
uncertain_farms = {
    '上海临港二期': {'total': 55, 'reason': 'WT_tbl中未出现'},
    '嘉兴2号':      {'total': 50, 'reason': 'Row 1的H171-6.2MW可能是嘉兴2号,待确认'},
    '岱山1号':      {'total': 36, 'reason': 'WT_tbl中无明确对应'},
}

# 在建风场(WT_tbl中标注但坐标文件里暂无)
under_construction = {
    '嵊泗3&4': {'model': 'Generic 12MW-211 Turbine', 'total': '未知',
                'source': 'WT_tbl Row 2: 嵊泗3&4全场'},
}

print()
print("=" * 60)
print("三、整理结果")
print("=" * 60)
print("\n[已确认/推断的风场]")
for f, info in farm_turbine_map.items():
    conf_label = 'V' if info['confidence'] == 'confirmed' else '~'
    print(f"  [{conf_label}] {f} ({info['total']}台):")
    for t_name, t_range, t_count in info['types']:
        print(f"      {t_range}: {t_name} x{t_count}")

print("\n[待确认的风场]")
for f, info in uncertain_farms.items():
    print(f"  ? {f}: {info['total']}台 -- {info['reason']}")

print("\n[在建风场] (坐标文件暂无)")
for f, info in under_construction.items():
    print(f"  NEW {f}: {info['model']} ({info['total']}台) -- {info['source']}")

# ====== 保存 ======
output_dir = 'data/processed/WT_tbl'
os.makedirs(output_dir, exist_ok=True)

df.to_csv(f'{output_dir}/风机类型_utf8.csv', index=False, encoding='utf-8-sig')

output = {
    'confirmed': {k: v for k, v in farm_turbine_map.items() if v['confidence'] == 'confirmed'},
    'inferred': {k: v for k, v in farm_turbine_map.items() if v['confidence'] == 'inferred'},
    'uncertain': uncertain_farms,
    'under_construction': under_construction,
}
with open(f'{output_dir}/farm_turbine_map.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n文件已保存:")
print(f"  {output_dir}/风机类型_utf8.csv")
print(f"  {output_dir}/farm_turbine_map.json")
