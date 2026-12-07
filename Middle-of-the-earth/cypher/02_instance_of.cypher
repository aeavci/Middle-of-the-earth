// Task 2 - Link every LPG node to its ontology class with INSTANCE_OF
// Run after ontology/load_ontology.py, which creates the class nodes
// (:Resource:Class {uri: 'http://example.org/lotr#Hobbit'}, ...).
// A character is linked to its most specific class (Hobbit, Man, ...).
// Its membership in Character follows from rdfs:subClassOf (RDFS rule rdfs9),
// so it is not stored twice.
// MERGE is used so that the file can be run again without duplicates.

// 1. Characters with a race: class named after the race
MATCH (n:Character) WHERE n.race IS NOT NULL
MATCH (c:Class {uri: 'http://example.org/lotr#' + n.race})
MERGE (n)-[:INSTANCE_OF]->(c);

// 2. Characters without a race (Sauron): Character
MATCH (n:Character) WHERE n.race IS NULL
MATCH (c:Class {uri: 'http://example.org/lotr#Character'})
MERGE (n)-[:INSTANCE_OF]->(c);

// 3. Group, Place, Artifact: class with the same name as the label
MATCH (n) WHERE n:Group OR n:Place OR n:Artifact
MATCH (c:Class) WHERE c.uri = 'http://example.org/lotr#' + labels(n)[0]
MERGE (n)-[:INSTANCE_OF]->(c);

// Checks
// Expected: 18 INSTANCE_OF relationships
MATCH (:!Resource)-[r:INSTANCE_OF]->(:Class) RETURN count(r) AS instance_of_links;

// Expected: no rows (every LPG node has a class)
MATCH (n:!Resource) WHERE NOT (n)-[:INSTANCE_OF]->() RETURN n.name AS node_without_class;

// Number of instances per class, direct or through subClassOf
MATCH (c:Class)
OPTIONAL MATCH (n)-[:INSTANCE_OF]->(:Class)-[:subClassOf*0..]->(c)
RETURN split(c.uri, '#')[1] AS class, count(n) AS instances ORDER BY instances DESC;
