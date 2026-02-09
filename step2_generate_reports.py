#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
步骤2: 生成报表
输入: Operations.csv, QA.csv
输出: result.csv (汇总报表), QA_详细数据_带地点.csv (QA详细数据)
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


def clean_device_id(device_id):
    """统一设备ID格式 - 提取后缀部分"""
    if pd.isna(device_id) or device_id == '':
        return None
    
    device_id = str(device_id).strip().lower()
    
    # 如果包含"-"，提取最后一部分（如 "071-b852" -> "b852"）
    if '-' in device_id:
        device_id = device_id.split('-')[-1]
    
    return device_id if device_id else None


def create_device_mapping(df_operations):
    """创建设备ID到地点的映射，支持多种匹配方式"""
    mapping = {}
    
    for _, row in df_operations.iterrows():
        device_id = str(row['摄像头编号']).strip().lower()
        location = row['采集地点']
        
        # 添加原始ID
        mapping[device_id] = location
        
        # 如果包含"-"，添加各个部分
        if '-' in device_id:
            parts = device_id.split('-')
            # 添加前缀
            mapping[parts[0]] = location
            # 添加后缀
            mapping[parts[-1]] = location
            # 添加完整ID（去掉"-"）
            mapping[device_id.replace('-', '')] = location
    
    return mapping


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
    print("步骤2: 生成报表")
    print("=" * 80)
    print()
    
    # 读取文件
    print("读取文件...")
    df_operations = read_csv_safe('Operations.csv')
    df_qa = read_csv_safe('QA.csv')
    
    print(f"✓ Operations.csv: {len(df_operations)} 行")
    print(f"✓ QA.csv: {len(df_qa)} 行")
    print()
    
    # 数据清洗
    print("数据清洗...")
    df_operations['标准日期'] = df_operations['日期'].apply(clean_date)
    df_operations['标准设备ID'] = df_operations['摄像头编号'].apply(clean_device_id)
    df_operations['采集时长_数值'] = pd.to_numeric(df_operations['采集时长'], errors='coerce')
    
    df_qa['标准日期'] = df_qa['采集日期'].apply(clean_date)
    df_qa['标准设备ID'] = df_qa['设备ID'].apply(clean_device_id)
    df_qa['原始上送时长_数值'] = pd.to_numeric(df_qa['原始上送时长'], errors='coerce')
    df_qa['运营端不合格时长_数值'] = pd.to_numeric(df_qa['运营端不合格时长'], errors='coerce')
    
    if '算法端可接受时长' in df_qa.columns:
        df_qa['算法端可接受时长_数值'] = pd.to_numeric(df_qa['算法端可接受时长'], errors='coerce')
    
    print(f"✓ 数据清洗完成")
    print()
    
    # 创建设备ID到地点的映射
    print("创建映射关系...")
    device_location_map = create_device_mapping(df_operations)
    print(f"✓ 创建了 {len(device_location_map)} 个设备ID映射")
    
    # 聚合Operations数据（按日期和设备ID）
    df_ops_agg = df_operations.groupby(['标准日期', '标准设备ID']).agg({
        '采集时长_数值': 'sum'
    }).reset_index()
    df_ops_agg.rename(columns={'采集时长_数值': '日报截屏上送时长'}, inplace=True)
    
    print(f"✓ Operations表聚合: {len(df_ops_agg)} 条")
    print()
    
    # 聚合QA数据（按日期和设备ID）
    print("聚合QA数据（按日期和设备ID）...")
    df_qa_valid = df_qa[df_qa['标准日期'].notna() & df_qa['标准设备ID'].notna()].copy()
    
    agg_dict = {
        '采集日期': 'first',
        '设备ID': 'first',
        '原始上送时长_数值': 'sum',
        '运营端不合格时长_数值': 'sum',
        '任务描述': 'first'
    }
    
    if '算法端可接受时长_数值' in df_qa_valid.columns:
        agg_dict['算法端可接受时长_数值'] = 'sum'
    
    df_qa_agg = df_qa_valid.groupby(['标准日期', '标准设备ID']).agg(agg_dict).reset_index()
    
    print(f"✓ QA表聚合: {len(df_qa_agg)} 条（从 {len(df_qa)} 条聚合而来）")
    print()
    
    # 为聚合后的QA表添加地点
    print("添加地点信息...")
    df_qa_agg['采集地点'] = df_qa_agg['标准设备ID'].map(device_location_map)
    matched_count = df_qa_agg['采集地点'].notna().sum()
    print(f"✓ 成功匹配地点: {matched_count} 条")
    print()
    
    # 关联Operations数据
    print("关联Operations数据...")
    df_merged = df_qa_agg.merge(df_ops_agg, on=['标准日期', '标准设备ID'], how='left')
    print(f"✓ 关联完成: {len(df_merged)} 条")
    print()
    
    # 构建输出表
    print("构建输出表...")
    df_output = pd.DataFrame()
    
    # 基础字段
    df_output['采集日期'] = df_merged['采集日期']
    df_output['设备ID'] = df_merged['设备ID']
    df_output['采集地点'] = df_merged['采集地点']
    
    # 日报截屏上送时长（小时）- 来自Operations表
    df_output['日报截屏上送时长（小时）'] = df_merged['日报截屏上送时长'].fillna(0).round(2)
    
    # 原始上送时长 - 来自QA表聚合（分钟）
    df_output['原始上送时长（分钟）'] = df_merged['原始上送时长_数值'].fillna(0).round(2)
    df_output['原始上送时长（小时）'] = (df_merged['原始上送时长_数值'] / 60).fillna(0).round(2)
    
    # 运营端不合格时长 - 来自QA表聚合（分钟）
    df_output['运营端不合格时长（分钟）'] = df_merged['运营端不合格时长_数值'].fillna(0).round(2)
    df_output['运营端不合格时长（小时）'] = (df_merged['运营端不合格时长_数值'] / 60).fillna(0).round(2)
    
    # 算法端可接受时长
    if '算法端可接受时长_数值' in df_merged.columns:
        df_output['算法端可接受时长（分钟）'] = df_merged['算法端可接受时长_数值'].fillna(0).round(2)
        df_output['算法端可接受时长（小时）'] = (df_merged['算法端可接受时长_数值'] / 60).fillna(0).round(2)
    
    # 计算不合格时长占比
    def calc_ratio(row):
        total = row['原始上送时长（分钟）']
        unqualified = row['运营端不合格时长（分钟）']
        if total > 0:
            ratio = (unqualified / total) * 100
            return f"{round(ratio, 2)}%"
        return "0%"
    
    df_output['不合格时长占比'] = df_output.apply(calc_ratio, axis=1)
    
    # 数据记录差异 = 原始上送时长（小时） - 日报截屏上送时长（小时）
    df_output['数据记录差异'] = (
        df_output['原始上送时长（小时）'] - df_output['日报截屏上送时长（小时）']
    ).round(2)
    
    # 任务描述
    df_output['任务描述'] = df_merged['任务描述']
    
    # 是否试采集（没有采集点的标记为"待确认"，有采集点的为空）
    def check_trial(row):
        if pd.isna(row['采集地点']) or row['采集地点'] == '':
            return '待确认'
        else:
            return ''
    
    df_output['是否试采集'] = df_output.apply(check_trial, axis=1)
    
    # 按日期和设备ID排序
    df_output = df_output.sort_values(['采集日期', '设备ID'], ascending=[True, True]).reset_index(drop=True)
    
    print(f"✓ 输出表构建完成: {len(df_output)} 条记录")
    print()
    
    # 保存文件
    print("保存文件...")
    df_output.to_csv('result.csv', index=False, encoding='utf-8-sig')
    
    print(f"✓ 聚合报表已保存: result.csv")
    print()
    
    # 统计摘要
    print("=" * 80)
    print("✓ 报表生成完成！")
    print("=" * 80)
    print()
    print("📊 数据统计:")
    print(f"  - 原始QA数据: {len(df_qa)} 条")
    print(f"  - 聚合后记录: {len(df_output)} 条")
    print(f"  - 有地点信息: {matched_count} 条 ({round(matched_count/len(df_output)*100, 1)}%)")
    print(f"  - 无地点信息: {len(df_output) - matched_count} 条")
    print()
    print("📁 输出文件:")
    print(f"  - result.csv ({len(df_output)} 行，按日期+设备ID聚合)")
    print()
    print("前5行预览:")
    print(df_output.head(5).to_string())
    print()


if __name__ == '__main__':
    main()
