"""Task 3 - GraphRAG (Text2Cypher) chatbot on the Lord of the Rings Knowledge Graph.

Flow:  user question -> LLM (Text2Cypher) -> Neo4j -> LLM (grounded answer)

  1. The schema of the graph (labels, relationship types, properties) is read
     from Neo4j and put in the Text2Cypher prompt.
  2. The LLM writes one read-only Cypher query. It is checked (no write clause)
     and run in a READ transaction. In v2 and v3: the direction of the
     symmetric COMPANION_OF relationship is removed by the code, and on an
     error, or when the query returns no rows, the problem is sent back to
     the LLM once to get a corrected query.
  3. The rows are given back to the LLM, which must answer from them only.
  4. The provenance (explicit or inferred) is computed by the code from the
     relationship types used by the query and from the `inferred` property of
     the returned relationships, then added to every answer. It is not left
     to the LLM, so it cannot be invented.

Four prompt versions are kept so that the error analysis can compare them (v1-v3: Assignment 4,
v4: final project):
  v1  baseline: schema only, one attempt
  v2  improved: schema + meaning of the relationships + exact entity names
      + rules + two examples, COMPANION_OF made undirected by the code, and
      one retry with the error message
  v3  v2 + the fixes found in the Colab test run of v1/v2: rules and examples
      for entity questions (properties AND relationships), comparisons (no
      LIMIT that hides a tie) and kinds of entities (use the ontology); the
      LLM may answer NONE when the schema cannot answer; the code refuses a
      query with relationship types that are not in the graph and does not
      re-run a retry that repeats the same query
  v4  final project (83 nodes, 46 relationship types, 3 origins):
      - route questions use ROUTE_TO only; other paths avoid shortcuts through books,
        ontology classes, Middle-earth and Wikidata facts
      - three origins per relationship: explicit, inferred, Wikidata
      - node labels are always written, so the indexes are used (add_labels repairs the query)
      - schema pruning (pruning.py): only the relevant part of the schema is in the prompt;
        a retry gets the full schema
      - tokens and seconds of every LLM call are recorded
"""
import json
import re
import threading
import time

from neo4j import READ_ACCESS, Query
from neo4j.exceptions import Neo4jError
from neo4j.graph import Node, Path, Relationship

from pruning import Q_FACTS_BETWEEN, Q_FACTS_TOUCHING, GraphInfo, normalise

MAX_ROWS_FOR_LLM = 50

# --------------------------------------------------------------------------
# LLM providers
# --------------------------------------------------------------------------

def make_llm(provider="colab", model=None, get_secret=None):
    """Return an LLM object: llm(prompt) -> text; llm.last = tokens and seconds of the last call.

    provider:
      colab      Gemini through Colab's built-in google.colab.ai (no API key, Colab only)
      gemini     Gemini API (google-genai), secret GEMINI_API_KEY, model required
      anthropic  Anthropic API, secret ANTHROPIC_API_KEY, model required
      openai     OpenAI API (openai), secret OPENAI_API_KEY, model required
      manual     prints the prompt; paste the reply of any chat interface
      reference  no LLM: returns the hand-written reference queries of
                 test_questions.py (only to test the Neo4j side offline)
    get_secret: function name -> value (Colab secrets, os.environ, ...).
    """
    provider = provider.lower()
    if provider == "colab":
        from google.colab import ai
        def call(prompt):
            text = ai.generate_text(prompt, model_name=model) if model else ai.generate_text(prompt)
            return text, None               # google.colab.ai does not report token counts
    elif provider == "gemini":
        from google import genai
        if not model:
            raise ValueError("Set MODEL, e.g. the name of a current Gemini Flash model.")
        client = genai.Client(api_key=get_secret("GEMINI_API_KEY"))
        def call(prompt):
            resp = client.models.generate_content(model=model, contents=prompt)
            u = resp.usage_metadata
            return resp.text, (u.prompt_token_count or 0,
                               (u.candidates_token_count or 0) + (u.thoughts_token_count or 0))
    elif provider == "anthropic":
        import anthropic
        client = anthropic.Anthropic(api_key=get_secret("ANTHROPIC_API_KEY"))
        if not model:
            raise ValueError("Select a model for the Anthropic provider.")
        chosen = model
        def call(prompt):
            msg = client.messages.create(model=chosen, max_tokens=1024,
                                         messages=[{"role": "user", "content": prompt}])
            return ("".join(b.text for b in msg.content if b.type == "text"),
                    (msg.usage.input_tokens, msg.usage.output_tokens))
    elif provider == "openai":
        from openai import OpenAI
        if not model:
            raise ValueError("Set MODEL to the name of an OpenAI chat model.")
        client = OpenAI(api_key=get_secret("OPENAI_API_KEY"))
        def call(prompt):
            resp = client.chat.completions.create(model=model,
                                                  messages=[{"role": "user", "content": prompt}])
            return resp.choices[0].message.content, (resp.usage.prompt_tokens, resp.usage.completion_tokens)
    elif provider == "manual":
        def call(prompt):
            print("=" * 80 + "\nCopy this prompt into the chat interface of an LLM:\n" + "=" * 80)
            print(prompt)
            return input("Paste the LLM's reply here: "), None
    elif provider == "reference":
        from test_questions import ReferenceLLM
        reference = ReferenceLLM()
        def call(prompt):
            return reference(prompt), None
    else:
        raise ValueError(f"Unknown provider: {provider}")
    return LLM(call, timeout=None if provider == "manual" else LLM_TIMEOUT)


def count_tokens(text):
    """(number of tokens, method). Used when the provider does not report its token counts:
    tiktoken if it is installed, otherwise about 4 characters per token."""
    global _ENCODER
    if _ENCODER is None:
        try:
            import tiktoken
            _ENCODER = tiktoken.get_encoding("o200k_base")
        except Exception:  # noqa: BLE001  (not installed, or no network to load the encoding)
            _ENCODER = False
    if _ENCODER:
        return len(_ENCODER.encode(text)), "tiktoken estimate"
    return round(len(text) / 4), "characters / 4 estimate"


_ENCODER = None


class LLM:
    """Calls the provider and records the cost of the last call in self.last. The time is that of
    the successful call only: failed calls and the pauses after them are not counted."""

    def __init__(self, call, timeout=None):
        self.last = None
        call = with_timeout(call, timeout) if timeout else call

        def timed(prompt):
            t0 = time.perf_counter()
            text, usage = call(prompt)
            seconds = time.perf_counter() - t0
            self.last = usage_record(prompt, text, seconds, usage)
            return text
        self._call = with_retries(timed)

    def __call__(self, prompt):
        self.last, t0 = None, time.perf_counter()
        text = self._call(prompt)
        # time lost on calls that failed or got no reply, and on the pauses after them
        self.last["lost_seconds"] = round(max(0.0, time.perf_counter() - t0 - self.last["seconds"]), 3)
        return text


def usage_record(prompt, text, seconds, usage=None):
    if usage:
        tokens_in, tokens_out, method = usage[0], usage[1], "reported by the provider"
    else:
        (tokens_in, method), (tokens_out, _) = count_tokens(prompt), count_tokens(text or "")
    return {"input_tokens": tokens_in, "output_tokens": tokens_out, "seconds": round(seconds, 3),
            "token_count": method}


LLM_TIMEOUT = 60   # seconds; google.colab.ai has no limit of its own and can stall for minutes


def with_timeout(call, seconds):
    """Give up on a reply that takes too long, so that with_retries can ask again."""
    def wrapped(prompt):
        box = {}

        def work():
            try:
                box["value"] = call(prompt)
            except BaseException as e:  # noqa: BLE001  (raised again in the calling thread)
                box["error"] = e
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        thread.join(seconds)
        if thread.is_alive():
            raise TimeoutError(f"no reply within {seconds} s")
        if "error" in box:
            raise box["error"]
        return box["value"]
    return wrapped


def with_retries(call, attempts=4, wait=8):
    """Retry on transient API errors (rate limits, timeouts) with a growing pause."""
    def wrapped(prompt):
        for i in range(attempts):
            try:
                return call(prompt)
            except Exception as e:  # noqa: BLE001  (provider SDKs raise different types)
                if i == attempts - 1:
                    raise
                print(f"  [LLM error: {type(e).__name__}: {str(e)[:120]} - retrying in {wait * (i + 1)} s]")
                time.sleep(wait * (i + 1))
    return wrapped

# --------------------------------------------------------------------------
# Reading the graph: schema, entity names, inferred relationship types
# --------------------------------------------------------------------------

def _rows(driver, database, cypher, **params):
    with driver.session(database=database, default_access_mode=READ_ACCESS) as s:
        return [r.data() for r in s.run(cypher, **params)]


def read_schema(driver, database):
    """Schema text built from the database itself (labels, properties, patterns)."""
    node_props = _rows(driver, database, """
        CALL db.schema.nodeTypeProperties() YIELD nodeLabels, propertyName
        WITH [l IN nodeLabels WHERE l <> 'Resource'] AS ls, propertyName
        WHERE size(ls) > 0
        RETURN ls[0] AS label, collect(DISTINCT propertyName) AS props ORDER BY label""")
    rel_props = _rows(driver, database, """
        CALL db.schema.relTypeProperties() YIELD relType, propertyName
        RETURN replace(replace(relType, ':`', ''), '`', '') AS type,
               collect(propertyName) AS props ORDER BY type""")
    patterns = _rows(driver, database, """
        MATCH (a)-[r]->(b)
        RETURN DISTINCT [l IN labels(a) WHERE l <> 'Resource'][0] AS src, type(r) AS rel,
                        [l IN labels(b) WHERE l <> 'Resource'][0] AS dst
        ORDER BY rel, src, dst""")
    lines = ["Node labels and their properties:"]
    lines += [f"  (:{r['label']} {{{', '.join(r['props'])}}})" for r in node_props]
    with_props = [r for r in rel_props if r["props"]]
    if with_props:
        lines.append("Relationship properties:")
        lines += [f"  [:{r['type']} {{{', '.join(r['props'])}}}]" for r in with_props]
    lines.append("Relationship patterns (direction as stored):")
    lines += [f"  (:{p['src']})-[:{p['rel']}]->(:{p['dst']})" for p in patterns]
    return "\n".join(lines)


def read_entities(driver, database):
    rows = _rows(driver, database, """
        MATCH (n) WHERE NOT n:Resource
        RETURN labels(n)[0] AS label, collect(n.name) AS names ORDER BY label""")
    classes = _rows(driver, database, "MATCH (c:Class) RETURN collect(c.label) AS names")[0]["names"]
    lines = [f"  {r['label']}: " + ", ".join(f"'{n}'" for n in sorted(r["names"])) for r in rows]
    lines.append("  Class (ontology, property `label`): " + ", ".join(f"'{c}'" for c in sorted(classes)))
    return "\n".join(lines)


def read_relationship_info(driver, database):
    all_types = {r["t"] for r in _rows(driver, database,
                 "CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType AS t")}
    inferred = _rows(driver, database, """
        MATCH ()-[r]->() WHERE r.inferred = true
        RETURN type(r) AS type, collect(DISTINCT r.rule) AS rules""")
    return all_types, {r["type"]: r["rules"] for r in inferred}

# --------------------------------------------------------------------------
# Prompts
# --------------------------------------------------------------------------

T2C_V1 = """You are an expert in Neo4j Cypher.
Write a Cypher query that answers the question, using this graph schema.

Schema:
{schema}

Question: {question}
Return only the Cypher query.
Cypher query:"""

T2C_V2 = """You are an expert in Neo4j Cypher. You translate questions about a Knowledge Graph
of The Lord of the Rings (the Fellowship and Middle-earth) into ONE read-only Cypher query.

Schema (read from the database):
{schema}

Meaning of the relationships:
  MEMBER_OF (Character -> Group), LEADS (Character -> Group), HEIR_OF (heir -> person inherited from),
  GARDENER_OF (gardener -> employer), CREATED / POSSESSED / BEARS / TRIED_TO_TAKE (Character -> Artifact),
  FORGED_IN (Artifact -> Place), LIVES_IN (Character -> Place),
  ROUTE_TO (Place -> next Place on the journey of the Fellowship; `order` = step number),
  COMPANION_OF (Character - Character): INFERRED by rule R1 (two members of the same Group are
  companions), every such relationship has inferred = true. It is symmetric and stored only once
  per pair, so ALWAYS match it WITHOUT direction: (a)-[:COMPANION_OF]-(b).
  INSTANCE_OF (node -> Class) and subClassOf (Class -> Class) come from the RDFS ontology:
  Hobbit, Man, Elf, Dwarf, Wizard are subClassOf Character. The same information is in the
  `race` property of Character.

Exact entity names in the graph (always use these exact strings, e.g. 'Samwise Gamgee' for Sam,
'Frodo Baggins' for Frodo, 'The Shire', 'Lothlórien' with its accent):
{entities}

Rules:
  - Use only the labels, relationship types and properties of the schema. Do not invent any.
  - Read only: never use CREATE, MERGE, DELETE, SET, REMOVE or DROP.
  - Return readable values (names, type(r), r.inferred, properties), not whole nodes.
  - When the question is about how two entities are linked, return type(r) and r.inferred.
  - For a path between two entities use shortestPath over relationships of any type, but ignore
    ontology nodes: WHERE none(n IN nodes(p) WHERE n:Resource).
  - If the graph cannot contain the answer, still write the closest query (it may return no rows).
  - Output only the query: no explanation, no markdown fences.

Example 1
Question: Where does Bilbo live?
Cypher query: MATCH (c:Character {{name: 'Bilbo Baggins'}})-[r:LIVES_IN]->(p:Place) RETURN c.name AS character, type(r) AS relation, p.name AS place

Example 2
Question: Which Hobbits are companions of Aragorn?
Cypher query: MATCH (a:Character {{name: 'Aragorn'}})-[r:COMPANION_OF]-(h:Character {{race: 'Hobbit'}}) RETURN h.name AS hobbit, r.inferred AS inferred

Question: {question}
Cypher query:"""

T2C_V3 = """You are an expert in Neo4j Cypher. You translate questions about a Knowledge Graph
of The Lord of the Rings (the Fellowship and Middle-earth) into ONE read-only Cypher query.

Schema (read from the database):
{schema}

Meaning of the relationships:
  MEMBER_OF (Character -> Group), LEADS (Character -> Group), HEIR_OF (heir -> person inherited from),
  GARDENER_OF (gardener -> employer), CREATED / POSSESSED / BEARS / TRIED_TO_TAKE (Character -> Artifact),
  FORGED_IN (Artifact -> Place), LIVES_IN (Character -> Place),
  ROUTE_TO (Place -> next Place on the journey of the Fellowship; `order` = step number),
  COMPANION_OF (Character - Character): INFERRED by rule R1 (two members of the same Group are
  companions), every such relationship has inferred = true. It is symmetric and stored only once
  per pair, so ALWAYS match it WITHOUT direction: (a)-[:COMPANION_OF]-(b).
  INSTANCE_OF (node -> Class) and subClassOf (Class -> Class) come from the RDFS ontology. Every
  node has exactly one INSTANCE_OF link, to its most specific class. Hobbit, Man, Elf, Dwarf and
  Wizard are subClassOf Character. The `race` property of Character is missing for some
  characters, so the ontology is the complete source for the kind of an entity.

Exact entity names in the graph (always use these exact strings, e.g. 'Samwise Gamgee' for Sam,
'Frodo Baggins' for Frodo, 'The Shire', 'Lothlórien' with its accent):
{entities}

Rules:
  - Use only the labels, relationship types and properties of the schema. Do not invent any.
  - Read only: never use CREATE, MERGE, DELETE, SET, REMOVE or DROP.
  - Return readable values (names, type(r), r.inferred, properties), not whole nodes.
  - When the question is about how two entities are linked, return type(r) and r.inferred.
  - For a question about one entity ("Who is X?", "What do we know about X?"), return its
    properties AND all its relationships to other entities, one row per relationship, ignoring
    ontology nodes (see Example 3).
  - For a comparison, return one row per compared entity with its value. Never use LIMIT to pick
    the winner: a tie would be hidden.
  - For the kinds, types or classes of entities, use the ontology (INSTANCE_OF, subClassOf), not
    the `race` property: (n)-[:INSTANCE_OF]->(k:Class)-[:subClassOf*0..]->(:Class {{label: 'Character'}})
    finds every character with its most specific kind (see Example 4).
  - For a path between two entities use shortestPath over relationships of any type, but ignore
    ontology nodes: WHERE none(n IN nodes(p) WHERE n:Resource).
  - If no label, relationship type or property of the schema is about the question (for example
    how or when someone died), output only the word NONE.
  - Output only the query (or NONE): no explanation, no markdown fences.

Example 1
Question: Where does Bilbo live?
Cypher query: MATCH (c:Character {{name: 'Bilbo Baggins'}})-[r:LIVES_IN]->(p:Place) RETURN c.name AS character, type(r) AS relation, p.name AS place

Example 2
Question: Which Hobbits are companions of Aragorn?
Cypher query: MATCH (a:Character {{name: 'Aragorn'}})-[r:COMPANION_OF]-(h:Character {{race: 'Hobbit'}}) RETURN h.name AS hobbit, r.inferred AS inferred

Example 3
Question: Who is Legolas?
Cypher query: MATCH (x {{name: 'Legolas'}}) OPTIONAL MATCH (x)-[r]-(y) WHERE NOT y:Resource RETURN properties(x) AS properties, type(r) AS relation, r.inferred AS inferred, y.name AS related_to

Example 4
Question: How many entities of each class are in the graph?
Cypher query: MATCH (n)-[:INSTANCE_OF]->(k:Class) RETURN k.label AS class, count(n) AS entities ORDER BY entities DESC

Question: {question}
Cypher query:"""

T2C_V4 = """You are an expert in Neo4j Cypher. You translate questions about a Knowledge Graph
of The Lord of the Rings into ONE read-only Cypher query.

Schema:
{schema}

Origin of the facts. Every relationship r has exactly one origin:
  r.inferred = true         created by our inference rules (COMPANION_OF, WITHIN, WAS_IN)
  r.source = 'wikidata'     imported from Wikidata
  neither property          written by hand by our team
  (r.wikidata_confirmed = true marks a hand-written fact that Wikidata also states)
To leave out Wikidata facts write r.source IS NULL, never r.source <> 'wikidata': a missing property is
null, and a comparison with null removes the row.

Rules:
  - Use only the labels, relationship types and properties of the schema. Do not invent any.
  - Read only: never use CREATE, MERGE, DELETE, SET, REMOVE or DROP.
  - ALWAYS write the label of a node: (c:Character {{name: 'Aragorn'}}), never (c {{name: 'Aragorn'}}).
    Without the label the index is not used.
  - Write the types marked "no direction" without an arrow: (a)-[:MARRIED_TO]-(b). For all other
    types follow the direction of the schema.
  - Return readable values (names, type(r), properties), not whole nodes. Only a connection
    (Example 6) returns the path itself.
  - When you return type(r), also return r.inferred AS inferred, r.source AS source. Never add these
    two columns to a count or a comparison: they would split the groups.
  - Use the facts of all origins. Only when the question says "according to Wikidata", keep
    WHERE r.source = 'wikidata' OR r.wikidata_confirmed = true.
  - Question about one entity ("Who is X?", "What is X?"): its properties AND its relationships
    (Example 1). Question about how two entities are related: every direct relationship between
    them (Example 2).
  - Yes/no question: return the facts that prove it, with r.via for an inferred relationship.
  - Comparison: one row per compared entity with its value. Never use LIMIT to pick the winner:
    a tie would be hidden.
  - Kinds of entities (Elf, Man, Battle, Realm, ...): use the ontology (Example 3).
  - Route, way or journey between places: ROUTE_TO relationships ONLY, in their direction, and
    return every stop (Example 4). Never use shortestPath over other types: "both are located in
    Middle-earth" is not a route. If the start or the end is a region that is not a stop itself,
    use a stop WITHIN it (Example 5).
  - Any other connection between two entities ("How is X connected to Y?"): shortestPath over all
    types, but without shortcuts through ontology nodes, books, Middle-earth or Wikidata facts
    (Example 6).
  - If nothing in the schema is about the question (for example the price of something), output only
    the word NONE.
  - Output only the query (or NONE): no explanation, no markdown fences.

Example 1
Question: Who is Legolas?
Cypher query: MATCH (x:Character {{name: 'Legolas'}}) OPTIONAL MATCH (x)-[r]-(y) WHERE NOT y:Resource AND NOT y:Work RETURN properties(x) AS properties, collect({{from: startNode(r).name, relation: type(r), to: endNode(r).name, inferred: r.inferred, source: r.source}}) AS relationships

Example 2
Question: What is the relationship between Gimli and Legolas?
Cypher query: MATCH (a:Character {{name: 'Gimli'}})-[r]-(b:Character {{name: 'Legolas'}}) RETURN startNode(r).name AS from, type(r) AS relation, endNode(r).name AS to, r.inferred AS inferred, r.source AS source

Example 3
Question: Which places are strongholds?
Cypher query: MATCH (p:Place)-[:INSTANCE_OF]->(:Class)-[:subClassOf*0..]->(:Class {{label: 'Stronghold'}}) RETURN p.name AS place ORDER BY place

Example 4
Question: Which route leads from Bree to Moria?
Cypher query: MATCH p = (:Place {{name: 'Bree'}})-[:ROUTE_TO*]->(:Place {{name: 'Moria'}}) RETURN [n IN nodes(p) | n.name] AS route, length(p) AS steps

Example 5
Question: How can one travel from Weathertop to Gondor?
Cypher query: MATCH p = (:Place {{name: 'Weathertop'}})-[:ROUTE_TO*]->(stop:Place) MATCH (stop)-[:WITHIN]->(:Place {{name: 'Gondor'}}) RETURN [n IN nodes(p) | n.name] AS route, length(p) AS steps ORDER BY steps LIMIT 1

Example 6
Question: How is Rosie Cotton connected to Rivendell?
Cypher query: MATCH p = shortestPath((:Character {{name: 'Rosie Cotton'}})-[*..8]-(:Place {{name: 'Rivendell'}})) WHERE none(n IN nodes(p) WHERE n:Resource OR n:Work OR n.name = 'Middle-earth') AND all(r IN relationships(p) WHERE r.source IS NULL) RETURN p

Question: {question}
Cypher query:"""

ROUTE_PROBLEM = ("the question asks for a route between places, but the query does not use ROUTE_TO. Use only "
                 "ROUTE_TO relationships (Example 4): a path over other types is not a route.")

RETRY = """

Your previous query was:
{cypher}
It had this problem: {problem}
Write a corrected query. Output only the query.
Cypher query:"""

NO_ROWS_PROBLEM = {
    "same": ("it ran but returned no rows. Check the exact entity names, the labels and the direction of "
             "the relationships (COMPANION_OF has no direction). If the graph really does not contain the "
             "answer, return the same query."),
    "none": ("it ran but returned no rows. Check the exact entity names, the labels and the direction of "
             "the relationships (COMPANION_OF has no direction). If the graph really does not contain the "
             "answer, output only the word NONE."),
    "v4": ("it ran but returned no rows. Check the exact entity names, the labels and the direction of the "
           "relationships. For a route, the journey may go the other way: swap the start and the end. If "
           "the graph really does not contain the answer, output only the word NONE."),
}

ANSWER = """You are a question-answering assistant for a Knowledge Graph about The Lord of the Rings.
Answer the user's question using ONLY the database result below. Do not add facts from your own
knowledge. If the result is empty, say that the knowledge graph does not contain this information.
Answer in 1 to 4 sentences of plain text. Do not mention Cypher or the database.

Question: {question}
Cypher query that was run: {cypher}
Database result ({n} rows, JSON): {rows}

Answer:"""

ANSWER_V4 = """You are a question-answering assistant for a Knowledge Graph about The Lord of the Rings.
Answer the user's question using ONLY the database result below. Do not add facts from your own
knowledge. If the result is empty, say that the knowledge graph does not contain this information.

The facts have three origins:
  - facts from Wikidata (source "wikidata", and every property whose name starts with wd_ or
    wikidata_): when you use one, write "according to Wikidata" in the same sentence;
  - inferred facts (inferred true): when you use one, say that it is inferred;
  - all other facts come from our own graph: say nothing about their origin.
{origins}
Answer in 1 to 4 sentences of plain text. Give the direct answer first and only the details that
matter for the question. For a route, name every stop in order. For a comparison, give both values.
Do not mention Cypher or the database.

Question: {question}
Cypher query that was run: {cypher}
Database result ({n} rows, JSON): {rows}

Answer:"""

PROMPTS = {"v1": T2C_V1, "v2": T2C_V2, "v3": T2C_V3, "v4": T2C_V4}
VERSIONS = {
    # v1 = baseline; v2 = fixes for the errors we expected; v3 = fixes for the errors seen in the v1/v2 run
    "v1": {"max_attempts": 1, "repair": False},
    "v2": {"max_attempts": 2, "repair": True},
    "v3": {"max_attempts": 2, "repair": True, "allow_none": True, "schema_check": True, "skip_same_retry": True},
    # v4 = final project: larger graph, Wikidata facts, schema pruning
    "v4": {"max_attempts": 2, "repair": True, "allow_none": True, "schema_check": True, "skip_same_retry": True,
           "three_origins": True},
}
DEFAULT_VERSION = "v4"
NOT_IN_GRAPH = "The knowledge graph does not contain this information."

# --------------------------------------------------------------------------
# Helpers: cleaning, safety, serialisation, provenance, evaluation
# --------------------------------------------------------------------------

WRITE_CLAUSES = re.compile(r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|FOREACH|LOAD\s+CSV)\b", re.I)


def strip_strings(cypher):
    return re.sub(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"", "''", cypher)


def clean_cypher(text):
    """Extract the query from the LLM reply (removes fences, prose and trailing ';')."""
    text = (text or "").strip()
    fence = re.search(r"```(?:cypher|sql)?\s*(.*?)```", text, re.S | re.I)
    if fence:
        text = fence.group(1).strip()
    text = re.sub(r"^(cypher query:|cypher:|query:)\s*", "", text, flags=re.I).strip()
    start = re.search(r"\b(MATCH|OPTIONAL MATCH|WITH|CALL|RETURN|UNWIND)\b", text, re.I)
    if start:
        text = text[start.start():]
    return text.split(";")[0].strip()


def is_read_only(cypher):
    return not WRITE_CLAUSES.search(strip_strings(cypher))


SYMMETRIC_TYPES = {"COMPANION_OF"}
SYMMETRIC_TYPES_V4 = {"COMPANION_OF", "MARRIED_TO", "ENGAGED_TO", "SIBLING_OF", "ENEMY_OF"}


def undirect_symmetric(cypher, types=SYMMETRIC_TYPES):
    """Remove the direction of symmetric relationships: (a)-[:COMPANION_OF]->(b)
    only finds the pairs stored in that direction (stored once per pair), so it
    silently returns half of the answer. A pattern that also has a type with a real
    direction ([:MARRIED_TO|PARENT_OF]) is left alone. Returns (new_query, changed)."""
    pattern = re.compile(r"<?-\[(\s*\w*\s*:\s*([\w`|:\s]+?)\s*(?:\*[\d.]*)?\s*(?:\{[^{}]*\})?\s*)\]->?")

    def undirect(m):
        written = {x for x in re.split(r"[|:`\s]+", m.group(2)) if x}
        return f"-[{m.group(1)}]-" if written and written <= set(types) else m.group(0)
    new = pattern.sub(undirect, cypher)
    return new, new != cypher


def include_fighting_groups(question, cypher):
    """Repair an unqualified participant listing when the model restricts it to people."""
    if not re.match(r"^\s*who fought (?:in|at) (?:the )?battle of .+?\??\s*$", question, re.I):
        return cypher, False
    if re.search(r"\b(only|characters?|individuals?|persons?|people|groups?|without|except|excluding|and|who was)\b", question, re.I):
        return cypher, False
    # Only a simple name listing is safe to widen. Keep extra filters and counts intact.
    m = re.fullmatch(r"\s*MATCH\s+\((\w+):Character\)(-\[:FOUGHT_IN\]->\([^)]*\)\s+"
                     r"RETURN\s+\1\.name(?:\s+AS\s+\w+)?)\s*", cypher, re.I)
    if not m:
        return cypher, False
    return f"MATCH ({m[1]}:Character|Group){m[2]}", True


def add_labels(cypher, labels):
    """(c {name: 'Aragorn'}) -> (c:Character {name: 'Aragorn'}). Without a label Neo4j cannot use the
    range index on name and reads every node (results/index_profile.md, Q16b)."""
    def repair(m):
        name = re.sub(r"\\(.)", r"\1", m.group(3)[1:-1])
        return f"({m.group(1)}:{labels[name]} {m.group(2)}{m.group(3)}" if name in labels else m.group(0)
    new = re.sub(r"\(\s*(\w*)\s*(\{\s*name\s*:\s*)('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")", repair, cypher)
    return new, new != cypher


def origin_of(rel):
    """explicit, inferred or wikidata: the three origins of a relationship."""
    return "wikidata" if rel.get("source") == "wikidata" else "inferred" if rel.get("inferred") else "explicit"


def to_jsonable(v):
    if isinstance(v, Node):
        d = dict(v)
        d["_labels"] = [l for l in v.labels if l != "Resource"]
        return d
    if isinstance(v, Relationship):
        d = {"_type": v.type, **dict(v)}
        d["_from"] = v.start_node.get("name") if v.start_node else None
        d["_to"] = v.end_node.get("name") if v.end_node else None
        return d
    if isinstance(v, Path):
        steps = [v.start_node.get("name") or v.start_node.get("label")]
        for i, rel in enumerate(v.relationships):
            origin = origin_of(rel)
            tag = "" if origin == "explicit" else f" ({origin})"
            # the arrow shows the stored direction: a path can follow a relationship backwards
            forward = rel.start_node == v.nodes[i]
            steps.append(f"-[{rel.type}{tag}]->" if forward else f"<-[{rel.type}{tag}]-")
            steps.append(v.nodes[i + 1].get("name") or v.nodes[i + 1].get("label"))
        return {"_path": steps}
    if isinstance(v, (list, tuple)):
        return [to_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {k: to_jsonable(x) for k, x in v.items()}
    if hasattr(v, "iso_format"):  # neo4j temporal types
        return v.iso_format()
    return v


def _walk_relationships(v):
    if isinstance(v, Relationship):
        yield v
    elif isinstance(v, Path):
        yield from v.relationships
    elif isinstance(v, (list, tuple)):
        for x in v:
            yield from _walk_relationships(x)
    elif isinstance(v, dict):
        for x in v.values():
            yield from _walk_relationships(x)


def relationship_types_in_query(cypher, all_types):
    """Relationship types written in the query (tokens after ':' or '|')."""
    tokens = re.findall(r"[:|]\s*`?([A-Za-z_][A-Za-z0-9_]*)`?", strip_strings(cypher))
    return {t for t in tokens if t in all_types}


REL_PATTERN = re.compile(r"-\[\s*`?\w*`?\s*:\s*([A-Za-z_`][A-Za-z0-9_`|:!&\s]*)")


def unknown_relationship_types(cypher, all_types):
    """Relationship types written in a relationship pattern -[r:TYPE|OTHER*..]- that do not exist
    in the graph. Neo4j only warns about them, so the query would run and return no rows."""
    written = set()
    for group in REL_PATTERN.findall(strip_strings(cypher)):
        written |= {t.strip("`") for t in re.split(r"[|:!&\s]+", group) if t.strip("`")}
    return sorted(written - set(all_types))


def is_none_reply(reply):
    """True when the LLM answers NONE: no part of the schema is about the question (v3)."""
    return bool(re.fullmatch(r"\W*NONE\W*", (reply or "").strip(), re.I))


def _scalars(key, value):
    """(key, value) pairs of the plain values of a column, also inside lists and maps."""
    if isinstance(value, dict):
        for k, x in value.items():
            yield from _scalars(str(k), x)
    elif isinstance(value, (list, tuple)):
        for x in value:
            yield from _scalars(key, x)
    else:
        yield key, value


def provenance(cypher, raw_records, all_types, inferred_rules):
    """Explicit or inferred, from three sources:
    1. relationship types written in the query,
    2. relationships / paths returned by the query (their `inferred` property),
    3. returned values that are relationship type names (RETURN type(r)) or
       columns about `inferred` (RETURN r.inferred), for untyped patterns -[r]-.
    """
    used = relationship_types_in_query(cypher, all_types)
    inferred, explicit = used & inferred_rules.keys(), used - inferred_rules.keys()
    for rec in raw_records:
        for rel in _walk_relationships(list(rec.values())):
            (inferred if rel.get("inferred") else explicit).add(rel.type)
        for key, value in rec.items():
            for k, v in _scalars(key, value):
                if isinstance(v, str) and v in all_types:
                    (inferred if v in inferred_rules else explicit).add(v)
                if "inferred" in k.lower() and v is True:
                    inferred.update(inferred_rules.keys() & used or inferred_rules.keys())
    rules = sorted({rule for t in inferred for rule in inferred_rules.get(t, [])})
    if inferred and explicit:
        kind = "explicit + inferred"
        text = (f"Provenance: EXPLICIT + INFERRED. The answer combines relationships stored explicitly "
                f"in the graph ({', '.join(sorted(explicit))}) and relationships produced by the graph's "
                f"inference rule ({', '.join(sorted(inferred))}; {'; '.join(rules)}).")
    elif inferred:
        kind = "inferred"
        text = (f"Provenance: INFERRED. This answer was produced by the graph's inference rule "
                f"({', '.join(sorted(inferred))}; {'; '.join(rules)}), not by a stored fact.")
    elif explicit:
        kind = "explicit"
        text = (f"Provenance: EXPLICIT. This answer comes from relationships stored explicitly in the "
                f"graph ({', '.join(sorted(explicit))}).")
    else:
        kind = "explicit"
        text = ("Provenance: EXPLICIT. This answer comes from node properties stored explicitly in "
                "the graph (no relationship was used).")
    return {"kind": kind, "explicit_types": sorted(explicit), "inferred_types": sorted(inferred),
            "text": text}


# --------------------------------------------------------------------------
# Provenance with three origins (v4)
# --------------------------------------------------------------------------

WD_PROPERTY = re.compile(r"\b(wd_\w+|wikidata_id)\b")
ONLY_WIKIDATA = re.compile(r"source\s*[:=]\s*['\"]wikidata['\"]", re.I)
NO_WIKIDATA = re.compile(r"source\s+IS\s+NULL|source\s*<>\s*['\"]wikidata['\"]|"
                         r"none\s*\([^()]*\bsource\s*=\s*['\"]wikidata['\"]", re.I)


def _fact(start, rel_type, end, origin, confirmed=False):
    return {"from": start, "type": rel_type, "to": end, "origin": origin, "confirmed": bool(confirmed)}


def _units(record):
    """The parts of a row that describe one relationship each: the maps of a collected list
    (collect({relation: type(r), ...})), or the row itself."""
    units, rest = [], {}
    for key, value in record.items():
        if isinstance(value, (list, tuple)) and value and all(isinstance(x, dict) for x in value):
            units += value
        else:
            rest[key] = value
    return units + ([rest] if rest else [])


def find_facts(info, cypher, raw_records):
    """The relationships behind a query result, each with its own origin.

    The type alone is not enough: PARENT_OF is written by hand for Denethor -> Boromir but comes from
    Wikidata for Elendil -> Isildur. So the origin is read per relationship:
      1. from the relationships and paths that the query returned;
      2. else from the graph, for the pairs of names found in the rows and in the query;
      3. else (counts, names not returned) from the relationships of that type that touch these names.
    A type with a single origin needs no lookup. from/to are None when the exact pair is not known.
    """
    typed = relationship_types_in_query(cypher, info.origins)
    literals = {re.sub(r"\\(.)", r"\1", a or b)
                for a, b in re.findall(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"", cypher)} & info.labels.keys()
    facts, returned = [], set()
    for rec in raw_records:
        for rel in _walk_relationships(list(rec.values())):
            ends = [n.get("name") or n.get("label") if n else None for n in (rel.start_node, rel.end_node)]
            facts.append(_fact(ends[0], rel.type, ends[1], origin_of(rel), rel.get("wikidata_confirmed")))
            returned.add(rel.type)

    units = []
    for rec in raw_records:
        for unit in _units({k: v for k, v in rec.items() if not isinstance(v, (Node, Relationship, Path))}):
            values = {v for k, v in _scalars("", unit) if isinstance(v, str)}
            units.append((values & info.labels.keys(), values & info.origins.keys()))
    in_rows = set().union(*(u[1] for u in units)) if units else set()
    row_names = set().union(*(u[0] for u in units)) if units else set()
    to_find = ((in_rows | {t for t in typed if info.is_mixed(t)}) - returned)
    names = sorted(row_names | literals)
    if to_find and names:
        for f in info.run(Q_FACTS_BETWEEN, names=names, types=sorted(to_find)):
            ends = {f["from"], f["to"]}
            for unit_names, unit_types in units:
                # a unit with a type and both names is complete; otherwise the query names the other end
                known = unit_names if unit_types and len(unit_names) >= 2 else unit_names | literals
                if ends <= known and f["type"] in (unit_types or typed):
                    facts.append(_fact(f["from"], f["type"], f["to"], f["origin"], f["confirmed"]))
                    break

    for t in sorted((typed | in_rows) - {f["type"] for f in facts}):
        origins = set(info.origins[t])
        if len(origins) > 1 and names:
            touching = info.run(Q_FACTS_TOUCHING, names=sorted(literals) or names, types=[t])
            origins = {f["origin"] for f in touching} or origins
        if len(origins) > 1 and NO_WIKIDATA.search(cypher):
            origins -= {"wikidata"}
        elif len(origins) > 1 and ONLY_WIKIDATA.search(cypher) and "wikidata_confirmed" not in cypher:
            origins &= {"wikidata"}
        facts += [_fact(None, t, None, o) for o in sorted(origins)]
    unique = {(f["from"], f["type"], f["to"], f["origin"]): f for f in facts}
    return list(unique.values())


def fact_text(f):
    return f"{f['from']} {f['type']} {f['to']}" if f["from"] and f["to"] else f["type"]


def origin_notes(facts, limit=15):
    """Tells the answer LLM which facts are not hand-written (the rows do not always show it)."""
    lines = []
    for origin, title in (("wikidata", "From Wikidata"), ("inferred", "Inferred by our rules")):
        texts = sorted({fact_text(f) for f in facts if f["origin"] == origin})
        if texts:
            more = f"; and {len(texts) - limit} more" if len(texts) > limit else ""
            lines.append(f"{title} in this result: {'; '.join(texts[:limit])}{more}.")
    return "\n".join(lines)


def _property_origins(info, cypher, rows, answer):
    """Origins of the node properties used by the answer."""
    said = normalise(answer)
    mentions = lambda v: isinstance(v, str) and len(v) > 2 and re.search(  # noqa: E731
        rf"(?<!\w){re.escape(normalise(v))}(?!\w)", said)
    origins = {"wikidata"} if WD_PROPERTY.search(strip_strings(cypher)) else set()

    def walk(v):
        if isinstance(v, dict):
            own = {x for k, val in v.items() if not WD_PROPERTY.match(k) for _, x in _scalars(k, val)}
            for k, val in v.items():
                if WD_PROPERTY.match(k):
                    if any(mentions(x) and x not in own for _, x in _scalars(k, val)):
                        origins.add("wikidata")
                elif k in ("race", "title", "type", "category", "alias", "size") and mentions(str(val)):
                    origins.add("explicit")
            for val in v.values():
                walk(val)
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x)
    walk(rows)
    return origins


def provenance_v4(info, facts, cypher, rows, question, answer):
    """The origins of the facts that the answer uses. "Who is Faramir?" returns all his
    relationships, but only those whose two ends are named in the question or the answer count."""
    named = set(info.link(question + " . " + answer))
    used = [f for f in facts if f["from"] is None or f["to"] is None or {f["from"], f["to"]} <= named]
    prop_origins = _property_origins(info, cypher, rows, answer)
    if not used and not prop_origins:
        used = facts
    origins = {f["origin"] for f in used} | prop_origins or {"explicit"}
    order = ["explicit", "inferred", "wikidata"]
    kind = " + ".join(o for o in order if o in origins)
    by_origin = {o: sorted({f["type"] for f in used if f["origin"] == o}) for o in order}

    parts = []
    if "explicit" in origins:
        what = ", ".join(by_origin["explicit"]) or "node properties"
        parts.append(f"From our own graph (explicit): {what}.")
    if "inferred" in origins:
        rules = sorted({r for t in by_origin["inferred"] for r in info.rules.get(t, [])})
        parts.append(f"Inferred by our rules: {', '.join(by_origin['inferred'])} ({'; '.join(rules)}).")
    if "wikidata" in origins:
        texts = sorted({fact_text(f) for f in used if f["origin"] == "wikidata"}) or ["node properties"]
        more = f" and {len(texts) - 5} more" if len(texts) > 5 else ""
        parts.append(f"According to Wikidata (external source): {'; '.join(texts[:5])}{more}.")
    confirmed = sorted({fact_text(f) for f in used if f["confirmed"]})
    if confirmed:
        more = f" and {len(confirmed) - 5} more" if len(confirmed) > 5 else ""
        parts.append(f"Wikidata also confirms: {'; '.join(confirmed[:5])}{more}.")
    return {"kind": kind, "explicit_types": by_origin["explicit"], "inferred_types": by_origin["inferred"],
            "wikidata_types": by_origin["wikidata"], "text": f"Provenance: {kind.upper()}. {' '.join(parts)}"}


def flatten_values(v):
    """All scalar values of a result, normalised, for the automatic check against the reference."""
    out = set()
    if isinstance(v, dict):
        for k, x in v.items():
            if k in ("_from", "_to", "rule"):
                continue
            out |= flatten_values(x)
    elif isinstance(v, (list, tuple)):
        for x in v:
            out |= flatten_values(x)
    elif isinstance(v, bool):
        out.add(str(v).lower())
    elif isinstance(v, float) and v.is_integer():
        out.add(str(int(v)))
    elif v is not None:
        s = str(v).strip().lower()
        m = re.fullmatch(r"<?-\[(\w+)(?: \((?:inferred|wikidata)\))?\]->?", s)  # path step -> type
        out.add(m.group(1).lower() if m else s)
    return out


def auto_check(rows, reference_rows):
    """Compare with the result of the hand-written reference query.

    match    every value of the reference result is in the chatbot's result
    partial  some of them are
    miss     none of them
    The check is a helper only: the report scores answers against the gold set.
    """
    ref, got = flatten_values(reference_rows), flatten_values(rows)
    if not ref:
        return {"verdict": "match" if not rows else "check", "coverage": None, "missing": []}
    missing = sorted(ref - got)
    coverage = round(1 - len(missing) / len(ref), 2)
    verdict = "match" if not missing else ("partial" if coverage > 0 else "miss")
    return {"verdict": verdict, "coverage": coverage, "missing": missing}

# --------------------------------------------------------------------------
# The chatbot
# --------------------------------------------------------------------------

class GraphRAGBot:
    def __init__(self, driver, llm, database="neo4j", query_timeout=15):
        self.driver, self.llm, self.database, self.timeout = driver, llm, database, query_timeout
        self.schema = read_schema(driver, database)
        self.entities = read_entities(driver, database)
        self.all_types, self.inferred_rules = read_relationship_info(driver, database)
        self.info = GraphInfo(lambda cypher, **params: _rows(driver, database, cypher, **params))

    def text2cypher_prompt(self, question, version=DEFAULT_VERSION, schema=None):
        """schema: the text of info.prune(question) or info.full() (v4 only)."""
        if version == "v4":
            return T2C_V4.format(schema=schema or self.info.full()["text"], question=question)
        return PROMPTS[version].format(schema=self.schema, entities=self.entities, question=question)

    def _call_llm(self, step, prompt, calls):
        t0 = time.perf_counter()
        reply = self.llm(prompt)
        record = getattr(self.llm, "last", None) or usage_record(prompt, reply, time.perf_counter() - t0)
        calls.append({"step": step, **record})
        return reply

    def run_query(self, cypher):
        with self.driver.session(database=self.database, default_access_mode=READ_ACCESS) as s:
            result = s.run(Query(cypher, timeout=self.timeout))
            raw = list(result)
        rows = [{k: to_jsonable(rec[k]) for k in rec.keys()} for rec in raw]
        return raw, rows

    def ask(self, question, version=DEFAULT_VERSION, max_attempts=None, repair=None, prune=True):
        """Run the whole flow and return every step (for display and for the test log).
        prune=False gives v4 the full schema, to measure what the pruning saves."""
        started = time.perf_counter()
        cfg = VERSIONS[version]
        v4 = cfg.get("three_origins", False)
        max_attempts = cfg["max_attempts"] if max_attempts is None else max_attempts
        repair = cfg["repair"] if repair is None else repair
        allow_none, schema_check = cfg.get("allow_none", False), cfg.get("schema_check", False)
        schema = (self.info.prune(question) if prune else self.info.full()) if v4 else None
        first_schema, calls = schema, []
        base_prompt = self.text2cypher_prompt(question, version, schema and schema["text"])
        prompt, attempts = base_prompt, []
        raw, rows, cypher, error, declined = [], [], "", None, False
        for i in range(max_attempts):
            reply = self._call_llm("text2cypher", prompt, calls)
            can_widen = v4 and schema["mode"] == "pruned" and i < max_attempts - 1
            if can_widen:   # v4: whatever goes wrong with the pruned schema, the retry gets the full one
                schema = self.info.full()
                base_prompt = self.text2cypher_prompt(question, version, schema["text"])
            if can_widen and is_none_reply(reply):
                attempts.append({"cypher": "", "llm_cypher": "NONE", "repaired": False, "error": None, "rows": 0,
                                 "note": "NONE with the pruned schema: asked again with the full schema"})
                prompt = base_prompt
                continue
            if allow_none and is_none_reply(reply):
                # v3: the LLM says that no part of the schema is about the question
                declined, cypher, error, raw, rows = True, "", None, [], []
                attempts.append({"cypher": "", "llm_cypher": "NONE", "repaired": False, "error": None,
                                 "rows": 0, "note": "the LLM answered NONE: the schema cannot answer"})
                break
            llm_cypher = cypher = clean_cypher(reply)
            repaired = False
            if repair:
                cypher, repaired = undirect_symmetric(cypher, SYMMETRIC_TYPES_V4 if v4 else SYMMETRIC_TYPES)
            if v4:
                cypher, labelled = add_labels(cypher, self.info.labels)
                repaired = repaired or labelled
                if repair:
                    cypher, widened = include_fighting_groups(question, cypher)
                    repaired = repaired or widened
            if (cfg.get("skip_same_retry") and attempts and cypher == attempts[-1]["cypher"]
                    and attempts[-1]["error"] is None and not attempts[-1].get("note")):
                # v3: the retry repeats the previous query, which already ran: keep its result
                attempts.append({"cypher": cypher, "llm_cypher": llm_cypher, "repaired": repaired,
                                 "error": None, "rows": len(rows),
                                 "note": "same query as the previous attempt: not run again"})
                break
            error, raw, rows, note = None, [], [], None
            unknown = unknown_relationship_types(cypher, self.all_types) if schema_check and cypher else []
            no_route = (v4 and i < max_attempts - 1 and self.info.is_route(question)
                        and "ROUTE_TO" not in cypher and re.search(r"\*|shortestPath", cypher))
            if not cypher:
                error = "The reply did not contain a Cypher query."
            elif not is_read_only(cypher):
                error = "The query contains a write clause; only read queries are allowed."
            elif unknown:
                # v3: Neo4j would only warn and return no rows; the code refuses the query instead
                note = f"not run: relationship type(s) not in the graph: {', '.join(unknown)}"
            elif no_route:
                note = "not run: a route question needs ROUTE_TO"
            else:
                try:
                    raw, rows = self.run_query(cypher)
                except Neo4jError as e:
                    error = f"{e.code}: {e.message}"
            attempt = {"cypher": cypher, "llm_cypher": llm_cypher, "repaired": repaired,
                       "error": error, "rows": len(rows)}
            if note:
                attempt["note"] = note
            attempts.append(attempt)
            if unknown:
                problem = (f"it uses relationship types that do not exist in the graph: {', '.join(unknown)}. "
                           "Use only the relationship types of the schema. If none of them is about the "
                           "question, output only the word NONE.")
            elif no_route:
                problem = ROUTE_PROBLEM
            elif error is None and not rows:
                problem = NO_ROWS_PROBLEM["v4" if v4 else "none" if allow_none else "same"]
            else:
                problem = error
            if problem is None or i == max_attempts - 1:
                break
            prompt = base_prompt + RETRY.format(cypher=cypher, problem=problem)

        if error:
            answer = "Sorry, I could not build a valid query for this question, so I cannot answer it from the graph."
            prov = {"kind": "none", "explicit_types": [], "inferred_types": [],
                    "text": "Provenance: none (no valid query)."}
        elif declined or (attempts and attempts[-1].get("note", "").startswith("not run")):
            answer = NOT_IN_GRAPH
            prov = {"kind": "none", "explicit_types": [], "inferred_types": [],
                    "text": "Provenance: NONE. No relationship or property of the graph is about this "
                            "question, so no fact of the graph supports an answer."}
        else:
            shown = json.dumps(rows[:MAX_ROWS_FOR_LLM], ensure_ascii=False)
            facts = find_facts(self.info, cypher, raw) if v4 and rows else []
            if v4:
                answer_prompt = ANSWER_V4.format(question=question, cypher=cypher, n=len(rows), rows=shown,
                                                 origins=origin_notes(facts))
            else:
                answer_prompt = ANSWER.format(question=question, cypher=cypher, n=len(rows), rows=shown)
            answer = self._call_llm("answer", answer_prompt, calls).strip()
            if rows and v4:
                prov = provenance_v4(self.info, facts, cypher, rows, question, answer)
            elif rows:
                prov = provenance(cypher, raw, self.all_types, self.inferred_rules)
            else:
                prov = {"kind": "none", "explicit_types": [], "inferred_types": [],
                        "text": "Provenance: NONE. The query returned no rows, so no fact of the graph "
                                "(explicit or inferred) supports an answer."}
        lost = sum(c.get("lost_seconds", 0) for c in calls)
        usage = {"calls": calls, "total_seconds": round(time.perf_counter() - started - lost, 3),
                 "lost_seconds": round(lost, 3),
                 "llm_seconds": round(sum(c["seconds"] for c in calls), 3),
                 "input_tokens": sum(c["input_tokens"] for c in calls),
                 "output_tokens": sum(c["output_tokens"] for c in calls)}
        return {"question": question, "version": version, "cypher": cypher, "attempts": attempts, "usage": usage,
                "schema": first_schema and {k: first_schema[k] for k in ("mode", "reason", "types", "names")},
                "error": error, "rows": rows, "answer": answer, "provenance": prov,
                "final_answer": f"{answer}\n{prov['text']}"}


def show(res, max_rows=12):
    """Print one chatbot turn: generated Cypher, raw result, grounded answer."""
    print(f"Q [{res['version']}]: {res['question']}")
    if res.get("schema"):
        print(f"  Schema: {res['schema']['mode']} ({res['schema']['reason']})")
    for i, a in enumerate(res["attempts"], 1):
        tag = f"error: {a['error']}" if a["error"] else a.get("note") or f"{a['rows']} rows"
        if a.get("repaired"):
            print(f"\n  LLM query (attempt {i}), repaired by the code (direction or label):\n    "
                  + a["llm_cypher"].replace("\n", "\n    "))
        query = a["cypher"] or a["llm_cypher"]
        print(f"\n  Cypher (attempt {i}, {tag}):\n    " + query.replace("\n", "\n    "))
    print(f"\n  Raw result ({len(res['rows'])} rows):")
    for r in res["rows"][:max_rows]:
        print("    " + json.dumps(r, ensure_ascii=False))
    if len(res["rows"]) > max_rows:
        print(f"    ... {len(res['rows']) - max_rows} more")
    print("\n  Answer: " + res["final_answer"].replace("\n", "\n  "))
    print("-" * 100)
