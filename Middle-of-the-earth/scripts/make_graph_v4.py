"""Draw the story graph of the final project: report/figures/graph_v4.png

The nodes and relationships are read from export/lotr_kg_export.cypher, so no database is needed.
Only the hand-written (explicit) part is drawn: no ontology, inferred or Wikidata relationships.

Usage: python scripts/make_graph_v4.py   (needs matplotlib, networkx, scipy)
"""
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patheffects import withStroke  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STYLE = {"Character": ("#257de0", "o"), "Place": ("#f47230", "s"), "Group": ("#00b894", "h"),
         "Artifact": ("#00b894", "D"), "Event": ("#6a4ce2", "^")}
SHORT = {"Frodo Baggins": "Frodo", "Samwise Gamgee": "Sam", "Merry Brandybuck": "Merry", "Pippin Took": "Pippin",
         "Bilbo Baggins": "Bilbo", "Fellowship of the Ring": "Fellowship", "Lord of the Nazgûl": "Witch-king",
         "Battle of the Pelennor Fields": "Pelennor Fields", "Battle of Helm's Deep": "Battle of Helm's Deep"}


def read_graph():
    src = (ROOT / "export" / "lotr_kg_export.cypher").read_text(encoding="utf-8")
    nodes, g = {}, nx.MultiDiGraph()
    for var, label, props in re.findall(r"^\s*\((\w+):(\w+) \{(.*)\}\)", src, re.M):
        name = re.search(r"\bname: '((?:\\.|[^'\\])*)'", props)
        if label in STYLE and name:
            nodes[var] = name.group(1).replace("\\'", "'")
            g.add_node(nodes[var], label=label)
    for a, rel, props, b in re.findall(r"^\s*\((\w+)\)-\[:(\w+)(?: \{(.*)\})?\]->\((\w+)\)", src, re.M):
        if a in nodes and b in nodes and "inferred: true" not in props and "source: 'wikidata'" not in props:
            g.add_edge(nodes[a], nodes[b], type=rel)
    return g


def main():
    g = read_graph()
    print(g.number_of_nodes(), "nodes,", g.number_of_edges(), "explicit relationships")
    simple = nx.Graph(g)
    pos = nx.kamada_kawai_layout(simple)
    fig, ax = plt.subplots(figsize=(8, 7.2), dpi=220)
    ax.axis("off")
    for a, b in simple.edges():
        ax.plot(*zip(pos[a], pos[b]), color="#b9c2bd", lw=0.8, zorder=1)
    for label, (color, marker) in STYLE.items():
        ns = [n for n, d in g.nodes(data=True) if d["label"] == label]
        ax.scatter([pos[n][0] for n in ns], [pos[n][1] for n in ns], c=color, marker=marker, zorder=2,
                   s=[45 + 16 * simple.degree(n) for n in ns], edgecolors="white", linewidths=0.8)
    placed = []
    halo = [withStroke(linewidth=2.5, foreground="white")]
    for n in sorted(simple, key=simple.degree, reverse=True)[:45]:   # best connected first, only where there is room
        x, y = pos[n]
        text = SHORT.get(n, n)
        half, dy = 0.013 * len(text) + 0.01, 0.045 + 0.0012 * simple.degree(n)
        for ly in (y - dy, y + dy):
            if (all(abs(x - u) > half + h or abs(ly - v) > 0.045 for u, v, h in placed)
                    and all(m == n or abs(pos[m][0] - x) > half + 0.015 or abs(pos[m][1] - ly) > 0.04 for m in simple)):
                placed.append((x, ly, half))
                ax.text(x, ly, text, ha="center", va="center", fontsize=10, color="#191919", zorder=3,
                        path_effects=halo)
                break
    ax.legend(handles=[Line2D([], [], color=c, marker=m, ls="", ms=9, label=k) for k, (c, m) in STYLE.items()],
              loc="lower center", ncol=5, frameon=False, fontsize=10.5, bbox_to_anchor=(0.5, -0.05),
              handletextpad=0.2, columnspacing=1.2)
    out = ROOT / "report" / "figures" / "graph_v4.png"
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    print("Wrote", out)


if __name__ == "__main__":
    main()
