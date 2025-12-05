import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import crawl_data
import logging

# 设置日志级别
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# 测试crawl_data函数
if __name__ == "__main__":
    try:
        keyword = "中国"
        count = 5
        data_source = "baidu"
        
        print(f"\n开始测试爬虫功能，关键词：{keyword}，数量：{count}，数据源：{data_source}")
        print("-" * 50)
        
        # 调用爬虫函数
        results = crawl_data(keyword, count, data_source)
        
        print(f"\n爬虫测试完成，共获取 {len(results)} 条结果")
        print("-" * 50)
        
        # 打印结果详情
        for i, result in enumerate(results, 1):
            print(f"\n结果 {i}:")
            print(f"标题: {result.get('title', 'N/A')}")
            print(f"摘要: {result.get('summary', 'N/A')[:100]}..." if result.get('summary') else "摘要: N/A")
            print(f"URL: {result.get('url', 'N/A')}")
            print(f"来源: {result.get('source', 'N/A')}")
            print(f"发布时间: {result.get('publish_time', 'N/A')}")
            print(f"封面URL: {result.get('cover_url', 'N/A')}")
            print("-" * 30)
            
    except Exception as e:
        print(f"测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()