# test_vis.py
from pyvis.network import Network
import streamlit as st
import streamlit.components.v1 as components

st.title("知识图谱测试 - 方剂与中药关系")

net = Network(height="500px", width="100%", directed=True)
net.add_node("麻杏石甘汤", color="#1E6F5C", title="方剂")
net.add_node("麻黄", color="#FFB347", title="中药")
net.add_node("杏仁", color="#FFB347", title="中药")
net.add_edge("麻杏石甘汤", "麻黄")
net.add_edge("麻杏石甘汤", "杏仁")

html_file = "test_graph.html"
net.save_graph(html_file)

with open(html_file, "r", encoding="utf-8") as f:
    html_content = f.read()

components.html(html_content, height=550)