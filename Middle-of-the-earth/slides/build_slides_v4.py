"""Build the final-project presentation: slides/LOTR_KG_final_presentation.pptx + speaker_notes_v4.md

The test, index and pruning numbers are read from results/ and evaluation/. The graph counts were read
from the database (see GRAPH below). The graph picture comes from scripts/make_graph_v4.py.

Usage: python slides/build_slides_v4.py     then export the .pptx to PDF
"""
import json
import statistics as st
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG = ROOT / "report" / "figures" / "graph_v4.png"
OUT = HERE / "LOTR_KG_final_presentation.pptx"

FOREST, MOSS, GOLD, RUST = "1F3A2E", "4E7D5B", "B8901C", "A4471C"
INK, MUTED, CARD, WHITE, PALE = "1E1E1E", "56636B", "EEF3EF", "FFFFFF", "DCE6DF"
WARM, VIOLET = "FBEFE9", "5B4AA8"
HEAD, BODY, MONO = "Georgia", "Arial", "Courier New"

# Final graph, counted in Neo4j Aura on 2026-12-21
GRAPH = {"nodes": 145, "rels": 637, "explicit": 356, "inferred": 109, "wikidata": 172}

# Seconds lost on calls without a reply (60 s each) and on the pauses after them (8, 16, 24 s), by
# (question, mode, repeat). That run still counted them in total_seconds; see evaluation/evaluation_v4.md.
LOST = {(6, "full", 1): 68, (6, "full", 3): 228, (10, "full", 2): 228, (10, "full", 3): 68}


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def pruning():
    """Per question the median of the 3 runs, then mean and median over the 16 questions."""
    runs = load("results/schema_pruning.json")["runs"]
    out = {"n": len(runs)}
    for mode in ("full", "pruned"):
        mine = [r for r in runs if r["mode"] == mode]
        for key in ("schema_tokens", "prompt_tokens", "total_tokens", "query_seconds", "total_seconds"):
            per_q = [st.median(r[key] - (LOST.get((q, mode, r["repeat"]), 0) if key == "total_seconds" else 0)
                               for r in mine if r["id"] == q) for q in sorted({r["id"] for r in mine})]
            out[mode, key] = (st.mean(per_q), st.median(per_q))
        # wrong runs: Q10 without the Rohirrim (the other "partial" flags are false alarms, all answers were read)
        out[mode, "correct"] = sum(not (r["id"] == 10 and r["check"] != "match") for r in mine)
        out[mode, "runs"] = len(mine)
    return out


# --------------------------------------------------------------------------
# Drawing helpers
# --------------------------------------------------------------------------

def rgb(h):
    return RGBColor.from_string(h)


def fill_text(tf, content, size, color, bold=False, font=BODY, align=PP_ALIGN.LEFT, italic=False, after=6):
    """content: str or list of paragraphs; a paragraph is a str or a list of (text, {options}) runs."""
    for i, para in enumerate(content if isinstance(content, list) else [content]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment, p.space_after = align, Pt(after)
        for t, o in (para if isinstance(para, list) else [(para, {})]):
            r = p.add_run()
            r.text = t
            f = r.font
            f.name, f.size = o.get("font", font), Pt(o.get("size", size))
            f.bold, f.italic = o.get("bold", bold), o.get("italic", italic)
            f.color.rgb = rgb(o.get("color", color))


def text(s, x, y, w, h, content, size=16, color=INK, anchor=MSO_ANCHOR.TOP, name=None, **kw):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.name = name or "Text"
    tf = box.text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    fill_text(tf, content, size, color, **kw)
    return box


def shape(s, kind, x, y, w, h, fill=CARD, line=None, content=None, size=14, color=INK, radius=0.08, name=None, **kw):
    shp = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.name = name or "Shape"
    if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    shp.shadow.inherit = False
    shp.fill.solid()
    shp.fill.fore_color.rgb = rgb(fill)
    if line:
        shp.line.color.rgb, shp.line.width = rgb(line), Pt(1.25)
    else:
        shp.line.fill.background()
    if content is not None:
        tf = shp.text_frame
        tf.word_wrap, tf.vertical_anchor = True, MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Inches(0.06)
        tf.margin_top = tf.margin_bottom = Inches(0.03)
        kw.setdefault("align", PP_ALIGN.CENTER)
        kw.setdefault("after", 0)
        fill_text(tf, content, size, color, **kw)
    return shp


def card(s, x, y, w, h, fill=CARD, line=None, radius=0.05):
    return shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, line, radius=radius, name="Card")


def box(s, x, y, w, h, label, fill=CARD, line=None, **kw):
    return shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, line, content=label, radius=0.18, name="Box", **kw)


def circle(s, x, y, d, label, fill=GOLD, size=15):
    return shape(s, MSO_SHAPE.OVAL, x, y, d, d, fill, content=label, size=size, color=WHITE, bold=True, name="Number")


def line(s, x1, y1, x2, y2, color="9CA8A1", width=1.5, arrow=True, dash=False):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.name = "Line"
    c.line.color.rgb, c.line.width = rgb(color), Pt(width)
    ln = c.line._get_or_add_ln()
    if dash:
        ln.append(parse_xml(f'<a:prstDash {nsdecls("a")} val="dash"/>'))
    if arrow:
        ln.append(parse_xml(f'<a:tailEnd {nsdecls("a")} type="triangle"/>'))
    return c


def code(s, x, y, w, h, src, size=13, fill="F2F4F3"):
    card(s, x, y, w, h, fill)
    return text(s, x + 0.18, y + 0.12, w - 0.36, h - 0.24, src.split("\n"), size=size, font=MONO, after=2,
                anchor=MSO_ANCHOR.MIDDLE, name="Code")


def bullets(s, x, y, w, h, items, size=16, after=10):
    b = text(s, x, y, w, h, items, size=size, after=after, name="Bullets")
    for p in b.text_frame.paragraphs:
        ppr = p._p.get_or_add_pPr()
        ppr.set("marL", str(Inches(0.25)))
        ppr.set("indent", str(-Inches(0.25)))
        ppr.append(parse_xml(f'<a:buChar {nsdecls("a")} char="•"/>'))
    return b


def ring(s, cx, cy, d, width=8, alpha=70):
    """A gold ring behind what comes after it."""
    shp = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - d / 2), Inches(cy - d / 2), Inches(d), Inches(d))
    shp.name = "Ring"
    shp.fill.background()
    shp.shadow.inherit = False
    shp.line.width = Pt(width)
    ln = shp.line._get_or_add_ln()
    for t in ("a:noFill", "a:solidFill", "a:gradFill"):
        for el in ln.findall(qn(t)):
            ln.remove(el)
    stops = "".join(f'<a:gs pos="{p}"><a:srgbClr val="{c}"><a:alpha val="{alpha * 1000}"/></a:srgbClr></a:gs>'
                    for p, c in [(0, "F6E08F"), (35000, "D4A82A"), (65000, "B8901C"), (100000, "7C5A0E")])
    ln.insert(0, parse_xml(f'<a:gradFill {nsdecls("a")} rotWithShape="1"><a:gsLst>{stops}</a:gsLst>'
                           '<a:lin ang="2700000" scaled="0"/></a:gradFill>'))


def picture(s, path, x, y, w, alt):
    pic = s.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic


def table(s, x, y, widths, rows, row_h=0.45, size=14, head_fill=FOREST):
    gf = s.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)),
                            Inches(row_h * len(rows)))
    gf.name = "Table"
    t = gf.table
    for i, w in enumerate(widths):
        t.columns[i].width = Inches(w)
    for r, row in enumerate(rows):
        t.rows[r].height = Inches(row_h)
        for c, val in enumerate(row):
            cell = t.cell(r, c)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.12)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(head_fill if r == 0 else (CARD if r % 2 == 0 else WHITE))
            fill_text(cell.text_frame, [val] if isinstance(val, list) else val, size,
                      WHITE if r == 0 else INK, bold=r == 0 or c == 0, after=0)
    return t


def bar_chart(s, x, y, w, h, cats, series, heading, fmt="#,##0", gap=60, kind=XL_CHART_TYPE.COLUMN_CLUSTERED,
              label_size=12):
    cd = CategoryChartData()
    cd.categories = cats
    for name, vals, _ in series:
        cd.add_series(name, vals)
    gf = s.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    gf.name = "Chart"
    ch = gf.chart
    ch.font.size, ch.font.name, ch.font.color.rgb = Pt(12), BODY, rgb(INK)
    ch.has_title = True
    ch.chart_title.include_in_layout = False
    fill_text(ch.chart_title.text_frame, heading, 14, INK, bold=True, align=PP_ALIGN.CENTER, after=0)
    ch.has_legend = len(series) > 1
    if ch.has_legend:
        ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.BOTTOM, False
    pl = ch.plots[0]
    pl.gap_width, pl.overlap, pl.has_data_labels = gap, -5, True
    pl.data_labels.number_format, pl.data_labels.number_format_is_linked = fmt, False
    pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    pl.data_labels.font.size = Pt(label_size)
    for ser, (_, _, col) in zip(pl.series, series):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(col)
    ch.value_axis.visible = False
    ch.value_axis.has_major_gridlines = False
    ch.category_axis.format.line.color.rgb = rgb("C9D2CD")
    if kind == XL_CHART_TYPE.BAR_CLUSTERED:
        ch.category_axis.reverse_order = True
    return ch


def stat(s, x, y, w, big, label, color=FOREST, h=1.65, size=40):
    card(s, x, y, w, h)
    text(s, x + 0.1, y + 0.12, w - 0.2, h * 0.52, big, size=size, bold=True, color=color,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, after=0)
    text(s, x + 0.15, y + h * 0.62, w - 0.3, h * 0.34, label, size=14, color=MUTED, align=PP_ALIGN.CENTER, after=0)


# --------------------------------------------------------------------------
# The deck
# --------------------------------------------------------------------------

class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(13.333), Inches(7.5)
        self.prs.core_properties.title = "The Lord of the Rings: a full-scale GraphRAG system"
        self.prs.core_properties.author = "Mirza Muhammed Kalidağ, Adam Naji, Arif Erdem Avcı"
        self.layout = self.prs.slide_layouts[5]   # "Title Only"
        for ph in list(self.layout.placeholders):
            if ph.placeholder_format.type != 1:   # keep the title, drop date/footer/number prompts
                ph._element.getparent().remove(ph._element)
        t = self.layout.placeholders[0]
        t.left, t.top, t.width, t.height = Inches(0.6), Inches(0.4), Inches(12.1), Inches(0.85)
        theme = [r.target_part for r in self.prs.slide_master.part.rels.values() if r.reltype.endswith("/theme")][0]
        blob = theme.blob.decode("utf-8")
        for tag, face in (("majorFont", HEAD), ("minorFont", BODY)):
            i = blob.index('typeface="', blob.index(f"<a:{tag}>")) + 10
            blob = blob[:i] + face + blob[blob.index('"', i):]
        theme._blob = blob.encode("utf-8")
        self.notes = []

    def slide(self, title, notes, dark=False, title_box=None, size=32):
        s = self.prs.slides.add_slide(self.layout)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = rgb(FOREST if dark else WHITE)
        t = s.shapes.title
        if title_box:
            t.left, t.top, t.width, t.height = (Inches(v) for v in title_box)
        tf = t.text_frame
        tf.word_wrap, tf.vertical_anchor = True, MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        fill_text(tf, title, size, WHITE if dark else FOREST, bold=True, font=HEAD, after=0)
        n = len(self.prs.slides)
        muted = "A9B8AE" if dark else MUTED
        text(s, 0.6, 7.0, 9, 0.3, "INF 528 · Final Project · The Lord of the Rings Knowledge Graph", size=10,
             color=muted, name="Footer")
        text(s, 11.9, 7.0, 0.8, 0.3, str(n), size=10, color=muted, align=PP_ALIGN.RIGHT, name="Slide number")
        s.notes_slide.notes_text_frame.text = notes
        self.notes.append((" ".join(title.split()) if isinstance(title, str) else " ".join(title), notes))
        return s


def build():
    d = Deck()
    answers = {r["id"]: r for r in load("results/test_results_v4.json")["results"]}
    verdicts = load("evaluation/review_v4.json")["verdicts"]["v4"]
    index = load("results/index_profile.json")
    p = pruning()
    B = {"bold": True}

    # 1. Title
    s = d.slide(["One Rule", "to Link Them All"],
                "[Part A speaker · 15 s] Hello, we're Mirza, Adam and Arif. In Assignment 4 we built a small knowledge "
                "graph of the Fellowship of the Ring. For the final project we scaled it up to the whole story and "
                "connected it to Wikidata.", dark=True, title_box=(0.8, 1.15, 6.6, 1.75), size=46)
    ring(s, 10.35, 3.6, 6.0, width=9, alpha=75)
    text(s, 0.8, 3.1, 6.4, 1.0, [[("Scaling the Knowledge Graph: A Full-Scale GraphRAG System", {"size": 20})],
                                 [("The Lord of the Rings", {"size": 16})]], italic=True, color=PALE)
    text(s, 0.8, 4.6, 6.4, 0.4, "INF 528 · Final Project", size=16, color=PALE)
    text(s, 0.8, 5.4, 6.9, 0.4, "Mirza Muhammed Kalidağ · Adam Naji · Arif Erdem Avcı", size=16, bold=True, color=WHITE)
    text(s, 0.8, 5.9, 6.4, 0.4, "github.com/aeavci/Middle-of-the-earth", size=13, color="A9B8AE", font=MONO)
    card(s, 8.1, 1.5, 4.5, 4.2, fill=WHITE)
    picture(s, FIG, 8.2, 1.58, 4.3, "The story graph: characters, places, groups, artifacts and events")

    # 2. Scale
    s = d.slide("Same architecture, seven times the relationships",
                "[Part A speaker · 40 s] The architecture is the one from Assignment 4, with two new steps at the end: "
                "evaluation and performance. What changed is the size. We went from 32 to 145 nodes and from 92 to 637 "
                "relationships, and from one inference rule to three. Every number is above what the project asks for.")
    rows = [("Nodes", GRAPH["nodes"], 32, "60"), ("Relationships", GRAPH["rels"], 92, "100"),
            ("Inferred by rules", GRAPH["inferred"], 36, "15"), ("Test questions", len(answers), 12, "15")]
    for i, (lab, big, was, need) in enumerate(rows):
        x = 0.6 + i * 3.1
        card(s, x, 1.65, 2.8, 2.95)
        text(s, x + 0.25, 1.85, 2.4, 0.4, lab, size=16, bold=True, color=MOSS)
        text(s, x + 0.25, 2.3, 2.4, 1.1, str(big), size=60, bold=True, color=FOREST, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.25, 3.55, 2.4, 0.8, [f"Assignment 4: {was}", f"Required: {need}"], size=14, color=MUTED, after=3)
    steps = ["LPG", "Ontology and inference", "GraphRAG chatbot", "Evaluation", "Performance"]
    for i, lab in enumerate(steps):
        x = 0.6 + i * 2.48
        new = i > 2
        box(s, x, 5.3, 2.18, 0.8, lab, fill=GOLD if new else FOREST, color=WHITE, bold=True, size=14)
        if i < 4:
            line(s, x + 2.2, 5.7, x + 2.46, 5.7)
    text(s, 0.6, 6.3, 12, 0.35, "Gold: new in the final project. Wikidata is new too, and feeds the graph.", size=14,
         color=MUTED)

    # 3. LPG
    s = d.slide("The story graph: 83 nodes, 181 hand-written facts",
                "[Part A speaker · 45 s] This is the part we wrote by hand with CREATE statements. It now covers the "
                "whole story: 34 characters, 27 places, the groups, the artifacts, and events such as the Battle of the "
                "Pelennor Fields. Aragorn and Frodo are the best connected. With the events in the graph we can ask who "
                "fought where, and with a 12-step route from the Shire to Mount Doom we can ask real path questions.")
    picture(s, FIG, 0.5, 1.35, 5.95, "The story graph: characters, places, groups, artifacts and events")
    bar_chart(s, 6.8, 1.35, 5.9, 3.0, ["Characters", "Places", "Groups", "Artifacts", "Events"],
              [("Nodes", (34, 27, 9, 7, 6), FOREST)], "Story nodes by label", kind=XL_CHART_TYPE.BAR_CLUSTERED, gap=45)
    bullets(s, 6.9, 4.6, 5.8, 2.2, [
        [("From the Fellowship to the whole story: ", B), ("Rohan, Gondor, Mordor and the end of the war", {})],
        [("Events are nodes: ", B), ("who fought, where it happened, which war it was part of", {})],
        [("One route of 12 steps: ", B), ("the Shire to Mount Doom, for path-finding questions", {})]], size=16)

    # 4. Ontology
    s = d.slide("The ontology: 18 classes on three levels",
                "[Part A speaker · 40 s] The ontology is still RDFS in a Turtle file. It has 18 classes on up to three "
                "levels, for example Agent, Character, Elf, and a domain and a range for each of the 39 properties. "
                "Every story node is linked to its most specific class, so Legolas is an instance of Elf. The chatbot "
                "uses this for questions like 'Which characters are Elves?'. The domain and range check finds no problem in our "
                "own facts, and one in the Wikidata facts: there, Sam 'wields' the Phial of Galadriel, which is a light "
                "and not a weapon.\n\n[If asked why it is in the graph: the import checked the node labels, and Weapon "
                "is a class of the ontology, not a label.]")
    def tree(x, w, root, kids, y=1.6):
        box(s, x + (w - 1.75) / 2, y, 1.75, 0.55, root, fill=FOREST, color=WHITE, bold=True, size=15)
        kw = 1.45
        step = (w - kw) / (len(kids) - 1) if len(kids) > 1 else 0
        for i, k in enumerate(kids):
            kx = x + i * step if len(kids) > 1 else x + (w - kw) / 2
            line(s, kx + kw / 2, y + 1.15, x + w / 2, y + 0.57)
            box(s, kx, y + 1.15, kw, 0.5, k, line=MOSS, size=14)
    tree(0.6, 3.1, "Agent", ["Character", "Group"])
    tree(4.2, 1.45, "Event", ["Battle"])
    tree(6.15, 1.45, "Artifact", ["Weapon"])
    # Place: 4 subclasses in one row
    box(s, 9.45, 1.6, 1.75, 0.55, "Place", fill=FOREST, color=WHITE, bold=True, size=15)
    for i, k in enumerate(["Realm", "Settlement", "Stronghold", "Natural\nPlace"]):
        kx = 7.98 + i * 1.2
        line(s, kx + 0.56, 2.75, 10.325, 2.17)
        box(s, kx, 2.75, 1.12, 0.5, k.split("\n"), line=MOSS, size=12)
    for i, k in enumerate(["Hobbit", "Man", "Elf", "Dwarf", "Wizard", "Ent"]):
        kx = 0.6 + i * 1.22
        line(s, kx + 0.55, 3.95, 1.325, 3.27)
        box(s, kx, 3.95, 1.1, 0.5, k, line=GOLD, fill="FBF6E6", size=14)
    text(s, 8.0, 3.95, 4.7, 0.5, "Arrows: rdfs:subClassOf", size=14, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
    for i, (big, lab) in enumerate([("39", "properties, each with a domain and a range"),
                                    ("83", "INSTANCE_OF links to the most specific class"),
                                    ("1", "range violation, in a Wikidata fact: Sam “wields” the Phial")]):
        x = 0.6 + i * 4.1
        card(s, x, 5.05, 3.85, 1.5)
        text(s, x + 0.2, 5.05, 1.1, 1.5, big, size=36, bold=True, color=FOREST, anchor=MSO_ANCHOR.MIDDLE,
             after=0)
        text(s, x + 1.35, 5.05, 2.35, 1.5, lab, size=15, anchor=MSO_ANCHOR.MIDDLE, after=0)

    # 5. Rules
    s = d.slide("Chained rules find facts nobody wrote down",
                "[Part A speaker · 60 s] We have three rules. R1: members of the same group are companions. R2: being "
                "located in a place is transitive. R3 is chained on R2: if you took part in an event, you were at its "
                "place, and in every place that contains it. For example, we wrote that Éowyn fought at the Pelennor "
                "Fields, and that this battle took place in Minas Tirith. R2 says that Minas Tirith is within Gondor. So "
                "R3 concludes that Éowyn was in Gondor, which nobody wrote. Together the rules add 109 relationships, "
                "all marked inferred: true.\n\n[If asked: 18 of the 27 WITHIN relationships repeat a direct LOCATED_IN "
                "step; 9 are new, longer ones.]")
    chain = [("Éowyn", "257DE0"), ("Battle of the\nPelennor Fields", VIOLET), ("Minas Tirith", "C4561A"),
             ("Gondor", "C4561A")]
    xs = [0.6, 4.0, 7.4, 10.8]
    for (lab, col), x in zip(chain, xs):
        box(s, x, 1.95, 1.9, 0.9, lab.split("\n"), fill=col, color=WHITE, bold=True, size=14)
    for i, (lab, col) in enumerate([("FOUGHT_IN", MUTED), ("TOOK_PLACE_IN", MUTED), ("WITHIN (R2)", GOLD)]):
        line(s, xs[i] + 1.93, 2.4, xs[i + 1] - 0.03, 2.4, color=col, width=2, dash=i == 2)
        text(s, xs[i] + 1.9, 2.02, 1.5, 0.3, lab, size=11, bold=True, color="8A6A10" if i == 2 else MUTED,
             align=PP_ALIGN.CENTER)
    line(s, 1.55, 3.45, 1.55, 2.88, color=GOLD, width=2.5, arrow=False, dash=True)
    line(s, 1.55, 3.45, 11.75, 3.45, color=GOLD, width=2.5, arrow=False, dash=True)
    line(s, 11.75, 3.45, 11.75, 2.88, color=GOLD, width=2.5, dash=True)
    box(s, 4.6, 3.2, 4.1, 0.5, "WAS_IN (R3), inferred: true", fill=GOLD, color=WHITE, bold=True, size=14)
    for i, (r, n, rule, res) in enumerate([
            ("R1", 39, "Same group", "COMPANION_OF"),
            ("R2", 27, "LOCATED_IN is transitive", "WITHIN"),
            ("R3", 43, "Took part in an event, plus R2", "WAS_IN")]):
        x = 0.6 + i * 4.1
        card(s, x, 4.35, 3.85, 1.85)
        circle(s, x + 0.25, 4.6, 0.62, r)
        text(s, x + 1.1, 4.55, 2.6, 0.7, str(n), size=36, bold=True, color=FOREST, anchor=MSO_ANCHOR.MIDDLE,
             after=0)
        text(s, x + 0.25, 5.35, 3.4, 0.8, [rule, [("⇒ " + res, {"font": MONO, "bold": True, "color": MOSS})]],
             size=15, after=2)
    text(s, 0.6, 6.4, 12, 0.35, "109 inferred relationships in total. Each one stores its rule and the nodes that justify it.",
         size=14, color=MUTED)

    # 6. Wikidata
    s = d.slide("Wikidata: 81 of 83 nodes linked",
                "[Part B speaker · 70 s] Next, we connected the graph to Wikidata. We searched a Wikidata item for every "
                "story node, and found one for 81 of the 83. With SPARQL we then fetched descriptions, aliases and "
                "relationships. Two things came out. Eighty Wikidata statements agree with 63 relationships that we had "
                "written ourselves. And 172 relationships are new; most of them say in which book a character appears. "
                "The hard part was names. A search for Balrog finds the species, but our Balrog is one individual, "
                "Durin's Bane. The Scouring of the Shire is only a chapter in Wikidata, not an event, so we left it "
                "unlinked.\n\n[If asked: 4 facts were rejected by our domain and range check, e.g. Bag End 'owned by' "
                "Bilbo, because Bag End is a place and not an artifact.]")
    for i, (big, lab) in enumerate([("81 / 83", "story nodes with a Wikidata ID"),
                                    ("63", "of our facts confirmed"),
                                    (str(GRAPH["wikidata"]), "new relationships, tagged source: \"wikidata\"")]):
        y = 1.5 + i * 1.78
        card(s, 0.6, y, 4.0, 1.55)
        text(s, 0.85, y + 0.13, 3.5, 0.7, big, size=34, bold=True, color=FOREST, anchor=MSO_ANCHOR.MIDDLE,
             after=0)
        text(s, 0.85, y + 0.86, 3.5, 0.6, lab, size=14, color=MUTED, after=0)
    text(s, 5.0, 1.5, 7.7, 0.4, "How we solved unclear names", size=18, bold=True, font=HEAD, color=FOREST)
    table(s, 5.0, 2.0, [2.0, 3.0, 2.7], [
        ["Our node", "Problem", "Decision"],
        ["Balrog", "Search finds the species", "Durin's Bane (Q2249758)"],
        ["Fangorn Forest", "Fangorn is also Treebeard's name", "The forest (Q1417506)"],
        ["Scouring of the Shire", "Only a book chapter exists", "Not linked"],
        ["Three Hunters", "Only paintings are found", "Not linked"]], row_h=0.62)
    card(s, 5.0, 5.45, 7.7, 1.16)
    text(s, 5.25, 5.45, 7.2, 1.16, [[("135 of the 172 ", B), ("say in which work a character appears. The other 37 are "
         "enemies, homes, family and possessions.", {})]], size=15, anchor=MSO_ANCHOR.MIDDLE, after=0)

    # 7. Pipeline
    s = d.slide("The chatbot now picks its schema before it asks",
                "[Part C speaker · 50 s] The chatbot keeps the Text2Cypher architecture. New is the second step: before "
                "the LLM writes a query, our code looks at the question and keeps only the part of the schema it needs. "
                "Then Gemini writes the Cypher, we run it read-only, and Gemini writes the answer from the rows only. "
                "Finally our code, not the LLM, adds where the facts come from. If a query fails or finds nothing, the "
                "chatbot tries once more with the full schema.")
    flow = [("Question", CARD, INK), ("Schema\npruning", GOLD, WHITE), ("LLM writes\nCypher", FOREST, WHITE),
            ("Neo4j,\nread-only", MOSS, WHITE), ("LLM writes\nthe answer", FOREST, WHITE),
            ("Provenance\nadded by code", GOLD, WHITE)]
    for i, (lab, f, c) in enumerate(flow):
        x = 0.6 + i * 2.08
        box(s, x, 1.75, 1.72, 1.0, lab.split("\n"), fill=f, color=c, bold=True, size=14, line=MOSS if i == 0 else None)
        if i < 5:
            line(s, x + 1.75, 2.25, x + 2.05, 2.25)
    line(s, 7.7, 3.3, 7.7, 2.78, color=RUST, arrow=False)
    line(s, 7.7, 3.3, 5.62, 3.3, color=RUST, arrow=False)
    line(s, 5.62, 3.3, 5.62, 2.78, color=RUST)
    text(s, 7.9, 3.12, 4.8, 0.4, "Error or no rows: one retry with the full schema", size=14, color=RUST)
    for i, (h, t) in enumerate([
            ("Pruning costs no tokens", "Names and words in the question select the labels and relationships. No LLM call "
             "is needed."),
            ("Queries are checked", "Only reading is allowed, and a relationship type that the graph doesn't have is "
             "refused."),
            ("Answers are grounded", "The LLM sees the returned rows only. If there are none, the bot says that the graph "
             "doesn't know.")]):
        x = 0.6 + i * 4.1
        card(s, x, 4.0, 3.85, 2.1)
        text(s, x + 0.25, 4.2, 3.4, 0.4, h, size=17, bold=True, font=HEAD, color=FOREST)
        text(s, x + 0.25, 4.75, 3.4, 1.3, t, size=15)
    text(s, 0.6, 6.35, 12, 0.35, "Gemini 3.8 Flash inside Google Colab, without an API key. Graph in Neo4j Aura.", size=14,
         color=MUTED)

    # 8. Demo / provenance
    s = d.slide("Every answer names its source",
                "[Part C speaker · 2 min, with the live demo] The graph has three kinds of facts, and the chatbot tells "
                "them apart. Let's ask it live. [Switch to Colab, section 8.]\n\n"
                "1. 'Which route leads from the Shire to Lothlórien?' A path of five steps, all written by us, so: "
                "explicit.\n2. 'Was Éowyn ever in Gondor?' This is the rule from before, so: inferred.\n3. 'Which "
                "characters of the graph also appear in The Hobbit, according to Wikidata?' Only Wikidata knows this, "
                "and the answer says so.\n\n[If Colab or the Wi-Fi fails, stay on this slide: these are the answers of "
                "our test run. Before the talk: check that the Aura database is running and run the notebook once.]")
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 10.75, 0.62, 1.95, 0.42, GOLD, content="Live demo", color=WHITE, bold=True,
          radius=0.5, name="Tag")
    for i, (qid, kind, col, tag) in enumerate([(8, "EXPLICIT", FOREST, "Written by us"),
                                               (6, "INFERRED", GOLD, "Derived by our rules"),
                                               (16, "WIKIDATA", VIOLET, "External source")]):
        r = answers[qid]
        assert r["provenance"]["kind"] == kind.lower()
        x = 0.6 + i * 4.1
        card(s, x, 1.55, 3.85, 5.1)
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.25, 1.8, 1.5, 0.4, col, content=kind, size=13, color=WHITE, bold=True,
              radius=0.5, name="Tag")
        text(s, x + 1.88, 1.8, 1.9, 0.4, tag, size=13, color=MUTED, anchor=MSO_ANCHOR.MIDDLE, after=0)
        text(s, x + 0.25, 2.4, 3.4, 1.25, "“" + r["question"] + "”", size=17, bold=True, font=HEAD, color=FOREST)
        text(s, x + 0.25, 3.75, 3.4, 1.75, r["answer"].split(" Provenance:")[0], size=14.5)
        rel = {8: "ROUTE_TO, 5 steps", 6: "WAS_IN, rule R3", 16: "APPEARS_IN"}[qid]
        text(s, x + 0.25, 5.65, 3.4, 0.8, ["Relationship used", [(rel, {"font": MONO, "bold": True, "color": INK})]],
             size=13, color=MUTED, after=2)

    # 9. Accuracy
    correct = sum(v["verdict"] == "correct" for v in verdicts.values())
    types = []
    for r in answers.values():
        if r["type"] not in types:
            types.append(r["type"])
    s = d.slide(f"{correct} of {len(answers)} test questions answered correctly",
                "[Part C speaker · 45 s] We wrote 16 questions with gold answers: three for each of the five types and one "
                "that only Wikidata can answer. The chatbot answered all 16 correctly, and the provenance was right in "
                "all 16. But please read this number with care. We wrote the prompt knowing these questions, and each "
                "question was asked once. When we asked them again for the schema comparison, we did find an error. "
                "That's the next slide.")
    card(s, 0.6, 1.55, 4.0, 3.05)
    text(s, 0.7, 1.75, 3.8, 1.5, f"{correct / len(answers):.0%}", size=72, bold=True, color=FOREST,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, after=0)
    text(s, 0.85, 3.4, 3.5, 1.0, "accuracy; the expected provenance is also right in all 16 answers", size=15, color=MUTED,
         align=PP_ALIGN.CENTER)
    card(s, 0.6, 4.85, 4.0, 1.8, fill=WARM)
    text(s, 0.85, 4.85, 3.5, 1.8, [[("Read it with care", {"bold": True, "color": RUST, "size": 16})],
                                   "The prompt was written knowing the questions, and each one was asked once."],
         size=15, anchor=MSO_ANCHOR.MIDDLE, after=4)
    example = {"Entity information": 1, "Relationship": 6, "Path-finding": 9, "Listing": 11, "Comparison": 14,
               "Wikidata": 16}
    rows = [["Question type", "Correct", "Example"]]
    for t in types:
        ids = [q for q, r in answers.items() if r["type"] == t]
        good = sum(verdicts[str(q)]["verdict"] == "correct" for q in ids)
        q = answers[example[t]]["question"].replace(" of the graph", "").replace(", according to Wikidata", "")
        rows.append([t, f"{good} / {len(ids)}", q])
    table(s, 5.0, 1.55, [2.15, 1.05, 4.5], rows, row_h=0.728, size=14)

    # 10. Error analysis
    s = d.slide("The error we found: “who” is not always a person",
                "[Part C speaker · 60 s] The question was 'Who fought in the Battle of Helm's Deep?'. With the full "
                "schema, Gemini got it wrong in two of three runs. It searched for characters only, but the Rohirrim are "
                "a group, so they are missing from the answer. This kind of error is dangerous because nothing fails: the "
                "query is valid, it returns rows, and the answer repeats them faithfully. With the pruned schema it was "
                "right three times out of three. We think the short schema makes it easier to see that groups can fight "
                "too, but three runs don't prove that.\n\n[If asked about our automatic check: it flagged a few correct "
                "answers as 'partial' because the reference query returns an extra column, so we read every flagged "
                "answer ourselves.]")
    text(s, 0.6, 1.4, 12, 0.45, "“Who fought in the Battle of Helm's Deep?”", size=20, italic=True, color=INK, font=HEAD)
    for x, h, col, fillc, src, ans, note in [
            (0.6, "Full schema: wrong in 2 of 3 runs", RUST, WARM,
             "MATCH (c:Character)\n  -[:FOUGHT_IN]->(:Event {...})\nRETURN c.name", "Aragorn, Gandalf, Théoden",
             "The Rohirrim are missing."),
            (6.8, "Pruned schema: right in 3 of 3 runs", MOSS, CARD,
             "MATCH (f:Character|Group)\n  -[:FOUGHT_IN]->(:Event {...})\nRETURN f.name",
             "Aragorn, Gandalf, Théoden, the Rohirrim", "Complete.")]:
        card(s, x, 2.1, 5.9, 3.0, fill=fillc)
        text(s, x + 0.25, 2.25, 5.4, 0.4, h, size=17, bold=True, font=HEAD, color=col)
        code(s, x + 0.25, 2.75, 5.4, 1.15, src, size=14, fill=WHITE)
        text(s, x + 0.25, 4.1, 5.4, 0.9, [[("Answer: ", B), (ans, {})], [(note, {"color": col, "bold": True})]], size=15,
             after=4)
    for i, (h, t) in enumerate([("Cause", "Wrong Cypher: the LLM read “who” as “which character”."),
                                ("Why it's dangerous", "The query is valid and returns rows, so nothing warns the user."),
                                ("What helps", "A short schema: Character|Group is easier to see. 3 runs are no proof.")]):
        x = 0.6 + i * 4.1
        text(s, x, 5.4, 3.85, 1.4, [[(h, {"bold": True, "color": FOREST, "size": 16})], t], size=15, after=4)

    # 11. Indexing
    qs = [str(i) for i in range(1, 17)]
    rec = index_values(index)
    before, after = [rec[q][0] for q in qs], [rec[q][1] for q in qs]
    drop = 1 - sum(after) / sum(before)
    s = d.slide(f"Indexes cut the database work by {drop:.0%}",
                "[Part B speaker · 50 s] Performance, part one: indexes. We created range indexes on the name of every "
                f"label and compared the plans with PROFILE. Over the 16 test queries the database hits fall from "
                f"{sum(before):,} to {sum(after):,}. The best case is question 5, from 268 hits to 4. Questions 12 and 13 "
                "don't improve, because they list a whole class instead of looking up a name. The time stays at about one "
                "millisecond, because our graph is still small; the gain would show on a larger one. And an index only "
                "helps when the query has a label, so the prompt tells the LLM to always write one.\n\n[If asked about 1,520 to "
                "723 (-52%): that total in results/index_profile.md also counts Q16b, an extra query without a label, "
                "which no index can help.]")
    bar_chart(s, 0.5, 1.4, 8.3, 5.35, [f"Q{q}" for q in qs], [("Without index", before, "B9C4BE"), ("With index", after, FOREST)],
              "Database hits per test query (PROFILE)", gap=35, label_size=9)
    stat(s, 9.1, 1.55, 3.6, f"{sum(before):,} → {sum(after):,}", "database hits, 16 queries", size=26, h=1.35)
    bullets(s, 9.1, 3.2, 3.6, 3.6, [
        [("Best: Q5, ", B), (f"{rec['5'][0]} → {rec['5'][1]} hits", {})],
        [("No gain: Q12 and Q13 ", B), ("list a class and look up no name", {})],
        [("Time: about 1 ms ", B), ("before and after, as the graph is small", {})],
        [("A label is needed: ", B), ("without it, the index is not used", {})]], size=15, after=9)

    # 12. Schema pruning
    def pc(key, k=0):
        return p["pruned", key][k] / p["full", key][k] - 1
    s = d.slide(f"Schema pruning halves the tokens per question",
                f"[Part C speaker · 60 s] Part two: schema pruning. We ran every question three times with the full schema "
                f"and three times with the pruned one, {p['n']} runs in total. The schema shrinks by "
                f"{-pc('schema_tokens'):.0%}, and all the tokens of a question by {-pc('total_tokens'):.0%}. A typical "
                f"question is also about {-pc('total_seconds', 1):.0%} faster. We use the median here because Gemini's "
                "speed varies a lot and a few very slow calls would make pruning look better than it is. And quality did "
                "not suffer: 48 of 48 runs were right, against 46 of 48 with the full schema.\n\n[If asked: tokens are "
                "estimated with tiktoken because Colab doesn't report them. The averages are "
                f"{p['full', 'total_seconds'][0]:.1f} s and {p['pruned', 'total_seconds'][0]:.1f} s. We removed the "
                "waiting time of 4 runs in which Gemini gave no reply. 4 of the 16 queries were not written faster.]")
    keys = ["schema_tokens", "prompt_tokens", "total_tokens"]
    bar_chart(s, 0.5, 1.4, 7.4, 5.0, ["Schema", "Query prompt", "Whole question"],
              [("Full schema", [round(p["full", k][0]) for k in keys], "B9C4BE"),
               ("Pruned schema", [round(p["pruned", k][0]) for k in keys], FOREST)],
              "Tokens per question (estimated, mean of 16)", gap=55)
    text(s, 0.6, 6.5, 7.3, 0.35, f"16 questions × 2 schemas × 3 runs = {p['n']} runs", size=13, color=MUTED)
    stat(s, 8.3, 1.55, 4.4, f"{pc('schema_tokens'):.0%}".replace("-", "−"), "schema tokens", h=1.5)
    stat(s, 8.3, 3.25, 4.4, f"{p['full', 'total_seconds'][1]:.1f} s → {p['pruned', 'total_seconds'][1]:.1f} s",
         f"median answer time ({pc('total_seconds', 1):.0%})".replace("-", "−"), size=28, h=1.5)
    stat(s, 8.3, 4.95, 4.4, f"{p['full', 'correct']} → {p['pruned', 'correct']}", "correct runs, out of 48", size=34, h=1.5)

    # 13. Conclusion
    s = d.slide("What we learned",
                "[Any speaker · 45 s] To sum up. The rules find facts that nobody wrote. Wikidata adds facts that we did "
                "not have, and the chatbot always says which is which. And a smaller schema is cheaper and did not cost "
                "us accuracy. There are limits: we tested 16 questions that we knew, with one model, and our rules ignore "
                "time. The next step would be new questions, written by someone who hasn't seen the prompt. Thank you. "
                "We're happy to take questions.", dark=True)
    ring(s, 12.95, 6.95, 3.4, width=8, alpha=55)
    for i, (h, t) in enumerate([
            ("Rules create knowledge", "109 relationships from 3 rules, two of them chained"),
            ("Provenance keeps it honest", "Explicit, inferred and Wikidata facts are never mixed up"),
            ("Less schema is enough", "Half the tokens, and no loss of accuracy in 48 runs")]):
        y = 1.6 + i * 1.35
        circle(s, 0.6, y + 0.08, 0.6, str(i + 1))
        text(s, 1.5, y, 5.4, 1.2, [[(h, {"bold": True, "font": HEAD, "size": 20, "color": WHITE})], t], size=15,
             color=PALE, after=4)
    card(s, 7.4, 1.6, 5.3, 3.1, fill="2C4A3C")
    text(s, 7.7, 1.8, 4.7, 0.4, "Limits and next steps", size=18, bold=True, font=HEAD, color="E3BE4F")
    b = bullets(s, 7.7, 2.4, 4.7, 2.2, ["We knew the 16 questions: test with new ones next",
                                        "One model, and estimated token counts",
                                        "Rules ignore time: Boromir stays a companion after his death"], size=16)
    for para in b.text_frame.paragraphs:
        for r in para.runs:
            r.font.color.rgb = rgb(PALE)
    text(s, 0.6, 6.0, 8, 0.5, "Thank you. Questions?", size=24, bold=True, font=HEAD, color=WHITE)

    d.prs.save(OUT)
    print("Wrote", OUT.name, len(d.prs.slides), "slides")
    lines = ["# Speaker notes: final presentation", "",
             "About 10 minutes with the live demo. Text in [brackets] is not read out. The same notes are in the "
             "PowerPoint file.", ""]
    for i, (t, n) in enumerate(d.notes, 1):
        lines += [f"## {i}. {t}", "", n, ""]
    (HERE / "speaker_notes_v4.md").write_text("\n".join(lines), encoding="utf-8")


def index_values(index):
    """{question id: (db hits before, db hits after)}"""
    out = {}
    for q, v in index.items():
        if isinstance(v, dict) and "before" in v:
            out[q] = tuple(v[k]["db_hits"] if isinstance(v[k], dict) else v[k] for k in ("before", "after"))
    return out


if __name__ == "__main__":
    build()
