"""Task 2 - Build the RDFS ontology with rdflib and write it as Turtle.

Usage: python ontology/build_ontology.py  (writes ontology/lotr_ontology.ttl)

Class names are the node labels used in Neo4j (or the values of the race and
category properties) and property names are the relationship types, so that the
ontology can be matched with the graph.
"""
from pathlib import Path
from rdflib import Graph, Namespace, Literal
from rdflib.namespace import RDF, RDFS

LOTR = Namespace("http://example.org/lotr#")
g = Graph()
g.bind("lotr", LOTR)
g.bind("rdfs", RDFS)

# Classes: name -> (superclass or None, comment)
classes = {
    # Agent has no Neo4j label. It is needed because a character or a whole
    # group can fight, serve or capture (several rdfs:domain statements on one
    # property would mean "both classes at once", not "one or the other").
    "Agent": (None, "Someone who can act: a character or a group"),
    # One class per Neo4j label
    "Character": ("Agent", "A person or being of Middle-earth"),
    "Group": ("Agent", "A named company, people or army"),
    "Place": (None, "A location of Middle-earth"),
    "Artifact": (None, "A notable object"),
    "Event": (None, "Something that happens in the story"),
    # Subclasses of Character: the values of the race property in the LPG
    "Hobbit": ("Character", None),
    "Man": ("Character", None),
    "Elf": ("Character", None),
    "Dwarf": ("Character", None),
    "Wizard": ("Character", None),
    "Ent": ("Character", None),
    # Subclasses of Place, Artifact and Event: the values of the category property
    "Realm": ("Place", "A kingdom, land or region"),
    "Settlement": ("Place", "A city, village or other inhabited place"),
    "Stronghold": ("Place", "A fortress, tower or fortified gate"),
    "NaturalPlace": ("Place", "A forest, hill, marsh, mountain or pass"),
    "Weapon": ("Artifact", "A weapon"),
    "Battle": ("Event", "An armed confrontation"),
}
for name, (parent, comment) in classes.items():
    g.add((LOTR[name], RDF.type, RDFS.Class))
    g.add((LOTR[name], RDFS.label, Literal(name)))
    if parent:
        g.add((LOTR[name], RDFS.subClassOf, LOTR[parent]))
    if comment:
        g.add((LOTR[name], RDFS.comment, Literal(comment, lang="en")))

# Properties (relationship types) with their domain and range
properties = {
    # Membership and leadership
    "MEMBER_OF":      ("Character", "Group"),
    "LEADS":          ("Character", "Group"),
    # Family and succession
    "PARENT_OF":      ("Character", "Character"),
    "DESCENDANT_OF":  ("Character", "Character"),
    "SISTER_OF":      ("Character", "Character"),
    "NIECE_OF":       ("Character", "Character"),
    "MARRIED_TO":     ("Character", "Character"),
    "ENGAGED_TO":     ("Character", "Character"),
    "HEIR_OF":        ("Character", "Character"),
    "SUCCEEDED_BY":   ("Character", "Character"),
    # Personal ties
    "GARDENER_OF":    ("Character", "Character"),
    "BEFRIENDED":     ("Character", "Character"),
    "HELPED":         ("Character", "Character"),
    "HEALED":         ("Character", "Character"),
    "SERVES":         ("Agent", "Character"),
    # Conflict
    "KILLED":         ("Character", "Character"),
    "WOUNDED":        ("Character", "Character"),
    "CAPTURED":       ("Agent", "Character"),
    "FOUGHT_AGAINST": ("Agent", "Group"),
    # Artifacts
    "CREATED":        ("Character", "Artifact"),
    "FORGED_IN":      ("Artifact", "Place"),
    "BEARS":          ("Character", "Artifact"),
    "POSSESSED":      ("Character", "Artifact"),
    "TRIED_TO_TAKE":  ("Character", "Artifact"),
    "USED":           ("Character", "Artifact"),
    "WIELDS":         ("Character", "Weapon"),
    "REFORGED_INTO":  ("Artifact", "Artifact"),
    # Places
    "RULES":          ("Character", "Place"),
    "LIVES_IN":       ("Character", "Place"),
    "SAILED_TO":      ("Character", "Place"),
    "LOCATED_IN":     ("Place", "Place"),
    "ROUTE_TO":       ("Place", "Place"),
    # Events
    "ATTENDED":       ("Character", "Event"),
    "FOUGHT_IN":      ("Agent", "Event"),
    "TOOK_PLACE_IN":  ("Event", "Place"),
    "PART_OF":        ("Event", "Event"),
    # Created by the inference rules
    "COMPANION_OF":   ("Character", "Character"),   # R1
    "WITHIN":         ("Place", "Place"),           # R2
    "WAS_IN":         ("Agent", "Place"),           # R3
}
for prop, (dom, rng) in properties.items():
    assert dom in classes and rng in classes, prop
    g.add((LOTR[prop], RDF.type, RDF.Property))
    g.add((LOTR[prop], RDFS.label, Literal(prop)))
    g.add((LOTR[prop], RDFS.domain, LOTR[dom]))
    g.add((LOTR[prop], RDFS.range, LOTR[rng]))

out = Path(__file__).with_name("lotr_ontology.ttl")
g.serialize(destination=out, format="turtle")
print(f"{len(classes)} classes, {len(properties)} properties, {len(g)} triples written to {out}")
