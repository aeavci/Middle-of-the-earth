// Task 1 - Labeled Property Graph (LPG)
// 18 nodes, 23 relationships (see text/entity_relationship_list.md).
// Run the whole CREATE block as a single statement: the variables
// (frodo, ring, ...) only exist inside one statement.
// No classes at this stage: the race is a simple string property.

// Reset before a re-run (deletes everything in the database):
// MATCH (n) DETACH DELETE n;

// Nodes (18)
CREATE
  // Character (11)
  (frodo:Character   {name: 'Frodo Baggins',    race: 'Hobbit'}),
  (sam:Character     {name: 'Samwise Gamgee',   race: 'Hobbit'}),
  (merry:Character   {name: 'Merry Brandybuck', race: 'Hobbit'}),
  (pippin:Character  {name: 'Pippin Took',      race: 'Hobbit'}),
  (bilbo:Character   {name: 'Bilbo Baggins',    race: 'Hobbit'}),
  (gandalf:Character {name: 'Gandalf',          race: 'Wizard'}),
  (aragorn:Character {name: 'Aragorn',          race: 'Man', alias: 'Strider'}),
  (boromir:Character {name: 'Boromir',          race: 'Man'}),
  (legolas:Character {name: 'Legolas',          race: 'Elf'}),
  (gimli:Character   {name: 'Gimli',            race: 'Dwarf'}),
  (sauron:Character  {name: 'Sauron',           title: 'Dark Lord'}),   // race not given in the texts

  // Group (1)
  (fellowship:Group {name: 'Fellowship of the Ring', size: 9, alias: 'Nine Walkers'}),

  // Place (5)
  (shire:Place      {name: 'The Shire',  type: 'region'}),
  (rivendell:Place  {name: 'Rivendell',  type: 'Elven sanctuary'}),
  (moria:Place      {name: 'Moria',      type: 'mines'}),
  (lorien:Place     {name: 'Lothlórien', type: 'Elven forest'}),
  (mordor:Place     {name: 'Mordor',     type: 'land'}),

  // Artifact (1)
  (ring:Artifact {name: 'One Ring', type: 'Ring of Power'}),

// Relationships (23)
  // Membership and leadership (10)
  (frodo)-[:MEMBER_OF]->(fellowship),
  (sam)-[:MEMBER_OF]->(fellowship),
  (merry)-[:MEMBER_OF]->(fellowship),
  (pippin)-[:MEMBER_OF]->(fellowship),
  (gandalf)-[:MEMBER_OF]->(fellowship),
  (aragorn)-[:MEMBER_OF]->(fellowship),
  (boromir)-[:MEMBER_OF]->(fellowship),
  (legolas)-[:MEMBER_OF]->(fellowship),
  (gimli)-[:MEMBER_OF]->(fellowship),
  (gandalf)-[:LEADS]->(fellowship),

  // Personal ties (2)
  (frodo)-[:HEIR_OF]->(bilbo),
  (sam)-[:GARDENER_OF]->(frodo),

  // The One Ring (5)
  (sauron)-[:CREATED]->(ring),
  (ring)-[:FORGED_IN]->(mordor),
  (bilbo)-[:POSSESSED]->(ring),
  (frodo)-[:BEARS]->(ring),
  (boromir)-[:TRIED_TO_TAKE]->(ring),

  // Places (6)
  (frodo)-[:LIVES_IN]->(shire),
  (bilbo)-[:LIVES_IN]->(shire),
  (shire)-[:ROUTE_TO {order: 1}]->(rivendell),
  (rivendell)-[:ROUTE_TO {order: 2}]->(moria),
  (moria)-[:ROUTE_TO {order: 3}]->(lorien),
  (lorien)-[:ROUTE_TO {order: 4}]->(mordor)
;

// Checks (run separately, before loading the ontology)
// Expected: 18 nodes
// MATCH (n) RETURN count(n) AS nodes;
// Expected: 23 relationships
// MATCH ()-[r]->() RETURN count(r) AS relationships;
// Per type:
// MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS n ORDER BY n DESC;
// Visual check:
// MATCH p = ()-[]->() RETURN p;
