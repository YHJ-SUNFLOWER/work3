from app import baidu_search
import logging

# 设置日志级别
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def test_baidu_search():
    """
    测试百度搜索功能
    """
    print("开始测试百度搜索功能...")
    
    # 测试关键词
    keywords = ["中国", "科技"]
    limit = 10
    
    try:
        # 调用百度搜索函数
        results = baidu_search(keywords, limit)
        
        print(f"\n搜索结果总数: {len(results)}")
        print("\n前5条搜索结果:")
        
        for i, result in enumerate(results[:5], 1):
            print(f"\n第{i}条:")
            print(f"标题: {result.get('title', 'N/A')}")
            print(f"摘要: {result.get('summary', 'N/A')[:100]}...")
            print(f"URL: {result.get('url', 'N/A')}")
            print(f"封面URL: {result.get('cover_url', 'N/A')}")
        
        print("\n百度搜索测试完成！")
        return True
        
    except Exception as e:
        print(f"百度搜索测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_baidu_search()