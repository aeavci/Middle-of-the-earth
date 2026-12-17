// Task 2 - Link every LPG node to its ontology class with INSTANCE_OF
// Run after ontology/load_ontology.py, which creates the class nodes
// (:Resource:Class {uri: 'http://example.org/lotr#Hobbit'}, ...).
// Each node is linked to its most specific class only (Frodo to Hobbit, Minas
// Tirith to Settlement). Its membership in the classes above (Character, Agent,
// Place, ...) follows from rdfs:subClassOf (RDFS rule rdfs9), so it is not
// stored twice.
// MERGE is used so that the file can be run again without duplicates.

// 1. Nodes with a race (Character) or a category (Place, Artifact, Event):
//    class named after that value
MATCH (n:!Resource) WHERE coalesce(n.race, n.category) IS NOT NULL
MATCH (c:Class {uri: 'http://example.org/lotr#' + coalesce(n.race, n.category)})
MERGE (n)-[:INSTANCE_OF]->(c);

// 2. All other nodes (Sauron, the groups, Moria, the One Ring, ...):
//    class with the same name as the label
MATCH (n:!Resource) WHERE coalesce(n.race, n.category) IS NULL
MATCH (c:Class {uri: 'http://example.org/lotr#' + labels(n)[0]})
MERGE (n)-[:INSTANCE_OF]->(c);

// Checks
// Expected: 83 INSTANCE_OF relationships
MATCH (:!Resource)-[r:INSTANCE_OF]->(:Class) RETURN count(r) AS instance_of_links;

// Expected: no rows (every LPG node has a class)
MATCH (n:!Resource) WHERE NOT (n)-[:INSTANCE_OF]->() RETURN n.name AS node_without_class;

// Number of instances per class, direct or through subClassOf
MATCH (c:Class)
OPTIONAL MATCH (n)-[:INSTANCE_OF]->(:Class)-[:subClassOf*0..]->(c)
RETURN split(c.uri, '#')[1] AS class, count(n) AS instances ORDER BY instances DESC;
