"""Task 2 - Build the RDFS ontology with rdflib and write it as Turtle.

Usage: python ontology/build_ontology.py  (writes ontology/lotr_ontology.ttl)

Class names are the node labels used in Neo4j and property names are the
relationship types, so that the ontology can be matched with the graph.
"""
from pathlib import Path
from rdflib import Graph, Namespace, Literal
from rdflib.namespace import RDF, RDFS

LOTR = Namespace("http://example.org/lotr#")
g = Graph()
g.bind("lotr", LOTR)
g.bind("rdfs", RDFS)

# Classes, one per Neo4j label
top_classes = {
    "Character": "A person or being of Middle-earth",
    "Group": "A named company of characters",
    "Place": "A location of Middle-earth",
    "Artifact": "A notable object",
}
for name, comment in top_classes.items():
    g.add((LOTR[name], RDF.type, RDFS.Class))
    g.add((LOTR[name], RDFS.label, Literal(name)))
    g.add((LOTR[name], RDFS.comment, Literal(comment, lang="en")))

# Subclasses of Character: the values of the race property in the LPG
for race in ["Hobbit", "Man", "Elf", "Dwarf", "Wizard"]:
    g.add((LOTR[race], RDF.type, RDFS.Class))
    g.add((LOTR[race], RDFS.label, Literal(race)))
    g.add((LOTR[race], RDFS.subClassOf, LOTR.Character))

# Properties (relationship types) with their domain and range
properties = {
    "MEMBER_OF":    ("Character", "Group"),
    "LIVES_IN":     ("Character", "Place"),
    "ROUTE_TO":     ("Place", "Place"),
    "BEARS":        ("Character", "Artifact"),
    "COMPANION_OF": ("Character", "Character"),   # created by the inference rule
}
for prop, (dom, rng) in properties.items():
    g.add((LOTR[prop], RDF.type, RDF.Property))
    g.add((LOTR[prop], RDFS.label, Literal(prop)))
    g.add((LOTR[prop], RDFS.domain, LOTR[dom]))
    g.add((LOTR[prop], RDFS.range, LOTR[rng]))

out = Path(__file__).with_name("lotr_ontology.ttl")
g.serialize(destination=out, format="turtle")
print(f"{len(g)} triples written to {out}")
