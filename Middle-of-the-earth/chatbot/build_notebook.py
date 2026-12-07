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
    md("""# INF 528 - Assignment 4, Task 3: GraphRAG chatbot on the Lord of the Rings Knowledge Graph

**Flow:** user question → **LLM (Text2Cypher)** → **Neo4j** → **LLM (grounded answer)**

The Knowledge Graph of Tasks 1-2 (LPG + RDFS ontology + inference rule R1) lives in Neo4j Aura.
The LLM gets the graph schema (read from the database) and writes a Cypher query; the query is run
on Neo4j; the rows go back to the LLM, which answers from them only. Every answer ends with its
provenance (explicit or inferred relationship), computed by the code.

**Before running** (Colab → 🔑 *Secrets* panel on the left, switch on *Notebook access*):

| Secret | Value |
|---|---|
| `NEO4J_URI` | `neo4j+s://xxxxxxxx.databases.neo4j.io` |
| `NEO4J_USERNAME` | `neo4j` |
| `NEO4J_PASSWORD` | your Aura password |

The default LLM is Gemini through Colab's built-in `google.colab.ai` module: no API key needed.
Other providers (`gemini`, `anthropic`, `openai`) read their key from the Secrets panel
(`GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`). No key is written in this notebook.

Run the cells in order (*Runtime → Run all*)."""),
    code('!pip -q install "neo4j>=5.28,<6"'),
    md("## 1. Code\nThese cells write the chatbot module, the test questions and the Cypher export "
       "(the same files as in the GitHub repository) to the Colab disk."),
    writefile("graphrag.py", HERE / "graphrag.py"),
    writefile("test_questions.py", HERE / "test_questions.py"),
    writefile("lotr_kg_export.cypher", ROOT / "export" / "lotr_kg_export.cypher"),
    md("## 2. Settings"),
    code('''import os

# LLM used for Text2Cypher and for the answers:
#   "colab"     Gemini through Colab's built-in google.colab.ai (no API key)  <- default
#   "gemini" / "anthropic" / "openai"   API key read from the Secrets panel
#   "manual"    prints each prompt; paste the reply of any chat interface (ChatGPT, Claude, ...)
#   "reference" no LLM: uses the hand-written reference queries (tests the Neo4j side only)
PROVIDER = os.environ.get("LLM_PROVIDER", "colab")
MODEL = None          # None = default model of the provider. With "colab", see the list printed below.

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
           OPTIONAL MATCH ()-[c:COMPANION_OF {inferred: true}]->() RETURN nodes, rels, count(c) AS inferred"""
    return driver.execute_query(q, database_=NEO4J_DATABASE).records[0].data()

REBUILD_IF_EMPTY = True
counts = graph_counts()
if counts["nodes"] == 0 and REBUILD_IF_EMPTY:
    text = open("lotr_kg_export.cypher", encoding="utf-8").read()
    for stmt in re.sub(r"(?m)^\\s*//.*$", "", text).split(";"):
        if stmt.strip():
            driver.execute_query(stmt, database_=NEO4J_DATABASE)
    counts = graph_counts()
print(counts, "(expected: 32 nodes, 92 relationships, 36 inferred)")'''),
    md("## 4. The chatbot\nThe schema below is read from the database and given to the LLM in the "
       "Text2Cypher prompt (prompts `v2` and `v3` also get the exact entity names, the meaning of each "
       "relationship, rules and examples). The chatbot uses the latest prompt, `v3`."),
    code('''from graphrag import GraphRAGBot, make_llm, show

llm = make_llm(PROVIDER, MODEL, get_secret)
bot = GraphRAGBot(driver, llm, database=NEO4J_DATABASE)
print(bot.schema)
print("\\nEntity names:\\n" + bot.entities)'''),
    md("### Three representative questions\nOne explicit, one inferred, one mixed. Each turn shows the "
       "generated Cypher, the raw Neo4j result and the grounded answer with its provenance."),
    code('''for question in ["How can one get from the Shire to Mordor?",     # explicit (ROUTE_TO)
                 "Who are Gimli's companions?",                   # inferred (COMPANION_OF, rule R1)
                 "What is the relationship between Sam and Frodo?"]:  # explicit + inferred
    show(bot.ask(question))'''),
    md("### Ask your own question\nEmpty input stops the loop."),
    code('''while True:
    try:
        question = input("Your question (empty to stop): ").strip()
    except Exception:
        print("No interactive input here.")
        break
    if not question:
        break
    show(bot.ask(question))'''),
    md("""## 5. Test suite
12 questions of 7 types (entity information, relationship, path-finding, listing, comparison,
aggregation over the ontology, out-of-graph). Three prompt versions:

* **v1** - baseline prompt: schema only, one attempt;
* **v2** - improved prompt: schema + exact entity names + meaning of the relationships + rules + 2 examples,
  `COMPANION_OF` made undirected by the code, and one retry with the error message;
* **v3** - v2 + the fixes for the errors of the v1/v2 run: entity questions return properties *and*
  relationships, comparisons return every compared value (no `LIMIT` hiding a tie), kinds of entities come
  from the ontology, the LLM may answer `NONE`, and the code refuses relationship types that are not in the graph.

v1 and v2 were run on 6 December 2026 (`results/test_results.json` in the repository), so this cell runs
**v3 only** and writes `test_results_v3.json`. Set `TEST_VERSIONS = ("v1", "v2", "v3")` to run all three again.

`auto_check` compares each result with a hand-written reference query (*match / partial / miss*).
It is only a helper: check the answers yourself before reporting them."""),
    code('''from test_questions import run_tests, summary, save_results, make_meta
from IPython.display import Markdown, display

TEST_VERSIONS = ("v3",)
PAUSE = 2   # seconds between questions, to stay under the rate limit of the free tier
suffix = "" if len(TEST_VERSIONS) == 3 else "_" + "_".join(TEST_VERSIONS)
JSON_FILE, MD_FILE = f"test_results{suffix}.json", f"test_results{suffix}.md"
results = run_tests(bot, versions=TEST_VERSIONS, pause=PAUSE)
save_results(results, make_meta(PROVIDER, MODEL), json_path=JSON_FILE, md_path=MD_FILE)
display(Markdown(summary(results)))'''),
    code('''display(Markdown(open(MD_FILE, encoding="utf-8").read()))'''),
    md("Download the two result files and add them to the repository (`results/`): "
       "the `.json` file feeds the report and the slides, the `.md` file is a readable table."),
    code('''try:
    from google.colab import files
    files.download(JSON_FILE)
    files.download(MD_FILE)
except ImportError:
    print("Not in Colab: the files are in", os.getcwd())'''),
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
