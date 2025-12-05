#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
百度搜索功能测试脚本
用于验证baidu_search函数是否能正常工作
"""

import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import baidu_search

def test_baidu_search():
    """测试百度搜索功能"""
    print("=== 百度搜索功能测试 ===")
    
    # 测试关键词列表
    keywords = ["中国", "科技", "人工智能"]
    
    for keyword in keywords:
        print(f"\n测试关键词: {keyword}")
        try:
            # 调用baidu_search函数
            results = baidu_search([keyword], limit=5)
            
            print(f"成功获取 {len(results)} 条结果")
            
            # 打印前3条结果的详细信息
            for i, result in enumerate(results[:3]):
                print(f"\n结果 {i+1}:")
                print(f"标题: {result.get('title', 'N/A')[:50]}...")
                print(f"摘要: {result.get('summary', 'N/A')[:100]}...")
                print(f"URL: {result.get('url', 'N/A')}")
                print(f"封面URL: {result.get('cover_url', 'N/A')}")
        
        except Exception as e:
            print(f"测试失败: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    test_baidu_search()
