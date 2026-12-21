// Part B, step 4 - Range indexes on the most frequently queried property: name.
// Every question type starts by finding one or two nodes by name
// (MATCH (c:Character {name: 'Faramir'}) ...), so name is the entry point of almost
// every query of the chatbot and of the test set.
//
// Without an index, Neo4j finds such a node with NodeByLabelScan + Filter: it reads every
// node of the label and compares the name. With a range index it uses NodeIndexSeek:
// it jumps straight to the matching node.
//
// A range index is only used when the query gives the LABEL and the property:
//   MATCH (c:Character {name: 'Aragorn'})   -> index used
//   MATCH (c {name: 'Aragorn'})             -> no label, index NOT used (AllNodesScan)
//
// Run after the graph is built (scripts/build_kg.py, wikidata/03_integrate.py).
// Measured before/after by scripts/profile_indexes.py (results/index_profile.md).

CREATE RANGE INDEX idx_character_name IF NOT EXISTS FOR (n:Character) ON (n.name);
CREATE RANGE INDEX idx_place_name IF NOT EXISTS FOR (n:Place) ON (n.name);
CREATE RANGE INDEX idx_group_name IF NOT EXISTS FOR (n:Group) ON (n.name);
CREATE RANGE INDEX idx_artifact_name IF NOT EXISTS FOR (n:Artifact) ON (n.name);
CREATE RANGE INDEX idx_event_name IF NOT EXISTS FOR (n:Event) ON (n.name);
CREATE RANGE INDEX idx_work_name IF NOT EXISTS FOR (n:Work) ON (n.name);

// Wait until the indexes are ONLINE before measuring
CALL db.awaitIndexes(300);

SHOW RANGE INDEXES YIELD name, labelsOrTypes, properties, state
WHERE name STARTS WITH 'idx_'
RETURN name, labelsOrTypes, properties, state ORDER BY name;
