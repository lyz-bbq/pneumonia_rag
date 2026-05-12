# test_env.py - 环境检测脚本

import sys
print("Python 版本:", sys.version)

# 测试导入所有关键库
packages = [
    "langchain", "neo4j", "chromadb", 
    "sentence_transformers", "openai", 
    "streamlit", "pandas", "tiktoken"
]

for pkg in packages:
    try:
        __import__(pkg)
        print(f"✅ {pkg} 已安装")
    except ImportError as e:
        print(f"❌ {pkg} 未安装: {e}")

# 测试 Neo4j 连接
from neo4j import GraphDatabase

# 请确认这里的信息和你的 Neo4j 一致
uri = "bolt://localhost:7687"
username = "neo4j"
password = "12345678"  # 改成你设置的密码

try:
    driver = GraphDatabase.driver(uri, auth=(username, password))
    driver.verify_connectivity()
    print("✅ Neo4j 连接成功")
    driver.close()
except Exception as e:
    print(f"❌ Neo4j 连接失败: {e}")

print("环境检测完成！")