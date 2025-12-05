#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
百度搜索爬虫程序
技术栈：Python3 + requests
功能：支持动态参数的百度搜索爬虫，获取搜索结果页面的文本数据
"""

import requests
import urllib.parse
from urllib.parse import quote

def baidu_search(keyword):
    """
    执行百度搜索并返回响应内容
    
    参数:
        keyword: 搜索关键词（字符串）
        
    返回:
        response.text: 搜索结果页面的HTML文本内容
    """
    # 构建请求URL
    base_url = "https://www.baidu.com/s"
    params = {
        "wd": keyword
    }
    
    # 设置请求头，模拟浏览器行为 - 移除Accept-Encoding，让requests自动处理
    headers = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
        "Cache-Control": "max-age=0",
        "Connection": "keep-alive",
        "Host": "www.baidu.com",
        "Sec-Ch-Ua": "\"Chromium\";v=\"142\", \"Microsoft Edge\";v=\"142\", \"Not_A Brand\";v=\"99\"",
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": "\"Windows\"",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142"
    }
    
    try:
        # 发送GET请求 - 让requests自动处理压缩和编码
        response = requests.get(
            url=base_url,
            params=params,
            headers=headers,
            timeout=10,
            allow_redirects=True
        )
        
        # 检查响应状态码
        response.raise_for_status()
        
        # 使用requests自动检测的编码
        response.encoding = response.apparent_encoding
        
        print(f"\n✅ 搜索关键词: {keyword}")
        print(f"🌐 请求URL: {response.url}")
        print(f"📊 响应状态: {response.status_code} {response.reason}")
        print(f"📝 响应长度: {len(response.text)} 字符")
        print(f"📋 内容编码: {response.encoding}")
        
        return response.text
        
    except requests.exceptions.RequestException as e:
        print(f"\n❌ 请求失败: {e}")
        return None

def main():
    """
    主函数，用于测试爬虫程序
    """
    print("""
    ======================================
        百度搜索爬虫程序
    ======================================
    技术栈: Python3 + requests
    功能: 支持动态参数的百度搜索爬虫
    """)
    
    # 示例搜索关键词
    keywords = ["成都", "Python", "人工智能"]
    
    for keyword in keywords:
        print(f"\n\n🔍 正在搜索: {keyword}")
        print("-" * 50)
        
        # 执行搜索
        html_content = baidu_search(keyword)
        
        if html_content:
            # 可以在这里添加数据解析逻辑
            # 例如：提取标题、摘要、URL等
            print("\n📄 页面内容前500字符:")
            print(html_content[:500] + "...")
        
        print("=" * 50)

if __name__ == "__main__":
    main()
