# Test set and gold-standard answers

16 questions: 3 per question type (15 core questions) plus 1 Wikidata-only question (Q16).
Each gold answer was verified on the original Aura snapshot and the corrected local export (145 nodes, 637 relationships: 356 explicit, 109 inferred, 172 Wikidata) using the reference Cypher queries below.
`test_set.json` holds the same content with the rows returned by every reference query.

Provenance: explicit 12, inferred 3, wikidata 1. Path-finding questions span 4 or 5 hops.

| # | Type | Question | Gold answer | Provenance |
|---|---|---|---|---|
| 1 | Entity information | Who is Faramir? | A Man, son of Denethor. He is Steward of Gondor and Prince of Ithilien. | explicit |
| 2 | Entity information | What is Andúril? | A sword wielded by Aragorn. It was reforged from Narsil. | explicit |
| 3 | Entity information | What was the Battle of the Pelennor Fields? | A battle of the War of the Ring. It took place in Minas Tirith. | explicit |
| 4 | Relationship | What is the relationship between Éowyn and Théoden? | Éowyn is the niece of Théoden. | explicit |
| 5 | Relationship | How are Aragorn and Arwen related? | Aragorn is married to Arwen. | explicit |
| 6 | Relationship | Was Éowyn ever in Gondor? | Yes. She fought in the Battle of the Pelennor Fields, which took place in Gondor (inferred). | inferred |
| 7 | Path-finding | Which route leads from Rivendell to the Emyn Muil? | Rivendell -> Moria -> Lothlórien -> Amon Hen -> Emyn Muil (4 steps). | explicit |
| 8 | Path-finding | Which route leads from the Shire to Lothlórien? | The Shire -> Bree -> Weathertop -> Rivendell -> Moria -> Lothlórien (5 steps). | explicit |
| 9 | Path-finding | Which route leads from the Dead Marshes to Mount Doom? | Dead Marshes -> Black Gate -> Ithilien -> Cirith Ungol -> Mount Doom (4 steps). | explicit |
| 10 | Listing | Who fought in the Battle of Helm's Deep? | Aragorn, Gandalf, Théoden and the Rohirrim. | explicit |
| 11 | Listing | Which places are within Mordor? | The Black Gate, Cirith Ungol and Mount Doom (inferred). | inferred |
| 12 | Listing | Which characters are Elves? | Arwen, Celeborn, Elrond, Galadriel, Glorfindel and Legolas. | explicit |
| 13 | Comparison | Are there more Men or more Elves among the characters? | More Men: 12 Men and 6 Elves. | explicit |
| 14 | Comparison | Who was in more places, Aragorn or Théoden? | Aragorn: 8 places, against 5 for Théoden (inferred). | inferred |
| 15 | Comparison | Which battle had more fighters, Helm's Deep or the Pelennor Fields? | The Battle of the Pelennor Fields: 6 fighters, against 4 at Helm's Deep. | explicit |
| 16 | Wikidata | Which characters of the graph also appear in The Hobbit, according to Wikidata? | According to Wikidata: Bilbo Baggins, Elrond, Gandalf, Gollum and Sauron. | wikidata |

Question 16 can only be answered from Wikidata: `APPEARS_IN` relationships and `Work` nodes exist only with `source: "wikidata"` (built by `wikidata/03_integrate.py`). The answer must say that the information comes from Wikidata.

Notes for the evaluation:

- An answer that gives more correct detail than the gold answer is still correct (question 4: Éowyn and Théoden are also companions, an inferred relationship).
- Questions 6, 11 and 14: the answer must say that it relies on an inferred relationship.

## Reference queries

**1. Who is Faramir?**

```cypher
MATCH (c:Character {name: 'Faramir'}) OPTIONAL MATCH (p:Character)-[:PARENT_OF]->(c) RETURN c.race AS race, c.title AS title, p.name AS parent
```

**2. What is Andúril?**

```cypher
MATCH (a:Artifact {name: 'Andúril'}) OPTIONAL MATCH (c:Character)-[:WIELDS]->(a) OPTIONAL MATCH (n:Artifact)-[:REFORGED_INTO]->(a) RETURN a.type AS type, c.name AS wielded_by, n.name AS reforged_from
```

**3. What was the Battle of the Pelennor Fields?**

```cypher
MATCH (e:Event {name: 'Battle of the Pelennor Fields'}) OPTIONAL MATCH (e)-[:TOOK_PLACE_IN]->(p:Place) OPTIONAL MATCH (e)-[:PART_OF]->(w:Event) RETURN e.category AS category, p.name AS place, w.name AS part_of
```

**4. What is the relationship between Éowyn and Théoden?**

```cypher
MATCH (:Character {name: 'Éowyn'})-[r]->(:Character {name: 'Théoden'}) WHERE r.inferred IS NULL RETURN type(r) AS relation
```

**5. How are Aragorn and Arwen related?**

```cypher
MATCH (a:Character {name: 'Aragorn'})-[r]-(b:Character {name: 'Arwen'}) RETURN type(r) AS relation, startNode(r).name AS from, coalesce(r.inferred, false) AS inferred
```

**6. Was Éowyn ever in Gondor?**

```cypher
MATCH (:Character {name: 'Éowyn'})-[r:WAS_IN]->(:Place {name: 'Gondor'}) RETURN count(r) > 0 AS was_in_gondor, collect(r.via) AS because_of
```

**7. Which route leads from Rivendell to the Emyn Muil?**

```cypher
MATCH p = (:Place {name: 'Rivendell'})-[:ROUTE_TO*]->(:Place {name: 'Emyn Muil'}) RETURN [n IN nodes(p) | n.name] AS route, length(p) AS hops
```

**8. Which route leads from the Shire to Lothlórien?**

```cypher
MATCH p = (:Place {name: 'The Shire'})-[:ROUTE_TO*]->(:Place {name: 'Lothlórien'}) RETURN [n IN nodes(p) | n.name] AS route, length(p) AS hops
```

**9. Which route leads from the Dead Marshes to Mount Doom?**

```cypher
MATCH p = (:Place {name: 'Dead Marshes'})-[:ROUTE_TO*]->(:Place {name: 'Mount Doom'}) RETURN [n IN nodes(p) | n.name] AS route, length(p) AS hops
```

**10. Who fought in the Battle of Helm's Deep?**

```cypher
MATCH (x)-[:FOUGHT_IN]->(:Event {name: 'Battle of Helm\'s Deep'}) RETURN x.name AS fighter ORDER BY fighter
```

**11. Which places are within Mordor?**

```cypher
MATCH (p:Place)-[:WITHIN]->(:Place {name: 'Mordor'}) RETURN p.name AS place ORDER BY place
```

**12. Which characters are Elves?**

```cypher
MATCH (c:Character)-[:INSTANCE_OF]->(:Class {label: 'Elf'}) RETURN c.name AS elf ORDER BY elf
```

**13. Are there more Men or more Elves among the characters?**

```cypher
MATCH (c:Character) WHERE c.race IN ['Man', 'Elf'] RETURN c.race AS race, count(*) AS characters ORDER BY characters DESC
```

**14. Who was in more places, Aragorn or Théoden?**

```cypher
MATCH (c:Character)-[:WAS_IN]->(p:Place) WHERE c.name IN ['Aragorn', 'Théoden'] RETURN c.name AS character, count(p) AS places ORDER BY places DESC
```

**15. Which battle had more fighters, Helm's Deep or the Pelennor Fields?**

```cypher
MATCH (x)-[:FOUGHT_IN]->(e:Event) WHERE e.name IN ['Battle of Helm\'s Deep', 'Battle of the Pelennor Fields'] RETURN e.name AS battle, count(x) AS fighters ORDER BY fighters DESC
```

**16. Which characters of the graph also appear in The Hobbit, according to Wikidata?**

```cypher
MATCH (c:Character)-[r:APPEARS_IN {source: 'wikidata'}]->(:Work {name: 'The Hobbit'}) RETURN c.name AS character, c.wikidata_id AS qid ORDER BY character
```
