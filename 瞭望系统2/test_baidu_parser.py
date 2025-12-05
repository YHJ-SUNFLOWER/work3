# 测试百度爬虫解析功能
import gzip
import io
from app import baidu_search, parse_baidu_results

def test_baidu_parser():
    print("测试百度爬虫解析功能...")
    
    # 进行百度搜索
    keyword = "成都"
    count = 1
    print(f"搜索关键词: {keyword}, 搜索数量: {count}")
    
    try:
        # 获取搜索结果
        results = baidu_search(keyword, count=count)
        print(f"获取到 {len(results)} 页搜索结果")
        
        # 保存HTML内容以便分析
        if results:
            html_content = results[0]
            
            # 尝试解压缩gzip内容
            try:
                html_content = gzip.decompress(html_content).decode('utf-8')
                print("检测到gzip压缩，已解压缩")
            except:
                # 尝试直接解码
                try:
                    html_content = html_content.decode('utf-8')
                except:
                    try:
                        html_content = html_content.decode('gbk')
                    except:
                        print("无法解码HTML内容")
                        html_content = str(html_content)[:2000]  # 只保留前2000字符
        
            # 只保存前2000字符以避免文件过大
            with open(f"baidu_test_{keyword}.html", "w", encoding="utf-8") as f:
                f.write(html_content[:2000])
            print(f"已保存HTML内容到 baidu_test_{keyword}.html")
            
            # 打印前500个字符以快速查看
            print("\nHTML内容前500字符:")
            print(html_content[:500] + "...")
        
        # 解析搜索结果
        parsed_results = parse_baidu_results(results)
        print(f"解析到 {len(parsed_results)} 条有效结果")
        
        # 打印前3条结果
        print("\n前3条结果:")
        for i, item in enumerate(parsed_results[:3]):
            print(f"\n结果 {i+1}:")
            print(f"标题: {item.get('title', '')[:50]}...")
            print(f"URL: {item.get('url', '')}")
            print(f"概要: {item.get('summary', '')[:100]}...")
            print(f"封面URL: {item.get('cover_url', '')}")
            print("-" * 50)
            
        print("\n测试完成!")
        return True
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_baidu_parser()