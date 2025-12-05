#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试微博热搜API原始响应
"""

import requests
import json

def test_weibo_raw_response():
    """测试微博热搜API原始响应"""
    print("测试微博热搜API原始响应...")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Referer': 'https://weibo.com/',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }
    
    url = 'https://weibo.com/ajax/statuses/hot_band'
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应头: {response.headers}")
        
        # 解析JSON
        data = response.json()
        
        # 打印完整数据结构
        print(f"\n完整响应数据:")
        print(json.dumps(data, ensure_ascii=False, indent=2))
        
        # 打印band_list第一个元素的详细结构
        if 'data' in data and 'band_list' in data['data'] and data['data']['band_list']:
            print(f"\n第一个热搜项详细结构:")
            print(json.dumps(data['data']['band_list'][0], ensure_ascii=False, indent=2))
            
    except Exception as e:
        print(f"错误: {e}")

if __name__ == "__main__":
    test_weibo_raw_response()
