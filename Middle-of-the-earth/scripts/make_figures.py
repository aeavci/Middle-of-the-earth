"""Draw the figures of the report and slides from the graph in Neo4j.

  report/figures/before_after.png   LPG (Task 1) next to the KG after rule R1
  report/figures/ontology.png       RDFS class hierarchy + domain/range
  report/figures/pipeline.png       GraphRAG flow of the chatbot

Usage: python scripts/make_figures.py   (after scripts/build_kg.py)
"""
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from neo4j import GraphDatabase  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report" / "figures"

# Reference palette (dataviz skill), light mode. Three hues only: Group and
# Artifact share the third one and are told apart by their shape and label.
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
TEXT, TEXT2, EDGE, SURFACE = "#191919", "#666666", "#9c9c9c", "#ffffff"
STYLE = {"Character": (BLUE, "o"), "Place": (ORANGE, "s"), "Group": (AQUA, "h"), "Artifact": (AQUA, "D")}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": TEXT})

# Hand-placed layout: Fellowship in the middle, its 9 members on a circle,
# the journey of the Fellowship (ROUTE_TO) around them.
import math  # noqa: E402
CIRCLE = ["Frodo Baggins", "Gimli", "Boromir", "Aragorn", "Legolas", "Gandalf", "Pippin Took",
          "Merry Brandybuck", "Samwise Gamgee"]
POS = {name: (2.3 * math.cos(math.radians(230 + 40 * i)), 2.3 * math.sin(math.radians(230 + 40 * i)))
       for i, name in enumerate(CIRCLE)}
POS.update({"Fellowship of the Ring": (0, 0), "One Ring": (0.2, -4.5), "Bilbo Baggins": (-3.9, -3.9),
            "Sauron": (2.9, -5.3), "The Shire": (-4.7, -0.9), "Rivendell": (-3.7, 3.3), "Moria": (0, 4.4),
            "Lothlórien": (3.7, 3.3), "Mordor": (4.7, -3.1)})
SHORT = {"Frodo Baggins": "Frodo", "Samwise Gamgee": "Sam", "Merry Brandybuck": "Merry",
         "Pippin Took": "Pippin", "Bilbo Baggins": "Bilbo", "Fellowship of the Ring": "Fellowship\nof the Ring"}


def read_graph():
    load_dotenv(ROOT / ".env")
    driver = GraphDatabase.driver(os.environ["NEO4J_URI"],
                                  auth=(os.environ.get("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"]))
    db = os.environ.get("NEO4J_DATABASE", "neo4j")
    nodes = [r.data() for r in driver.execute_query(
        "MATCH (n) WHERE NOT n:Resource RETURN n.name AS name, labels(n)[0] AS label", database_=db).records]
    rels = [r.data() for r in driver.execute_query(
        "MATCH (a)-[r]->(b) WHERE NOT a:Resource AND NOT b:Resource "
        "RETURN a.name AS a, b.name AS b, type(r) AS type, coalesce(r.inferred, false) AS inferred",
        database_=db).records]
    onto = [r.data() for r in driver.execute_query(
        "MATCH (a:Resource)-[r]->(b:Resource) RETURN a.label AS a, b.label AS b, type(r) AS type",
        database_=db).records]
    driver.close()
    return nodes, rels, onto


def draw_panel(ax, nodes, rels, show_inferred, title):
    ax.set_title(title, fontsize=11, loc="left", color=TEXT, pad=8)
    if show_inferred:
        for r in rels:
            if r["inferred"]:
                gimli = "Gimli" in (r["a"], r["b"])
                (x1, y1), (x2, y2) = POS[r["a"]], POS[r["b"]]
                ax.plot([x1, x2], [y1, y2], ls=(0, (3, 2)), lw=1.6 if gimli else 0.8,
                        color=VIOLET, alpha=1 if gimli else 0.45, zorder=1)
    for r in rels:
        if r["inferred"]:
            continue
        (x1, y1), (x2, y2) = POS[r["a"]], POS[r["b"]]
        rad = 0.25 if r["type"] == "LEADS" else 0.0
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=8,
                                     connectionstyle=f"arc3,rad={rad}", lw=1.0, color=EDGE,
                                     shrinkA=9, shrinkB=9, zorder=2))
        if r["type"] != "MEMBER_OF":
            t = {"BEARS": 0.35, "TRIED_TO_TAKE": 0.75}.get(r["type"], 0.5)  # keep clear of Gimli
            mx, my = x1 + t * (x2 - x1), y1 + t * (y2 - y1)
            if rad:
                mx, my = mx + 0.35, my + 0.45
            ax.text(mx, my, r["type"], fontsize=6.3, color=TEXT2, ha="center", va="center", zorder=3,
                    bbox=dict(boxstyle="round,pad=0.12", fc=SURFACE, ec="none", alpha=0.85))
    for n in nodes:
        color, marker = STYLE[n["label"]]
        x, y = POS[n["name"]]
        ax.scatter([x], [y], s=210 if n["label"] != "Group" else 420, c=color, marker=marker,
                   edgecolors=SURFACE, linewidths=2, zorder=4)
        ha = "center"
        if n["name"] in CIRCLE:            # label outside the circle, along the radius
            d = math.hypot(x, y)
            lx, ly = x + 0.62 * x / d, y + 0.62 * y / d
            if abs(x / d) > 0.75:          # left / right side: text beside the node
                lx, ly, ha = x + (0.3 if x > 0 else -0.3), y, ("left" if x > 0 else "right")
        elif n["label"] == "Group":
            lx, ly = x, y - 0.95
        else:
            lx, ly = x, y + (-0.55 if y <= 0.1 else 0.55)
        ax.text(lx, ly, SHORT.get(n["name"], n["name"]), fontsize=8.3, ha=ha, va="center",
                color=TEXT, zorder=5,
                bbox=dict(boxstyle="round,pad=0.1", fc=SURFACE, ec="none", alpha=0.85) if n["label"] == "Group" else None)
    ax.set_xlim(-6, 6)
    ax.set_ylim(-6.0, 5.2)
    ax.set_aspect("equal")
    ax.axis("off")


def before_after(nodes, rels):
    n_explicit = sum(not r["inferred"] for r in rels)
    n_inferred = sum(r["inferred"] for r in rels)
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.4), facecolor=SURFACE)
    draw_panel(axes[0], nodes, rels, False,
               f"Before: Labeled Property Graph (Task 1)\n{len(nodes)} nodes, {n_explicit} explicit relationships")
    draw_panel(axes[1], nodes, rels, True,
               f"After: + ontology + inference rule R1 (Task 2)\n+ {n_inferred} inferred COMPANION_OF "
               f"(Gimli's 8 in bold)")
    handles = [Line2D([], [], ls="", marker="o", ms=9, mfc=BLUE, mec=SURFACE, label="Character"),
               Line2D([], [], ls="", marker="s", ms=8, mfc=ORANGE, mec=SURFACE, label="Place"),
               Line2D([], [], ls="", marker="h", ms=10, mfc=AQUA, mec=SURFACE, label="Group"),
               Line2D([], [], ls="", marker="D", ms=7, mfc=AQUA, mec=SURFACE, label="Artifact"),
               Line2D([], [], color=EDGE, lw=1.2, label="explicit relationship (unlabelled = MEMBER_OF)"),
               Line2D([], [], color=VIOLET, lw=1.6, ls=(0, (3, 2)), label="inferred COMPANION_OF {inferred: true}")]
    fig.legend(handles=handles, loc="lower center", ncol=6, frameon=False, fontsize=8.5)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.88, bottom=0.07, wspace=0.04)
    fig.savefig(OUT / "before_after.png", dpi=200)
    plt.close(fig)


def box(ax, x, y, w, h, text, fc, ec, fontsize=9, bold=False, color=TEXT):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=fc, ec=ec, lw=1.2))
    ax.text(x, y, text, ha="center", va="center", fontsize=fontsize, color=color,
            fontweight="bold" if bold else "normal")


def arrow(ax, a, b, label=None, rad=0.0, color=TEXT2, style="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=11, lw=1.1, color=color,
                                 connectionstyle=f"arc3,rad={rad}", linestyle=ls))
    if label:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + (0.18 if not rad else 0.5), label, ha="center",
                fontsize=7.5, color=TEXT2, bbox=dict(boxstyle="round,pad=0.1", fc=SURFACE, ec="none"))


def ontology_figure(onto):
    fig, ax = plt.subplots(figsize=(9.5, 4.2), facecolor=SURFACE)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.4)
    ax.axis("off")
    pos = {"Character": (2.3, 2.6), "Group": (5.6, 3.8), "Place": (8.4, 2.6), "Artifact": (5.6, 1.15)}
    subs = sorted(r["a"] for r in onto if r["type"] == "subClassOf")
    for i, s in enumerate(subs):
        pos[s] = (0.55 + i * 0.95, 0.55)
    for name, (x, y) in pos.items():
        top = name in ("Character", "Group", "Place", "Artifact")
        box(ax, x, y, 1.45 if top else 0.85, 0.5, name, "#eef4fc" if top else SURFACE, BLUE if top else EDGE,
            fontsize=9 if top else 8, bold=top)
    for s in subs:
        arrow(ax, (pos[s][0], 0.8), (pos["Character"][0] + (pos[s][0] - 2.3) * 0.25, 2.35), color=EDGE)
    ax.text(0.15, 1.45, "rdfs:subClassOf", fontsize=7.5, color=TEXT2, rotation=0)
    props = {r["a"]: {} for r in onto if r["type"] in ("domain", "range")}
    for r in onto:
        if r["type"] in ("domain", "range"):
            props[r["a"]][r["type"]] = r["b"]
    arrow(ax, (3.0, 2.8), (4.88, 3.7), "MEMBER_OF")
    arrow(ax, (3.03, 2.55), (7.68, 2.55), "LIVES_IN")
    arrow(ax, (3.0, 2.35), (4.88, 1.25), "BEARS")
    arrow(ax, (8.0, 2.86), (8.8, 2.86), rad=-1.1)
    ax.text(8.4, 3.55, "ROUTE_TO", ha="center", fontsize=7.5, color=TEXT2)
    arrow(ax, (1.9, 2.86), (2.7, 2.86), rad=-1.1, color=VIOLET, ls="--")
    ax.text(2.3, 3.55, "COMPANION_OF (inferred by R1)", ha="center", fontsize=7.5, color=VIOLET)
    ax.text(10, 0.05, "Each arrow: rdfs:domain -> rdfs:range of a property (" + ", ".join(sorted(props)) + ")",
            ha="right", fontsize=7.5, color=TEXT2)
    fig.tight_layout()
    fig.savefig(OUT / "ontology.png", dpi=200)
    plt.close(fig)


def pipeline_figure():
    fig, ax = plt.subplots(figsize=(11, 2.3), facecolor=SURFACE)
    ax.set_xlim(0, 11)
    ax.set_ylim(-0.35, 2.1)
    ax.axis("off")
    steps = [("User question", "#f5f5f5", EDGE),
             ("LLM\nText2Cypher\n(schema + names + rules)", "#eef4fc", BLUE),
             ("Safety check\n+ COMPANION_OF\nundirected", "#f5f5f5", EDGE),
             ("Neo4j\n(READ transaction)", "#e8f8f4", AQUA),
             ("LLM\ngrounded answer\n(rows only)", "#eef4fc", BLUE),
             ("Answer +\nprovenance\n(explicit / inferred)", "#f5f5f5", EDGE)]
    xs = [0.85 + i * 1.86 for i in range(len(steps))]
    for x, (text, fc, ec) in zip(xs, steps):
        box(ax, x, 1.3, 1.55, 1.0, text, fc, ec, fontsize=8.2)
    for a, b in zip(xs, xs[1:]):
        arrow(ax, (a + 0.8, 1.3), (b - 0.8, 1.3))
    arrow(ax, (xs[3], 0.78), (xs[1], 0.78), rad=-0.25, color=ORANGE)
    ax.text((xs[1] + xs[3]) / 2, -0.12, "error or 0 rows: problem sent back to the LLM (1 retry)",
            ha="center", fontsize=7.8, color=TEXT2)
    fig.tight_layout()
    fig.savefig(OUT / "pipeline.png", dpi=200)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    nodes, rels, onto = read_graph()
    before_after(nodes, rels)
    ontology_figure(onto)
    pipeline_figure()
    print("Wrote", ", ".join(p.name for p in sorted(OUT.glob("*.png"))))


if __name__ == "__main__":
    main()
