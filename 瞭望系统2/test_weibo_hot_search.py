#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试微博热搜抓取功能
"""

from app import weibo_hot_search

def test_weibo_hot_search():
    """测试微博热搜抓取"""
    print("测试微博热搜抓取功能...")
    
    # 抓取微博热搜数据
    results = weibo_hot_search(count=10)
    
    print(f"共抓取到 {len(results)} 条微博热搜数据")
    
    # 打印前5条结果
    print("\n前5条微博热搜数据:")
    for i, result in enumerate(results[:5]):
        print(f"\n{i+1}. 排名: {result['rank']}")
        print(f"   标题: {result['title']}")
        print(f"   概要: {result['summary']}")
        print(f"   热度: {result['hot_value']}")
        print(f"   URL: {result['url']}")
    
    print("\n测试完成!")

if __name__ == "__main__":
    test_weibo_hot_search()
