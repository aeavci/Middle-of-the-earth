"""Final project, Task 5 - Schema pruning for the GraphRAG chatbot (prompt v4).

The full schema (every label, property, relationship type and entity name) is long, and most
of it is useless for one given question. prune() keeps only the relevant elements:

  1. entity linking   names, aliases and Wikidata aliases found in the question -> graph nodes
  2. intent           words of the question -> relationship types ("married" -> MARRIED_TO)
  3. grounding        without such a word: the relationship types that touch the linked nodes
  4. safety           nothing found -> full schema; and when the first query fails or returns
                      no rows, the chatbot retries with the full schema

No LLM call is needed, so pruning itself costs no tokens. The choice uses the schema and the
nodes named in the question only, never the answer.
"""
import re
import unicodedata

# --------------------------------------------------------------------------
# What each relationship type means (added to the schema lines of the prompt)
# --------------------------------------------------------------------------

MEANING = {
    "MEMBER_OF": "member -> group",
    "LEADS": "leader -> group; `period` when the leader changed",
    "PARENT_OF": "parent -> child",
    "DESCENDANT_OF": "descendant -> distant ancestor",
    "SISTER_OF": "sister -> her sibling",
    "SIBLING_OF": "siblings, no direction",
    "NIECE_OF": "niece -> uncle or aunt",
    "MARRIED_TO": "spouses, no direction",
    "ENGAGED_TO": "engaged couple, no direction",
    "HEIR_OF": "heir -> person inherited from",
    "SUCCEEDED_BY": "ruler -> next ruler",
    "GARDENER_OF": "gardener -> employer",
    "BEFRIENDED": "who made friends -> new friend",
    "HELPED": "helper -> helped",
    "HEALED": "healer -> healed",
    "SERVES": "servant -> master",
    "KILLED": "killer -> victim",
    "WOUNDED": "attacker -> wounded",
    "CAPTURED": "captor -> captive",
    "FOUGHT_AGAINST": "attacker -> opponent",
    "ENEMY_OF": "enemies, no direction",
    "CREATED": "maker -> artifact",
    "FORGED_IN": "artifact -> place",
    "POSSESSED": "owner at some time -> artifact",
    "BEARS": "bearer of the One Ring -> artifact",
    "TRIED_TO_TAKE": "who tried to take it -> artifact",
    "WIELDS": "wielder -> weapon or object",
    "REFORGED_INTO": "old artifact -> new artifact",
    "USED": "user -> artifact",
    "RULES": "ruler -> place",
    "LIVES_IN": "inhabitant -> place",
    "LOCATED_IN": "place -> place that directly contains it",
    "WITHIN": "place -> any place that contains it, directly or not (rule R2)",
    "ROUTE_TO": "place -> next stop of a journey; `order` = step number",
    "SAILED_TO": "traveller -> place",
    "ATTENDED": "participant -> council",
    "FOUGHT_IN": "fighter (character or group) -> battle or rebellion",
    "TOOK_PLACE_IN": "event -> place",
    "PART_OF": "event -> larger event",
    "COMPANION_OF": "members of the same group, no direction (rule R1)",
    "WAS_IN": "took part in an event there -> place; `via` = the events (rule R3)",
    "APPEARS_IN": "node -> book by Tolkien (Work)",
    "INSTANCE_OF": "node -> its most specific class (ontology)",
    "subClassOf": "class -> broader class (ontology)",
    "domain": "ontology: class of the start node of a relationship type",
    "range": "ontology: class of the end node of a relationship type",
}

ONTOLOGY_TYPES = {"INSTANCE_OF", "subClassOf", "domain", "range"}
CLASS_TYPES = {"INSTANCE_OF", "subClassOf"}

# --------------------------------------------------------------------------
# Words of the question -> relationship types
# --------------------------------------------------------------------------

INTENTS = [
    (r"\b(marr(y|ied|iage)|wife|husband|spouses?|wed(ding)?|engaged|fianc[eé]e?)\b", "MARRIED_TO ENGAGED_TO"),
    (r"\b(parents?|father|mother|sons?|daughters?|child(ren)?)\b", "PARENT_OF"),
    (r"\b(siblings?|brothers?|sisters?)\b", "SISTER_OF SIBLING_OF PARENT_OF"),
    (r"\b(uncle|aunt|niece|nephew)\b", "NIECE_OF SISTER_OF SIBLING_OF PARENT_OF"),
    (r"\b(ancestors?|descend(ants?|ed|s)?|family|relatives?|grand\w+)\b",
     "PARENT_OF DESCENDANT_OF MARRIED_TO ENGAGED_TO SISTER_OF SIBLING_OF NIECE_OF HEIR_OF"),
    (r"\b(heirs?|inherit(ed|s)?|succe(ed|eds|eded|ssors?))\b", "HEIR_OF SUCCEEDED_BY"),
    (r"\b(gardeners?)\b", "GARDENER_OF"),
    (r"\b(companions?)\b", "COMPANION_OF"),
    (r"\b(friends?|befriend(ed|s)?)\b", "BEFRIENDED COMPANION_OF"),
    (r"\b(members?|belongs? to|belonged)\b", "MEMBER_OF"),
    (r"\b(leads?|led|leaders?)\b(?! (from|to)\b)", "LEADS"),
    (r"\b(help(ed|s)?)\b", "HELPED"),
    (r"\b(heal(ed|s|er)?|cured?)\b", "HEALED"),
    (r"\b(serv(e|es|ed|ants?)|masters?)\b", "SERVES"),
    (r"\b(kill(ed|s|er)?|slew|slain|murder(ed|er)?)\b", "KILLED"),
    (r"\b(wound(ed|s)?|injured?|stabbed)\b", "WOUNDED"),
    (r"\b(captur(e|ed|es)|captives?|prisoners?|imprisoned|caught)\b", "CAPTURED"),
    (r"\b(enem(y|ies)|foes?)\b", "ENEMY_OF FOUGHT_AGAINST"),
    (r"\b(fought against|fight against)\b", "FOUGHT_AGAINST"),
    (r"\b(fought|fight(s|ing|ers?)?|battles?|took part|participat\w+)\b", "FOUGHT_IN"),
    (r"\b(attend(ed|s|ees?)?|councils?)\b", "ATTENDED"),
    (r"\b(created?|made|makers?|creators?|forged?)\b", "CREATED FORGED_IN"),
    (r"\b(reforged)\b", "REFORGED_INTO"),
    (r"\b(own(s|ed|ers?)?|possess(ed|es)?|had|bears?|bore|bearers?|carr(y|ied|ies))\b", "POSSESSED BEARS WIELDS"),
    (r"\b(tried to (take|steal|seize)|stole|steal)\b", "TRIED_TO_TAKE"),
    (r"\b(wield(s|ed|er)?|swords?|weapons?)\b", "WIELDS POSSESSED"),
    (r"\b(used?|uses)\b", "USED"),
    (r"\b(rul(e|es|ed|ers?)|kings?|queens?|stewards?|lords? of)\b", "RULES SUCCEEDED_BY"),
    (r"\b(liv(e|es|ed|ing)|homes?|inhabit\w*|resid\w+)\b", "LIVES_IN"),
    (r"\b(sail(ed|s)?|ships?|undying lands)\b", "SAILED_TO"),
    (r"\b(ever in|ever been|been (in|to)|visit(ed|s)?|(was|were) in|more places|most places)\b", "WAS_IN"),
    (r"\b(took place|take place|happen(ed)?)\b", "TOOK_PLACE_IN"),
    (r"\b(within|inside|located|contains?|places are in)\b", "WITHIN LOCATED_IN"),
    (r"\b(part of)\b", "PART_OF"),
    (r"\b(appear(s|ed|ance|ances)?|books?|novels?|works?)\b", "APPEARS_IN"),
]

ROUTE_WORDS = re.compile(r"\b(routes?|roads?|journey|stops?)\b", re.I)
TRAVEL_WORDS = re.compile(r"\b(path|way|travel(s|led)?|get|go|goes|went|walk(s|ed)?|reach(es|ed)?|leads?)\b", re.I)
RELATION_WORDS = re.compile(r"\b(relat(ed|ion|ions|ionships?)|know each other|to each other)\b", re.I)
CONNECT_WORDS = re.compile(r"\b(connect(ed|ion|ions|s)?|link(ed|s)?|path)\b", re.I)
CLASS_WORDS = re.compile(r"\b(kinds?|types?|class(es)?|races?|species|categor(y|ies))\b", re.I)
WIKIDATA_WORDS = re.compile(r"\b(wikidata|universe|qids?|alias(es)?|also (known|called)|other names?|nicknames?|gender)\b", re.I)
PLURALS = {"elves": "Elf", "men": "Man", "dwarves": "Dwarf", "natural places": "NaturalPlace"}
# classes that are also node labels: 'which characters' needs the label, not the ontology
LABEL_CLASSES = {"Character", "Group", "Place", "Artifact", "Event", "Agent"}
# short forms that the graph does not store as aliases
EXTRA_FORMS = {"One Ring": ["the ring"], "Fangorn Forest": ["fangorn"]}
QUESTION_WORDS = set("who what which where when why how is are was were does did do can has have had tell name "
                     "list show give according the a an in on of and or if not i".split())


def normalise(text):
    """Lower case, no accents, plain apostrophes: 'Lothlórien' and 'Lothlorien' are the same."""
    text = unicodedata.normalize("NFD", text.replace("’", "'"))
    return "".join(c for c in text if not unicodedata.combining(c)).lower()

# --------------------------------------------------------------------------
# Reading the graph
# --------------------------------------------------------------------------

ORIGIN = ("CASE WHEN r.source = 'wikidata' THEN 'wikidata' WHEN r.inferred = true THEN 'inferred' "
          "ELSE 'explicit' END")

Q_ENTITIES = """
    MATCH (n) WHERE NOT n:Resource
    RETURN n.name AS name, labels(n)[0] AS label, n.alias AS alias, n.wd_aliases AS wd_aliases
    ORDER BY label, name"""
Q_CLASSES = "MATCH (c:Class) RETURN c.label AS name ORDER BY name"
Q_NODE_PROPS = """
    CALL db.schema.nodeTypeProperties() YIELD nodeLabels, propertyName
    WITH [l IN nodeLabels WHERE l <> 'Resource'] AS ls, propertyName
    WHERE size(ls) > 0 AND propertyName IS NOT NULL
    RETURN ls[0] AS label, collect(DISTINCT propertyName) AS props ORDER BY label"""
Q_REL_PROPS = """
    CALL db.schema.relTypeProperties() YIELD relType, propertyName
    WITH replace(replace(relType, ':`', ''), '`', '') AS type, propertyName
    WHERE propertyName IS NOT NULL
    RETURN type, collect(DISTINCT propertyName) AS props ORDER BY type"""
Q_PATTERNS = f"""
    MATCH (a)-[r]->(b)
    RETURN [l IN labels(a) WHERE l <> 'Resource'][0] AS src, type(r) AS type,
           [l IN labels(b) WHERE l <> 'Resource'][0] AS dst, {ORIGIN} AS origin, count(*) AS n
    ORDER BY type, src, dst, origin"""
Q_RULES = "MATCH ()-[r]->() WHERE r.inferred = true RETURN type(r) AS type, collect(DISTINCT r.rule) AS rules"
Q_TOUCHING = """
    MATCH (x)-[r]-(y) WHERE x.name IN $names AND NOT x:Resource AND NOT y:Resource
    RETURN DISTINCT type(r) AS type ORDER BY type"""
# Facts of the given types: between two of the names (both ends), or touching one of them
FACT_COLUMNS = (f"a.name AS from, type(r) AS type, b.name AS to, {ORIGIN} AS origin, "
                "coalesce(r.wikidata_confirmed, false) AS confirmed")
Q_FACTS_BETWEEN = f"""
    MATCH (a)-[r]->(b) WHERE a.name IN $names AND b.name IN $names AND type(r) IN $types
    RETURN {FACT_COLUMNS}"""
Q_FACTS_TOUCHING = f"""
    MATCH (a)-[r]->(b) WHERE (a.name IN $names OR b.name IN $names) AND type(r) IN $types
    RETURN {FACT_COLUMNS}"""


class GraphInfo:
    """Schema, entity names and origins, read once from the graph. run(cypher, **params) -> rows."""

    # wd_* and wikidata_* properties, and the bookkeeping of the Wikidata import
    WIKIDATA_PROP = re.compile(r"^(wd_|wikidata_)")
    HIDDEN_REL_PROPS = {"property", "property_label", "wikidata_property"}

    def __init__(self, run):
        self.run = run
        self.node_props = {r["label"]: sorted(r["props"]) for r in run(Q_NODE_PROPS)}
        self.rel_props = {r["type"]: sorted(r["props"]) for r in run(Q_REL_PROPS)}
        self.classes = [r["name"] for r in run(Q_CLASSES)]
        self.rules = {r["type"]: sorted(r["rules"]) for r in run(Q_RULES)}
        self.patterns, self.origins = {}, {}   # type -> {(src, dst)}, type -> {origin: count}
        for r in run(Q_PATTERNS):
            self.patterns.setdefault(r["type"], set()).add((r["src"], r["dst"]))
            counts = self.origins.setdefault(r["type"], {})
            counts[r["origin"]] = counts.get(r["origin"], 0) + r["n"]
        self.labels, self.aliases = {}, {}     # name -> label, name -> [aliases]
        for r in run(Q_ENTITIES):
            self.labels[r["name"]] = r["label"]
            extra = ([r["alias"]] if r["alias"] else []) + list(r["wd_aliases"] or [])
            self.aliases[r["name"]] = [a for a in dict.fromkeys(extra) if a != r["name"]]
        self.lexicon = self._build_lexicon()
        self._scan = re.compile(r"(?<!\w)(" + "|".join(
            re.escape(k) for k in sorted(self.lexicon, key=len, reverse=True)) + r")(?!\w)")

    def _build_lexicon(self):
        """Normalised written form -> names of the graph. A form can be ambiguous: 'Helm's Deep' is
        a Place and also the short name of a battle. All candidates are kept."""
        lexicon = {}

        def add(form, name):
            form = normalise(form).strip()
            if len(form) >= 3:
                lexicon.setdefault(form, [])
                if name not in lexicon[form]:
                    lexicon[form].append(name)

        exact = {normalise(n) for n in self.labels}
        # Wikidata gives Sauron the alias 'Lord of the Rings': it must not hide the book
        exact |= {normalise(re.sub(r"^The ", "", n)) for n, l in self.labels.items() if l == "Work"}
        for name, label in self.labels.items():
            forms = [name]
            if label != "Work":                      # 'The Hobbit' (book) is not 'Hobbit' (race)
                forms.append(re.sub(r"^The ", "", name))
                forms += self.aliases[name]
            if label == "Character":
                forms.append(name.split()[0])        # Frodo, Bilbo, ...
            elif label == "Group":
                forms.append(name.split(" of ")[0])  # the Fellowship, the Rangers
            elif label == "Event":
                forms.append(re.sub(r"^Battle of (the )?", "", name))
            for form in EXTRA_FORMS.get(name, []):
                add(form, name)
            for form in forms:
                # an alias never hides or doubles the exact name of another node,
                # except the short names of battles (see above)
                if form != name and normalise(form) in exact and label != "Event":
                    continue
                add(form, name)
        # single words that would match everyday words of a question
        class_words = {normalise(c) for c in self.classes} | QUESTION_WORDS | {"lord", "king", "lady", "gate"}
        return {k: v for k, v in lexicon.items() if k not in class_words}

    def link(self, text):
        """Names of the graph found in a text, longest form first, in order of appearance."""
        found = []
        for m in self._scan.finditer(normalise(text)):
            found += [n for n in self.lexicon[m.group(1)] if n not in found]
        return found

    def unresolved(self, question):
        """Capitalised words that are neither a known name nor a class: maybe a name we missed."""
        rest = self._scan.sub(" ", normalise(question))
        rest_words = set(re.findall(r"[\w']+", rest))
        classes = {normalise(c) for c in self.classes}
        known = classes | {c + "s" for c in classes} | set(PLURALS) | QUESTION_WORDS | {"wikidata", "tolkien", "qid", "compare"}
        words = [normalise(re.sub(r"['’]s$", "", w)) for w in re.findall(r"[^\W\d_][\w'’]*", question)
                 if w[0].isupper()]
        return [w for w in words if w in rest_words and w not in known]

    def without_names(self, question):
        """The question without the names of the graph: the word 'battle' in 'Battle of Helm's Deep'
        says nothing about the intent. A name that is also a class word ('Ents') is kept."""
        class_words = {normalise(c) + "s" for c in self.classes}
        return self._scan.sub(lambda m: m.group(1) if m.group(1) in class_words else " ", normalise(question))

    def classes_in(self, text):
        found = {c for w, c in PLURALS.items() if re.search(rf"\b{w}\b", text)}
        found |= {c for c in self.classes if re.search(rf"\b{normalise(c)}s?\b", text)}
        return found & set(self.classes)

    def is_route(self, question):
        """'Which route leads from A to B?' needs ROUTE_TO only, never a path over any type."""
        places = [n for n in self.link(question) if self.labels[n] == "Place"]
        return bool(places and ROUTE_WORDS.search(question)
                    or len(places) >= 2 and TRAVEL_WORDS.search(question))

    def is_mixed(self, rel_type):
        return len(self.origins.get(rel_type, {})) > 1

    # ---- text for the prompt ----

    def _origin_note(self, t):
        origins = self.origins.get(t, {})
        if set(origins) == {"inferred"}:
            return " [all inferred]"
        if set(origins) == {"wikidata"}:
            return " [all from Wikidata]"
        if "wikidata" in origins:
            return " [some from Wikidata]"
        return ""

    def render(self, types=None, labels=None, names=None, wikidata=True, classes=True):
        """The schema part of the prompt. None = everything."""
        types = sorted(self.patterns, key=str.lower) if types is None else sorted(types, key=str.lower)
        labels = sorted(self.node_props) if labels is None else sorted(set(labels) & set(self.node_props))
        lines = ["Node labels and their properties:"]
        for label in labels:
            props = [p for p in self.node_props[label] if wikidata or not self.WIKIDATA_PROP.match(p)]
            lines.append(f"  (:{label} {{{', '.join(props)}}})")
        if types:
            lines.append("Relationship types (direction as stored):")
        for t in types:
            pairs = {}
            for src, dst in sorted(self.patterns[t]):
                pairs.setdefault(dst, []).append(src)
            shape = ", ".join(f"(:{'|'.join(srcs)})-[:{t}]->(:{dst})" for dst, srcs in sorted(pairs.items()))
            own = [p for p in self.rel_props.get(t, [])
                   if p not in self.HIDDEN_REL_PROPS and p not in ("inferred", "source", "rule")]
            if not wikidata:
                own = [p for p in own if not self.WIKIDATA_PROP.match(p)]
            props = f" {{{', '.join(own)}}}" if own else ""
            meaning = f"  // {MEANING[t]}" if t in MEANING else ""
            lines.append(f"  {shape}{props}{meaning}{self._origin_note(t)}")
        if names is None:
            by_label = {}
            for n, label in self.labels.items():
                by_label.setdefault(label, []).append(n)
            lines.append("Entity names (property `name`, use these exact strings):")
            lines += [f"  {label}: " + ", ".join(quote(n) for n in sorted(ns)) for label, ns in sorted(by_label.items())]
        elif names:
            lines.append("Entities of the question (property `name`, use these exact strings):")
            for n in names:
                also = f"  // also called {', '.join(self.aliases[n][:4])}" if self.aliases[n] else ""
                lines.append(f"  (:{self.labels[n]} {{name: {quote(n)}}}){also}")
        if classes:
            lines.append("Classes of the ontology (property `label` of :Class): "
                         + ", ".join(quote(c) for c in self.classes))
        return "\n".join(lines)

    def full(self):
        return {"mode": "full", "reason": "full schema", "text": self.render(),
                "types": sorted(self.patterns), "names": sorted(self.labels)}

    def prune(self, question):
        """The schema elements relevant to one question (see the top of this file)."""
        names, rest = self.link(question), self.without_names(question)
        node_labels = {self.labels[n] for n in names}
        found = self.classes_in(rest)
        classes, mentioned = found - LABEL_CLASSES, found & LABEL_CLASSES
        wikidata = bool(WIKIDATA_WORDS.search(question))
        types, reason = set(), []

        if self.is_route(question):
            types |= {"ROUTE_TO", "WITHIN"}  # WITHIN: 'to Mordor' = to a stop inside Mordor
            reason.append("route")
        else:
            for pattern, wanted in INTENTS:
                if re.search(pattern, rest, re.I):
                    types |= set(wanted.split())
            if any(self.labels[n] == "Work" for n in names):
                types.add("APPEARS_IN")
            if types:
                reason.append("words of the question")
            if RELATION_WORDS.search(rest) and len(names) >= 2:
                # every type that can link these two kinds of nodes, not only those that do
                types |= {t for t, pairs in self.patterns.items() if t not in ONTOLOGY_TYPES
                          and any(s in node_labels and d in node_labels for s, d in pairs)}
                reason.append("relation between " + " and ".join(sorted(node_labels)))
            if classes or CLASS_WORDS.search(rest):
                types |= CLASS_TYPES
                reason.append("classes")
            if names and (not types - CLASS_TYPES or CONNECT_WORDS.search(rest)):
                touching = {r["type"] for r in self.run(Q_TOUCHING, names=names)}
                types |= touching if wikidata else touching - {"APPEARS_IN"}
                reason.append("types that touch the named nodes")
            if wikidata and not types:
                types |= {t for t, o in self.origins.items() if "wikidata" in o}
                reason.append("Wikidata facts")

        types &= set(self.patterns)
        if not types:
            return {**self.full(), "reason": "nothing relevant found: full schema"}
        labels = node_labels | (mentioned & set(self.node_props))
        for t in types - ONTOLOGY_TYPES:
            for pair in self.patterns[t]:
                labels |= set(pair)
        if types & CLASS_TYPES:
            labels |= {"Class"} if labels else {"Class", "Character"}
        unresolved = self.unresolved(question)
        if unresolved:
            reason.append(f"unknown name(s) {', '.join(unresolved)}: all entity names kept")
        return {"mode": "pruned", "reason": "; ".join(reason),
                "text": self.render(types, labels, None if unresolved else names, wikidata=wikidata,
                                    classes=bool(types & CLASS_TYPES)),
                "types": sorted(types), "names": names}


def quote(name):
    return "'" + name.replace("\\", "\\\\").replace("'", "\\'") + "'"
