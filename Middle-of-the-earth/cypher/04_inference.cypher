// Task 2 - Inference rule R1
// Two characters who are members of the same group are companions:
//   (a)-[:MEMBER_OF]->(g)<-[:MEMBER_OF]-(b)  =>  (a)-[:COMPANION_OF]->(b)
// COMPANION_OF is symmetric, so it is stored once per pair (a.name < b.name)
// and queried without direction. Created relationships carry inferred: true.

// Before the rule (question of Task 1c): expected 0 rows
MATCH (:Character {name: 'Gimli'})-[:COMPANION_OF]-(c) RETURN c.name AS companion_of_gimli;

// Rule R1
MATCH (a:Character)-[:MEMBER_OF]->(g:Group)<-[:MEMBER_OF]-(b:Character)
WHERE a.name < b.name
MERGE (a)-[r:COMPANION_OF]->(b)
ON CREATE SET r.inferred = true,
              r.rule = 'R1: same Group => COMPANION_OF',
              r.via = g.name
RETURN count(r) AS companion_of_relationships;   // expected 36 (9 members, 9*8/2 pairs)

// After the rule: expected 8 companions
MATCH (:Character {name: 'Gimli'})-[r:COMPANION_OF]-(c)
RETURN c.name AS companion_of_gimli, r.inferred AS inferred ORDER BY c.name;

// Explicit and inferred relationships per type
MATCH ()-[r]->()
RETURN type(r) AS type, coalesce(r.inferred, false) AS inferred, count(*) AS n
ORDER BY inferred DESC, n DESC;
