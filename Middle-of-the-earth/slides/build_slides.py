"""Build the 10-minute presentation: slides/LOTR_KG_presentation.pptx

Uses the figures of report/figures and, for the demo and test slides, the
chatbot results in results/test_results.json (written by the Colab notebook).
Without real results those slides show a yellow placeholder.

Usage: python slides/build_slides.py [--results path] [--draft-with-reference]
"""
import argparse
import json
import re
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG = ROOT / "report" / "figures"
sys.path.insert(0, str(ROOT / "chatbot"))
from test_questions import load_results  # noqa: E402

FOREST, MOSS, GOLD = "1F3A2E", "4E7D5B", "B8901C"
INK, MUTED, CARD, CODE, WHITE = "1E1E1E", "56636B", "EEF3EF", "F2F4F3", "FFFFFF"
TODO = "FFF3BF"
HEAD, BODY, MONO = "Cambria", "Calibri", "Courier New"


def rgb(h):
    return RGBColor.from_string(h)


def text(slide, x, y, w, h, content, size=16, color=INK, bold=False, font=BODY, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, italic=False, name=None, margin=0.05):
    """content: str, or list of paragraphs; a paragraph is str or list of (text, {opts}) runs."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, f"margin_{side}", Inches(margin))
    paras = content if isinstance(content, list) else [content]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        runs = para if isinstance(para, list) else [(para, {})]
        for t, opts in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = opts.get("font", font)
            f.size = Pt(opts.get("size", size))
            f.bold = opts.get("bold", bold)
            f.italic = opts.get("italic", italic)
            f.color.rgb = rgb(opts.get("color", color))
        if isinstance(para, list) and para and para[0][1].get("space_after") is not None:
            p.space_after = Pt(para[0][1]["space_after"])
        else:
            p.space_after = Pt(6)
    return box


def bullets(slide, x, y, w, h, items, size=16, color=INK, name=None):
    box = text(slide, x, y, w, h, "", size=size, color=color, name=name)
    tf = box.text_frame
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        runs = item if isinstance(item, list) else [(item, {})]
        for t, opts in runs:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(opts.get("size", size))
            r.font.bold = opts.get("bold", False)
            r.font.italic = opts.get("italic", False)
            r.font.name = opts.get("font", BODY)
            r.font.color.rgb = rgb(opts.get("color", color))
        p.space_after = Pt(8)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.25)))
        pPr.set("indent", str(-Inches(0.25)))
        from pptx.oxml.ns import qn
        for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
            for el in pPr.findall(qn(tag)):
                pPr.remove(el)
        bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
        pPr.append(bu)
    return box


def card(slide, x, y, w, h, fill=CARD, name=None, line=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.adjustments[0] = 0.06
    shp.fill.solid()
    shp.fill.fore_color.rgb = rgb(fill)
    if line:
        shp.line.color.rgb = rgb(line)
        shp.line.width = Pt(1)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    if name:
        shp.name = name
    return shp


def circle(slide, x, y, d, label, fill=GOLD, size=16):
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    shp.fill.solid()
    shp.fill.fore_color.rgb = rgb(fill)
    shp.line.fill.background()
    shp.shadow.inherit = False
    tf = shp.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.size, r.font.bold, r.font.name = Pt(size), True, BODY
    r.font.color.rgb = rgb(WHITE)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    return shp


def code(slide, x, y, w, h, src, size=12, name=None):
    card(slide, x, y, w, h, fill=CODE)
    lines = [[(line, {"space_after": 2})] for line in src.split("\n")]
    return text(slide, x + 0.12, y + 0.08, w - 0.24, h - 0.16, lines, size=size, font=MONO,
                color=INK, name=name)


def ring(slide, cx, cy, d, width=8, alpha=70):
    """A gold ring (an oval outline with a metallic gradient), drawn behind what comes after it."""
    from pptx.oxml import parse_xml
    from pptx.oxml.ns import nsdecls, qn
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - d / 2), Inches(cy - d / 2), Inches(d), Inches(d))
    shp.name = "Ring"
    shp.fill.background()
    shp.shadow.inherit = False
    shp.line.width = Pt(width)
    ln = shp.line._get_or_add_ln()
    for tag in ("a:noFill", "a:solidFill", "a:gradFill"):
        for el in ln.findall(qn(tag)):
            ln.remove(el)
    a = alpha * 1000
    stops = "".join(f'<a:gs pos="{pos}"><a:srgbClr val="{col}"><a:alpha val="{a}"/></a:srgbClr></a:gs>'
                    for pos, col in [(0, "F6E08F"), (35000, "D4A82A"), (65000, "B8901C"), (100000, "7C5A0E")])
    ln.insert(0, parse_xml(f'<a:gradFill {nsdecls("a")} rotWithShape="1"><a:gsLst>{stops}</a:gsLst>'
                           '<a:lin ang="2700000" scaled="0"/></a:gradFill>'))
    return shp


def tag(slide, x, y, w, label):
    """A small gold label, e.g. on the demo slides."""
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.42))
    shp.adjustments[0] = 0.5
    shp.fill.solid()
    shp.fill.fore_color.rgb = rgb(GOLD)
    shp.line.fill.background()
    shp.shadow.inherit = False
    tf = shp.text_frame
    tf.margin_left = tf.margin_right = Inches(0.1)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.size, r.font.bold, r.font.name = Pt(13), True, BODY
    r.font.color.rgb = rgb(WHITE)
    return shp


def title(slide, t, dark=False):
    text(slide, 0.6, 0.35, 12.1, 0.9, t, size=34, bold=True, font=HEAD, color=WHITE if dark else FOREST,
         anchor=MSO_ANCHOR.MIDDLE, name="Title")


def footer(slide, n, dark=False):
    text(slide, 0.6, 7.0, 9, 0.35, "INF 528 · Assignment 4 · The Lord of the Rings Knowledge Graph", size=10,
         color="A9B8AE" if dark else MUTED, name="Footer")
    text(slide, 11.9, 7.0, 0.8, 0.35, str(n), size=10, color="A9B8AE" if dark else MUTED, align=PP_ALIGN.RIGHT,
         name="Slide number")


def background(slide, color):
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = rgb(color)


def placeholder(slide, x, y, w, h, msg="Result of the Colab run goes here: run chatbot/GraphRAG_chatbot.ipynb, "
                                        "put test_results.json in results/ and rebuild the slides."):
    card(slide, x, y, w, h, fill=TODO, line="E0B000")
    text(slide, x + 0.2, y + 0.15, w - 0.4, h - 0.3, msg, size=14, color=INK, anchor=MSO_ANCHOR.MIDDLE)


def crops():
    im = Image.open(FIG / "before_after.png")
    w, h = im.size
    out = {}
    for key, box in {"before": (0, int(h * 0.115), w // 2, int(h * 0.93)),
                     "after": (w // 2, int(h * 0.115), w, int(h * 0.93)),
                     "legend": (int(w * 0.1), int(h * 0.94), int(w * 0.9), h)}.items():
        path = HERE / f"_{key}.png"
        im.crop(box).save(path)
        out[key] = path
    return out


def shorten(s, n):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def demo_column(slide, x, w, r, label):
    card(slide, x, 1.45, w, 5.35, fill="F7F9F8", line="D5DED8")
    text(slide, x + 0.25, 1.55, w - 0.5, 0.4, f"{label} · test run {r['version']}".upper(), size=12, bold=True,
         color=MOSS)
    text(slide, x + 0.25, 1.9, w - 0.5, 0.8, "“" + r["question"] + "”", size=18, bold=True, font=HEAD, color=INK)
    last = r["attempts"][-1] if r["attempts"] else {}
    note = last.get("note", "")
    code(slide, x + 0.25, 2.75, w - 0.5, 1.1, shorten(r["cypher"] or last.get("llm_cypher", ""), 230), size=11)
    rows = json.dumps(r["rows"], ensure_ascii=False)
    n_rows = len(r["rows"])
    if note.startswith("not run"):  # v3: the code refused a query with an unknown relationship type
        result = "not run: " + note.split(": ", 1)[1]
    elif note.startswith("the LLM answered NONE"):  # v3: no part of the schema is about the question
        result = "no query: the LLM answered NONE"
    else:
        result = f"{n_rows} row{'' if n_rows == 1 else 's'}  " + shorten(rows, 100)
    text(slide, x + 0.25, 3.95, w - 0.5, 0.8, [[("Neo4j: ", {"bold": True, "size": 12, "color": MUTED}),
                                               (result, {"size": 12, "color": MUTED, "font": MONO})]], size=12)
    text(slide, x + 0.25, 4.85, w - 0.5, 1.3, shorten(r["answer"], 260), size=14, color=INK)
    kind = r["provenance"]["kind"].upper()
    text(slide, x + 0.25, 6.2, w - 0.5, 0.5, [[("Provenance: ", {"bold": True, "size": 13, "color": FOREST}),
                                              (kind, {"bold": True, "size": 13, "color": GOLD})]], size=13)


def build(results, draft, review=None, repeat=None):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    img = crops()
    by = {(r["version"], r["id"]): r for r in results["results"]} if results else {}
    versions = sorted({r["version"] for r in results["results"]}) if results else []
    latest = versions[-1] if versions else "v3"  # the final chatbot: its runs are shown in the demo slides
    n = 0

    def new(dark=False):
        nonlocal n
        n += 1
        s = prs.slides.add_slide(blank)
        background(s, FOREST if dark else WHITE)
        footer(s, n, dark)
        if draft:
            text(s, 8.8, 0.05, 4.4, 0.35, "DRAFT - reference mode, not LLM output", size=12, color="C00000",
                 align=PP_ALIGN.RIGHT)
        return s

    # 1. Title -------------------------------------------------------------
    s = new(dark=True)
    ring(s, 10.5, 3.675, 5.9, width=9, alpha=75)
    text(s, 0.8, 1.2, 6.9, 1.8, [[("One Rule", {"space_after": 0})], [("to Link Them All", {"space_after": 0})]],
         size=46, bold=True, font=HEAD, color=WHITE, name="Deck title")
    text(s, 0.8, 3.0, 6.7, 1.0, [[("From a Labeled Property Graph to a GraphRAG Chatbot", {"size": 20})],
                                 [("The Lord of the Rings: The Fellowship and Middle-earth", {"size": 16})]],
         italic=True, color="DCE6DF")
    text(s, 0.8, 4.4, 7.2, 1.2, ["INF 528 · Assignment 4 · Topic 8", "Tuesday, 8 December 2026"], size=16,
         color="DCE6DF")
    text(s, 0.8, 5.5, 7.0, 0.5, "Mirza Muhammed Kalidağ · Adam NAJI · Arif Erdem Avcı", size=17, bold=True,
         color=WHITE)
    text(s, 0.8, 6.0, 7.0, 0.4, "github.com/aeavci/Middle-of-the-earth", size=13, color="A9B8AE", font=MONO)
    card(s, 8.2, 1.75, 4.6, 3.85, fill=WHITE)
    s.shapes.add_picture(str(img["after"]), Inches(8.4), Inches(1.98), width=Inches(4.2))
    s.notes_slide.notes_text_frame.text = (
        "[Speaker 1 · about 25 s] Hi everyone, our topic is number 8, The "
        "Lord of the Rings. One question drove the whole project: our graph had all nine members of the Fellowship, "
        "so why couldn't it tell us who Gimli's companions are? We'll show how one rule linked them all, and a "
        "chatbot that answers from the graph and says whether each answer was stored or inferred.")

    # 2. Formula -----------------------------------------------------------
    s = new()
    title(s, "LPG + Ontology + Inference = Knowledge Graph")
    steps = [("18 / 23", "nodes / relationships", "Task 1 · LPG", "Hand-written CREATE from two Wikipedia articles"),
             ("47", "RDFS triples", "Task 2 · Ontology", "9 classes, domain/range for 5 properties, rdflib-neo4j"),
             ("36", "inferred relationships", "Task 2 · Rule R1", "Same group ⇒ COMPANION_OF {inferred: true}"),
             (f"12 × {len(versions) or 3}", "questions × prompts", "Task 3 · GraphRAG", "Text2Cypher on Neo4j, grounded answers")]
    for i, (big, unit, head, desc) in enumerate(steps):
        x = 0.6 + i * 3.1
        card(s, x, 1.7, 2.8, 4.4)
        circle(s, x + 0.25, 1.95, 0.55, str(i + 1))
        text(s, x + 0.95, 1.98, 1.8, 0.5, head, size=14, bold=True, color=MOSS, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.25, 2.8, 2.4, 1.0, big, size=48, bold=True, font=HEAD, color=FOREST)
        text(s, x + 0.25, 3.85, 2.4, 0.5, unit, size=14, color=MUTED)
        text(s, x + 0.25, 4.55, 2.4, 1.4, desc, size=15, color=INK)
        if i < 3:
            text(s, x + 2.78, 3.4, 0.35, 0.6, "›", size=32, bold=True, color=GOLD, align=PP_ALIGN.CENTER)
    text(s, 0.6, 6.3, 12, 0.5, "Whole KG: 32 nodes, 92 relationships (23 LPG + 15 ontology + 18 INSTANCE_OF + 36 "
         "inferred), exported to export/lotr_kg_export.cypher", size=14, color=MUTED)
    n_words = {1: "one", 2: "two", 3: "three"}.get(len(versions), "three")
    s.notes_slide.notes_text_frame.text = (
        "[Speaker 1 · about 35 s] Here's the formula from the assignment, with our numbers. We wrote the LPG by hand: "
        "18 nodes and 23 relationships from two Wikipedia articles. Then a small RDFS ontology of 47 triples, and "
        "one inference rule that added 36 relationships. On top, a GraphRAG chatbot, tested on 12 questions with "
        f"{n_words} prompt versions. Now, the graph itself.")

    # 3. LPG ---------------------------------------------------------------
    s = new()
    title(s, "Task 1 · The LPG stores facts, not their meaning")
    s.shapes.add_picture(str(img["before"]), Inches(0.5), Inches(1.3), height=Inches(5.6))
    bullets(s, 6.6, 1.5, 6.2, 3.2, [
        [("Built by hand: ", {"bold": True}), ("one CREATE statement, 18 nodes, 23 relationships of 11 types", {})],
        [("Labels: ", {"bold": True}), ("Character, Group, Place, Artifact; race is only a string", {})],
        [("Answers directly: ", {"bold": True}), ("members of the Fellowship, who bears the Ring, the route "
                                                  "from the Shire to Mordor", {})]], size=17)
    card(s, 6.6, 4.55, 6.1, 1.95, fill="FBEFE9")
    text(s, 6.85, 4.65, 5.7, 0.45, "Cannot answer yet", size=14, bold=True, color="A4471C")
    text(s, 6.85, 5.05, 5.7, 1.4, [[("“Who are Gimli's companions?” → 0 rows. ", {"bold": True}),
                                    ("Gimli and Legolas are both MEMBER_OF the Fellowship, but the rule "
                                     "“same group ⇒ companions” lives only in our heads.", {})]], size=15)
    s.notes_slide.notes_text_frame.text = (
        "[Speaker 2 · about 50 s] Task 1. Everything here comes from the text: the characters, the Fellowship, five "
        "places and the One Ring. Race is just a string property, like 'Hobbit'. This graph already answers a lot: "
        "who's in the Fellowship, who carries the Ring, the route from the Shire to Mordor. But ask 'Who are "
        "Gimli's companions?' and you get zero rows. Gimli and Legolas are both in the Fellowship, so of course "
        "they're companions, but no edge says so. That rule lives only in our heads, so neither the database nor "
        "an LLM reading the schema knows it.")

    # 4. Ontology ----------------------------------------------------------
    s = new()
    title(s, "Task 2 · An RDFS ontology gives the graph a vocabulary")
    s.shapes.add_picture(str(FIG / "ontology.png"), Inches(0.5), Inches(1.35), width=Inches(7.2))
    code(s, 0.6, 4.75, 7.0, 1.75, "lotr:Hobbit rdfs:subClassOf lotr:Character .\n"
                                  "lotr:MEMBER_OF a rdf:Property ;\n"
                                  "    rdfs:domain lotr:Character ;\n    rdfs:range  lotr:Group .", size=12)
    bullets(s, 8.0, 1.5, 4.8, 5.0, [
        [("rdflib → Turtle: ", {"bold": True}), ("47 triples, names = Neo4j labels and types", {})],
        [("Loaded with rdflib-neo4j ", {"bold": True}), ("as :Resource:Class and :Resource:Property nodes", {})],
        [("18 INSTANCE_OF links ", {"bold": True}), ("to the most specific class (Frodo → Hobbit)", {})],
        [("Domain/range check: 0 violations. ", {"bold": True}),
         ("A test edge One Ring -LIVES_IN → The Shire was caught.", {})]], size=17)
    s.notes_slide.notes_text_frame.text = (
        "[Speaker 2 · about 45 s] Task 2 starts with the ontology: 47 triples written with rdflib, with Hobbit, Man, "
        "Elf, Dwarf and Wizard as subclasses of Character, and a domain and range for five properties. We loaded it "
        "into Neo4j with rdflib-neo4j and linked each of the 18 nodes to its class with INSTANCE_OF. The "
        "domain/range check found zero violations. Zero could also mean a check that never fails, so we tested it: "
        "we moved the One Ring into the Shire with a LIVES_IN edge, and the check caught it.")

    # 5. Before / after ----------------------------------------------------
    s = new()
    title(s, "Before / after · Gimli's companions: 0 → 8")
    s.shapes.add_picture(str(img["after"]), Inches(0.5), Inches(1.3), height=Inches(5.25))
    for i, (big, lab, col) in enumerate([("0", "rows in the LPG", "A4471C"), ("8", "companions in the KG", FOREST)]):
        x = 6.9 + i * 3.0
        card(s, x, 1.45, 2.7, 1.9)
        text(s, x, 1.45, 2.7, 1.25, big, size=60, bold=True, font=HEAD, color=col, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)
        text(s, x, 2.7, 2.7, 0.5, lab, size=14, color=MUTED, align=PP_ALIGN.CENTER)
    code(s, 6.9, 3.6, 5.7, 1.45, "MATCH (a:Character)-[:MEMBER_OF]->(g:Group)\n      <-[:MEMBER_OF]-(b:Character)\n"
                                 "WHERE a.name < b.name\nMERGE (a)-[r:COMPANION_OF]->(b)\n"
                                 "SET r.inferred = true", size=11)
    text(s, 6.9, 5.2, 5.8, 1.7, "“In the LPG stage I could not answer who Gimli's companions are, because the "
         "graph had no COMPANION_OF relationship. After the ontology and rule R1, COMPANION_OF became part of the "
         "graph and I can now answer.”", size=15, italic=True, color=INK)
    s.notes_slide.notes_text_frame.text = (
        "[Speaker 2 · about 50 s] Now the rule: if two characters are members of the same group, they're companions. "
        "It created 36 COMPANION_OF relationships, one per pair of the nine members, each marked inferred: true, "
        "so they never get mixed up with facts from the text. Companionship goes both ways, so we store each pair "
        "once and query it without direction. The result: 'Who are Gimli's companions?' went from zero rows to "
        "eight. Next, the chatbot that asks this graph questions.")

    # 6. Pipeline ----------------------------------------------------------
    s = new()
    title(s, "Task 3 · The GraphRAG chatbot")
    s.shapes.add_picture(str(FIG / "pipeline.png"), Inches(0.6), Inches(1.35), width=Inches(12.1))
    cards = [("Text2Cypher", "Schema read from Neo4j. Prompts v2 and v3 add exact names, the meaning of "
                             "each relationship, rules and examples."),
             ("Safe execution", "Read-only check, READ transaction, unknown relationship types refused (v3), "
                                "one retry with the error message."),
             ("Grounded answer", "The LLM sees only the rows. The code adds the provenance: explicit or "
                                 "inferred.")]
    for i, (h, d) in enumerate(cards):
        x = 0.6 + i * 4.1
        card(s, x, 4.15, 3.8, 2.35)
        text(s, x + 0.25, 4.3, 3.3, 0.5, h, size=18, bold=True, font=HEAD, color=FOREST)
        text(s, x + 0.25, 4.85, 3.3, 1.6, d, size=15, color=INK)
    model = (results["meta"].get("model") or "Colab default model") if results else "Colab default model"
    text(s, 0.6, 6.55, 12, 0.4, f"Google Colab · Gemini through google.colab.ai ({model}), no API key · Neo4j "
         "password in Colab Secrets", size=12, color=MUTED)
    s.notes_slide.notes_text_frame.text = (
        "[Speaker 3 · about 1 min] Task 3, the chatbot. Gemini runs inside Colab, so we need no API key. It reads the "
        "graph schema and writes a Cypher query; we run it on Neo4j and send the rows back, and Gemini must answer "
        "from those rows only. Two parts we're proud of. Safety: anything that writes is rejected, every query runs "
        "read-only, and v3 refuses a relationship type the graph doesn't have. And provenance: our code, not the "
        "LLM, says whether an answer comes from explicit or inferred relationships, so it can't be made up. Prompt "
        "v1 is just the schema; v2 adds names, meanings, rules and examples; v3 fixes the errors we saw in v1 and "
        "v2.")

    # 7-8. Demo ------------------------------------------------------------
    q12 = by.get((latest, 12))
    q12_notes = [a.get("note", "") for a in q12["attempts"]] if q12 else []
    refused = any(n.startswith("not run") for n in q12_notes)
    declined = any(n.startswith("the LLM answered NONE") for n in q12_notes)
    if refused and declined:
        q12_story = ("Gemini first invented a KILLED relationship. Our code saw that the graph has no such type and "
                     "refused to run it, and on the retry Gemini answered NONE: nothing in the schema is about deaths.")
    elif refused:
        q12_story = ("Gemini still invented a KILLED relationship, but this time our code saw that the graph has "
                     "no such type and refused to run the query.")
    elif declined:
        q12_story = ("Gemini saw that nothing in the schema is about deaths and answered NONE instead of writing "
                     "a query.")
    else:
        q12_story = "Gemini invented a KILLED relationship, which doesn't exist, so the query returned no rows."
    demo_notes = [
        "[Speaker 3 · about 1 min 30 s, with the live question] Let's ask it live. [Switch to the Colab tab: the "
        "notebook has already run and the question box is waiting.] First, the question the LPG couldn't answer: "
        "'Who are Gimli's companions?' [Type it. While it runs:] Gemini should write a query that follows "
        "COMPANION_OF in both directions. [When the answer appears:] Eight names, labelled inferred, because those "
        "edges come from rule R1, not from the text. [Back to the slide.] On the left, an explicit case from our "
        f"test run with prompt {latest}: the Shire to Mordor. One does not simply walk into Mordor, but four hops "
        "get you there, and each is a ROUTE_TO edge written in the text. This query returned only place names, so "
        "the provenance line can't name ROUTE_TO; the report discusses that limit.",
        "[Speaker 3 · about 1 min 20 s, with the live questions] Two more, live. [Type:] 'What is the relationship "
        "between Sam and Frodo?' [While it runs:] This one mixes both kinds of knowledge. [Answer:] Sam is Frodo's "
        "gardener, written in the text, and his companion, inferred by the rule, so explicit plus inferred. Now a "
        "trap: [type] 'Who killed Boromir?' Every Tolkien fan knows, and so does Gemini, but it's not in our graph. "
        "[Answer:] The bot says the graph doesn't contain it instead of answering from memory. That's grounding. "
        f"[If asked how: in our test run with prompt {latest}, " + q12_story[0].lower() + q12_story[1:] + "]"
        "\n\n[If Colab is slow or offline, stay on slides 7 and 8: they show these questions from our test run.]"
        "\n\nHandover: 'So how did the tests go?'"]
    for (pair, head), notes in zip([([(5, "Explicit · path-finding"), (7, "Inferred · listing")],
                                     "Demo · explicit vs inferred answer"),
                                    ([(3, "Explicit + inferred · relationship"), (12, "Out of the graph · grounding")],
                                     "Demo · mixed and out-of-graph questions")], demo_notes):
        s = new()
        title(s, head)
        tag(s, 10.45, 0.6, 2.25, "Live demo in Colab")
        for j, (qid, label) in enumerate(pair):
            r = by.get((latest, qid))
            x = 0.6 + j * 6.15
            if r:
                demo_column(s, x, 5.95, r, label)
            else:
                placeholder(s, x, 1.45, 5.95, 5.35, f"{label}: Q{qid} - result of the Colab run goes here "
                            "(run the notebook, put test_results.json in results/, rebuild).")
        s.notes_slide.notes_text_frame.text = notes

    # 9. Tests -------------------------------------------------------------
    s = new()
    rep_results = repeat["results"] if repeat else []
    title(s, f"Tests · 12 questions, 7 types, prompts {', '.join(versions or ['v1', 'v2', 'v3'])}")
    # one group of bars per run: (label, review key, results)
    groups = []
    for v in versions:
        groups.append((f"{v}", "verdicts", [r for r in results["results"] if r["version"] == v] if results else []))
        rep_v = [r for r in rep_results if r["version"] == v]
        if rep_v:
            groups.append((f"{v} repeat", "verdicts_repeat", rep_v))
    every = [r for _, _, rs in groups for r in rs]

    def verdict_of(r, key):
        if review:
            return review.get(key, {}).get(r["version"], {}).get(str(r["id"]), {}).get("verdict", "correct")
        return r["auto_check"]["verdict"]
    if results:
        cd = CategoryChartData()
        cd.categories = [g[0] for g in groups]
        if review:
            series = ["correct", "incomplete", "wrong"]
            chart_title = "Our verdict on the 12 answers, per prompt and run"
        else:
            series = ["match", "partial", "miss"]
            chart_title = "Automatic check against the reference queries (11 checkable questions)"
        for verdict in series:
            cd.add_series(verdict, [sum(verdict_of(r, key) == verdict for r in rs) for _, key, rs in groups])
        gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.4), Inches(6.3),
                                Inches(4.55), cd)
        ch = gf.chart
        ch.has_legend, ch.legend.position, ch.legend.include_in_layout = True, XL_LEGEND_POSITION.BOTTOM, False
        ch.legend.font.size, ch.legend.font.name = Pt(12), BODY
        ch.has_title = True
        ch.chart_title.text_frame.text = chart_title
        written = [r for r in every if r["cypher"]]
        valid = sum(not r["error"] for r in written)
        nones = len(every) - len(written)
        prov = sum(r["provenance"]["kind"] in r.get("accepted_provenance", [r["expected_provenance"]]) for r in every)
        auto = " · ".join(f"{label} {sum(r['auto_check']['verdict'] == 'match' for r in rs)}" for label, _, rs in groups)
        text(s, 0.6, 6.05, 6.3, 0.8, [f"{valid}/{len(written)} final queries valid and read-only"
                                      + (f" (+{nones} NONE)" if nones else "")
                                      + f" · provenance as expected {prov}/{len(every)}",
                                      f"Automatic check, out of 11: {auto}"],
             size=12, color=MUTED)
        ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
        ch.chart_title.text_frame.paragraphs[0].runs[0].font.name = BODY
        for ser, col in zip(ch.plots[0].series, [FOREST, GOLD, "A4471C"]):
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = rgb(col)
        plot = ch.plots[0]
        plot.gap_width, plot.overlap = 60, -10
        plot.has_data_labels = True
        plot.data_labels.font.size, plot.data_labels.font.name = Pt(12), BODY
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        ch.value_axis.has_major_gridlines = True
        ch.value_axis.major_gridlines.format.line.color.rgb = rgb("E3E7E5")
        ch.value_axis.tick_labels.font.size = ch.category_axis.tick_labels.font.size = Pt(12)
        ch.value_axis.format.line.fill.background()
    else:
        placeholder(s, 0.6, 1.4, 6.3, 4.9)
    bullets(s, 7.3, 1.45, 5.5, 5.4, [
        [("LIMIT 1 hides a tie (Q10, v1): ", {"bold": True}),
         ("“Frodo has more companions”, but both have 8. In both runs of v1.", {})],
        [("Ontology ignored (Q11, v1/v2): ", {"bold": True}),
         ("the race property instead of the classes.", {})],
        [("Node without its links (Q1, v1/v2): ", {"bold": True}),
         ("Aragorn's Fellowship membership missing.", {})],
        [("Grounding held (Q12, v1/v2): ", {"bold": True}),
         ("3 of 4 answers invented KILLED → 0 rows → “not in the graph”. Never answered from memory.", {})],
        [("v3, one fix per slip: 12/12 correct. ", {"bold": True}),
         ("It was written knowing these questions, so new questions are the fair test.", {})]], size=15)
    notes9 = ("[Speaker 1 · about 1 min 40 s] How did the tests go? We wrote 12 questions of 7 types, each with a "
              "hand-written reference query, and judged every answer ourselves. ")
    if results and review:
        if "v1" in versions and verdict_of(by[("v1", 10)], "verdicts") == "wrong":
            notes9 += ("Here's one answer from prompt v1: 'Frodo has more companions than Gandalf.' Valid Cypher, "
                       "real data. Can anyone spot the problem? (pause) Both have eight. The query kept only the top "
                       "row with LIMIT 1, so the tie vanished, and v1 did it in both runs. That's the most dangerous "
                       "kind of error, because it looks perfectly grounded. ")

        def n_correct(label):
            return [sum(verdict_of(r, key) == "correct" for r in rs) for lab, key, rs in groups
                    if lab.split()[0] == label]
        twice = [f"{v} {c[0]}, then {c[1]}" for v in versions if len(c := n_correct(v)) == 2]
        if twice:
            notes9 += ("We ran v1 and v2 twice, and the number of correct answers moved: " + "; ".join(twice)
                       + ". ")
        written = [r for r in every if r["cypher"]]
        valid = sum(not r["error"] for r in written)
        prov = sum(r["provenance"]["kind"] in r.get("accepted_provenance", [r["expected_provenance"]]) for r in every)
        notes9 += f"All {valid} final queries were valid and read-only. "
        notes9 += ("The other slips: for Q11 Gemini used the race property instead of the ontology, and for Q1 it "
                   "gave Aragorn's details but not his links. ")
        if "v3" in versions:
            notes9 += (f"So we wrote v3, one fix per slip, and it got {n_correct('v3')[0]} of 12: it reported the "
                       "tie, used the class hierarchy, and for Boromir answered NONE. One caveat: we wrote v3 "
                       "knowing these questions, so new questions would be the fair test. ")
        if prov < len(every):
            notes9 += (f"[If asked about provenance {prov}/{len(every)}: the one miss is the v2 repeat of Q12. It "
                       "matched any relationship into Boromir and found only Aragorn's COMPANION_OF edge, so the "
                       "label said inferred instead of none; the answer itself still said 'not in the graph'.] ")
    notes9 += "The full tables are in the report appendix."
    s.notes_slide.notes_text_frame.text = notes9

    # 10. Conclusion -------------------------------------------------------
    s = new(dark=True)
    ring(s, 12.95, 6.95, 3.4, width=8, alpha=55)
    title(s, "Limitations and conclusion", dark=True)
    lims = [("Coarse rule", "R1 ignores time: Boromir dies, yet stays everyone's companion"),
            ("RDFS limits", "domain/range used as checks; no owl:SymmetricProperty"),
            ("Scale", "all entity names in the prompt works for 18 nodes, not for thousands")]
    for i, (h, d) in enumerate(lims):
        y = 1.55 + i * 1.25
        card(s, 0.6, y, 6.4, 1.05, fill="2C4A3C")
        text(s, 0.85, y + 0.1, 5.9, 0.4, h, size=16, bold=True, color=GOLD)
        text(s, 0.85, y + 0.48, 5.9, 0.55, d, size=14, color="DCE6DF")
    text(s, 7.6, 1.55, 5.1, 3.6, [
        [("Meaning in the graph", {"bold": True, "color": WHITE, "size": 24, "font": HEAD})],
        [("ontology + rule R1: 0 → 8 companions", {"color": "DCE6DF", "size": 16})],
        [("+ meaning in the prompt", {"bold": True, "color": WHITE, "size": 24, "font": HEAD})],
        [("names, relationship semantics, examples", {"color": "DCE6DF", "size": 16})],
        [("= grounded answers with provenance", {"bold": True, "color": GOLD, "size": 24, "font": HEAD})]],
        size=16)
    text(s, 0.6, 5.6, 12, 0.5, "Thank you. Questions?", size=20, bold=True, color=WHITE)
    s.notes_slide.notes_text_frame.text = (
        "[Speaker 1 · about 40 s] To wrap up, three limits. Our rule ignores time: Boromir tries to take the Ring and "
        "dies, yet stays everyone's companion forever. RDFS can't even say that companionship is symmetric, so we "
        "used domain and range as checks. And listing every name in the prompt works for 18 nodes, not thousands. "
        "Our takeaway: the LPG had the facts; the ontology and the rule put the meaning into the graph, and the "
        "prompt puts it in front of the LLM. That's what gives grounded answers with provenance. Thank you; we're "
        "happy to take questions.")

    out = HERE / "LOTR_KG_presentation.pptx"
    prs.save(out)
    for p in img.values():
        p.unlink()
    print(f"Wrote {out} ({n} slides)")
    write_notes(prs, HERE / "speaker_notes.md")


def write_notes(prs, path):
    """The speaker notes of every slide in one text file, to rehearse the talk."""
    notes = [slide.notes_slide.notes_text_frame.text.strip() for slide in prs.slides]
    words = sum(len(re.sub(r"\[[^\]]*\]", "", t).split()) for t in notes)  # stage directions are not spoken
    lines = ["# Speaker notes - LOTR Knowledge Graph presentation (10 minutes)", "",
             "| Speaker | Slides | Time |", "|---|---|---|",
             "| Speaker 1 | 1-2 (intro), 9-10 (tests, conclusion) | about 3 min 20 s |",
             "| Speaker 2 (best: whoever built the graph) | 3-5 (LPG, ontology, inference) | about 2 min 25 s |",
             "| Speaker 3 (Arif, who built the chatbot) | 6-8 (chatbot, live demo) | about 3 min 50 s, with the live "
             "questions |", "",
             f"About {words} spoken words: roughly {words / 130:.1f} minutes at a calm pace (130 words a minute). "
             "That leaves about 2 minutes for typing and waiting during the live demo, the handovers and the "
             "pause on slide 9. Text in [brackets] is a stage direction, not to be read out.", "",
             "## Before the talk", "",
             "- The assignment asks for 2-3 example questions and answers from the chatbot, live or as a recording. "
             "We ask three questions live on slides 7-8.",
             "- About 15 minutes before: open the notebook in Colab (Secrets on), Runtime -> Run all. It runs the "
             "three example questions, which also wakes up Neo4j Aura and Gemini, then stops at the question box "
             "(section 4). Leave it there: an empty Enter would end the loop and start the 5-minute test suite. "
             "If the runtime has disconnected by the time you present, Run all again.",
             "- If the Wi-Fi or Colab fails, stay on slides 7-8: they show the same questions from our test run. "
             "(Optional: a short screen recording of the live questions as an extra backup.)",
             "- Live questions, in this order (each took 3-16 s in our test run): 'Who are Gimli's companions?', "
             "'What is the relationship between Sam and Frodo?', 'Who killed Boromir?'. Avoid the Shire-to-Mordor "
             "path live: it took 140 s in the test run.",
             "- Live answers can be worded differently from the slides: read out what appears.", ""]
    for i, (slide, note) in enumerate(zip(prs.slides, notes), 1):
        heads = [sh.text_frame.text for sh in slide.shapes if sh.name in ("Title", "Deck title")]
        lines += [f"## Slide {i} - {' '.join(heads[0].split()) if heads else ''}", "", note, ""]
    lines += ["## Q&A prep", "",
              "- **Why provenance 59/60?** The v2 repeat of Q12 matched any relationship into Boromir and found only "
              "Aragorn's COMPANION_OF edge, so the label said inferred instead of none. The answer itself still "
              "said the graph does not contain the information.",
              "- **Why does the Q5 answer of v3 not name ROUTE_TO?** Its query returned place names only, so the code "
              "could not see which relationships the path used. Provenance is only as precise as what the query "
              "returns.",
              "- **Prompt v3's Example 2 still filters on race: 'Hobbit'.** True: we kept the prompt exactly as it "
              "ran (report Appendix A4). Its rule says to use INSTANCE_OF, and Gemini followed the rule on Q8, Q9 and "
              "Q11.",
              "- **Is 12/12 for v3 a fair score?** No: v3 was written after seeing the v1/v2 errors on these 12 "
              "questions. It shows that the fixes work, not that v3 generalizes; new questions would be the test.",
              "- **Why store COMPANION_OF once per pair?** Neo4j relationships always have a direction. Storing both "
              "directions would double every companion count; we store a.name < b.name and query without direction.",
              "- **Why use domain/range as checks?** In RDFS they are inference rules (they would derive the class "
              "of the subject). We used them as a closed-world check, which is closer to SHACL.",
              "- **Backup live questions:** 'Did any companion of Frodo try to take the One Ring?' (Boromir: inferred "
              "COMPANION_OF plus explicit TRIED_TO_TAKE). 'Who destroyed the One Ring?' (Gollum is not in the graph, "
              "so the bot should say it does not know).", ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", nargs="+", default=[str(ROOT / "results" / "test_results.json"),
                                                     str(ROOT / "results" / "test_results_v3.json")])
    ap.add_argument("--review", default=str(ROOT / "results" / "manual_review.json"))
    ap.add_argument("--repeat", default=str(ROOT / "results" / "test_results_run2.json"),
                    help="a second run of the same prompts, shown next to the first one on the tests slide")
    ap.add_argument("--draft-with-reference", action="store_true")
    args = ap.parse_args()
    results, draft = None, False
    paths = [p for p in args.results if Path(p).exists()]
    if paths:
        results = load_results(paths)
        if "reference" in results["meta"].get("provider", ""):
            draft = args.draft_with_reference
            results = results if draft else None
    review = repeat = None
    if results and not draft and Path(args.review).exists():
        review = json.loads(Path(args.review).read_text(encoding="utf-8"))
    if results and not draft and Path(args.repeat).exists():
        repeat = json.loads(Path(args.repeat).read_text(encoding="utf-8"))
    build(results, draft, review, repeat)


if __name__ == "__main__":
    sys.exit(main())
