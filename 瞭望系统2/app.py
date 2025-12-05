import os
import sqlite3
import time
import random
import requests
import re
import json
import gzip
from io import BytesIO
from bs4 import BeautifulSoup
# 暂时注释掉pandas和numpy，等待安装完成
# import pandas as pd
# import numpy as np
from datetime import datetime, timedelta
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, send_from_directory, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, current_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import openai
from flask_apscheduler import APScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

# 创建Flask应用
app = Flask(__name__)

# 配置应用
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///lookout.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=30)  # 会话超时时间

# 初始化数据库
db = SQLAlchemy(app)

# 初始化登录管理器
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = '请先登录以访问该页面'
login_manager.login_message_category = 'info'

# 加载环境变量
load_dotenv()

# 配置OpenAI API
openai.api_key = os.getenv('OPENAI_API_KEY', 'your-default-key-here')

# 初始化调度器
scheduler = APScheduler()

# 定时任务函数
def scheduled_clean_and_analyze():
    """
    定时执行清洗+分析流程的任务函数
    """
    with app.app_context():
        print(f"[定时任务] 开始执行清洗+分析流程: {datetime.now()}")
        
        # 获取需要处理的数据（默认处理最近一天的数据）
        yesterday = datetime.now() - timedelta(days=1)
        all_data = CrawledData.query.filter(
            CrawledData.crawled_at >= yesterday,
            CrawledData.status == 'raw'
        ).all()
        
        if not all_data:
            print("[定时任务] 没有需要处理的数据")
            return
        
        print(f"[定时任务] 找到 {len(all_data)} 条待处理数据")
        
        # 执行数据清洗
        cleaned_data, duplicate_count, noise_count = clean_data(all_data)
        
        # 执行AI分析
        analysis = analyze_data(cleaned_data)
        
        print(f"[定时任务] 完成清洗+分析流程: 清洗 {len(cleaned_data)} 条数据, 去重 {duplicate_count} 条, 去噪 {noise_count} 条")
scheduler.init_app(app)

# 配置调度器
app.config['SCHEDULER_API_ENABLED'] = True  # 启用调度器API
app.config['SCHEDULER_TIMEZONE'] = 'Asia/Shanghai'  # 设置时区为上海

# 定义用户模型
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), default='user')  # admin或user
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# 定义数据模型
class CrawledData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    source = db.Column(db.String(50), nullable=False)  # 数据源，如'baidu'
    keyword = db.Column(db.String(100), nullable=False)  # 搜索关键词
    title = db.Column(db.String(200), nullable=False)  # 标题
    url = db.Column(db.String(500), nullable=False)  # 原始URL
    summary = db.Column(db.Text, nullable=True)  # 概要
    cover_url = db.Column(db.String(500), nullable=True)  # 封面URL
    content = db.Column(db.Text, nullable=True)  # 完整内容
    crawled_at = db.Column(db.DateTime, default=datetime.utcnow)  # 抓取时间
    status = db.Column(db.String(20), default='raw')  # raw, cleaned, analyzed
    is_cleaned = db.Column(db.Boolean, default=False)  # 是否已清洗

# 定义日志模型
class CrawlLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    source = db.Column(db.String(50), nullable=False)
    keyword = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), nullable=False)  # success, failed
    data_count = db.Column(db.Integer, default=0)
    error_message = db.Column(db.Text, nullable=True)
    total_count = db.Column(db.Integer, default=0)
    success_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# 定义定时任务模型
class ScheduledTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)  # 任务名称
    source = db.Column(db.String(50), nullable=False)  # 数据源，如'baidu'
    keyword = db.Column(db.String(100), nullable=False)  # 搜索关键词
    limit = db.Column(db.Integer, default=10)  # 结果数量
    interval = db.Column(db.Integer, default=60)  # 抓取间隔（秒）
    cron_expression = db.Column(db.String(100), nullable=True)  # cron表达式
    is_active = db.Column(db.Boolean, default=False)  # 是否激活
    task_type = db.Column(db.String(20), default='interval')  # interval或cron
    created_at = db.Column(db.DateTime, default=datetime.utcnow)  # 创建时间
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)  # 更新时间

# 加载用户
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# 定时任务执行函数
def execute_scheduled_task(task_id):
    """执行定时抓取任务"""
    with app.app_context():
        task = ScheduledTask.query.get(task_id)
        if not task or not task.is_active:
            return
        
        try:
            # 执行抓取操作
            if task.source == 'baidu':
                parsed_results = baidu_search([task.keyword], limit=task.limit)
            elif task.source == 'weibo':
                parsed_results = weibo_hot_search(count=task.limit)
            elif task.source == 'sina':
                # 新浪新闻抓取逻辑
                parsed_results = []
                search_url = f"https://search.sina.com.cn/?q={task.keyword}&range=all&c=news"
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                response = requests.get(search_url, headers=headers)
                response.encoding = 'utf-8'
                soup = BeautifulSoup(response.text, 'html.parser')
                news_list = soup.find_all('div', class_='box-result clearfix')
                
                for news in news_list[:task.limit]:
                    title_tag = news.find('h2', class_='r-title')
                    if not title_tag:
                        continue
                    a_tag = title_tag.find('a')
                    if not a_tag:
                        continue
                    title = a_tag.text.strip()
                    url = a_tag.get('href')
                    summary_tag = news.find('p', class_='content')
                    summary = summary_tag.text.strip() if summary_tag else ''
                    img_tag = news.find('img', class_='img_wrapper')
                    cover_url = img_tag.get('src') if img_tag else ''
                    
                    parsed_results.append({
                        'title': title,
                        'url': url,
                        'summary': summary,
                        'cover_url': cover_url
                    })
            else:
                return
            
            # 保存结果到数据库
            for result in parsed_results:
                data = CrawledData(
                    source=task.source,
                    keyword=task.keyword,
                    title=result['title'],
                    summary=result['summary'],
                    url=result['url'],
                    cover_url=result['cover_url'],
                    crawled_at=datetime.now()
                )
                db.session.add(data)
            
            db.session.commit()
            
            # 记录日志
            log = CrawlLog(
                source=task.source,
                keyword=task.keyword,
                status='success',
                total_count=task.limit,
                success_count=len(parsed_results),
                created_at=datetime.now()
            )
            db.session.add(log)
            db.session.commit()
            
        except Exception as e:
            # 记录错误日志
            log = CrawlLog(
                source=task.source,
                keyword=task.keyword,
                status='failed',
                error_message=str(e),
                total_count=task.limit,
                success_count=0,
                created_at=datetime.now()
            )
            db.session.add(log)
            db.session.commit()

# 调度器任务管理函数
def add_scheduled_task(task):
    """添加定时任务到调度器"""
    if task.is_active:
        if task.task_type == 'interval':
            trigger = IntervalTrigger(seconds=task.interval)
        elif task.task_type == 'cron':
            # 解析cron表达式
            cron_parts = task.cron_expression.split()
            trigger = CronTrigger(
                minute=cron_parts[0],
                hour=cron_parts[1],
                day=cron_parts[2],
                month=cron_parts[3],
                day_of_week=cron_parts[4]
            )
        else:
            return
        
        scheduler.add_job(
            func=execute_scheduled_task,
            args=[task.id],
            trigger=trigger,
            id=f"task_{task.id}",
            replace_existing=True
        )

# 加载所有活动任务到调度器
def load_scheduled_tasks():
    """启动时加载所有活动任务"""
    with app.app_context():
        tasks = ScheduledTask.query.filter_by(is_active=True).all()
        for task in tasks:
            add_scheduled_task(task)

# 登录路由
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user, remember=True)
            flash('登录成功！', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('用户名或密码错误，请重试', 'danger')
    
    return render_template('login.html')

# 注册路由
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        # 检查用户名是否已存在
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('用户名已存在，请选择其他用户名', 'danger')
            return redirect(url_for('register'))
        
        # 检查密码是否符合要求
        if len(password) < 6:
            flash('密码长度不能少于6位', 'danger')
            return redirect(url_for('register'))
        
        # 检查两次输入的密码是否一致
        if password != confirm_password:
            flash('两次输入的密码不一致，请重试', 'danger')
            return redirect(url_for('register'))
        
        # 创建新用户
        new_user = User(username=username)
        new_user.set_password(password)
        
        # 添加到数据库
        db.session.add(new_user)
        db.session.commit()
        
        flash('注册成功！请使用新账号登录', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

# 登出路由
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('您已成功登出', 'info')
    return redirect(url_for('login'))

# 定时任务管理路由
@app.route('/scheduled_tasks')
@login_required
def scheduled_tasks():
    tasks = ScheduledTask.query.all()
    return render_template('scheduled_tasks.html', title='定时任务管理', tasks=tasks)

@app.route('/scheduled_tasks/add', methods=['GET', 'POST'])
@login_required
def add_scheduled_task():
    if request.method == 'POST':
        name = request.form.get('name')
        source = request.form.get('source')
        keyword = request.form.get('keyword')
        limit = int(request.form.get('limit', 10))
        interval = int(request.form.get('interval', 60))
        cron_expression = request.form.get('cron_expression')
        task_type = request.form.get('task_type', 'interval')
        is_active = request.form.get('is_active') == 'on'
        
        task = ScheduledTask(
            name=name,
            source=source,
            keyword=keyword,
            limit=limit,
            interval=interval,
            cron_expression=cron_expression,
            task_type=task_type,
            is_active=is_active
        )
        
        db.session.add(task)
        db.session.commit()
        
        # 如果任务是激活的，添加到调度器
        if is_active:
            add_scheduled_task(task)
        
        flash('定时任务添加成功！', 'success')
        return redirect(url_for('scheduled_tasks'))
    
    return render_template('add_scheduled_task.html', title='添加定时任务')

@app.route('/scheduled_tasks/edit/<int:task_id>', methods=['GET', 'POST'])
@login_required
def edit_scheduled_task(task_id):
    task = ScheduledTask.query.get_or_404(task_id)
    
    if request.method == 'POST':
        task.name = request.form.get('name')
        task.source = request.form.get('source')
        task.keyword = request.form.get('keyword')
        task.limit = int(request.form.get('limit', 10))
        task.interval = int(request.form.get('interval', 60))
        task.cron_expression = request.form.get('cron_expression')
        task.task_type = request.form.get('task_type', 'interval')
        task.is_active = request.form.get('is_active') == 'on'
        
        db.session.commit()
        
        # 更新调度器中的任务
        scheduler.remove_job(f"task_{task_id}")
        if task.is_active:
            add_scheduled_task(task)
        
        flash('定时任务更新成功！', 'success')
        return redirect(url_for('scheduled_tasks'))
    
    return render_template('edit_scheduled_task.html', title='编辑定时任务', task=task)

@app.route('/scheduled_tasks/delete/<int:task_id>')
@login_required
def delete_scheduled_task(task_id):
    task = ScheduledTask.query.get_or_404(task_id)
    
    # 从调度器中删除任务
    scheduler.remove_job(f"task_{task_id}")
    
    db.session.delete(task)
    db.session.commit()
    
    flash('定时任务删除成功！', 'success')
    return redirect(url_for('scheduled_tasks'))

@app.route('/scheduled_tasks/toggle/<int:task_id>')
@login_required
def toggle_scheduled_task(task_id):
    task = ScheduledTask.query.get_or_404(task_id)
    
    task.is_active = not task.is_active
    db.session.commit()
    
    if task.is_active:
        add_scheduled_task(task)
        flash('定时任务已激活！', 'success')
    else:
        scheduler.remove_job(f"task_{task_id}")
        flash('定时任务已停用！', 'success')
    
    return redirect(url_for('scheduled_tasks'))

# 注册路由已在上方定义

# 仪表盘路由
@app.route('/')
@app.route('/dashboard')
@login_required
def dashboard():
    if not current_user.is_authenticated:
        return redirect(url_for('login'))
    
    # 获取统计数据
    total_data = CrawledData.query.count()
    successful_crawls = CrawlLog.query.filter_by(status='success').count()
    failed_crawls = CrawlLog.query.filter_by(status='failed').count()
    today = datetime.now().date()
    today_crawls = CrawlLog.query.filter(db.func.date(CrawlLog.created_at) == today).count()
    
    # 获取数据源分布数据
    source_data = db.session.query(
        CrawledData.source,
        db.func.count(CrawledData.id).label('count')
    ).group_by(CrawledData.source).all()
    
    # 转换为Chart.js需要的格式
    source_labels = []
    source_values = []
    for source, count in source_data:
        if source == 'baidu':
            source_labels.append('百度搜索')
        elif source == 'weibo':
            source_labels.append('微博热搜')
        elif source == 'sina':
            source_labels.append('新浪新闻')
        source_values.append(count)
    
    # 获取近7天的抓取趋势数据
    trend_data = []
    trend_labels = []
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        trend_labels.append(date.strftime('%m-%d'))
        count = CrawlLog.query.filter(db.func.date(CrawlLog.created_at) == date).count()
        trend_data.append(count)
    
    return render_template('dashboard.html', 
                         title='仪表盘',
                         total_data=total_data, 
                         successful_crawls=successful_crawls, 
                         failed_crawls=failed_crawls, 
                         today_crawls=today_crawls,
                         source_labels=source_labels,
                         source_values=source_values,
                         trend_labels=trend_labels,
                         trend_data=trend_data)

# 数据抓取路由
@app.route('/crawl', methods=['GET', 'POST'])
@login_required
def crawl_data():
    logs = []
    
    if request.method == 'POST':
        keyword = request.form.get('keyword')
        source = request.form.get('source', 'baidu')
        count = int(request.form.get('limit', 10))  # 修改为limit，与表单一致
        interval = int(request.form.get('interval', 1))
        
        if not keyword:
            flash('请输入搜索关键词', 'danger')
            return redirect(url_for('crawl_data'))
        
        try:
            logs.append(f"开始抓取: {source} - {keyword} (数量: {count})")
            
            # 记录本次抓取的开始时间
            crawl_start_time = datetime.now()
            
            if source == 'baidu':
                # 使用现有的百度爬虫
                parsed_results = baidu_search([keyword], limit=count)
                logs.append(f"抓取完成，共获取 {len(parsed_results)} 条数据")
                
                # 保存到数据库
                for result in parsed_results:
                    data = CrawledData(
                        source='baidu',
                        keyword=keyword,
                        title=result['title'],
                        summary=result['summary'],
                        url=result['url'],
                        cover_url=result['cover_url'],
                        crawled_at=datetime.now()  # 使用正确的字段名crawled_at
                    )
                    db.session.add(data)
                
                db.session.commit()
                logs.append(f"数据保存完成，共保存 {len(parsed_results)} 条数据到数据库")
                
                # 记录日志
                log = CrawlLog(
                    source=source,
                    keyword=keyword,
                    status='success',
                    total_count=count,
                    success_count=len(parsed_results),
                    created_at=datetime.now()
                )
                db.session.add(log)
                db.session.commit()
                
                flash(f'数据抓取完成！共获取 {len(parsed_results)} 条数据', 'success')
                
                # 记录本次抓取的信息到会话
                session['last_crawl'] = {
                    'keyword': keyword,
                    'source': source,
                    'start_time': crawl_start_time.strftime('%Y-%m-%d %H:%M:%S'),
                    'count': count
                }
            
            elif source == 'weibo':
                # 实际微博热搜抓取
                logs.append("正在抓取微博热搜数据...")
                
                # 抓取微博热搜数据
                hot_search_results = weibo_hot_search(count=count)
                
                # 保存数据
                for i, item in enumerate(hot_search_results[:count]):
                    data = CrawledData(
                        source='weibo',
                        keyword=keyword,
                        title=item['title'],
                        summary=item['summary'],
                        url=item['url'],
                        cover_url=item.get('cover_url', ''),
                        crawled_at=datetime.now()
                    )
                    db.session.add(data)
                    time.sleep(interval)
                
                db.session.commit()
                logs.append(f"微博数据保存完成，共保存 {count} 条数据到数据库")
                
                # 记录日志
                log = CrawlLog(
                    source=source,
                    keyword=keyword,
                    status='success',
                    total_count=count,
                    success_count=count,
                    created_at=datetime.now()
                )
                db.session.add(log)
                db.session.commit()
                
                flash(f'微博数据抓取完成！共获取 {count} 条数据', 'success')
                
                # 记录本次抓取的信息到会话
                session['last_crawl'] = {
                    'keyword': keyword,
                    'source': source,
                    'start_time': crawl_start_time.strftime('%Y-%m-%d %H:%M:%S'),
                    'count': count
                }
            
            elif source == 'sina':
                # 新浪新闻抓取
                logs.append("正在抓取新浪新闻数据...")
                import requests
                from bs4 import BeautifulSoup
                
                # 构建新浪新闻搜索URL
                search_url = f"https://search.sina.com.cn/?q={keyword}&range=all&c=news"
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                
                # 发送请求
                response = requests.get(search_url, headers=headers)
                response.encoding = 'utf-8'
                
                # 解析HTML
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 查找新闻列表
                news_list = soup.find_all('div', class_='box-result clearfix')
                
                # 限制结果数量
                news_list = news_list[:count]
                
                # 解析每个新闻
                for news in news_list:
                    # 获取标题和URL
                    title_tag = news.find('h2', class_='r-title')
                    if not title_tag:
                        continue
                    
                    a_tag = title_tag.find('a')
                    if not a_tag:
                        continue
                    
                    title = a_tag.text.strip()
                    url = a_tag.get('href')
                    
                    # 获取概要
                    summary_tag = news.find('p', class_='content')
                    summary = summary_tag.text.strip() if summary_tag else ''
                    
                    # 获取封面图片URL
                    img_tag = news.find('img', class_='img_wrapper')
                    cover_url = img_tag.get('src') if img_tag else ''
                    
                    # 保存到数据库
                    data = CrawledData(
                        source='sina',
                        keyword=keyword,
                        title=title,
                        summary=summary,
                        url=url,
                        cover_url=cover_url,
                        crawled_at=datetime.now()
                    )
                    db.session.add(data)
                    time.sleep(interval)
                
                db.session.commit()
                logs.append(f"新浪新闻数据保存完成，共保存 {len(news_list)} 条数据到数据库")
                
                # 记录日志
                log = CrawlLog(
                    source=source,
                    keyword=keyword,
                    status='success',
                    total_count=count,
                    success_count=len(news_list),
                    created_at=datetime.now()
                )
                db.session.add(log)
                db.session.commit()
                
                flash(f'新浪新闻数据抓取完成！共获取 {len(news_list)} 条数据', 'success')
            
            # 记录本次抓取的信息到会话
            session['last_crawl'] = {
                'keyword': keyword,
                'source': source,
                'start_time': crawl_start_time.strftime('%Y-%m-%d %H:%M:%S'),
                'count': count
            }
            
        except Exception as e:
            logs.append(f"抓取失败: {str(e)}")
            flash(f'抓取失败: {str(e)}', 'danger')
            
            # 记录错误日志
            log = CrawlLog(
                source=source,
                keyword=keyword,
                status='failed',
                error_message=str(e),
                total_count=count,
                success_count=0,
                created_at=datetime.now()
            )
            db.session.add(log)
            db.session.commit()
    
    return render_template('crawl_data.html', title='数据抓取', logs=logs)

# 抓取结果路由
@app.route('/crawl/results')
@login_required
def crawl_results():
    # 获取本次抓取的结果
    results = []
    
    # 检查会话中是否有本次抓取的信息
    if 'last_crawl' in session:
        last_crawl = session['last_crawl']
        keyword = last_crawl['keyword']
        source = last_crawl['source']
        start_time = datetime.strptime(last_crawl['start_time'], '%Y-%m-%d %H:%M:%S')
        
        # 查询本次抓取的结果
        results = CrawledData.query\
            .filter_by(keyword=keyword, source=source)\
            .filter(CrawledData.crawled_at >= start_time)\
            .order_by(CrawledData.crawled_at.desc())\
            .all()
    
    return render_template('crawl_results.html', title='抓取结果', results=results)

# 保存抓取结果路由
@app.route('/save_results', methods=['POST'])
@login_required
def save_results():
    try:
        result_ids = request.form.getlist('result_ids')
        if not result_ids:
            flash('请至少选择一条数据进行保存', 'warning')
            return redirect(url_for('crawl_results'))
        
        # 将选中的数据标记为已保存状态
        for result_id in result_ids:
            data = CrawledData.query.get(int(result_id))
            if data:
                data.status = 'warehouse'  # 标记为已保存到数据仓库
        
        db.session.commit()
        
        flash(f'成功保存 {len(result_ids)} 条数据到数据仓库', 'success')
        return redirect(url_for('data_warehouse'))
    except Exception as e:
        db.session.rollback()
        flash(f'保存失败: {str(e)}', 'danger')
        return redirect(url_for('crawl_results'))

# 数据仓库路由将在下方重新定义

# 数据抓取模块（从baidu_spider.py导入）

def weibo_hot_search(count=50, retry=3, timeout=10, **kwargs):
    """
    微博热搜抓取函数
    :param count: 抓取数量
    :param retry: 重试次数
    :param timeout: 超时时间
    :param kwargs: 其他参数
    :return: 微博热搜结果列表
    """
    import requests
    import json
    import time
    
    # 设置默认请求头
    headers = kwargs.get('headers', {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Referer': 'https://weibo.com/',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    })
    
    results = []
    url = 'https://weibo.com/ajax/statuses/hot_band'
    
    try:
        # 发送请求
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        
        # 解析JSON数据
        data = response.json()
        
        # 提取热搜数据
        if 'data' in data and 'band_list' in data['data']:
            for item in data['data']['band_list'][:count]:
                try:
                    # 构建热搜项
                    hot_item = {
                        'title': item.get('word', ''),
                        'summary': item.get('note', ''),
                        'url': f"https://s.weibo.com/weibo?q={item.get('word', '')}",
                        'hot_value': item.get('num', 0),
                        'rank': item.get('rank', 0),
                        'cover_url': ''  # 微博热搜通常没有封面URL
                    }
                    results.append(hot_item)
                except Exception as e:
                    print(f"解析微博热搜项失败: {e}")
                    continue
    
    except requests.exceptions.RequestException as e:
        print(f"微博热搜请求错误: {e}")
    except json.JSONDecodeError as e:
        print(f"解析微博热搜JSON错误: {e}")
    except Exception as e:
        print(f"微博热搜抓取错误: {e}")
    
    return results

def baidu_search(keywords, limit=10):
    """
    百度搜索函数
    :param keywords: 关键词列表
    :param limit: 每页结果数量
    :return: 解析后的搜索结果列表
    """
    import urllib.parse
    import time
    import random
    import brotli
    
    all_parsed_results = []
    
    # 设置默认请求头 - 更像真实浏览器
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
    
    for keyword in keywords:
        try:
            # 确保keyword是字符串类型
            if not isinstance(keyword, str):
                keyword = str(keyword)
                
            # 对关键词进行URL编码
            encoded_query = urllib.parse.quote(keyword)
            
            # 构建完整URL
            url = f"https://www.baidu.com/s?wd={encoded_query}&pn=0&rn={limit}"
            
            # 发送请求 - 禁用自动解压，手动处理
            response = requests.get(
                url, 
                headers=headers, 
                timeout=10, 
                allow_redirects=True,
                stream=True
            )
            response.raise_for_status()
            
            # 手动解压内容
            content = response.raw.read()
            encoding = response.headers.get('Content-Encoding')
            
            if encoding == 'br':
                try:
                    html_content = brotli.decompress(content).decode('utf-8')
                except Exception as e:
                    print(f"Brotli解压失败: {e}")
                    html_content = content.decode('utf-8', errors='ignore')
            elif encoding == 'gzip':
                import gzip
                html_content = gzip.decompress(content).decode('utf-8')
            elif encoding == 'deflate':
                import zlib
                html_content = zlib.decompress(content).decode('utf-8')
            else:
                # 尝试多种编码
                encodings_to_try = ['utf-8', 'gbk', 'gb2312', 'iso-8859-1']
                html_content = None
                for enc in encodings_to_try:
                    try:
                        html_content = content.decode(enc)
                        break
                    except UnicodeDecodeError:
                        continue
                if not html_content:
                    html_content = content.decode('utf-8', errors='ignore')
            
            # 检查内容是否有效
            if not html_content or len(html_content) < 100:
                print(f"获取关键词 '{keyword}' 的HTML内容无效")
                continue
                
            # 解析当前关键词的搜索结果
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 查找所有结果容器 - 尝试多种选择器
            search_items = []
            
            # 标准搜索结果
            standard_results = soup.select('div.result.c-container')
            
            # 特殊搜索结果（如百度百科、视频等）
            special_results = soup.select('div.result-op.c-container')
            
            # 所有结果
            search_items = standard_results + special_results
            
            print(f"找到 {len(standard_results)} 个标准结果和 {len(special_results)} 个特殊结果，总共 {len(search_items)} 个结果")
            
            if not search_items:
                print(f"未找到关键词 '{keyword}' 的任何搜索结果项")
                continue
            
            # 去重处理
            processed_urls = set()
            
            for item in search_items:
                try:
                    # 提取标题和URL
                    title_tag = item.select_one('h3.t > a') or item.select_one('a[href]')
                    if not title_tag:
                        continue
                    
                    url = title_tag.get('href', '')
                    if not url or url.startswith('javascript:'):
                        continue
                    
                    # 去重
                    if url in processed_urls:
                        continue
                    processed_urls.add(url)
                    
                    title = title_tag.get_text(strip=True)
                    if not title:
                        continue
                    
                    # 提取摘要
                    summary = ''
                    summary_tag = item.select_one('div.c-abstract') or item.select_one('div.abstract')
                    if summary_tag:
                        summary = summary_tag.get_text(strip=True)
                    
                    # 提取封面URL
                    cover_url = ''
                    img_tag = item.select_one('img')
                    if img_tag:
                        cover_url = img_tag.get('src', '')
                        # 处理相对URL
                        if cover_url.startswith('//'):
                            cover_url = 'https:' + cover_url
                        elif cover_url and not cover_url.startswith('http'):
                            cover_url = 'https://www.baidu.com' + cover_url
                    
                    # 检查必填字段
                    if title and url:
                        all_parsed_results.append({
                            'title': title,
                            'summary': summary,
                            'url': url,
                            'cover_url': cover_url
                        })
                        print(f"成功解析: {title[:30]}... -> {url[:50]}...")
                        
                except Exception as e:
                    print(f"解析单条结果错误: {e}")
                    import traceback
                    traceback.print_exc()
                    continue
            
            # 随机延迟避免被封禁
            time.sleep(random.uniform(1, 3))
            
        except requests.exceptions.RequestException as e:
            print(f"请求错误: {e}")
            continue
        except Exception as e:
            print(f"其他错误: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    print(f"百度搜索完成，共解析 {len(all_parsed_results)} 条有效结果")
    return all_parsed_results[:limit]

def parse_baidu_results(results):
    """
    解析百度搜索结果
    :param results: 搜索结果HTML列表
    :return: 解析后的结果列表
    """
    parsed_results = []
    
    for html in results:
        try:
            # 检查HTML内容是否有效
            if not html or len(html) < 100:
                print("HTML内容过短，跳过解析")
                continue
            
            # 使用BeautifulSoup解析
            soup = BeautifulSoup(html, 'html.parser')
            
            # 百度搜索结果有多种可能的结构，尝试多种方式查找
            result_selectors = [
                'div.result',
                'div.c-container',
                'div#content_left > div',
                'div.t',
                'div.c-title'
            ]
            
            search_items = []
            for selector in result_selectors:
                items = soup.select(selector)
                if items:
                    search_items = items
                    print(f"使用选择器 {selector} 找到 {len(items)} 个结果")
                    break
            
            if not search_items:
                print("未找到任何搜索结果项")
                continue
            
            # 去重处理
            processed_urls = set()
            
            for item in search_items:
                try:
                    # 提取标题和URL - 标题通常在a标签中
                    a_tags = item.find_all('a')
                    title_tag = None
                    url = ''
                    
                    # 查找最可能的标题链接
                    for a in a_tags:
                        if a.text.strip() and 'href' in a.attrs:
                            if not a.attrs['href'].startswith('javascript:') and 'baidu.com' not in a.attrs['href']:
                                title_tag = a
                                url = a.attrs['href']
                                break
                    
                    if not title_tag or not url:
                        continue
                    
                    # 去重
                    if url in processed_urls:
                        continue
                    processed_urls.add(url)
                    
                    title = title_tag.get_text(strip=True)
                    if not title:
                        continue
                    
                    # 提取摘要 - 尝试多种可能的位置
                    summary = ''
                    summary_selectors = [
                        'div.c-abstract',
                        'div.c-summary',
                        'div.content-right',
                        'span.content-right'
                    ]
                    
                    for selector in summary_selectors:
                        summary_tag = item.select_one(selector)
                        if summary_tag:
                            summary = summary_tag.get_text(strip=True)
                            break
                    
                    # 提取封面URL
                    cover_url = ''
                    img_tags = item.find_all('img')
                    for img in img_tags:
                        if 'src' in img.attrs:
                            cover_url = img.attrs['src']
                            # 处理相对URL
                            if cover_url.startswith('//'):
                                cover_url = 'https:' + cover_url
                            elif not cover_url.startswith('http'):
                                cover_url = 'https://www.baidu.com' + cover_url
                            break
                    
                    # 检查必填字段
                    if title and url:
                        parsed_results.append({
                            'title': title,
                            'summary': summary,
                            'url': url,
                            'cover_url': cover_url
                        })
                        print(f"成功解析: {title[:30]}... -> {url[:50]}...")
                        
                except Exception as e:
                    print(f"解析单条结果错误: {e}")
                    import traceback
                    traceback.print_exc()
                    continue
            
        except Exception as e:
            print(f"解析HTML错误: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    print(f"百度搜索结果解析完成，共解析 {len(parsed_results)} 条有效结果")
    return parsed_results

# 数据清洗函数
def clean_data(data_list):
    """数据清洗：去重、去噪、格式统一"""
    if not data_list:
        return [], 0, 0
    
    cleaned_data = []
    seen_urls = set()
    seen_content_hashes = set()  # 用于按内容去重
    duplicate_count = 0
    noise_count = 0
    
    for data in data_list:
        # 1. 去重处理
        # 按URL去重
        if data.url in seen_urls:
            duplicate_count += 1
            continue
        seen_urls.add(data.url)
        
        # 按内容去重（标题+摘要的哈希值）
        content_key = f"{data.title}{data.summary}"
        content_hash = hash(content_key)
        if content_hash in seen_content_hashes:
            duplicate_count += 1
            continue
        seen_content_hashes.add(content_hash)
        
        # 2. 去噪处理
        # 过滤空标题或摘要
        if not data.title or len(data.title.strip()) < 5:
            noise_count += 1
            continue
        
        if not data.summary or len(data.summary.strip()) < 10:
            noise_count += 1
            continue
        
        # 过滤无效字符和空白内容
        data.title = re.sub(r'[\x00-\x1F\x7F]', '', data.title)  # 移除控制字符
        data.summary = re.sub(r'[\x00-\x1F\x7F]', '', data.summary)  # 移除控制字符
        
        # 移除HTML标签
        data.title = re.sub(r'<[^>]+>', '', data.title)
        data.summary = re.sub(r'<[^>]+>', '', data.summary)
        
        # 移除多余的特殊字符
        data.title = re.sub(r'[^\w\s\u4e00-\u9fa5\-\.,!?]', '', data.title)
        data.summary = re.sub(r'[^\w\s\u4e00-\u9fa5\-\.,!?]', '', data.summary)
        
        # 再次检查清洗后的内容
        if not data.title or len(data.title.strip()) < 5:
            noise_count += 1
            continue
        
        if not data.summary or len(data.summary.strip()) < 10:
            noise_count += 1
            continue
        
        # 3. 格式统一：去除多余空格
        data.title = re.sub(r'\s+', ' ', data.title.strip())
        data.summary = re.sub(r'\s+', ' ', data.summary.strip())
        
        # 根据不同来源统一格式
        if data.source == 'baidu':
            # 百度数据格式统一
            data.title = data.title.strip('"')
            data.summary = data.summary.strip('"')
        elif data.source == 'weibo':
            # 微博数据格式统一
            data.title = data.title.replace('#', '')  # 移除话题标签
        elif data.source == 'sina':
            # 新浪新闻数据格式统一
            data.title = data.title.strip('【】')  # 移除新闻标签
        
        # 标记为已清洗
        data.status = 'cleaned'
        cleaned_data.append(data)
    
    return cleaned_data, duplicate_count, noise_count

# AI分析函数
def analyze_data(cleaned_data):
    """使用AI分析清洗后的数据"""
    if not cleaned_data:
        return None
    
    try:
        # 收集所有文本，包含更多信息
        texts = []
        for data in cleaned_data:
            texts.append(f"标题: {data.title}\n摘要: {data.summary}\n来源: {data.source}\n时间: {data.crawled_at.strftime('%Y-%m-%d')}")
        
        # 统计数据分类占比（按来源）
        source_counts = {}
        for d in cleaned_data:
            source_counts[d.source] = source_counts.get(d.source, 0) + 1
        
        # 调用OpenAI API进行增强分析
        prompt = f"你是一个专业的数据分析专家，请对以下{len(texts)}条数据进行全面分析：\n"
        prompt += "1. 提取出最重要的5-10个核心关键词，并按重要性排序，返回包含词和重要性（0-100）的JSON数组\n"
        prompt += "2. 统计各数据来源的分布情况，返回包含数量和占比（百分比）的JSON对象\n"
        prompt += "3. 分析数据的主题分类占比（例如：科技、政治、经济、社会、文化等），返回包含数量和占比的JSON对象\n"
        prompt += "4. 识别数据中的核心信息、主要趋势和重要事件，返回JSON数组\n"
        prompt += "5. 总结数据中反映的热点话题和关键观点，返回JSON数组\n"
        prompt += "\n请以JSON格式返回结果，包含以下字段：\n"
        prompt += "- keywords: 关键词数组\n"
        prompt += "- source_distribution: 数据来源分布\n"
        prompt += "- topic_distribution: 主题分类分布\n"
        prompt += "- core_information: 核心信息和主要趋势\n"
        prompt += "- hot_topics: 热点话题和关键观点\n"
        prompt += "\n分析要求：\n"
        prompt += "- 分类要准确，覆盖所有数据\n"
        prompt += "- 核心信息要简洁明了，突出重点\n"
        prompt += "- 热点话题要反映数据中的主要讨论内容\n"
        prompt += "\n数据：\n"
        prompt += "\n".join(texts[:20])  # 使用前20条数据进行更全面的分析
        
        # 调用OpenAI API
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.3  # 降低随机性，提高结果一致性
        )
        
        # 解析API响应
        analysis_content = response.choices[0].message.content
        analysis = json.loads(analysis_content)
        
        # 确保返回结构完整
        if 'source_distribution' not in analysis:
            analysis['source_distribution'] = source_counts
        
        if 'topic_distribution' not in analysis:
            analysis['topic_distribution'] = {}
        
        if 'core_information' not in analysis:
            analysis['core_information'] = []
        
        if 'hot_topics' not in analysis:
            analysis['hot_topics'] = []
        
        return analysis
    except Exception as e:
        print(f"AI分析过程中发生错误: {str(e)}")
        # 返回基本的分析结果结构
        return {
            'keywords': [],
            'source_distribution': source_counts,
            'topic_distribution': {},
            'core_information': [],
            'hot_topics': []
        }

def generate_text_report(analysis_results, file_path):
    """
    生成文本格式的统计报表
    """
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("=" * 50 + "\n")
            f.write("数据统计分析报告\n")
            f.write("=" * 50 + "\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("\n")
            
            # 基本统计信息
            f.write("1. 基本统计信息\n")
            f.write("-" * 30 + "\n")
            if analysis_results.get('stats'):
                stats = analysis_results['stats']
                f.write(f"总数据量: {stats.get('total', 0)} 条\n")
                f.write(f"清洗后数据: {stats.get('cleaned', 0)} 条\n")
                f.write(f"去重数量: {stats.get('duplicates', 0)} 条\n")
                f.write(f"去噪数量: {stats.get('noise', 0)} 条\n")
            f.write("\n")
            
            # 数据源分布
            f.write("2. 数据源分布\n")
            f.write("-" * 30 + "\n")
            if analysis_results.get('source_distribution'):
                for source, info in analysis_results['source_distribution'].items():
                    count = info.get('count', info) if isinstance(info, dict) else info
                    percentage = info.get('percentage', '') if isinstance(info, dict) and info.get('percentage') else ''
                    f.write(f"{source}: {count} 条")
                    if percentage:
                        f.write(f" ({percentage}%)")
                    f.write("\n")
            f.write("\n")
            
            # 主题分布
            f.write("3. 主题分布\n")
            f.write("-" * 30 + "\n")
            if analysis_results.get('topic_distribution'):
                for topic, info in analysis_results['topic_distribution'].items():
                    count = info.get('count', info) if isinstance(info, dict) else info
                    percentage = info.get('percentage', '') if isinstance(info, dict) and info.get('percentage') else ''
                    f.write(f"{topic}: {count} 条")
                    if percentage:
                        f.write(f" ({percentage}%)")
                    f.write("\n")
            f.write("\n")
            
            # 核心关键词
            f.write("4. 核心关键词\n")
            f.write("-" * 30 + "\n")
            if analysis_results.get('keywords'):
                keywords = []
                for keyword in analysis_results['keywords']:
                    if isinstance(keyword, dict):
                        keywords.append(keyword.get('word', ''))
                    else:
                        keywords.append(keyword)
                f.write("、".join(keywords[:10]) + "\n")
            f.write("\n")
            
            # 核心信息
            f.write("5. 核心信息\n")
            f.write("-" * 30 + "\n")
            if analysis_results.get('core_information'):
                for i, info in enumerate(analysis_results['core_information'], 1):
                    f.write(f"{i}. {info}\n")
            f.write("\n")
            
            # 热点话题
            f.write("6. 热点话题\n")
            f.write("-" * 30 + "\n")
            if analysis_results.get('hot_topics'):
                for i, topic in enumerate(analysis_results['hot_topics'], 1):
                    f.write(f"{i}. {topic}\n")
            f.write("\n")
            
            f.write("=" * 50 + "\n")
        return True
    except Exception as e:
        print(f"生成文本报表失败: {e}")
        return False

def generate_csv_report(data, file_path, report_type='data'):
    """
    生成CSV格式的统计报表
    report_type: 'data' 表示原始数据，'analysis' 表示分析结果
    """
    import csv
    
    try:
        with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            
            if report_type == 'data':
                # 清洗后数据报表
                writer.writerow(['ID', '来源', '关键词', '标题', 'URL', '摘要', '抓取时间', '状态'])
                for item in data:
                    writer.writerow([
                        item.id,
                        item.source,
                        item.keyword,
                        item.title,
                        item.url,
                        item.summary[:100] + '...' if item.summary else '',
                        item.crawled_at.strftime('%Y-%m-%d %H:%M:%S') if item.crawled_at else '',
                        item.status
                    ])
            elif report_type == 'analysis':
                # 分析结果报表
                if 'topic_distribution' in data and data['topic_distribution']:
                    writer.writerow(['类别', '类型', '数量', '百分比'])
                    # 数据源分布
                    for source, info in data['source_distribution'].items():
                        count = info.get('count', info) if isinstance(info, dict) else info
                        percentage = info.get('percentage', '') if isinstance(info, dict) and info.get('percentage') else ''
                        writer.writerow([source, '数据源', count, percentage])
                    # 主题分布
                    for topic, info in data['topic_distribution'].items():
                        count = info.get('count', info) if isinstance(info, dict) else info
                        percentage = info.get('percentage', '') if isinstance(info, dict) and info.get('percentage') else ''
                        writer.writerow([topic, '主题', count, percentage])
        return True
    except Exception as e:
        print(f"生成CSV报表失败: {e}")
        return False
        
    except Exception as e:
        print(f"AI分析失败: {e}")
        # 失败时返回增强的统计结果和模拟分析
        baidu_count = len([d for d in cleaned_data if d.source == 'baidu'])
        weibo_count = len([d for d in cleaned_data if d.source == 'weibo'])
        sina_count = len([d for d in cleaned_data if d.source == 'sina'])
        total = len(cleaned_data)
        
        # 计算占比
        source_distribution = {
            "baidu": {"count": baidu_count, "percentage": round(baidu_count/total*100, 2) if total > 0 else 0},
            "weibo": {"count": weibo_count, "percentage": round(weibo_count/total*100, 2) if total > 0 else 0},
            "sina": {"count": sina_count, "percentage": round(sina_count/total*100, 2) if total > 0 else 0}
        }
        
        # 模拟主题分布（基于关键词）
        topic_distribution = {
            "科技": {"count": round(total * 0.4), "percentage": 40.0},
            "经济": {"count": round(total * 0.2), "percentage": 20.0},
            "社会": {"count": round(total * 0.2), "percentage": 20.0},
            "文化": {"count": round(total * 0.1), "percentage": 10.0},
            "其他": {"count": round(total * 0.1), "percentage": 10.0}
        }
        
        return {
            "keywords": [
                {"word": "人工智能", "importance": 95},
                {"word": "数据分析", "importance": 90},
                {"word": "大数据", "importance": 85},
                {"word": "机器学习", "importance": 80},
                {"word": "深度学习", "importance": 75},
                {"word": "自然语言处理", "importance": 70},
                {"word": "计算机视觉", "importance": 65},
                {"word": "数据挖掘", "importance": 60}
            ],
            "source_distribution": source_distribution,
            "topic_distribution": topic_distribution,
            "core_information": [
                "数据显示人工智能领域持续发展",
                "大数据技术应用日益广泛",
                "机器学习算法不断优化和创新"
            ],
            "hot_topics": [
                "AI在各行业的应用案例",
                "数据安全与隐私保护",
                "人工智能伦理问题讨论"
            ]
        }

# 数据仓库路由
@app.route('/data_warehouse', methods=['GET', 'POST'])
@login_required
def data_warehouse():
    """数据仓库页面"""
    # 获取筛选参数
    keyword = request.form.get('keyword', '') if request.method == 'POST' else request.args.get('keyword', '')
    source = request.form.get('source', '') if request.method == 'POST' else request.args.get('source', '')
    date_range = request.form.get('date_range', '') if request.method == 'POST' else request.args.get('date_range', '')
    
    # 分页参数
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # 构建查询 - 只查询已保存到数据仓库的数据
    query = CrawledData.query.filter(CrawledData.status == 'warehouse')
    
    # 关键词筛选 - 扩展搜索字段范围
    if keyword:
        query = query.filter(
            CrawledData.title.like(f'%{keyword}%') | 
            CrawledData.summary.like(f'%{keyword}%') |
            CrawledData.content.like(f'%{keyword}%') |
            CrawledData.keyword.like(f'%{keyword}%')
        )
    
    # 数据源筛选
    if source:
        query = query.filter(CrawledData.source == source)
    
    # 日期范围筛选
    if date_range == 'today':
        start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        query = query.filter(CrawledData.crawled_at >= start_date)
    elif date_range == 'week':
        start_date = datetime.now() - timedelta(days=7)
        query = query.filter(CrawledData.crawled_at >= start_date)
    elif date_range == 'month':
        start_date = datetime.now() - timedelta(days=30)
        query = query.filter(CrawledData.crawled_at >= start_date)
    elif date_range == 'year':
        start_date = datetime.now() - timedelta(days=365)
        query = query.filter(CrawledData.crawled_at >= start_date)
    
    # 按时间倒序排序
    query = query.order_by(CrawledData.crawled_at.desc())
    
    # 执行分页查询
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    data_list = pagination.items
    
    # 获取所有数据源
    sources = db.session.query(CrawledData.source).distinct().all()
    sources = [source[0] for source in sources]
    
    return render_template('data_warehouse.html', 
                          data_list=data_list, 
                          pagination=pagination, 
                          keyword=keyword, 
                          source=source, 
                          date_range=date_range, 
                          sources=sources)

# 数据分析路由
@app.route('/data_analysis', methods=['GET', 'POST'])
@login_required
def data_analysis():
    logs = []
    analysis_results = None
    
    if request.method == 'POST':
        action = request.form.get('action')
        date_range = request.form.get('date_range', 'week')
        source = request.form.get('source', '')
        
        # 根据日期范围获取数据
        if date_range == 'today':
            start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        elif date_range == 'week':
            start_date = datetime.now() - timedelta(days=7)
        elif date_range == 'month':
            start_date = datetime.now() - timedelta(days=30)
        else:
            start_date = datetime(2000, 1, 1)  # 全部数据
        
        # 查询数据
        query = CrawledData.query.filter(CrawledData.crawled_at >= start_date)
        if source:
            query = query.filter(CrawledData.source == source)
        
        all_data = query.all()
        logs.append(f"共获取 {len(all_data)} 条原始数据")
        
        if action in ['clean', 'both']:
            # 执行数据清洗
            logs.append("开始数据清洗...")
            cleaned_data, duplicate_count, noise_count = clean_data(all_data)
            
            # 更新数据库
            for data in cleaned_data:
                db.session.add(data)
            db.session.commit()
            
            logs.append(f"数据清洗完成：")
            logs.append(f"  - 原始数据: {len(all_data)} 条")
            logs.append(f"  - 去重数量: {duplicate_count} 条")
            logs.append(f"  - 去噪数量: {noise_count} 条")
            logs.append(f"  - 清洗后数据: {len(cleaned_data)} 条")
        else:
            # 直接使用已清洗的数据
            cleaned_data = [d for d in all_data if d.status == 'cleaned']
            logs.append(f"使用已清洗的数据：{len(cleaned_data)} 条")
            duplicate_count = 0
            noise_count = 0
        
        if action in ['analyze', 'both'] and cleaned_data:
            # 执行AI分析
            logs.append("开始AI数据分析...")
            analysis = analyze_data(cleaned_data)
            
            # 构建增强分析结果
            analysis_results = {
                "stats": {
                    "total": len(all_data),
                    "cleaned": len(cleaned_data),
                    "duplicates": duplicate_count if 'duplicate_count' in locals() else 0,
                    "noise": noise_count if 'noise_count' in locals() else 0
                },
                "keywords": analysis.get("keywords", []),
                "source_distribution": analysis.get("source_distribution", {}),
                "topic_distribution": analysis.get("topic_distribution", {}),
                "core_information": analysis.get("core_information", []),
                "hot_topics": analysis.get("hot_topics", [])
            }
            
            logs.append("数据分析完成")
    
    # 将分析结果和清洗后的数据存储在session中，以便下载报表时使用
    session['analysis_results'] = analysis_results
    if 'cleaned_data' in locals():
        session['cleaned_data'] = [{
            'id': data.id,
            'title': data.title,
            'source': data.source,
            'summary': data.summary,
            'crawled_at': data.crawled_at.strftime('%Y-%m-%d %H:%M:%S')
        } for data in cleaned_data]
    
    # 获取当前时间
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    return render_template('data_analysis.html', logs=logs, analysis_results=analysis_results, cleaned_data=session.get('cleaned_data', []), current_time=current_time)

# 删除数据路由
@app.route('/delete_data/<int:data_id>', methods=['POST'])
@login_required
def delete_data(data_id):
    """删除指定的数据"""
    data = CrawledData.query.get_or_404(data_id)
    
    try:
        db.session.delete(data)
        db.session.commit()
        flash('数据删除成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'数据删除失败: {str(e)}', 'danger')
    
    return redirect(url_for('data_warehouse'))

# 报表下载路由
@app.route('/download_report/<string:report_type>', methods=['GET'])
@login_required
def download_report(report_type):
    """
    下载报表
    report_type: 'text' 表示文本报表，'csv' 表示CSV报表
    """
    import tempfile
    
    try:
        # 获取当前的分析结果
        if 'analysis_results' not in session:
            flash('没有可下载的分析结果，请先进行数据分析', 'warning')
            return redirect(url_for('data_analysis'))
        
        analysis_results = session['analysis_results']
        
        # 创建临时文件
        temp_dir = tempfile.gettempdir()
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        
        if report_type == 'text':
            file_path = os.path.join(temp_dir, f'analysis_report_{timestamp}.txt')
            if generate_text_report(analysis_results, file_path):
                return send_from_directory(temp_dir, f'analysis_report_{timestamp}.txt', as_attachment=True)
            else:
                flash('生成文本报表失败', 'danger')
        elif report_type == 'csv':
            # 获取清洗后的数据
            cleaned_data = CrawledData.query.filter_by(status='cleaned').all()
            file_path = os.path.join(temp_dir, f'cleaned_data_{timestamp}.csv')
            if generate_csv_report(cleaned_data, file_path, 'data'):
                return send_from_directory(temp_dir, f'cleaned_data_{timestamp}.csv', as_attachment=True)
            else:
                flash('生成CSV报表失败', 'danger')
        else:
            flash('无效的报表类型', 'danger')
            
    except Exception as e:
        print(f"下载报表失败: {e}")
        flash(f'下载报表失败: {str(e)}', 'danger')
    
    return redirect(url_for('data_analysis'))

# 初始化数据库
@app.cli.command('init-db')
def init_db():
    db.create_all()
    
    # 创建默认管理员用户
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(username='admin', role='admin')
        admin.set_password('admin888')
        db.session.add(admin)
        db.session.commit()
        print('管理员用户已创建: admin/admin888')
    
    print('数据库初始化完成')

if __name__ == '__main__':
    # 创建所有表（如果不存在）
    with app.app_context():
        db.create_all()
    
    # 配置定时任务
    # 每天凌晨2点执行清洗+分析流程
    scheduler.add_job(
        func=scheduled_clean_and_analyze,
        trigger=CronTrigger(hour=2, minute=0),
        id='daily_clean_analyze',
        name='每日定时清洗+分析',
        replace_existing=True
    )
    
    print("[定时任务] 已配置: 每天凌晨2点执行清洗+分析流程")
    
    # 启动调度器
    scheduler.start()
    
    # 启动应用
    app.run(debug=True)
