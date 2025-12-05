#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查看百度搜索原始HTML内容的脚本
用于分析百度搜索响应的结构
"""

import requests
import urllib.parse
from bs4 import BeautifulSoup
import bs4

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
    'Sec-Fetch-User': '?1',
    'Cache-Control': 'max-age=0',
    'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
    'Sec-Ch-Ua-Mobile': '?0',
    'Sec-Ch-Ua-Platform': '"Windows"',
}

# 测试关键词
keyword = "中国"
encoded_query = urllib.parse.quote(keyword)

# 构建URL
url = f"https://www.baidu.com/s?wd={encoded_query}&pn=0&rn=10"

print(f"请求URL: {url}")
print("\n发送请求...")

# 发送请求 - 禁用自动解压，手动处理
try:
    response = requests.get(
        url, 
        headers=headers, 
        timeout=10, 
        allow_redirects=True,
        stream=True  # 启用流模式
    )
    response.raise_for_status()
    
    # 手动解压内容
    content = response.raw.read()
    encoding = response.headers.get('Content-Encoding')
    
    if encoding == 'br':
        import brotli
        content = brotli.decompress(content)
    elif encoding == 'gzip':
        import gzip
        content = gzip.decompress(content)
    elif encoding == 'deflate':
        import zlib
        content = zlib.decompress(content)
    
    print(f"\n响应状态码: {response.status_code}")
    print(f"响应URL: {response.url}")
    print(f"响应原始编码: {response.encoding}")
    print(f"响应内容字节数: {len(content)} 字节")
    print(f"响应头 Content-Encoding: {response.headers.get('Content-Encoding', '无')}")
    print(f"响应头 Content-Type: {response.headers.get('Content-Type', '无')}")
    print(f"响应头 Server: {response.headers.get('Server', '无')}")
    
    # 处理 Set-Cookie 头
    set_cookie_count = 0
    for key in response.headers:
        if key.lower() == 'set-cookie':
            set_cookie_count += 1
    print(f"响应头 Set-Cookie: {set_cookie_count} 个")
    
    # 尝试多种方式解码
    html_content = None
    encodings_to_try = ['utf-8', 'gbk', 'gb2312', 'iso-8859-1']
    
    for encoding in encodings_to_try:
        try:
            html_content = content.decode(encoding)
            print(f"\n使用 {encoding} 解码成功")
            # 保存原始HTML到文件
            with open("baidu_response.html", "w", encoding="utf-8") as f:
                f.write(html_content)
            print(f"原始HTML已保存到 baidu_response.html")
            break
        except UnicodeDecodeError:
            print(f"使用 {encoding} 解码失败")
    
    if html_content:
        # 导入BeautifulSoup用于解析
        from bs4 import BeautifulSoup
        
        # 解析HTML结构
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # 保存HTML内容到文件以便进一步分析
    with open('baidu_response.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    # 打印基本信息
    print(f"\nHTML内容已保存到 baidu_response.html")
    print(f"页面标题: {soup.title.string if soup.title else '无标题'}")
    
    # 直接查找所有result元素
    result_elements = soup.find_all('div', class_='result')
    print(f"\n找到 {len(result_elements)} 个 class='result' 的元素")
    
    # 查找所有c-container元素
    c_container_elements = soup.find_all('div', class_='c-container')
    print(f"找到 {len(c_container_elements)} 个 class='c-container' 的元素")
    
    # 查找所有标题元素
    title_elements = soup.find_all('h3', class_='t')
    print(f"找到 {len(title_elements)} 个 class='t' 的标题元素")
    
    # 详细检查前几个标题元素及其父容器
    for i, title in enumerate(title_elements[:3]):
        print(f"\n标题 {i}:")
        print(f"  文本: {title.text.strip()}")
        
        # 查找链接
        a_tag = title.find('a')
        if a_tag:
            print(f"  链接: {a_tag.get('href', '')}")
        
        # 查找父容器
        parent = title.parent
        while parent and isinstance(parent, bs4.element.Tag):
            classes = parent.get('class', [])
            if classes:
                print(f"  父容器类名: {' '.join(classes)}")
                # 检查是否是结果容器
                if 'result' in classes or 'c-container' in classes:
                    # 查找摘要
                    summary = parent.find('div', class_=['c-abstract', 'abstract'])
                    if summary:
                        print(f"  摘要: {summary.text.strip()[:100]}...")
                    break
            parent = parent.parent
            
        # 检查是否有JavaScript重定向
        scripts = soup.find_all('script')
        for script in scripts[:10]:
            if 'window.location' in str(script) or 'window.open' in str(script):
                print(f"\n发现JavaScript重定向脚本:\n{script}")
        
        # 检查是否有验证码提示
        if "验证码" in html_content or "captcha" in html_content.lower():
            print("\n发现验证码提示")
        
        # 检查是否有反爬提示
        if "百度安全验证" in html_content:
            print("\n发现百度安全验证页面")
        
except Exception as e:
    print(f"请求错误: {e}")
    import traceback
    traceback.print_exc()
