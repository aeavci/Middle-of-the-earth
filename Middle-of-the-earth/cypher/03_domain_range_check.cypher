// Task 2 - Domain / range check
// For each property declared in the ontology, every relationship of that type
// is tested: the start node must be an instance of the domain class and the
// end node an instance of the range class. subClassOf*0.. accepts subclasses
// (a Hobbit is a valid Character).

MATCH (p:Property)-[:domain]->(dom:Class),
      (p)-[:range]->(rng:Class)
WITH split(p.uri, '#')[1] AS relType, dom, rng
OPTIONAL MATCH (a)-[r]->(b) WHERE type(r) = relType
WITH relType, dom, rng, a, b, r,
     CASE WHEN r IS NULL THEN true
          ELSE EXISTS { (a)-[:INSTANCE_OF]->(:Class)-[:subClassOf*0..]->(dom) } END AS domainOk,
     CASE WHEN r IS NULL THEN true
          ELSE EXISTS { (b)-[:INSTANCE_OF]->(:Class)-[:subClassOf*0..]->(rng) } END AS rangeOk
RETURN relType,
       split(dom.uri, '#')[1] + ' -> ' + split(rng.uri, '#')[1] AS expected,
       count(r) AS checked,
       sum(CASE WHEN NOT (domainOk AND rangeOk) THEN 1 ELSE 0 END) AS violations,
       [x IN collect(CASE WHEN NOT (domainOk AND rangeOk)
                          THEN a.name + ' -' + relType + '-> ' + b.name END) WHERE x IS NOT NULL] AS details
ORDER BY relType;

// Relationship types used in the graph but not declared in the ontology.
// Expected before enrichment: no rows. After enrichment, check the three external types separately.
MATCH (a:!Resource)-[r]->(b:!Resource)
WITH DISTINCT type(r) AS relType, r
WHERE NOT (coalesce(r.source, '') = 'wikidata' AND relType IN ['APPEARS_IN', 'ENEMY_OF', 'SIBLING_OF'])
AND NOT EXISTS { MATCH (p:Property) WHERE p.uri = 'http://example.org/lotr#' + relType }
RETURN DISTINCT relType AS undeclared_type;

// Optional: add a wrong relationship to see a violation, then remove it
// MATCH (r:Artifact {name: 'One Ring'}), (s:Place {name: 'The Shire'})
// CREATE (r)-[:LIVES_IN {test: true}]->(s);   // an Artifact is not a Character
// (run the check again: LIVES_IN shows 1 violation)
// MATCH ()-[t:LIVES_IN {test: true}]->() DELETE t;
