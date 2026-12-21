"""Convert slides/LOTR_KG_final_presentation.pptx to PDF without PowerPoint (needs Google Chrome).

Draws the shapes that build_slides_v4.py uses (text, boxes, lines, pictures, tables, bar charts) as HTML and prints
it with headless Chrome. It also reports text that does not fit in its box. PowerPoint's own export
(File > Export > PDF) works as well.

Usage: python slides/export_pdf.py
"""
import base64
import html
import re
import subprocess
import tempfile
from pathlib import Path

from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn

HERE = Path(__file__).resolve().parent
SRC = HERE / "LOTR_KG_final_presentation.pptx"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
IN = 914400 / 96          # EMU per CSS pixel
PT = 96 / 72              # CSS pixels per point


def px(v):
    return (v or 0) / IN


def paragraphs(tf):
    out = []
    for p in tf.paragraphs:
        ppr = p._p.pPr
        bullet = ppr is not None and ppr.find(qn("a:buChar")) is not None
        align = {2: "center", 3: "right"}.get(p.alignment, "left")
        style = f"text-align:{align};margin:0 0 {p.space_after.pt * PT if p.space_after is not None else 0:.2f}px 0;"
        if bullet:
            style += f"padding-left:{px(int(ppr.get('marL'))):.1f}px;position:relative;"
        runs = ""
        for r in p.runs:
            f = r.font
            runs += (f"<span style=\"font-family:'{f.name}';font-size:{f.size.pt * PT:.2f}px;color:#{f.color.rgb};"
                     f"font-weight:{700 if f.bold else 400};font-style:{'italic' if f.italic else 'normal'}\">"
                     f"{html.escape(r.text)}</span>")
        if bullet:
            size, col = p.runs[0].font.size.pt * PT, p.runs[0].font.color.rgb
            runs = f"<span style='position:absolute;left:0;font:{size:.1f}px Arial;color:#{col}'>•</span>" + runs
        out.append(f"<p style='{style}'>{runs or '&nbsp;'}</p>")
    return "".join(out)


def text_layer(shape):
    tf = shape.text_frame
    if not tf.text.strip():
        return ""
    just = {3: "center", 4: "flex-end"}.get(tf.vertical_anchor, "flex-start")
    pad = " ".join(f"{px(v):.1f}px" for v in (tf.margin_top, tf.margin_right, tf.margin_bottom, tf.margin_left))
    return (f"<div class='t' data-n='{html.escape(shape.name)}' style='justify-content:{just};padding:{pad}'>"
            f"<div>{paragraphs(tf)}</div></div>")


def frame(shape, inner, extra=""):
    return (f"<div class='s' style='left:{px(shape.left):.2f}px;top:{px(shape.top):.2f}px;width:{px(shape.width):.2f}px;"
            f"height:{px(shape.height):.2f}px;{extra}'>{inner}</div>")


def autoshape(shape):
    if shape.name == "Ring":
        w, sw = px(shape.width), shape.line.width.pt * PT
        stops = "".join(f"<stop offset='{int(g.get('pos')) / 1000}%' stop-color='#{g[0].get('val')}' stop-opacity="
                        f"'{int(g[0][0].get('val')) / 100000}'/>" for g in shape._element.iter(qn("a:gs")))
        gid = f"g{shape.shape_id}{int(w)}"
        return frame(shape, f"<svg width='{w}' height='{w}' style='overflow:visible'><defs><linearGradient id='{gid}' x1='0' "
                            f"y1='0' x2='1' y2='1'>{stops}</linearGradient></defs><circle cx='{w / 2}' cy='{w / 2}' "
                            f"r='{w / 2}' fill='none' stroke='url(#{gid})' stroke-width='{sw}'/></svg>")
    css = ""
    if shape.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
        css = f"background:#{shape.fill.fore_color.rgb};"
        geom = shape._element.spPr.find(qn("a:prstGeom")).get("prst")
        if geom == "ellipse":
            css += "border-radius:50%;"
        elif geom == "roundRect":
            css += f"border-radius:{shape.adjustments[0] * min(px(shape.width), px(shape.height)):.1f}px;"
        if shape.line.fill.type == 1:
            w = shape.line.width.pt * PT
            css += f"box-shadow:0 0 0 {w / 2:.2f}px #{shape.line.color.rgb}, inset 0 0 0 {w / 2:.2f}px #{shape.line.color.rgb};"
    return frame(shape, text_layer(shape), css)


def connector(c):
    x1, y1, x2, y2 = (px(v) for v in (c.begin_x, c.begin_y, c.end_x, c.end_y))
    ln, col, w = c.line._get_or_add_ln(), c.line.color.rgb, c.line.width.pt * PT
    dash = f"stroke-dasharray='{4 * w} {3 * w}'" if ln.find(qn("a:prstDash")) is not None else ""
    head = ""
    if ln.find(qn("a:tailEnd")) is not None:
        d = max(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5, 0.01)
        ux, uy, s = (x2 - x1) / d, (y2 - y1) / d, 3.2 * w
        bx, by = x2 - ux * s, y2 - uy * s
        head = (f"<polygon fill='#{col}' points='{x2},{y2} {bx - uy * s / 2},{by + ux * s / 2} "
                f"{bx + uy * s / 2},{by - ux * s / 2}'/>")
        x2, y2 = bx, by
    return (f"<svg class='s' style='left:0;top:0;width:1280px;height:720px'><line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' "
            f"stroke='#{col}' stroke-width='{w}' {dash}/>{head}</svg>")


def table(shape):
    t, rows = shape.table, ""
    for r in t.rows:
        cells = "".join(
            f"<td style='background:#{c.fill.fore_color.rgb};padding:{px(c.margin_top):.1f}px {px(c.margin_left):.1f}px'>"
            f"{paragraphs(c.text_frame)}</td>" for c in r.cells)
        rows += f"<tr style='height:{px(r.height):.2f}px'>{cells}</tr>"
    cols = "".join(f"<col style='width:{px(c.width):.2f}px'>" for c in t.columns)
    return frame(shape, f"<table class='tb' style='width:{px(shape.width):.1f}px'><colgroup>{cols}</colgroup>{rows}</table>")


def chart(shape):
    ch, w, h = shape.chart, px(shape.width), px(shape.height)
    plot = ch.plots[0]
    cats, series = list(plot.categories), list(plot.series)
    cols = [s.format.fill.fore_color.rgb for s in series]
    lab = plot.data_labels.font.size.pt * PT
    top, bottom = 40, 62 if ch.has_legend else 14
    vmax = max(max(s.values) for s in series)
    out = [f"<text x='{w / 2}' y='22' text-anchor='middle' font-weight='700' font-size='{14 * PT}'>"
           f"{html.escape(ch.chart_title.text_frame.text)}</text>"]
    horizontal = ch.chart_type == XL_CHART_TYPE.BAR_CLUSTERED
    x0, x1, y0, y1 = (100 if horizontal else 12), w - (40 if horizontal else 12), top, h - bottom
    slot = (y1 - y0 if horizontal else x1 - x0) / len(cats)
    bar = slot / (len(series) * 1.0 + plot.gap_width / 100)
    for i, cat in enumerate(cats):
        a = (y0 if horizontal else x0) + i * slot + (slot - bar * len(series)) / 2
        for k, s in enumerate(series):
            v, p = s.values[i], a + k * bar
            if horizontal:
                n = (x1 - x0) * v / vmax
                out.append(f"<rect x='{x0}' y='{p}' width='{n}' height='{bar * 0.95}' fill='#{cols[k]}'/>"
                           f"<text x='{x0 + n + 6}' y='{p + bar / 2 + lab * 0.35}' font-size='{lab}'>{v:,.0f}</text>")
            else:
                n = (y1 - y0 - 22) * v / vmax
                out.append(f"<rect x='{p}' y='{y1 - n}' width='{bar * 0.95}' height='{n}' fill='#{cols[k]}'/><text "
                           f"x='{p + bar * 0.475}' y='{y1 - n - 5}' text-anchor='middle' font-size='{lab}'>{v:,.0f}</text>")
        mid = a + bar * len(series) / 2
        out.append(f"<text x='{x0 - 8}' y='{mid + 5}' text-anchor='end' font-size='16'>{cat}</text>" if horizontal else
                   f"<text x='{mid}' y='{y1 + 20}' text-anchor='middle' font-size='16'>{cat}</text>")
    out.append(f"<line x1='{x0}' y1='{y0 if horizontal else y1}' x2='{x0 if horizontal else x1}' y2='{y1}' stroke='#C9D2CD'/>")
    if ch.has_legend:
        x = w / 2 - 150
        for s, c in zip(series, cols):
            out.append(f"<rect x='{x}' y='{h - 24}' width='12' height='12' fill='#{c}'/>"
                       f"<text x='{x + 18}' y='{h - 13}' font-size='16'>{html.escape(s.name)}</text>")
            x += 165
    return frame(shape, f"<svg width='{w}' height='{h}' font-family='Arial' fill='#1E1E1E'>{''.join(out)}</svg>")


def picture(shape):
    data = base64.b64encode(shape.image.blob).decode()
    return frame(shape, f"<img src='data:{shape.image.content_type};base64,{data}' style='width:100%;height:100%'>")


def main():
    slides = ""
    for s in Presentation(SRC).slides:
        body = ""
        for sh in s.shapes:
            if sh.has_chart if hasattr(sh, "has_chart") else False:
                body += chart(sh)
            elif getattr(sh, "has_table", False) and sh.has_table:
                body += table(sh)
            elif sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                body += picture(sh)
            elif sh.shape_type == MSO_SHAPE_TYPE.LINE:
                body += connector(sh)
            else:
                body += autoshape(sh)
        slides += f"<section style='background:#{s.background.fill.fore_color.rgb}'>{body}</section>"
    check = """<script>addEventListener('load',()=>{const o=[];document.querySelectorAll('section').forEach((s,i)=>{
      s.querySelectorAll('.t').forEach(t=>{const c=t.firstChild,cs=getComputedStyle(t);
        const last=c.lastElementChild?parseFloat(getComputedStyle(c.lastElementChild).marginBottom):0;
        const need=c.getBoundingClientRect().height-last+parseFloat(cs.paddingTop)+parseFloat(cs.paddingBottom);
        if(need>t.clientHeight+1||c.scrollWidth>c.clientWidth+1)o.push(`slide ${i+1} ${t.dataset.n}: needs ${Math.round(need)} of ${t.clientHeight} px: ${t.innerText.slice(0,50).replace(/\\n/g,' / ')}`)});
      s.querySelectorAll('.tb').forEach(t=>{if(t.offsetHeight>t.parentElement.clientHeight+2)o.push(`slide ${i+1} table: ${t.offsetHeight} of ${t.parentElement.clientHeight} px`)})});
      const d=document.createElement('pre');d.id='report';d.style.display='none';d.textContent=o.join('\\n')||'all text fits';document.body.append(d)})</script>"""
    page = f"""<!doctype html><meta charset=utf-8><title>The Lord of the Rings: a full-scale GraphRAG system</title><style>
      @page{{size:1280px 720px;margin:0}} *{{box-sizing:border-box}} body{{margin:0;-webkit-print-color-adjust:exact}}
      section{{position:relative;width:1280px;height:720px;overflow:hidden;break-after:page}} section:last-of-type{{break-after:auto}}
      .s{{position:absolute}} .t{{position:absolute;inset:0;display:flex;flex-direction:column;white-space:pre-wrap}}
      .t>div{{width:100%}} p{{white-space:pre-wrap}} .tb{{border-collapse:collapse;table-layout:fixed}} td{{vertical-align:middle}}
      </style>{slides}{check}"""
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "deck.html"
        f.write_text(page, encoding="utf-8")
        base = [CHROME, "--headless=new", f"--user-data-dir={tmp}/profile", "--no-first-run", "--disable-gpu"]
        out = SRC.with_suffix(".pdf")
        subprocess.run(base + ["--no-pdf-header-footer", f"--print-to-pdf={out}", f.as_uri()], capture_output=True, timeout=50)
        dom = subprocess.run(base + ["--dump-dom", f.as_uri()], capture_output=True, text=True, timeout=50).stdout
    m = re.search(r'<pre id="report"[^>]*>(.*?)</pre>', dom, re.S)
    print(html.unescape(m.group(1)) if m else "no text check")
    print("Wrote", out.name)


if __name__ == "__main__":
    main()
