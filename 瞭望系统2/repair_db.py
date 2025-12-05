import os
import sys

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 首先删除损坏的数据库文件，不依赖于Flask应用
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'lookout.db')

if os.path.exists(DB_PATH):
    print(f"删除损坏的数据库文件: {DB_PATH}")
    try:
        os.remove(DB_PATH)
        print("数据库文件删除成功")
    except Exception as e:
        print(f"删除数据库文件失败: {e}")
        sys.exit(1)
else:
    print("数据库文件不存在")

# 现在导入Flask应用并重新初始化数据库
from app import db, app

print("重新初始化数据库...")
with app.app_context():
    try:
        db.create_all()
        print("数据库表创建成功")
    except Exception as e:
        print(f"数据库表创建失败: {e}")
        sys.exit(1)

print("数据库修复完成")
