# app.py - 中医肺病智能辨证系统（含知识图谱可视化，修复版）
import streamlit as st
import pandas as pd
import plotly.express as px
from neo4j import GraphDatabase
from openai import OpenAI
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from pyvis.network import Network
import streamlit.components.v1 as components
import os
import re
from datetime import datetime

os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

# ==================== 页面配置 ====================
st.set_page_config(
    page_title="中医肺病智能辨证系统",
    page_icon="🫁",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== 账号配置 ====================
VALID_USERS = {"student": "123456", "doctor": "123456"}

# ==================== 登录界面 ====================
def login_page():
    st.markdown("""
    <style>
    .login-container {
        max-width: 400px;
        margin: 10% auto;
        padding: 2rem;
        background: white;
        border-radius: 20px;
        box-shadow: 0 8px 25px rgba(0,0,0,0.1);
        text-align: center;
    }
    </style>
    """, unsafe_allow_html=True)
    with st.container():
        st.markdown('<div class="login-container">', unsafe_allow_html=True)
        st.image("https://img.icons8.com/color/96/000000/lungs.png", width=80)
        st.markdown("## 🫁 中医肺病智能辨证系统")
        username = st.text_input("用户名", placeholder="student / doctor", key="login_username")
        password = st.text_input("密码", type="password", placeholder="123456", key="login_password")
        if st.button("登录", type="primary", use_container_width=True):
            if username in VALID_USERS and VALID_USERS[username] == password:
                st.session_state["logged_in"] = True
                st.session_state["username"] = username
                st.rerun()
            else:
                st.error("用户名或密码错误")
        st.markdown("演示账号：student / 123456 &nbsp;&nbsp; doctor / 123456")
        st.markdown('</div>', unsafe_allow_html=True)

# ==================== 主系统核心功能 ====================
API_KEY = "sk-37c8a5b281044c01a975822f47ceb6c1"   # 请替换
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"

@st.cache_resource
def get_llm_client():
    return OpenAI(api_key=API_KEY, base_url="https://api.deepseek.com/v1")

@st.cache_resource
def get_vector_store():
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    return Chroma(persist_directory="./chroma_db", embedding_function=embeddings)

@st.cache_data(ttl=3600)
def get_graph_stats():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        node_counts = {}
        for label in ["方剂", "中药", "症状", "证型"]:
            result = session.run(f"MATCH (n:{label}) RETURN count(n) AS count")
            node_counts[label] = result.single()["count"]
        rel_counts = {}
        for rel in ["包含", "可治疗", "对应", "表现为", "源于"]:
            result = session.run(f"MATCH ()-[r:{rel}]->() RETURN count(r) AS count")
            rel_counts[rel] = result.single()["count"]
        result = session.run("MATCH (n) RETURN count(n) AS total")
        total_nodes = result.single()["total"]
    driver.close()
    return node_counts, rel_counts, total_nodes

@st.cache_data(ttl=3600)
def get_syndrome_formula_table():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        result = session.run("MATCH (z:证型)-[:对应]->(f:方剂) RETURN z.name AS 证型, collect(f.name) AS 方剂")
        rows = [{"证型": r["证型"], "方剂": ", ".join(r["方剂"])} for r in result.data()]
    driver.close()
    return pd.DataFrame(rows)

@st.cache_data(ttl=3600)
def get_random_cases(n=2):
    df_cases = pd.read_csv("data/pneumonia_cases.csv")
    return df_cases.sample(min(n, len(df_cases)))["content"].tolist()

@st.cache_data(ttl=1800)
def get_graph_knowledge_summary():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        q1 = session.run("MATCH (f:方剂)-[:包含]->(h:中药) RETURN f.name AS formula, collect(h.name) AS herbs LIMIT 8").data()
        q4 = session.run("MATCH (z:证型)-[:对应]->(f:方剂) RETURN z.name AS syndrome, collect(f.name) AS formulas LIMIT 6").data()
    driver.close()
    info = "### 📜 方剂举隅\n"
    for r in q1:
        herbs = r['herbs'][:4]
        info += f"- **{r['formula']}** : {', '.join(herbs)}{'...' if len(r['herbs'])>4 else ''}\n"
    info += "\n### 🧠 辨证举隅\n"
    for r in q4:
        info += f"- **{r['syndrome']}** → {', '.join(r['formulas'])}\n"
    return info

def ask_question(question):
    vector_store = get_vector_store()
    docs = vector_store.similarity_search(question, k=2)
    case_context = "\n".join([doc.page_content for doc in docs])
    graph_summary = get_graph_knowledge_summary()
    prompt = f"""你是资深中医专家。请根据以下信息回答问题，注重辨证论治。

【相似病历参考（真实医案）】
{case_context}

【中医知识图谱摘要（方剂组成、证型-方剂对应）】
{graph_summary}

问题：{question}
请给出基于中医理论的专业、简洁回答。如涉及证型，请说明辨证依据。"""
    client = get_llm_client()
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1
    )
    return response.choices[0].message.content, docs

# ==================== 知识图谱可视化（修复版） ====================
@st.cache_data(ttl=3600)
def get_visual_graph(limit=40):
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        result = session.run(
            "MATCH (f:方剂)-[:包含]->(h:中药) "
            "RETURN f.name AS formula, h.name AS herb "
            "LIMIT $limit", limit=limit
        )
        edges = [(r["formula"], r["herb"]) for r in result]
    driver.close()
    if not edges:
        return "<div>⚠️ 未找到方剂-中药关系数据，请检查知识图谱。</div>"
    net = Network(height="500px", width="100%", directed=True, notebook=False)
    for f, h in edges:
        net.add_node(f, label=f, color="#1E6F5C", title=f)
        net.add_node(h, label=h, color="#FFB347", title=h)
        net.add_edge(f, h)
    # 使用默认配置，不添加自定义options避免语法错误
    html_file = "temp_knowledge_graph.html"
    try:
        net.save_graph(html_file)
        with open(html_file, "r", encoding="utf-8") as f:
            content = f.read()
        if not content.strip():
            return "<div>❌ 生成的HTML文件为空。</div>"
        return content
    except Exception as e:
        return f"<div>❌ 生成图谱失败：{e}</div>"

# ==================== 主界面 ====================
def main_system():
    st.markdown("""
    <style>
    .main-title {
        background: linear-gradient(135deg, #0B3B3B, #1E6F5C);
        padding: 1.5rem;
        border-radius: 20px;
        text-align: center;
        color: white;
        margin-bottom: 1.5rem;
    }
    .main-title h1 { font-size: 2.2rem; margin: 0; }
    .answer-card {
        background-color: #E9F7F2;
        padding: 1.2rem;
        border-radius: 16px;
        border-left: 6px solid #1E6F5C;
        margin: 1rem 0;
    }
    .hotspot-card {
        background-color: #FFF9E8;
        border-left: 4px solid #FFB347;
        padding: 0.6rem;
        border-radius: 10px;
        margin-bottom: 0.8rem;
    }
    .stButton > button {
        background-color: #1E6F5C;
        color: white;
        border-radius: 30px;
        font-weight: 600;
    }
    </style>
    """, unsafe_allow_html=True)

    with st.sidebar:
        st.image("https://img.icons8.com/color/96/000000/lungs.png", width=60)
        st.markdown("## 系统情报板")
        node_counts, rel_counts, total_nodes = get_graph_stats()
        col1, col2 = st.columns(2)
        with col1:
            st.metric("📦 总节点", total_nodes)
            st.metric("💊 中药", node_counts.get("中药", 0))
            st.metric("📋 方剂", node_counts.get("方剂", 0))
        with col2:
            st.metric("🔗 总关系", sum(rel_counts.values()))
            st.metric("🩺 症状", node_counts.get("症状", 0))
            st.metric("⚖️ 证型", node_counts.get("证型", 0))
        st.markdown("---")
        st.markdown("### 📁 数据基石")
        st.markdown("- 真实肺炎病历 **1,135** 份\n- 中医古籍及现代医案\n- 知识图谱含 **方剂‑中药‑症状‑证型**")
        st.markdown("---")
        st.markdown("### 🔍 快速概览")
        st.markdown(get_graph_knowledge_summary())
        st.markdown("---")
        st.caption(f"👋 欢迎，{st.session_state.get('username', '用户')} | 系统仅供学习参考")

    tab1, tab2 = st.tabs(["💬 智能辨证问答", "📊 系统仪表盘"])

    # ---------- 问答标签页 ----------
    with tab1:
        st.markdown('<div class="main-title"><h1>🫁 中医肺病智能辨证系统</h1><p>知识图谱 + 病历检索 + 大模型</p ></div>', unsafe_allow_html=True)
        col_left, col_mid, col_right = st.columns([2.2, 1.2, 1.2])
        with col_left:
            user_question = st.text_area(
                "📝 输入临床表现或问题",
                placeholder="例如：发热、咳嗽、黄痰、喘促，舌红苔黄，脉滑数。这是什么证型？",
                height=150,
                key="main_question"
            )
            if st.button("🔍 开始辨证分析", key="ask_btn", use_container_width=True):
                if user_question:
                    with st.spinner("检索知识库并生成辨证..."):
                        try:
                            answer, docs = ask_question(user_question)
                            st.markdown('<div class="answer-card">', unsafe_allow_html=True)
                            st.markdown("#### 🌟 辨证结果")
                            st.write(answer)
                            st.markdown('</div>', unsafe_allow_html=True)
                            with st.expander("📜 查看参考病历（RAG证据）"):
                                for i, doc in enumerate(docs):
                                    if hasattr(doc, 'page_content'):
                                        content = doc.page_content[:500]
                                    else:
                                        content = str(doc)[:500]
                                    st.info(f"**相似病历 {i+1}**\n\n{content}...")
                        except Exception as e:
                            st.error(f"分析失败：{e}")
                else:
                    st.warning("请输入问题")
        with col_mid:
            st.markdown("#### 📌 示例问题")
            examples = [
                "恶寒无汗、咳痰清稀、舌淡苔白，宜用什么方剂？",
                "干咳少痰、咽干鼻燥、舌红少津，属于什么证型？",
                "发热、咳嗽、黄痰、喘促，如何辨证论治？",
                "六君子汤由哪些中药组成？",
                "肺脾气虚证有哪些表现？用什么方？"
            ]
            for idx, ex in enumerate(examples):
                if st.button(ex, key=f"ex_{idx}", use_container_width=True):
                    with st.spinner("分析中..."):
                        ans, _ = ask_question(ex)
                        st.info(f"**问题**：{ex}\n\n**回答**：{ans}")
            st.markdown("---")
            if st.button("🎲 随机病历提问", key="random_case", use_container_width=True):
                try:
                    df_cases = pd.read_csv("data/pneumonia_cases.csv")
                    sample = df_cases.sample(1)["content"].iloc[0][:150]
                    st.info(f"随机病历摘要：{sample}...\n\n请复制到左侧提问框进行辨证。")
                except:
                    st.error("病历文件缺失")
        with col_right:
            st.markdown("#### 🔥 热点症状组合")
            hotspots = [
                ("恶寒 + 无汗 + 清稀痰", "风寒犯肺 → 小青龙汤"),
                ("发热 + 黄痰 + 喘促", "痰热壅肺 → 麻杏石甘汤"),
                ("干咳 + 咽干 + 鼻燥", "燥邪犯肺 → 桑杏汤"),
                ("咳嗽 + 痰多 + 胸闷", "痰湿蕴肺 → 二陈汤")
            ]
            for text, sugg in hotspots:
                st.markdown(f'<div class="hotspot-card">🧩 <strong>{text}</strong><br>→ {sugg}</div>', unsafe_allow_html=True)
            st.markdown("---")
            st.markdown("#### ⚙️ 系统状态")
            st.markdown(f"- Neo4j: ✅ 已连接\n- 病历库: 1135 条\n- 知识图谱节点: {total_nodes}\n- 大模型: DeepSeek 在线")
            st.caption(f"最后更新: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    # ---------- 仪表盘标签页（含可视化） ----------
    with tab2:
        st.markdown("## 📈 知识图谱与数据洞察")
        
        # 交互式知识图谱
        st.subheader("🕸️ 知识图谱可视化（方剂→中药 包含关系）")
        try:
            html_graph = get_visual_graph(limit=40)
            components.html(html_graph, height=550)
        except Exception as e:
            st.error(f"无法生成可视化图谱：{e}。请检查 pyvis 是否安装，或 Neo4j 连接是否正常。")

        # 柱状图
        node_counts, _, _ = get_graph_stats()
        df_nodes = pd.DataFrame(list(node_counts.items()), columns=["节点类型", "数量"])
        fig = px.bar(df_nodes, x="节点类型", y="数量", color="节点类型", text="数量",
                     title="知识图谱各类型节点数量", color_discrete_sequence=px.colors.qualitative.Set2)
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("📖 证型与方剂对应关系")
        df_syndrome = get_syndrome_formula_table()
        if not df_syndrome.empty:
            st.dataframe(df_syndrome, use_container_width=True, hide_index=True)
        else:
            st.info("暂无证型-方剂对应数据")

        col_data, col_random = st.columns(2)
        with col_data:
            st.markdown("### 🗂️ 真实病历数据")
            try:
                df_cases = pd.read_csv("data/pneumonia_cases.csv")
                st.metric("总病历份数", len(df_cases))
                st.caption("字段：content (主诉/病史), output (诊断)")
                st.dataframe(df_cases.head(3), use_container_width=True)
            except:
                st.warning("未找到 data/pneumonia_cases.csv")
        with col_random:
            st.markdown("### 🎲 随机病历示例")
            if st.button("刷新随机病历", key="refresh_cases"):
                st.cache_data.clear()
            cases = get_random_cases(2)
            for i, case in enumerate(cases):
                with st.expander(f"病历摘要 {i+1}"):
                    st.write(case[:300] + "...")

        st.markdown("---")
        st.markdown("### 🧩 系统架构")
        st.markdown("""
        - **知识图谱**：Neo4j (方剂、中药、症状、证型及关系)
        - **向量检索**：Sentence‑Transformers + Chroma (1,135 份真实肺炎医案)
        - **大语言模型**：DeepSeek API
        - **前端**：Streamlit 仪表板 + 交互式图谱
        """)
        st.info("毕业设计：基于知识图谱与检索增强生成的中医肺病智能问答系统 - 医学信息工程专业")

# ==================== 入口 ====================
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if st.session_state["logged_in"]:
    main_system()
else:
    login_page()