# prepare_data.py - 准备病历向量数据
import json
import pandas as pd
import os

# 读取之前下载的中医数据集（如果你本地有备份）
# 如果没有，我们先用之前 OpenBayes 上看到的示例数据

# 从 entities.csv 所在目录读取，或者直接用示例数据
sample_cases = [
    "患者咳嗽、发热、气喘，舌红苔黄，脉滑数。诊断为邪热壅肺，治以麻杏石甘汤加减。",
    "患者咳嗽痰多，色白易咯，胸脘痞闷，恶心呕吐。诊断为湿痰证，治以二陈汤燥湿化痰。",
    "患者发热头痛，咽痛咳嗽，舌尖红，脉浮数。诊断为风热犯肺，治以银翘散疏风清热。",
    "患者咳嗽日久，神疲乏力，食少纳呆。诊断为肺脾气虚，治以六君子汤健脾益气。"
]

# 保存到 CSV 文件
data_dir = "data"
if not os.path.exists(data_dir):
    os.makedirs(data_dir)

df = pd.DataFrame(sample_cases, columns=["content"])
df.to_csv("data/pneumonia_cases.csv", index=False, encoding="utf-8")
print(f"已保存 {len(df)} 条病历到 data/pneumonia_cases.csv")