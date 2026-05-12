# hybrid_qa_no_vector.py - 仅用知识图谱 + 大模型
from neo4j import GraphDatabase
from openai import OpenAI
import os

# 配置 DeepSeek API
client = OpenAI(
    api_key="sk-37c8a5b281044c01a975822f47ceb6c1",  # 你的 Key
    base_url="https://api.deepseek.com/v1"
)

# Neo4j 配置
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"

# 从知识图谱获取方剂-中药关系
def get_graph_knowledge():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        result = session.run(
            "MATCH (f:方剂)-[:包含]->(h:中药) RETURN f.name AS formula, collect(h.name) AS herbs LIMIT 5"
        )
        records = result.data()
    driver.close()
    
    if records:
        info = "中医方剂知识：\n"
        for r in records:
            herbs = r['herbs']
            herbs_str = ', '.join(herbs[:6]) + ('等' if len(herbs) > 6 else '')
            info += f"- {r['formula']} 由 {herbs_str} 组成\n"
        return info
    return "暂无图谱数据"

# 问答函数
def ask(question):
    graph_knowledge = get_graph_knowledge()
    prompt = f"""你是一个中医助手。请根据以下中医知识回答问题。
{graph_knowledge}
问题：{question}
请给出简洁、专业的回答。"""
    
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )
    return response.choices[0].message.content

if __name__ == "__main__":
    q = "肺炎咳嗽应该用什么中药？"
    print(f"问：{q}")
    print(f"答：{ask(q)}")