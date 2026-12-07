"""Task 2 - Load lotr_ontology.ttl into Neo4j with rdflib-neo4j.

Connection settings are read from the .env file at the root of the project
(NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD, NEO4J_DATABASE), or from the
environment if they are already set there.

Usage: python ontology/load_ontology.py
(scripts/build_kg.py also calls load() as one step of the full rebuild)

With the IGNORE strategy only the local part of each URI is kept, which gives:
  (:Resource:Class {uri, label})     for each rdfs:Class
  (:Resource:Property {uri, label})  for each rdf:Property
  subClassOf, domain and range relationships between these nodes
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from rdflib import Graph
from rdflib_neo4j import Neo4jStoreConfig, Neo4jStore, HANDLE_VOCAB_URI_STRATEGY

HERE = Path(__file__).resolve().parent


def load():
    load_dotenv(HERE.parent / ".env")
    auth = {
        "uri": os.environ["NEO4J_URI"],
        "database": os.environ.get("NEO4J_DATABASE", "neo4j"),
        "user": os.environ.get("NEO4J_USERNAME", "neo4j"),
        "pwd": os.environ["NEO4J_PASSWORD"],
    }
    config = Neo4jStoreConfig(
        auth_data=auth,
        handle_vocab_uri_strategy=HANDLE_VOCAB_URI_STRATEGY.IGNORE,
        batching=True,
    )
    g = Graph(store=Neo4jStore(config=config))  # creates the :Resource(uri) constraint if needed
    g.parse(HERE / "lotr_ontology.ttl", format="ttl")
    g.close(True)  # writes the remaining triples and prints the total


if __name__ == "__main__":
    load()
