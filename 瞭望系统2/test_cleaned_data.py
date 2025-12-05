from flask import Flask, session, render_template_string
import datetime

app = Flask(__name__)
app.secret_key = 'test_key'

# 模拟清洗后的数据
test_cleaned_data = [
    {
        'id': 1,
        'title': '测试标题1',
        'source': 'baidu',
        'summary': '这是测试摘要1，用于验证清洗后数据的显示功能。',
        'crawled_at': '2025-12-05 14:00:00'
    },
    {
        'id': 2,
        'title': '测试标题2',
        'source': 'weibo',
        'summary': '这是测试摘要2，用于验证清洗后数据的显示功能。',
        'crawled_at': '2025-12-05 14:01:00'
    }
]

@app.route('/test_cleaned_data')
def test_cleaned_data_display():
    # 模拟session数据
    session['cleaned_data'] = test_cleaned_data
    session['analysis_results'] = {'test': 'result'}
    
    # 简单的HTML模板，包含清洗后数据的显示部分
    template = '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>测试清洗后数据显示</title>
        <style>
            .result-section {
                background-color: #f8f9fa;
                padding: 20px;
                margin: 20px 0;
                border-radius: 8px;
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
            }
            
            .section-title {
                color: #333;
                font-size: 1.5em;
                margin-bottom: 15px;
                border-bottom: 2px solid #ddd;
                padding-bottom: 10px;
            }
            
            .cleaned-data-container {
                overflow-x: auto;
                border-radius: 8px;
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
                background-color: white;
            }
            
            .data-table {
                width: 100%;
                border-collapse: collapse;
                font-size: 0.9em;
            }
            
            .data-table th, .data-table td {
                padding: 12px 15px;
                text-align: left;
                border-bottom: 1px solid #e0e0e0;
            }
            
            .data-table th {
                background-color: #f8f9fa;
                font-weight: 600;
                color: #333;
                border-bottom: 2px solid #ddd;
            }
            
            .data-table tbody tr {
                transition: background-color 0.2s ease;
            }
            
            .data-table tbody tr:hover {
                background-color: #f8f9fa;
            }
            
            .data-title-cell {
                font-weight: 500;
                color: #333;
                max-width: 250px;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }
            
            .data-source {
                font-weight: 500;
                color: #007bff;
                max-width: 120px;
            }
            
            .data-summary {
                max-width: 400px;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
                color: #666;
            }
            
            .data-date {
                color: #888;
                font-size: 0.85em;
                min-width: 150px;
            }
        </style>
    </head>
    <body>
        <div class="result-section">
            <h2 class="section-title">清洗后数据</h2>
            <div class="cleaned-data-container">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>标题</th>
                            <th>数据源</th>
                            <th>摘要</th>
                            <th>抓取时间</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for data in cleaned_data %}
                            <tr>
                                <td class="data-title-cell">{{ data.title }}</td>
                                <td class="data-source">
                                    {% if data.source == 'baidu' %}百度搜索{% endif %}
                                    {% if data.source == 'weibo' %}微博热搜{% endif %}
                                    {% if data.source == 'sina' %}新浪新闻{% endif %}
                                </td>
                                <td class="data-summary">{{ data.summary }}</td>
                                <td class="data-date">{{ data.crawled_at }}</td>
                            </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </body>
    </html>
    '''
    
    return render_template_string(template, cleaned_data=test_cleaned_data)

if __name__ == '__main__':
    app.run(debug=True, port=5001)
