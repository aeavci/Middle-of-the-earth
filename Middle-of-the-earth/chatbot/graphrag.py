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

Three prompt versions are kept so that the error analysis can compare them:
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
"""
import json
import re
import time

from neo4j import READ_ACCESS, Query
from neo4j.exceptions import Neo4jError
from neo4j.graph import Node, Path, Relationship

MAX_ROWS_FOR_LLM = 50

# --------------------------------------------------------------------------
# LLM providers
# --------------------------------------------------------------------------

def make_llm(provider="colab", model=None, get_secret=None):
    """Return a function prompt -> text.

    provider:
      colab      Gemini through Colab's built-in google.colab.ai (no API key, Colab only)
      gemini     Gemini API (google-genai), secret GEMINI_API_KEY, model required
      anthropic  Claude API (anthropic), secret ANTHROPIC_API_KEY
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
            return ai.generate_text(prompt, model_name=model) if model else ai.generate_text(prompt)
    elif provider == "gemini":
        from google import genai
        if not model:
            raise ValueError("Set MODEL, e.g. the name of a current Gemini Flash model.")
        client = genai.Client(api_key=get_secret("GEMINI_API_KEY"))
        def call(prompt):
            return client.models.generate_content(model=model, contents=prompt).text
    elif provider == "anthropic":
        import anthropic
        client = anthropic.Anthropic(api_key=get_secret("ANTHROPIC_API_KEY"))
        chosen = model or "claude-sonnet-5-5"
        def call(prompt):
            msg = client.messages.create(model=chosen, max_tokens=1024,
                                         messages=[{"role": "user", "content": prompt}])
            return "".join(b.text for b in msg.content if b.type == "text")
    elif provider == "openai":
        from openai import OpenAI
        if not model:
            raise ValueError("Set MODEL to the name of an OpenAI chat model.")
        client = OpenAI(api_key=get_secret("OPENAI_API_KEY"))
        def call(prompt):
            resp = client.chat.completions.create(model=model,
                                                  messages=[{"role": "user", "content": prompt}])
            return resp.choices[0].message.content
    elif provider == "manual":
        def call(prompt):
            print("=" * 80 + "\nCopy this prompt into the chat interface of an LLM:\n" + "=" * 80)
            print(prompt)
            return input("Paste the LLM's reply here: ")
    elif provider == "reference":
        from test_questions import ReferenceLLM
        call = ReferenceLLM()
    else:
        raise ValueError(f"Unknown provider: {provider}")
    return with_retries(call)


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
}

ANSWER = """You are a question-answering assistant for a Knowledge Graph about The Lord of the Rings.
Answer the user's question using ONLY the database result below. Do not add facts from your own
knowledge. If the result is empty, say that the knowledge graph does not contain this information.
Answer in 1 to 4 sentences of plain text. Do not mention Cypher or the database.

Question: {question}
Cypher query that was run: {cypher}
Database result ({n} rows, JSON): {rows}

Answer:"""

PROMPTS = {"v1": T2C_V1, "v2": T2C_V2, "v3": T2C_V3}
VERSIONS = {
    # v1 = baseline; v2 = fixes for the errors we expected; v3 = fixes for the errors seen in the v1/v2 run
    "v1": {"max_attempts": 1, "repair": False},
    "v2": {"max_attempts": 2, "repair": True},
    "v3": {"max_attempts": 2, "repair": True, "allow_none": True, "schema_check": True, "skip_same_retry": True},
}
DEFAULT_VERSION = "v3"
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


def undirect_symmetric(cypher, types=SYMMETRIC_TYPES):
    """Remove the direction of symmetric relationships: (a)-[:COMPANION_OF]->(b)
    only finds the pairs stored in that direction (stored once per pair), so it
    silently returns half of the answer. Returns (new_query, changed)."""
    alt = "|".join(sorted(types))
    pattern = re.compile(r"<?-\[([^\[\]]*?:\s*`?(?:" + alt + r")`?[^\[\]]*)\]->?")
    new = pattern.sub(lambda m: f"-[{m.group(1)}]-", cypher)
    return new, new != cypher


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
        for rel in v.relationships:
            tag = " (inferred)" if rel.get("inferred") else ""
            steps.append(f"-[{rel.type}{tag}]-")
            steps.append(rel.end_node.get("name") or rel.end_node.get("label"))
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
        m = re.fullmatch(r"-\[(\w+)(?: \(inferred\))?\]-", s)  # path step -> type
        out.add(m.group(1).lower() if m else s)
    return out


def auto_check(rows, reference_rows):
    """Compare with the result of the hand-written reference query.

    match    every value of the reference result is in the chatbot's result
    partial  some of them are
    miss     none of them
    The check is a helper only: the final verdict in the report is a human one.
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

    def text2cypher_prompt(self, question, version=DEFAULT_VERSION):
        return PROMPTS[version].format(schema=self.schema, entities=self.entities, question=question)

    def run_query(self, cypher):
        with self.driver.session(database=self.database, default_access_mode=READ_ACCESS) as s:
            result = s.run(Query(cypher, timeout=self.timeout))
            raw = list(result)
        rows = [{k: to_jsonable(rec[k]) for k in rec.keys()} for rec in raw]
        return raw, rows

    def ask(self, question, version=DEFAULT_VERSION, max_attempts=None, repair=None):
        """Run the whole flow and return every step (for display and for the test log)."""
        cfg = VERSIONS[version]
        max_attempts = cfg["max_attempts"] if max_attempts is None else max_attempts
        repair = cfg["repair"] if repair is None else repair
        allow_none, schema_check = cfg.get("allow_none", False), cfg.get("schema_check", False)
        base_prompt = self.text2cypher_prompt(question, version)
        prompt, attempts = base_prompt, []
        raw, rows, cypher, error, declined = [], [], "", None, False
        for i in range(max_attempts):
            reply = self.llm(prompt)
            if allow_none and is_none_reply(reply):
                # v3: the LLM says that no part of the schema is about the question
                declined, cypher, error, raw, rows = True, "", None, [], []
                attempts.append({"cypher": "", "llm_cypher": "NONE", "repaired": False, "error": None,
                                 "rows": 0, "note": "the LLM answered NONE: the schema cannot answer"})
                break
            llm_cypher = cypher = clean_cypher(reply)
            repaired = False
            if repair:
                cypher, repaired = undirect_symmetric(cypher)
            if (cfg.get("skip_same_retry") and attempts and cypher == attempts[-1]["cypher"]
                    and attempts[-1]["error"] is None and not attempts[-1].get("note")):
                # v3: the retry repeats the previous query, which already ran: keep its result
                attempts.append({"cypher": cypher, "llm_cypher": llm_cypher, "repaired": repaired,
                                 "error": None, "rows": len(rows),
                                 "note": "same query as the previous attempt: not run again"})
                break
            error, raw, rows, note = None, [], [], None
            unknown = unknown_relationship_types(cypher, self.all_types) if schema_check and cypher else []
            if not cypher:
                error = "The reply did not contain a Cypher query."
            elif not is_read_only(cypher):
                error = "The query contains a write clause; only read queries are allowed."
            elif unknown:
                # v3: Neo4j would only warn and return no rows; the code refuses the query instead
                note = f"not run: relationship type(s) not in the graph: {', '.join(unknown)}"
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
            elif error is None and not rows:
                problem = NO_ROWS_PROBLEM["none" if allow_none else "same"]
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
            shown = rows[:MAX_ROWS_FOR_LLM]
            answer = self.llm(ANSWER.format(question=question, cypher=cypher, n=len(rows),
                                            rows=json.dumps(shown, ensure_ascii=False))).strip()
            if rows:
                prov = provenance(cypher, raw, self.all_types, self.inferred_rules)
            else:
                prov = {"kind": "none", "explicit_types": [], "inferred_types": [],
                        "text": "Provenance: NONE. The query returned no rows, so no fact of the graph "
                                "(explicit or inferred) supports an answer."}
        return {"question": question, "version": version, "cypher": cypher, "attempts": attempts,
                "error": error, "rows": rows, "answer": answer, "provenance": prov,
                "final_answer": f"{answer}\n{prov['text']}"}


def show(res, max_rows=12):
    """Print one chatbot turn: generated Cypher, raw result, grounded answer."""
    print(f"Q [{res['version']}]: {res['question']}")
    for i, a in enumerate(res["attempts"], 1):
        tag = f"error: {a['error']}" if a["error"] else a.get("note") or f"{a['rows']} rows"
        if a.get("repaired"):
            print(f"\n  LLM query (attempt {i}), direction of COMPANION_OF removed by the code:\n    "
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
