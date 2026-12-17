// Task 2 - Inference rules R1, R2 and R3
// Run the rules in this order: R3 reads the WITHIN relationships created by R2.
//
//   R1 (same group)      (a)-[:MEMBER_OF]->(g)<-[:MEMBER_OF]-(b)  =>  (a)-[:COMPANION_OF]->(b)
//   R2 (transitive)      (p)-[:LOCATED_IN*]->(q)                  =>  (p)-[:WITHIN]->(q)
//   R3 (chained on R2)   (x)-[:FOUGHT_IN|ATTENDED]->(e)-[:TOOK_PLACE_IN]->(p), and q = p or
//                        (p)-[:WITHIN]->(q)                       =>  (x)-[:WAS_IN]->(q)
//
// Every created relationship carries inferred: true, rule (the rule that created it)
// and via (the names of the nodes that justify it). COMPANION_OF, WITHIN and WAS_IN are
// only created by the rules, so an inferred type is never mixed with stored facts.
// MERGE is used so that the file can be run again without duplicates.

// Before the rules: expected 0 rows for both questions
MATCH (:Character {name: 'Gimli'})-[:COMPANION_OF]-(c) RETURN c.name AS companion_of_gimli;
MATCH (x)-[:WAS_IN]->(:Place {name: 'Gondor'}) RETURN x.name AS was_in_gondor;

// Rule R1: two members of the same group are companions.
// COMPANION_OF is symmetric, so it is stored once per pair (a.name < b.name)
// and queried without direction. Two characters can share several groups
// (Fellowship and Three Hunters): via lists all of them.
MATCH (a:Character)-[:MEMBER_OF]->(g:Group)<-[:MEMBER_OF]-(b:Character)
WHERE a.name < b.name
WITH a, b, g ORDER BY g.name
WITH a, b, collect(g.name) AS groups
MERGE (a)-[r:COMPANION_OF]->(b)
SET r.inferred = true,
    r.rule = 'R1: same Group => COMPANION_OF',
    r.via = groups
RETURN count(r) AS companion_of_relationships;   // expected 39 (36 Fellowship + 3 Rohirrim pairs)

// Rule R2: LOCATED_IN is transitive. WITHIN is its transitive closure: it contains
// the direct steps (18) and the new indirect ones (9, e.g. Minas Tirith -> Middle-earth).
// via lists the places in between (empty for a direct step).
MATCH path = (p:Place)-[:LOCATED_IN*1..]->(q:Place)
WITH p, q, path ORDER BY length(path)
WITH p, q, head(collect(path)) AS shortest
MERGE (p)-[r:WITHIN]->(q)
SET r.inferred = true,
    r.rule = 'R2: LOCATED_IN transitive => WITHIN',
    r.via = [n IN nodes(shortest)[1..-1] | n.name]
RETURN count(r) AS within_relationships;   // expected 27

// Rule R3: whoever took part in an event was in the place of the event, and in
// every place that contains it (output of R2). via lists the events.
// The event of a group is not passed on to its members: the Rohirrim fought at
// Helm's Deep, but this does not prove that Éowyn did.
MATCH (x)-[:FOUGHT_IN|ATTENDED]->(e:Event)-[:TOOK_PLACE_IN]->(:Place)-[:WITHIN*0..1]->(q:Place)
WITH DISTINCT x, q, e.name AS event ORDER BY event
WITH x, q, collect(event) AS events
MERGE (x)-[r:WAS_IN]->(q)
SET r.inferred = true,
    r.rule = 'R3: took part in Event + TOOK_PLACE_IN + WITHIN (R2) => WAS_IN',
    r.via = events
RETURN count(r) AS was_in_relationships;   // expected 43

// After the rules: expected 8 companions of Gimli
MATCH (:Character {name: 'Gimli'})-[r:COMPANION_OF]-(c)
RETURN c.name AS companion_of_gimli, r.inferred AS inferred ORDER BY c.name;

// Expected 6 rows: Aragorn, Lord of the Nazgûl, Merry Brandybuck, Rohirrim, Théoden, Éowyn
MATCH (x)-[r:WAS_IN]->(:Place {name: 'Gondor'})
RETURN x.name AS was_in_gondor, r.via AS because_of, r.inferred AS inferred ORDER BY x.name;

// Explicit and inferred relationships per type (expected 109 inferred in total)
MATCH ()-[r]->()
RETURN type(r) AS type, coalesce(r.inferred, false) AS inferred, count(*) AS n
ORDER BY inferred DESC, n DESC;
