#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试百度搜索响应
"""

import requests
import random

# 设置请求头
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    'Accept-Encoding': 'gzip, deflate, br',
    'Referer': 'https://www.baidu.com/',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-Fetch-User': '?1'
}

# 测试直接请求
print("测试直接请求百度搜索...")

# 构建URL
url = 'https://www.baidu.com/s?wd=成都'

# 发送请求
response = requests.get(url, headers=headers, timeout=10)

print(f"响应状态码: {response.status_code}")
print(f"响应头: {dict(response.headers)}")
print(f"响应编码: {response.encoding}")
print(f"响应明显编码: {response.apparent_encoding}")
print(f"响应内容类型: {response.headers.get('Content-Type')}")
print(f"响应内容长度: {len(response.content)}")

# 尝试多种编码方式解码
encodings = ['utf-8', 'gbk', 'gb2312', 'iso-8859-1']
for encoding in encodings:
    try:
        content = response.content.decode(encoding)
        print(f"\n使用{encoding}解码成功，前500字符:")
        print(content[:500] + "...")
        break
    except Exception as e:
        print(f"使用{encoding}解码失败: {e}")

# 保存原始响应内容
with open('baidu_response_raw.html', 'wb') as f:
    f.write(response.content)
print("\n已保存原始响应内容到 baidu_response_raw.html")
