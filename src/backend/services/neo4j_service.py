import os
from typing import List, Dict, Any
from neo4j import GraphDatabase

class Neo4jService:
    def __init__(self):
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "password")
        
        try:
            self.driver = GraphDatabase.driver(uri, auth=(user, password))
            self.driver.verify_connectivity()
            print(f"✅ Connected to Neo4j at {uri}")
        except Exception as e:
            print(f"⚠️ Neo4j connection failed: {e}")
            self.driver = None
    
    def close(self):
        if self.driver:
            self.driver.close()
    
    def execute_cypher(self, query: str, params: dict = None) -> List[Dict]:
        """Execute a Cypher query and return results."""
        if not self.driver:
            return []
        
        with self.driver.session() as session:
            result = session.run(query, params or {})
            return [record.data() for record in result]
    
    def add_idea(self, idea_id: str, title: str, description: str, idea_type: str = "Idea") -> Dict:
        """Add an idea node to the graph."""
        query = """
        MERGE (n:Idea {id: $id})
        SET n.title = $title, 
            n.description = $description,
            n.type = $type,
            n.created_at = datetime()
        RETURN n
        """
        result = self.execute_cypher(query, {
            "id": idea_id,
            "title": title,
            "description": description,
            "type": idea_type
        })
        return result[0] if result else {}
    
    def add_concept(self, concept_id: str, name: str) -> Dict:
        """Add a concept node to the graph."""
        query = """
        MERGE (n:Concept {id: $id})
        SET n.name = $name
        RETURN n
        """
        result = self.execute_cypher(query, {"id": concept_id, "name": name})
        return result[0] if result else {}
    
    def link_idea_to_concept(self, idea_id: str, concept_id: str, relation: str = "RELATED_TO") -> Dict:
        """Create a relationship between an idea and a concept."""
        query = f"""
        MATCH (i:Idea {{id: $idea_id}})
        MATCH (c:Concept {{id: $concept_id}})
        MERGE (i)-[r:{relation}]->(c)
        RETURN i, r, c
        """
        result = self.execute_cypher(query, {"idea_id": idea_id, "concept_id": concept_id})
        return result[0] if result else {}
    
    def get_full_graph(self) -> Dict[str, Any]:
        """Get all nodes and relationships for visualization."""
        nodes_query = """
        MATCH (n)
        RETURN n.id as id, n.title as title, n.name as name, 
               n.description as description, labels(n)[0] as type
        """
        
        edges_query = """
        MATCH (a)-[r]->(b)
        RETURN a.id as source, b.id as target, type(r) as relation
        """
        
        nodes_result = self.execute_cypher(nodes_query)
        edges_result = self.execute_cypher(edges_query)
        
        # Format for force-graph
        nodes = []
        for n in nodes_result:
            nodes.append({
                "id": n["id"],
                "label": n.get("title") or n.get("name") or n["id"],
                "group": 1 if n.get("type") == "Idea" else 2
            })
        
        links = []
        for e in edges_result:
            links.append({
                "source": e["source"],
                "target": e["target"],
                "label": e.get("relation", "RELATED")
            })
        
        return {"nodes": nodes, "links": links}
    
    def clear_graph(self):
        """Clear all nodes and relationships (for testing)."""
        self.execute_cypher("MATCH (n) DETACH DELETE n")


# Singleton instance
_neo4j_service = None

def get_neo4j_service() -> Neo4jService:
    global _neo4j_service
    if _neo4j_service is None:
        _neo4j_service = Neo4jService()
    return _neo4j_service
