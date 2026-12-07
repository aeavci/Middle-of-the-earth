# Notes for the report (Tasks 1 and 2)

## Task 1 - LPG

a. Questions the LPG answers directly (stored relationships, one hop or a simple path):
- Who are the members of the Fellowship? (MEMBER_OF)
- Who bears the One Ring, who created it, where was it forged? (BEARS, CREATED, FORGED_IN)
- Where does Frodo live? What is Sam to Frodo? (LIVES_IN, GARDENER_OF)
- What is the route from the Shire to Mordor? (ROUTE_TO, ordered by `order`)
- How many Hobbits are in the Fellowship? (filter on the `race` string)

b. Relationship not written but derivable: Gimli COMPANION_OF Legolas. Both are MEMBER_OF the Fellowship, so they are companions, but this fact is not stored. The same holds for every pair of members (36 pairs).

c. Why "Who are Gimli's companions?" cannot be answered yet: there is no COMPANION_OF relationship, so the query returns no rows. Nothing in the LPG says that two members of the same group are companions, and "Hobbit" is only a string, not a kind of Character. A 2-hop MEMBER_OF query can be written by hand, but the rule "same group means companion" is only in the head of the person writing the query, not in the graph, so neither the database nor an LLM reading the schema can use it (course L08 "Knowledge Graphs", slides 15-18: an LPG alone is not a KG).

## Task 2 - Ontology and inference

a. Before/after, using the template of the statement:
"In the LPG stage I could not answer *Who are Gimli's companions?* because *the graph only stored MEMBER_OF links and contained neither a COMPANION_OF relationship nor a rule linking membership to companionship*. After adding the ontology and the inference rule, the *COMPANION_OF* relationship became part of the graph and I can now answer this question."
Numbers: before 0 rows, the rule creates 36 relationships with inferred: true, after 8 companions for Gimli.

b. To show in the report:
- Turtle excerpt from ontology/lotr_ontology.ttl, for example `lotr:Hobbit rdfs:subClassOf lotr:Character` and `lotr:MEMBER_OF rdfs:domain lotr:Character ; rdfs:range lotr:Group`.
- Result table of cypher/03_domain_range_check.cypher (0 violations).
- Loading method: rdflib-neo4j (ontology/load_ontology.py), on Neo4j Aura.
