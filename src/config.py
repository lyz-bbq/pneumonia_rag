# src/config.py - 配置文件

# Neo4j 图数据库配置
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"  # ⚠️ 改成你的 Neo4j 密码

# DeepSeek API 配置
DEEPSEEK_API_KEY = "sk-37c8a5b281044c01a975822f47ceb6c1"  # ⚠️ 改成你刚复制的 API Key
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"

# 向量检索配置
TOP_K = 3

# 文本切分配置
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

# 嵌入模型名称
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"