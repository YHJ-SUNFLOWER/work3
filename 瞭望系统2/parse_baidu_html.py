import os
from bs4 import BeautifulSoup

# 读取保存的HTML文件
if os.path.exists('baidu_response.html'):
    with open('baidu_response.html', 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    # 解析HTML
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # 1. 查找所有标题元素
    print("=== 查找所有标题元素 ===")
    titles = soup.find_all(['h3', 'a'], class_=['t', 'c-title'])
    print(f"找到 {len(titles)} 个标题元素")
    
    # 2. 查找所有结果容器
    print("\n=== 查找所有结果容器 ===")
    containers = []
    
    # 尝试不同的容器类型
    for selector in [
        'div.result',
        'div.c-container', 
        'div.result.c-container',
        'div#content_left > div'
    ]:
        found = soup.select(selector)
        containers.extend(found)
        print(f"选择器 '{selector}' 找到 {len(found)} 个元素")
    
    # 去重容器
    unique_containers = []
    seen = set()
    for container in containers:
        if container not in seen:
            seen.add(container)
            unique_containers.append(container)
    
    print(f"\n总共找到 {len(unique_containers)} 个唯一容器")
    
    # 3. 提取每个容器的信息
    print("\n=== 提取容器信息 ===")
    for i, container in enumerate(unique_containers[:10]):
        print(f"\n容器 {i}:")
        
        # 提取类名
        classes = container.get('class', [])
        if classes:
            print(f"  类名: {' '.join(classes)}")
        
        # 提取标题
        title = container.find(['h3', 'div'], class_=['t', 'c-title'])
        if title:
            title_text = title.get_text(strip=True)
            print(f"  标题: {title_text[:50]}..." if len(title_text) > 50 else f"  标题: {title_text}")
        
        # 提取链接
        link = container.find('a', href=True)
        if link:
            link_href = link.get('href', '')
            if link_href and not link_href.startswith('javascript:'):
                print(f"  链接: {link_href[:50]}..." if len(link_href) > 50 else f"  链接: {link_href}")
        
        # 提取摘要
        summary = container.find('div', class_=['c-abstract', 'abstract'])
        if summary:
            summary_text = summary.get_text(strip=True)
            print(f"  摘要: {summary_text[:100]}..." if len(summary_text) > 100 else f"  摘要: {summary_text}")
else:
    print("baidu_response.html 文件不存在")