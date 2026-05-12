# graph_query.py
from neo4j import GraphDatabase

# Neo4j 连接配置（根据你的实际情况修改）
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"

class GraphQuery:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    def close(self):
        self.driver.close()
    
    # 1. 根据症状查询相关的中药
    def get_herbs_by_symptom(self, symptom_name):
        query = """
        MATCH (s:症状 {name: $symptom})-[:属于]->(d:疾病)-[:治疗用]->(h:中药)
        RETURN h.name AS herb, h.frequency AS frequency
        LIMIT 10
        """
        with self.driver.session() as session:
            result = session.run(query, symptom=symptom_name)
            return [{"herb": record["herb"], "frequency": record["frequency"]} for record in result]
    
    # 2. 根据症状查询相关的方剂
    def get_formulas_by_symptom(self, symptom_name):
        query = """
        MATCH (s:症状 {name: $symptom})-[:属于]->(d:疾病)-[:治疗用]->(f:方剂)
        RETURN f.name AS formula, f.frequency AS frequency
        LIMIT 10
        """
        with self.driver.session() as session:
            result = session.run(query, symptom=symptom_name)
            return [{"formula": record["formula"], "frequency": record["frequency"]} for record in result]
    
    # 3. 查询某个方剂的组成中药
    def get_herbs_in_formula(self, formula_name):
        query = """
        MATCH (f:方剂 {name: $formula})-[:包含]->(h:中药)
        RETURN h.name AS herb, h.frequency AS frequency
        """
        with self.driver.session() as session:
            result = session.run(query, formula=formula_name)
            return [{"herb": record["herb"], "frequency": record["frequency"]} for record in result]
    
    # 4. 综合查询：给定症状，推荐相关的方剂和中药
    def recommend_by_symptom(self, symptom_name):
        herbs = self.get_herbs_by_symptom(symptom_name)
        formulas = self.get_formulas_by_symptom(symptom_name)
        return {
            "symptom": symptom_name,
            "related_herbs": herbs,
            "related_formulas": formulas
        }

# 测试代码
if __name__ == "__main__":
    gq = GraphQuery(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    
    # 测试查询
    symptom = "咳嗽"
    result = gq.recommend_by_symptom(symptom)
    
    print(f"症状: {result['symptom']}")
    print("\n相关中药:")
    for h in result['related_herbs']:
        print(f"  - {h['herb']} (出现次数: {h['frequency']})")
    
    print("\n相关方剂:")
    for f in result['related_formulas']:
        print(f"  - {f['formula']} (出现次数: {f['frequency']})")
    
    # 查询麻杏石甘汤的组成
    print("\n麻杏石甘汤的组成:")
    herbs = gq.get_herbs_in_formula("麻杏石甘汤")
    for h in herbs:
        print(f"  - {h['herb']}")
    
    gq.close()