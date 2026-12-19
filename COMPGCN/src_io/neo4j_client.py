import os
from neo4j import GraphDatabase

class Neo4jClient:
    def __init__(self, uri, user, password, database="neo4j"):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.database = database

    def close(self):
        if self.driver:
            self.driver.close()

    def query(self, cypher_query, parameters=None):
        with self.driver.session() as session:
            result = session.run(cypher_query, parameters)
            return [record.data() for record in result]
            
    def count_nodes(self, label):
        query = f"MATCH (n:{label}) RETURN count(n) as count"
        res = self.query(query)
        return res[0]['count'] if res else 0
        
    def count_edges(self, rel_type):
        query = f"MATCH ()-[r:{rel_type}]->() RETURN count(r) as count"
        res = self.query(query)
        return res[0]['count'] if res else 0
