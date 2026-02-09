#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
步骤1: 合并运营端数据
输入: 01.csv, 02.csv, 03.csv
输出: Operations.csv
"""

import pandas as pd
import warnings
warnings.filterwarnings('ignore')


def clean_date(date_str):
    """统一日期格式为 YYYY-MM-DD"""
    if pd.isna(date_str) or date_str == '':
        return None
    
    date_str = str(date_str).strip()
    
    try:
        if '年' in date_str and '月' in date_str and '日' in date_str:
            date_str = date_str.replace('年', '-').replace('月', '-').replace('日', '')
            dt = pd.to_datetime(date_str, format='%Y-%m-%d', errors='coerce')
        else:
            dt = pd.to_datetime(date_str, errors='coerce')
        
        return dt.strftime('%Y-%m-%d') if pd.notna(dt) else None
    except:
        return None


def read_csv_safe(file_path):
    """安全读取CSV文件"""
    try:
        return pd.read_csv(file_path, encoding='utf-8-sig')
    except:
        try:
            return pd.read_csv(file_path, encoding='gbk')
        except:
            return pd.read_csv(file_path, encoding='utf-8')


def main():
    print("=" * 80)
    print("步骤1: 合并运营端数据")
    print("=" * 80)
    print()
    
    # 读取三个CSV文件
    print("读取文件...")
    df_01 = read_csv_safe('01.csv')
    df_02 = read_csv_safe('02.csv')
    df_03 = read_csv_safe('03.csv')
    
    print(f"✓ 01.csv: {len(df_01)} 行")
    print(f"✓ 02.csv: {len(df_02)} 行")
    print(f"✓ 03.csv: {len(df_03)} 行")
    print()
    
    # 统一列名：只保留前5列
    columns_to_keep = [
        '日期', '摄像头编号', '采集地点', '当日采集任务', '采集时长'
    ]
    
    # 对每个DataFrame只保留前5列并统一列名
    df_01 = df_01.iloc[:, :5]
    df_02 = df_02.iloc[:, :5]
    df_03 = df_03.iloc[:, :5]
    
    df_01.columns = columns_to_keep
    df_02.columns = columns_to_keep
    df_03.columns = columns_to_keep
    
    # 垂直合并三个表
    df_operations = pd.concat([df_01, df_02, df_03], ignore_index=True)
    
    # 清理数据：去除完全空白的行
    df_operations = df_operations.dropna(how='all')
    
    # 统一日期格式并排序
    print("排序数据...")
    df_operations['日期_排序'] = df_operations['日期'].apply(clean_date)
    df_operations = df_operations.sort_values('日期_排序', ascending=True).reset_index(drop=True)
    df_operations = df_operations.drop('日期_排序', axis=1)
    
    # 保存文件
    output_file = 'Operations.csv'
    df_operations.to_csv(output_file, index=False, encoding='utf-8-sig')
    
    print(f"✓ 合并完成: {len(df_operations)} 行")
    print(f"✓ 已保存: {output_file}")
    print()


if __name__ == '__main__':
    main()
