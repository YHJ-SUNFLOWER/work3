# 获取百度搜索页面HTML以分析结构
import requests
import time
import random

# 设置请求头
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

def get_baidu_html(keyword):
    """获取百度搜索页面的HTML内容"""
    url = f'https://www.baidu.com/s?wd={keyword}'
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        # 保存HTML内容到文件
        with open(f'baidu_{keyword}.html', 'w', encoding='utf-8') as f:
            f.write(response.text)
        
        print(f'已保存百度搜索"{keyword}"的HTML内容到 baidu_{keyword}.html')
        print(f'响应状态码: {response.status_code}')
        print(f'页面编码: {response.encoding}')
        print(f'页面大小: {len(response.text)} 字节')
        
        # 输出页面前1000个字符
        print('\n页面前1000个字符:')
        print(response.text[:1000])
        
        return response.text
    except Exception as e:
        print(f'获取百度页面失败: {e}')
        return None

if __name__ == '__main__':
    get_baidu_html('成都')