from pymilvus import connections, Collection
import dashscope

def search_law(query: str):
    connections.connect(host="127.0.0.1", port="19530")
    collection = Collection("fire_laws")
    collection.load()
    
    # 获取 embedding
    resp = dashscope.TextEmbedding.call(model="text-embedding-v1", input=query)
    vector = resp.output['embeddings'][0]['embedding']
    
    # 向量搜索
    res = collection.search([vector], "embedding", {"metric_type": "L2"}, limit=3)
    return [hit.entity.get('text') for hits in res for hit in hits]