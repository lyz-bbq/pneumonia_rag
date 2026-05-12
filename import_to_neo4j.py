# import_to_neo4j.py
import pandas as pd
from neo4j import GraphDatabase

# Neo4j 连接配置（请根据你的实际密码修改）
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"  # ⚠️ 改成你 Neo4j 的实际密码

# 读取 CSV 文件
df = pd.read_csv('data/entities.csv')

# 连接 Neo4j
driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

def create_entity(tx, name, type_label, frequency):
    query = (
        f"MERGE (e:{type_label} {{name: $name, frequency: $frequency}})"
    )
    tx.run(query, name=name, frequency=frequency)

# 导入实体
with driver.session() as session:
    for _, row in df.iterrows():
        session.execute_write(create_entity, row['name'], row['type'], int(row['frequency']))
        print(f"已导入: {row['name']} ({row['type']})")

driver.close()
print("导入完成！")