#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
详细测试百度搜索响应和编码问题
"""

import requests
import gzip
import io

def test_baidu_detailed():
    """详细测试百度搜索"""
    print("详细测试百度搜索响应和编码...")
    
    query = "成都"
    url = f"https://www.baidu.com/s?wd={query}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Referer': 'https://www.baidu.com/',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Cache-Control': 'max-age=0',
        'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"Windows"',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'same-origin',
        'Sec-Fetch-User': '?1',
    }
    
    try:
        # 发送请求，允许重定向，不自动解压gzip
        response = requests.get(url, headers=headers, timeout=10, stream=True, allow_redirects=True)
        response.raise_for_status()
        
        print(f"\n1. 响应状态码: {response.status_code}")
        
        print(f"\n2. 请求历史:")
        for i, resp in enumerate(response.history):
            print(f"   {i+1}. {resp.status_code} -> {resp.url}")
        print(f"   最终URL: {response.url}")
        
        print(f"\n2. 响应头:")
        for key, value in response.headers.items():
            print(f"   {key}: {value}")
        
        print(f"\n3. 自动检测编码: {response.apparent_encoding}")
        print(f"   服务器声明编码: {response.encoding}")
        
        # 读取原始内容
        raw_content = response.raw.read()
        print(f"\n4. 原始内容大小: {len(raw_content)} 字节")
        
        # 如果内容为空，尝试使用response.text
        if len(raw_content) == 0:
            print(f"\n5. 原始内容为空，尝试使用response.text获取内容...")
            try:
                text_content = response.text
                print(f"   response.text大小: {len(text_content)} 字符")
                if text_content:
                    print(f"   前200字符: {repr(text_content[:200])}")
            except Exception as e:
                print(f"   获取response.text失败: {e}")
        
        # 检查是否为gzip压缩
        elif response.headers.get('Content-Encoding') == 'gzip':
            print(f"\n5. 内容是gzip压缩的，正在解压...")
            try:
                # 使用gzip解压
                buffer = io.BytesIO(raw_content)
                with gzip.GzipFile(fileobj=buffer, mode='rb') as f:
                    decompressed_content = f.read()
                print(f"   解压后大小: {len(decompressed_content)} 字节")
                
                # 尝试多种编码解码
                encodings = ['utf-8', 'gbk', 'gb2312', 'iso-8859-1']
                for encoding in encodings:
                    try:
                        decoded_text = decompressed_content.decode(encoding)
                        print(f"\n7. 使用 {encoding} 解码成功")
                        print(f"   前200字符: {repr(decoded_text[:200])}")
                    except UnicodeDecodeError:
                        print(f"   使用 {encoding} 解码失败")
                        continue
                        
            except Exception as e:
                print(f"   解压失败: {e}")
        
        else:
            print(f"\n5. 内容未压缩")
            # 尝试多种编码解码
            encodings = ['utf-8', 'gbk', 'gb2312', 'iso-8859-1']
            for encoding in encodings:
                try:
                    decoded_text = raw_content.decode(encoding)
                    print(f"\n6. 使用 {encoding} 解码成功")
                    print(f"   前200字符: {repr(decoded_text[:200])}")
                except UnicodeDecodeError:
                    print(f"   使用 {encoding} 解码失败")
                    continue
    
    except Exception as e:
        print(f"\n错误: {e}")

if __name__ == "__main__":
    test_baidu_detailed()
