# vector_retriever.py - 向量检索模块
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
import pandas as pd
import os

# 设置国内镜像
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

# 加载病历数据
df = pd.read_csv("data/pneumonia_cases.csv")
texts = df["content"].tolist()

# 初始化嵌入模型
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

# 创建向量库
vector_store = Chroma.from_texts(texts, embeddings, persist_directory="./chroma_db")
vector_store.persist()

print(f"向量库创建成功，共 {len(texts)} 条病历")