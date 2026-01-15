import os
import re
import hashlib
from typing import List, Dict, Any, Tuple
from .neo4j_service import get_neo4j_service

# Semantic relationship mappings based on concept types
RELATIONSHIP_TYPES = {
    # Technology concepts
    'AI': 'POWERED_BY',
    'ML': 'POWERED_BY',
    'blockchain': 'BUILT_ON',
    'cloud': 'DEPLOYED_ON',
    'API': 'INTEGRATES',
    
    # Platform concepts
    'platform': 'USES_PLATFORM',
    'app': 'IMPLEMENTED_AS',
    'game': 'GAMIFIES',
    'SaaS': 'DELIVERED_AS',
    
    # Business concepts
    'B2B': 'TARGETS_MARKET',
    'B2C': 'TARGETS_MARKET',
    'startup': 'BUSINESS_MODEL',
    'enterprise': 'TARGETS_SEGMENT',
    
    # Data concepts
    'data': 'PROCESSES_DATA',
    'analytics': 'ANALYZES',
    'database': 'STORES_IN',
    
    # Social concepts
    'social': 'ENABLES_SOCIAL',
    'community': 'BUILDS_COMMUNITY',
    
    # Domain concepts
    'finance': 'IN_DOMAIN',
    'health': 'IN_DOMAIN',
    'education': 'IN_DOMAIN',
    'gaming': 'IN_DOMAIN',
}

# Default relationship for unknown concepts
DEFAULT_RELATIONSHIP = 'RELATES_TO'

class TextIngestionService:
    def __init__(self):
        self.neo4j = get_neo4j_service()
    
    def _generate_id(self, text: str) -> str:
        """Generate a unique ID from text."""
        return hashlib.md5(text.encode()).hexdigest()[:12]
    
    def _get_relationship_type(self, concept: str) -> str:
        """Determine the semantic relationship type for a concept."""
        concept_lower = concept.lower()
        
        # Check exact matches first
        for key, rel_type in RELATIONSHIP_TYPES.items():
            if key.lower() == concept_lower:
                return rel_type
        
        # Check partial matches
        for key, rel_type in RELATIONSHIP_TYPES.items():
            if key.lower() in concept_lower or concept_lower in key.lower():
                return rel_type
        
        return DEFAULT_RELATIONSHIP
    
    def _categorize_concept(self, concept: str) -> str:
        """Categorize a concept for grouping."""
        concept_lower = concept.lower()
        
        tech_keywords = ['ai', 'ml', 'api', 'cloud', 'data', 'blockchain', 'iot']
        business_keywords = ['b2b', 'b2c', 'saas', 'startup', 'enterprise']
        platform_keywords = ['app', 'platform', 'game', 'social']
        
        for kw in tech_keywords:
            if kw in concept_lower:
                return 'Technology'
        for kw in business_keywords:
            if kw in concept_lower:
                return 'Business'
        for kw in platform_keywords:
            if kw in concept_lower:
                return 'Platform'
        
        return 'Concept'
    
    def _extract_concepts(self, text: str) -> List[Tuple[str, str, str]]:
        """
        Extract key concepts with their relationship types.
        Returns: List of (concept_name, relationship_type, category)
        """
        concepts = []
        
        # Look for capitalized words/phrases (proper nouns, brands)
        caps = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
        for cap in caps[:3]:
            rel_type = self._get_relationship_type(cap)
            category = self._categorize_concept(cap)
            concepts.append((cap, rel_type, category))
        
        # Look for tech/business buzzwords with their relationships
        buzzwords = ['AI', 'ML', 'API', 'SaaS', 'B2B', 'B2C', 'IoT', 'blockchain', 
                     'platform', 'app', 'startup', 'game', 'social', 'data', 'cloud',
                     'analytics', 'mobile', 'web', 'enterprise', 'community']
        
        for word in buzzwords:
            if word.lower() in text.lower():
                rel_type = self._get_relationship_type(word)
                category = self._categorize_concept(word)
                # Avoid duplicates
                if not any(c[0].lower() == word.lower() for c in concepts):
                    concepts.append((word, rel_type, category))
        
        # Look for action verbs that suggest relationships
        if 'build' in text.lower() or 'create' in text.lower():
            concepts.append(('Creation', 'INVOLVES', 'Action'))
        if 'connect' in text.lower() or 'integrate' in text.lower():
            concepts.append(('Integration', 'REQUIRES', 'Action'))
        if 'automate' in text.lower():
            concepts.append(('Automation', 'ENABLES', 'Action'))
        
        return list(set(concepts))[:8]  # Dedupe and limit
    
    def ingest_text(self, text: str) -> Dict[str, Any]:
        """
        Parse text, extract entities, and save to Neo4j with semantic relationships.
        """
        # Clean input
        clean_text = re.sub(r'^Ingest\s+this\s+text[:\s]*', '', text, flags=re.IGNORECASE).strip()
        
        # Generate idea from the text
        idea_id = f"idea_{self._generate_id(clean_text)}"
        
        # Extract title
        lines = clean_text.split('\n')
        title = lines[0][:60] if lines else clean_text[:60]
        if len(title) < len(lines[0] if lines else clean_text):
            title += "..."
        
        description = clean_text[:500]
        
        # Extract concepts with relationships
        concept_tuples = self._extract_concepts(clean_text)
        
        # Save to Neo4j
        created_nodes = []
        created_edges = []
        
        # Add main idea
        self.neo4j.add_idea(idea_id, title, description)
        created_nodes.append({"id": idea_id, "type": "Idea", "title": title})
        
        # Add concepts with semantic relationships
        for concept_name, rel_type, category in concept_tuples:
            concept_id = f"concept_{concept_name.lower().replace(' ', '_')}"
            
            # Add concept node with category
            self._add_concept_with_category(concept_id, concept_name, category)
            
            # Create semantic relationship
            self._link_with_relationship(idea_id, concept_id, rel_type)
            
            created_nodes.append({
                "id": concept_id, 
                "type": "Concept", 
                "name": concept_name,
                "category": category
            })
            created_edges.append({
                "from": idea_id, 
                "to": concept_id, 
                "relation": rel_type
            })
        
        return {
            "idea_id": idea_id,
            "title": title,
            "concepts": [c[0] for c in concept_tuples],
            "relationships": [c[1] for c in concept_tuples],
            "nodes_created": len(created_nodes),
            "edges_created": len(created_edges),
            "details": {
                "nodes": created_nodes,
                "edges": created_edges
            }
        }
    
    def _add_concept_with_category(self, concept_id: str, name: str, category: str):
        """Add a concept node with category metadata."""
        query = """
        MERGE (n:Concept {id: $id})
        SET n.name = $name, n.category = $category
        RETURN n
        """
        self.neo4j.execute_cypher(query, {"id": concept_id, "name": name, "category": category})
    
    def _link_with_relationship(self, idea_id: str, concept_id: str, rel_type: str):
        """Create a semantic relationship between idea and concept."""
        # Dynamic relationship type using APOC or string formatting
        # Since Cypher doesn't allow parameterized relationship types, we use a safe approach
        query = f"""
        MATCH (i:Idea {{id: $idea_id}})
        MATCH (c:Concept {{id: $concept_id}})
        MERGE (i)-[r:{rel_type}]->(c)
        RETURN r
        """
        self.neo4j.execute_cypher(query, {"idea_id": idea_id, "concept_id": concept_id})
    
    def get_graph_data(self) -> Dict[str, Any]:
        """Get the current knowledge graph with relationship names for visualization."""
        nodes_query = """
        MATCH (n)
        RETURN n.id as id, n.title as title, n.name as name, 
               n.description as description, n.category as category,
               labels(n)[0] as type
        """
        
        edges_query = """
        MATCH (a)-[r]->(b)
        RETURN a.id as source, b.id as target, type(r) as relation
        """
        
        nodes_result = self.neo4j.execute_cypher(nodes_query)
        edges_result = self.neo4j.execute_cypher(edges_query)
        
        # Format for force-graph with categories
        nodes = []
        for n in nodes_result:
            node_type = n.get("type", "Unknown")
            category = n.get("category", "")
            
            # Determine group based on type and category
            if node_type == "Idea":
                group = 1
            elif category == "Technology":
                group = 2
            elif category == "Business":
                group = 3
            elif category == "Platform":
                group = 4
            else:
                group = 5
            
            nodes.append({
                "id": n["id"],
                "label": n.get("title") or n.get("name") or n["id"],
                "group": group,
                "category": category
            })
        
        # Include relationship names for edge labels
        links = []
        for e in edges_result:
            links.append({
                "source": e["source"],
                "target": e["target"],
                "label": e.get("relation", "RELATES_TO")
            })
        
        return {"nodes": nodes, "links": links}
