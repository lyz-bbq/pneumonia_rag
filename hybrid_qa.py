# hybrid_qa.py - 混合检索（向量 + 知识图谱）
import os
# 关键：设置国内镜像，解决下载问题
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.chat_models import ChatOpenAI
from neo4j import GraphDatabase

# 配置 DeepSeek API
os.environ["OPENAI_API_KEY"] = "sk-37c8a5b281044c01a975822f47ce6c1"  # 你的 Key
os.environ["OPENAI_API_BASE"] = "https://api.deepseek.com/v1"

# Neo4j 配置
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"

# 1. 初始化向量库（示例病历文本）
sample_texts = [
    "肺炎患者常见症状：发热、咳嗽、咳痰、胸痛。",
    "中医治疗肺炎常用麻杏石甘汤，适用于邪热壅肺证。",
    "老年肺炎患者可能表现为意识模糊、食欲下降，发热不明显。",
    "病毒性肺炎常见症状包括干咳、咽痛、乏力。"
]

# 添加镜像后，下载应该能正常进行
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
vector_store = Chroma.from_texts(sample_texts, embeddings)
retriever = vector_store.as_retriever(search_kwargs={"k": 2})

# 2. 初始化大模型
llm = ChatOpenAI(model_name="deepseek-chat", temperature=0)

# 3. 知识图谱查询函数
def get_graph_knowledge():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        result = session.run(
            "MATCH (f:方剂)-[:包含]->(h:中药) RETURN f.name AS formula, collect(h.name) AS herbs LIMIT 3"
        )
        records = result.data()
    driver.close()
    
    if records:
        info = "中医方剂知识：\n"
        for r in records:
            herbs_str = ', '.join(r['herbs'][:6])
            info += f"- {r['formula']} 由 {herbs_str} 组成\n"
        return info
    return "暂无图谱数据"

# 4. 混合问答
def hybrid_ask(question):
    # 向量检索
    docs = retriever.get_relevant_documents(question)
    context = "\n".join([d.page_content for d in docs])
    
    # 图谱查询
    graph_knowledge = get_graph_knowledge()
    
    # 构建提示词
    prompt = f"""请根据以下信息回答问题：
病历资料：{context}
{graph_knowledge}
问题：{question}
请给出简洁的回答。"""
    
    return llm.predict(prompt)

if __name__ == "__main__":
    q = "肺炎咳嗽应该用什么中药？"
    print(f"问：{q}")
    print(f"答：{hybrid_ask(q)}")