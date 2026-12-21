"""Build chatbot/GraphRAG_chatbot.ipynb, a self-contained Google Colab notebook.

The notebook embeds graphrag.py, test_questions.py and the Cypher export with
%%writefile cells, so it runs in Colab without cloning the repository.
Run this script again after editing one of those files.

Usage: python chatbot/build_notebook.py
"""
from pathlib import Path

import nbformat as nbf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def writefile(name, path):
    return nbf.v4.new_code_cell(f"%%writefile {name}\n" + path.read_text(encoding="utf-8"))


md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
    md("""# INF 528 - Final project: GraphRAG chatbot on the Lord of the Rings Knowledge Graph

**Flow:** user question → **LLM (Text2Cypher)** → **Neo4j** → **LLM (grounded answer)**

The Knowledge Graph (LPG + ontology + inference rules R1-R3 + Wikidata facts) lives in Neo4j Aura.
The LLM gets the part of the schema that is relevant to the question (schema pruning) and writes a
Cypher query; the query is run on Neo4j; the rows go back to the LLM, which answers from them only.
Every answer ends with its provenance, computed by the code: **explicit** (our own data),
**inferred** (our rules) or **Wikidata** (external source).

**Before running** (Colab → 🔑 *Secrets* panel on the left, switch on *Notebook access*):

| Secret | Value |
|---|---|
| `NEO4J_URI` | `neo4j+s://xxxxxxxx.databases.neo4j.io` |
| `NEO4J_USERNAME` | the username of the Aura credentials file |
| `NEO4J_PASSWORD` | your Aura password |
| `NEO4J_DATABASE` | the database name of the Aura credentials file |

The default LLM is Gemini through Colab's built-in `google.colab.ai` module: no API key needed.
Other providers (`gemini`, `anthropic`, `openai`) read their key from the Secrets panel
(`GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`). No key is written in this notebook.

For a demo, run through section 4, then jump to section 8. Sections 5–7 run the full experiments and save results. Use a dedicated empty database for first setup."""),
    code('!pip -q install "neo4j==5.28.8" "tiktoken==0.14.0"'),
    md("## 1. Code\nThese cells write the chatbot module, the test questions and the Cypher export "
       "(the same files as in the GitHub repository) to the Colab disk."),
    writefile("graphrag.py", HERE / "graphrag.py"),
    writefile("pruning.py", HERE / "pruning.py"),
    writefile("compare_schema.py", HERE / "compare_schema.py"),
    writefile("test_set.json", ROOT / "evaluation" / "test_set.json"),
    writefile("test_questions.py", HERE / "test_questions.py"),
    writefile("lotr_kg_export.cypher", ROOT / "export" / "lotr_kg_export.cypher"),
    writefile("06_snapshot_update.cypher", ROOT / "cypher" / "06_snapshot_update.cypher"),
    md("## 2. Settings"),
    code('''import os

# LLM used for Text2Cypher and for the answers:
#   "colab"     Gemini through Colab's built-in google.colab.ai (no API key)  <- default
#   "gemini" / "anthropic" / "openai"   API key read from the Secrets panel
#   "manual"    prints each prompt; paste the reply of any chat interface
#   "reference" no LLM: uses the hand-written reference queries (tests the Neo4j side only)
PROVIDER = os.environ.get("LLM_PROVIDER", "colab")
MODEL = "google/gemini-3.8-flash" if PROVIDER == "colab" else None   # colab: one of the models printed below

try:
    from google.colab import userdata
    def get_secret(name, default=None):
        try:
            return userdata.get(name)
        except Exception:
            return default
except ImportError:   # outside Colab: environment variables or a .env file
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    def get_secret(name, default=None):
        return os.environ.get(name, default)

if PROVIDER == "colab":
    from google.colab import ai
    try:
        print("Models available through google.colab.ai:", ai.list_models())
    except Exception as e:  # the list is informative only
        print("Could not list the models:", e)'''),
    md("## 3. Connect to Neo4j\nIf the database is empty (a new or reset Aura instance), the graph is rebuilt "
       "from `lotr_kg_export.cypher`, the Cypher export of the whole Knowledge Graph."),
    code('''import re
from neo4j import GraphDatabase

NEO4J_DATABASE = get_secret("NEO4J_DATABASE", "neo4j") or "neo4j"
driver = GraphDatabase.driver(get_secret("NEO4J_URI"),
                              auth=(get_secret("NEO4J_USERNAME", "neo4j"), get_secret("NEO4J_PASSWORD")))
driver.verify_connectivity()

def graph_counts():
    q = """MATCH (n) WITH count(n) AS nodes
           OPTIONAL MATCH ()-[r]->() WITH nodes, count(r) AS rels
           OPTIONAL MATCH ()-[c]->() WHERE c.inferred = true WITH nodes, rels, count(c) AS inferred
           OPTIONAL MATCH ()-[w]->() WHERE w.source = 'wikidata'
           RETURN nodes, rels, inferred, count(w) AS wikidata"""
    return driver.execute_query(q, database_=NEO4J_DATABASE).records[0].data()

REBUILD_IF_EMPTY = True
UPGRADE_PREVIOUS_EXPORT = False  # Only for the original project graph, after a backup.
counts = graph_counts()
if counts["nodes"] == 0 and REBUILD_IF_EMPTY:
    text = open("lotr_kg_export.cypher", encoding="utf-8").read()
    for stmt in re.sub(r"(?m)^\\s*//.*$", "", text).split(";"):
        if stmt.strip():
            driver.execute_query(stmt, database_=NEO4J_DATABASE)
    driver.execute_query("CALL db.awaitIndexes(300)", database_=NEO4J_DATABASE)
    counts = graph_counts()
print(counts, "(expected: 145 nodes, 637 relationships, 109 inferred, 172 from Wikidata)")
assert counts == dict(nodes=145, rels=637, inferred=109, wikidata=172), "Use an empty, dedicated Neo4j database."
check = driver.execute_query("MATCH (n) WHERE n.wikidata_id IS NOT NULL AND 'Q81738' IN n.wd_universe_qids RETURN count(n) AS n", database_=NEO4J_DATABASE)
if check.records[0]["n"] == 0 and UPGRADE_PREVIOUS_EXPORT:
    upgrade = open("06_snapshot_update.cypher", encoding="utf-8").read()
    upgraded = driver.execute_query(upgrade, database_=NEO4J_DATABASE)
    assert upgraded.records and upgraded.records[0]["updated_nodes"] == 81, "Earlier export did not match."
elif check.records[0]["n"] != 81:
    raise RuntimeError("Older graph detected. Load the current export into a separate empty database, or apply the migration in the README.")'''),
    md("## 4. The chatbot\nPrompt `v4`. Below: the full schema, then the pruned schema of one question."),
    code('''from graphrag import GraphRAGBot, make_llm, show

llm = make_llm(PROVIDER, MODEL, get_secret)
bot = GraphRAGBot(driver, llm, database=NEO4J_DATABASE)
print(bot.info.full()["text"])
example = bot.info.prune("Which route leads from the Shire to Lothlórien?")
print("\\n--- Pruned schema:", example["reason"], "---\\n" + example["text"])'''),
    md("### Three representative questions\nA 5-step route (explicit), an inferred relationship, and a question that "
       "only Wikidata can answer. Each turn shows the generated Cypher, the raw result and the answer."),
    code('''for question in ["Which route leads from the Shire to Lothlórien?",
                 "Was Éowyn ever in Gondor?",
                 "Which characters of the graph also appear in The Hobbit, according to Wikidata?"]:
    show(bot.ask(question))'''),
    md("""## 5. Evaluation: 16 questions
3 questions for each of the 5 types, plus the Wikidata question (`evaluation/test_set.json`).
`auto_check` compares the rows with those of the reference query (*match / partial / miss*). It is only
a helper: the accuracy of the report comes from reading each answer against the gold answer."""),
    code('''from test_questions import run_tests, summary, save_results, make_meta
from IPython.display import Markdown, display
import time

PAUSE = 2   # seconds between questions, to stay under the rate limit of the free tier
results = globals().get("results", [])   # run the cell again to continue a run that stopped
for i in range(10):
    results = run_tests(bot, versions=("v4",), pause=PAUSE, done=results)
    if len(results) == 16:
        break
    print("The LLM does not answer: next try in a minute")
    time.sleep(60)
save_results(results, make_meta(PROVIDER, MODEL), json_path="test_results_v4.json", md_path="test_results_v4.md")
display(Markdown(open("test_results_v4.md", encoding="utf-8").read()))'''),
    md("""## 6. Schema pruning: full schema against pruned schema
Every question is asked with both schemas, `REPEATS` times. With `google.colab.ai` the token counts are
estimates, because it does not report them. `graphrag.py` records API timeout/retry wait time separately
(`lost_seconds`) and subtracts it from `total_seconds`."""),
    code('''from compare_schema import run_comparison, save_comparison

REPEATS = 3
runs = globals().get("runs", [])   # run the cell again to continue a comparison that stopped
for i in range(10):
    runs = run_comparison(bot, repeats=REPEATS, pause=PAUSE, done=runs)
    if len(runs) == 16 * 2 * REPEATS:
        break
    print("The LLM does not answer: next try in a minute")
    time.sleep(60)
save_comparison(runs, PROVIDER, MODEL)
display(Markdown(open("schema_pruning.md", encoding="utf-8").read()))'''),
    md("## 7. Download the results\nKeep fresh runs separate from the archived Colab measurements in `results/`."),
    code('''import zipfile

OUTPUTS = ["test_results_v4.json", "test_results_v4.md", "schema_pruning.json", "schema_pruning.md"]
with zipfile.ZipFile("results_v4.zip", "w") as z:
    for name in OUTPUTS:
        z.write(name)
try:
    from google.colab import files
    files.download("results_v4.zip")
except ImportError:
    print("Not in Colab: the files are in", os.getcwd())'''),
    md("## 8. Ask your own question\nEmpty input stops the loop."),
    code('''while True:
    try:
        question = input("Your question (empty to stop): ").strip()
    except Exception:
        print("No interactive input here.")
        break
    if not question:
        break
    show(bot.ask(question))'''),
    code("driver.close()"),
]

nb = nbf.v4.new_notebook(cells=cells, metadata={
    "kernelspec": {"name": "python3", "display_name": "Python 3"},
    "language_info": {"name": "python"},
    "colab": {"provenance": [], "toc_visible": True},
})
out = HERE / "GraphRAG_chatbot.ipynb"
nbf.write(nb, out)
print(f"Wrote {out}")
