# 智能瞭望数据分析处理系统

一个集数据抓取、存储、分析和可视化于一体的网络数据监控平台，支持多数据源信息采集与智能分析。

## 功能特点

### 1. 用户认证系统
- 用户注册与登录
- 会话管理与权限控制

### 2. 多源数据抓取
- 百度搜索数据抓取
- 微博热搜数据抓取
- 新浪新闻数据抓取
- 自定义抓取参数（间隔、数量）
- 抓取历史记录跟踪

### 3. 数据仓库管理
- 结构化数据存储
- 全文搜索功能
- 多维度筛选（数据源、日期）
- 数据生命周期管理

### 4. 智能数据分析
- 数据清洗与预处理
- 关键词自动提取
- 数据源分布统计
- 内容摘要生成

### 5. 数据可视化
- 仪表盘统计卡片
- 数据源分布饼图
- 抓取趋势折线图
- 关键词云可视化
- 交互式数据图表

## 环境搭建

1. **创建虚拟环境**
   ```bash
   python -m venv venv
   ```

2. **激活虚拟环境**
   - Windows (命令提示符):
     ```bash
     venv\Scripts\activate
     ```
   - Windows (PowerShell):
     ```bash
     .\venv\Scripts\Activate.ps1
     ```
   - Linux/macOS:
     ```bash
     source venv/bin/activate
     ```

3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

4. **初始化数据库**
   ```bash
   python init_db.py
   ```

## 使用方法

### 启动系统

```bash
python -m flask run --host=0.0.0.0 --port=5000
```

然后在浏览器中访问：http://localhost:5000

### 系统操作流程

1. **用户注册与登录**
   - 首次使用需注册账号
   - 登录后进入系统仪表盘

2. **数据抓取**
   - 在仪表盘或数据抓取页面输入关键词
   - 选择数据源（百度搜索/微博热搜/新浪新闻）
   - 设置结果数量和抓取间隔
   - 点击开始抓取按钮

3. **查看与管理数据**
   - 在抓取结果页面查看最新数据
   - 在数据仓库页面管理所有存储数据
   - 使用搜索和筛选功能查找特定数据

4. **数据分析与可视化**
   - 在数据分析页面进行数据清洗和分析
   - 查看各种可视化图表
   - 导出分析结果

## 项目结构

```
.
├── app.py              # 主应用程序
├── init_db.py          # 数据库初始化脚本
├── requirements.txt    # 依赖文件
├── README.md           # 项目说明文档
├── templates/          # HTML模板文件
│   ├── dashboard.html      # 仪表盘页面
│   ├── login.html          # 登录页面
│   ├── register.html       # 注册页面
│   ├── crawl_data.html     # 数据抓取页面
│   ├── crawl_results.html  # 抓取结果页面
│   ├── data_warehouse.html # 数据仓库页面
│   └── data_analysis.html  # 数据分析页面
└── venv/               # 虚拟环境目录
```

## 技术栈

### 后端
- Python 3.8+
- Flask 框架
- SQLAlchemy ORM
- SQLite 数据库

### 前端
- HTML5
- CSS3
- JavaScript (ES6+)
- Chart.js 图表库

### 数据处理
- Requests (HTTP请求)
- BeautifulSoup (网页解析)
- jieba (中文分词)

## 数据模型

### User
- id: 用户ID
- username: 用户名
- email: 邮箱
- password_hash: 密码哈希值
- created_at: 创建时间

### CrawledData
- id: 数据ID
- title: 标题
- url: URL地址
- summary: 内容摘要
- content: 完整内容
- source: 数据源
- keywords: 关键词
- crawled_at: 抓取时间

### CrawlLog
- id: 日志ID
- keyword: 搜索关键词
- source: 数据源
- status: 状态（success/failed）
- message: 消息
- timestamp: 时间戳

## 注意事项

1. 请遵守各网站的爬虫协议(robots.txt)
2. 请勿设置过短的抓取间隔，避免给目标网站造成压力
3. 本项目仅供学习和研究使用
4. 生产环境建议使用MySQL或PostgreSQL数据库
5. 定期备份数据库以防止数据丢失

## 百度搜索爬虫程序

### 功能说明
这是一个独立的百度搜索动态参数爬虫程序，支持通过`wd`参数进行动态关键词搜索。

### 使用方法

1. **确保虚拟环境已激活**

2. **运行爬虫**
   ```bash
   python baidu_spider.py
   ```

3. **自定义参数**
   在`baidu_spider.py`文件的`main`函数中，您可以修改`keywords`列表来自定义要搜索的关键词：
   ```python
   keywords = ["成都", "Python", "人工智能"]
   ```

### 爬虫特点
- 支持动态参数搜索
- 模拟浏览器请求头，提高爬取成功率
- 自动处理编码问题，确保中文内容正确显示
- 包含错误处理机制
- 支持批量搜索

## 扩展建议

1. 添加代理IP池支持，提高抓取稳定性
2. 实现多线程/异步爬虫，提高抓取效率
3. 增加更多数据源支持
4. 实现定时自动抓取功能
5. 增强数据分析算法，提供更深入的洞察
6. 添加数据导出功能（CSV、Excel、PDF）
7. 实现用户权限分级管理
