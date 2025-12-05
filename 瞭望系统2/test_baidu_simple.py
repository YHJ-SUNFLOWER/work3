#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简单测试百度爬虫功能
"""

from app import baidu_search, parse_baidu_results

def simple_test():
    """简单测试百度搜索结果解析"""
    print("测试百度爬虫...")
    
    # 搜索关键词
    keyword = "成都"
    count = 1
    
    print(f"搜索关键词: {keyword}")
    
    # 获取搜索结果
    results = baidu_search(keyword, count=count)
    print(f"获取到 {len(results)} 页搜索结果")
    
    if results:
        print("HTML内容前50字符:", repr(results[0][:50]))
    
    # 解析搜索结果
    parsed_results = parse_baidu_results(results)
    print(f"解析到 {len(parsed_results)} 条有效结果")
    
    if parsed_results:
        print("第一条结果标题:", parsed_results[0]['title'])
        print("第一条结果URL:", parsed_results[0]['url'])
    
    print("测试完成!")

if __name__ == "__main__":
    simple_test()
