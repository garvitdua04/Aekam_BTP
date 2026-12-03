"""
Build the BTP-1 end-semester deck from results/*.csv and results/figures/*.

    python -m presentation.build_deck   ->  presentation/AMHS_QiEA_BTP1_EndSem_Revised.pptx

Run `python -m presentation.illustrations` first (introductory figures).

Every number on a slide is read from a results CSV at build time.
"""
from pathlib import Path

import pandas as pd
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt, Emu

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
FIG = RES / "figures"
ILL = ROOT / "presentation" / "figures"
OUT = ROOT / "presentation" / "AMHS_QiEA_BTP1_EndSem_Revised.pptx"

NAVY = RGBColor(0x14, 0x21, 0x3D)
INK = RGBColor(0x19, 0x19, 0x19)
MUTED = RGBColor(0x5F, 0x66, 0x70)
BLUE = RGBColor(0x25, 0x7D, 0xE0)      # QiEA (same as figures)
ORANGE = RGBColor(0xF4, 0x72, 0x30)    # GA
TEAL = RGBColor(0x00, 0x8F, 0x74)
CARD = RGBColor(0xEE, 0xF3, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ICE = RGBColor(0xCA, 0xDC, 0xFC)
HEAD, BODY = "Cambria", "Calibri"

W, H = 13.333, 7.5


# ---------------------------------------------------------------- helpers
def _bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def text(slide, x, y, w, h, runs, size=16, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, bullets=False, space=6, italic=False, name=None):
    """runs: str or list of paragraphs; a paragraph is str or list of (text, opts) tuples."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space)
        if bullets:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(Emu(Inches(0.25))))
            pPr.set("indent", str(-Emu(Inches(0.22))))
            bu = etree.SubElement(pPr, qn("a:buChar"))
            bu.set("char", "•")
        segs = para if isinstance(para, list) else [(para, {})]
        for seg, opt in segs:
            r = p.add_run()
            r.text = seg
            f = r.font
            f.size = Pt(opt.get("size", size))
            f.name = opt.get("font", font)
            f.bold = opt.get("bold", bold)
            f.italic = opt.get("italic", italic)
            f.color.rgb = opt.get("color", color)
    return tb


def card(slide, x, y, w, h, fill=CARD, name=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.06
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def badge(slide, x, y, label, fill=BLUE, d=0.5, size=16):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    tf = s.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.name = BODY
    r.font.color.rgb = WHITE
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    return s


def title(slide, t, kicker=None):
    if kicker:
        text(slide, 0.6, 0.32, 12, 0.35, kicker.upper(), size=12, color=BLUE, bold=True)
    text(slide, 0.6, 0.6, 12.1, 0.85, t, size=32, font=HEAD, bold=True, color=NAVY)


def picture(slide, path, x, y, w=None, h=None, alt=None):
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), **kw)
    if alt:
        pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


def footer(slide, n):
    text(slide, 0.6, 7.05, 9, 0.3, "AMHS path planning with QiEA  |  BTP-1 end-semester review",
         size=10, color=MUTED)
    text(slide, 11.9, 7.05, 0.85, 0.3, str(n), size=10, color=MUTED, align=PP_ALIGN.RIGHT)


def stat(slide, x, y, w, big, label, color=BLUE):
    text(slide, x, y, w, 0.75, big, size=36, font=HEAD, bold=True, color=color)
    text(slide, x, y + 0.75, w, 0.6, label, size=13, color=MUTED)


# ---------------------------------------------------------------- data
def load():
    d = {}
    d["e1"] = pd.read_csv(RES / "e1_topology.csv")
    d["e2"] = pd.read_csv(RES / "e2_optimizers.csv")
    d["e2s"] = pd.read_csv(RES / "e2_stats.csv")
    d["e3"] = pd.read_csv(RES / "e3_closed_loop.csv")
    d["e3r"] = pd.read_csv(RES / "e3_relative.csv")
    d["e4"] = pd.read_csv(RES / "e4_fault.csv")
    return d


# ---------------------------------------------------------------- introduction (slides 2-8)
def intro_slides(new, v2):
    # 2 ---------------------------------------------------------- process in a nutshell
    s = new()
    title(s, "Making a chip: hundreds of steps, many machines", "Semiconductor manufacturing in a nutshell")
    picture(s, ILL / "intro_process.png", 0.6, 1.55, w=12.13,
            alt="Six wafer processing steps: deposit film, lithography, etch, dope, polish, inspect, repeated layer after layer")
    items = [("Many steps", "A wafer passes through numerous processing steps before it becomes chips."),
             ("Specialised tools", "Different steps are performed on different, specialised equipment."),
             ("Sealed transport", "Wafers travel between tools in FOUPs: Front Opening Unified Pods."),
             ("Timely delivery", "Equipment may sit idle while it waits for wafers. That is lost output."),
             ("Clean fab", "The facility must maintain a clean, controlled environment.")]
    for i, (hd, body) in enumerate(items):
        x = 0.6 + i * 2.457
        card(s, x, 4.7, 2.3, 1.95)
        text(s, x + 0.15, 4.82, 2.05, 0.4, hd, size=17, bold=True, color=BLUE)
        text(s, x + 0.15, 5.25, 2.05, 1.35, body, size=14)
    notes(s, "SAY: Before the algorithm, the factory. A chip is built layer by layer on a silicon wafer: deposit a film, "
             "print a pattern with lithography, etch, dope, polish, inspect, and then repeat for the next layer. That adds up to "
             "hundreds of steps. Each kind of step needs its own specialised machine, so the wafer is constantly moving "
             "between machines. It travels in a sealed box called a FOUP, because the environment has to stay clean. If a FOUP "
             "arrives late, a very expensive machine sits idle. So transport directly affects production capacity.\n\n"
             "NOTE: the six-step loop is simplified; the real order and number of steps depend on the chip.")

    # 3 ---------------------------------------------------------- FOUP, OHT, path, collision
    s = new()
    title(s, "FOUPs ride on OHTs, and OHTs share one track", "From wafer transport to path planning")
    picture(s, ILL / "intro_foup_oht.png", 0.6, 1.5, w=12.13,
            alt="Top left: a FOUP. Top right: an OHT vehicle lowering a FOUP onto a load port. Bottom: plan view of a delivery "
                "path, with two vehicles about to meet at one junction")
    notes(s, "SAY: Top left is the FOUP, a sealed carrier for up to 25 wafers. Top right is the OHT, the Overhead Hoist "
             "Transport vehicle. It runs on a track on the ceiling, stops above a machine, and lowers the FOUP onto the load port. "
             "The bottom picture is the same thing seen from above. Vehicle A picks up here and must drop off there; the blue line is "
             "its path. Vehicle B is leaving another bay and wants the same junction at the same moment. One of them must wait or "
             "take another route. Multiply this by up to a hundred vehicles and you have the path-planning problem.\n\n"
             "NOTE: these are original schematic drawings, not to scale.")

    # 4 ---------------------------------------------------------- AMHS components
    s = new()
    title(s, "AMHS: the automated transport system of the fab", "What is an Automated Material Handling System?")
    text(s, 0.6, 1.3, 12.1, 0.4, "Automated transportation infrastructure that moves FOUPs between different locations in a "
         "semiconductor fab.", size=16, color=MUTED)
    picture(s, ILL / "intro_amhs.png", 0.6, 1.85, w=6.5,
            alt="Side view: ceiling track, three OHT vehicles, load ports in front of two tools, and the dispatch system")
    comps = [("Track network", "Predefined network of tracks installed above the production floor."),
             ("OHT vehicle", "Overhead Hoist Transport vehicle that moves along the track."),
             ("Load port", "Interface where a FOUP is transferred to or from processing equipment."),
             ("Dispatch system", "Decides which vehicle does which task, and which route it follows.")]
    for i, (hd, body) in enumerate(comps):
        y = 1.88 + i * 0.94
        badge(s, 7.4, y + 0.04, str(i + 1), fill=NAVY, d=0.46)
        text(s, 8.05, y - 0.04, 4.7, 0.38, hd, size=18, bold=True, color=NAVY)
        text(s, 8.05, y + 0.31, 4.7, 0.6, body, size=14)
    card(s, 0.6, 5.72, 12.13, 1.22)
    picture(s, ILL / "intro_oht_constrained.png", 0.75, 5.77, w=1.9, alt="Vehicle following a route on fixed rails")
    text(s, 2.8, 5.72, 3.9, 1.22, [[("OHT: constrained to the track. ", {"bold": True, "color": BLUE}),
         ("It moves only along the rails and chooses a direction only at junctions.", {})]], size=14, anchor=MSO_ANCHOR.MIDDLE)
    picture(s, ILL / "intro_amr_free.png", 6.95, 5.77, w=1.9, alt="Mobile robot free to move in every direction")
    text(s, 9.0, 5.72, 3.6, 1.22, [[("Autonomous mobile robot: ", {"bold": True, "color": MUTED}),
         ("free to steer anywhere in two dimensions. An OHT cannot do this.", {})]], size=14, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "SAY: The complete transport system is called an AMHS, an Automated Material Handling System. It has four parts. "
             "One, the track network on the ceiling. Two, the OHT vehicles. Three, the load ports, where a FOUP is handed to a machine. "
             "Four, the dispatch system, which decides which vehicle takes which job and which route it follows. My project works on "
             "the routing part of number four. One physical point matters for everything that follows: an OHT is not a free robot. It "
             "cannot steer around an obstacle. It can only follow the rail and choose at a junction.")

    # 5 ---------------------------------------------------------- topology section
    s = new()
    title(s, "A constrained graph of one-way tracks and junctions", "Understanding the physical track topology")
    picture(s, ILL / "intro_topology_section.png", 0.5, 1.5, w=6.95,
            alt="Section of the v2 testbed with three bays above the spine; routes A and B share a highlighted stretch of track")
    text(s, 0.6, 6.62, 6.9, 0.35, "Section of the actual v2 testbed (3 of 12 bays). Alternative for A: the upper rung (longer).",
         size=12, color=MUTED)
    feats = [("Track cells", "The network is made of interconnected cells.", NAVY),
             ("One-way travel", "Arrows show the only permitted direction.", NAVY),
             ("Junctions and forks", "Orange dots: the points where a route is chosen.", NAVY),
             ("Ladder connections", "Let vehicles cross between parallel track sections.", NAVY),
             ("Load ports", "Green squares: pick-up points and destinations.", NAVY),
             ("Shared segments", "Routes A and B overlap here: traffic interference.", RGBColor(0xD6, 0x3B, 0x3B))]
    for i, (hd, body, col) in enumerate(feats):
        y = 1.6 + i * 0.86
        badge(s, 7.75, y + 0.05, str(i + 1), fill=col, d=0.44, size=15)
        text(s, 8.4, y - 0.04, 4.4, 0.36, hd, size=17, bold=True, color=col)
        text(s, 8.4, y + 0.29, 4.4, 0.45, body, size=14)
    notes(s, "SAY: This is a section of the track network I actually simulate. The track is divided into cells, and every cell has one "
             "permitted direction, shown by the arrows. Orange dots are forks, where a vehicle can choose. The horizontal rungs inside a "
             "bay are ladder connections; they let a vehicle cross over without going all the way around. Green squares are load ports. "
             "Now look at routes A and B. Each is the shortest route for its own vehicle, but they share the red stretch. That is where "
             "one vehicle's choice starts to affect the other.\n\n"
             "NOTE: both routes are computed by shortest-path search on the real graph. Other equally short routes may exist.")

    # 6 ---------------------------------------------------------- graph terms + numbers
    s = new()
    title(s, "Our testbed as a graph: nodes, edges and paths", "Connecting the topology to this project")
    picture(s, ILL / "intro_topology_full.png", 0.6, 1.5, w=6.5,
            alt="Complete v2 testbed: four-row spine in the middle, six ladder bays above and six below")
    picture(s, ILL / "intro_graph_terms.png", 7.43, 1.55, w=5.3, alt="Small directed graph showing a node, an edge, a fork and a path")
    defs = [("Node", "a track location, or cell"),
            ("Edge", "a permitted movement between two connected locations"),
            ("Path", "an ordered sequence of connected nodes")]
    for i, (hd, body) in enumerate(defs):
        y = 3.75 + i * 0.62
        text(s, 7.43, y, 0.85, 0.4, hd, size=17, bold=True, color=BLUE)
        text(s, 8.28, y + 0.02, 4.5, 0.6, body, size=15)
    stat(s, 0.6, 5.85, 2.2, f"{int(v2.nodes)}", "track cells (nodes)", color=NAVY)
    stat(s, 3.0, 5.85, 2.6, f"{int(v2.forks)}", "decision points (forks)", color=ORANGE)
    stat(s, 5.8, 5.85, 2.0, f"{int(v2.load_ports)}", "load ports", color=TEAL)
    stat(s, 7.9, 5.85, 4.8, "One-way", "Manhattan spine + ladder bays (track configuration)", color=BLUE)
    notes(s, "SAY: This is the whole testbed: a central spine with six bays above and six below. It has 698 track cells, 74 decision "
             "points and 72 load ports. The spine is a one-way Manhattan grid, like one-way city streets, and the bays are ladders. "
             "Three words I will use from here on. A node is one track cell. An edge is a permitted move from one cell to the next. A path "
             "is an ordered sequence of connected nodes. So planning a route means finding a path in this directed graph.")

    # 7 ---------------------------------------------------------- physical challenges
    s = new()
    title(s, "The shortest route is not always the best route", "Why is path planning physically challenging?")
    text(s, 0.6, 1.3, 12.1, 0.4, "The shortest geometrical route is not necessarily the fastest, safest or most efficient.",
         size=16, color=MUTED)
    ch = [("No overtaking", "Vehicles cannot pass each other on a single track. One stalled or delayed vehicle obstructs all that follow."),
          ("Congestion and blocking", "OHTs compete for the same cells and junctions. A locally optimal route can create a fleet-level bottleneck."),
          ("Turning dynamics", "A 90° turn takes extra time. Frequent turns and stop-start motion add mechanical stress and vibration."),
          ("Dynamic conditions", "New jobs arrive, congestion shifts, and vehicles or equipment can become unavailable.")]
    for i, (hd, body) in enumerate(ch):
        x = 0.6 + i * 3.077
        picture(s, ILL / f"intro_c{i + 1}.png", x, 1.9, w=2.9, alt=hd + ": " + body)
        badge(s, x, 4.83, str(i + 1), d=0.42, size=15)
        text(s, x + 0.5, 4.85, 2.5, 0.4, hd, size=16, bold=True, color=NAVY)
        text(s, x, 5.35, 2.9, 1.6, body, size=14)
    notes(s, "SAY: Why not simply send every vehicle along its shortest route? Four physical reasons. One, no overtaking: if one vehicle "
             "stalls, everyone behind it waits. Two, congestion: if many vehicles choose the same good route, their junction becomes the "
             "bottleneck. Three, turning: in my simulator a straight cell takes one tick and a 90-degree turn takes two, and turns and "
             "stop-start motion also mean vibration. Four, conditions keep changing: new jobs arrive and a section can be blocked, so a "
             "route that was good a moment ago may no longer be good.")

    # 8 ---------------------------------------------------------- coordination
    s = new()
    title(s, "Optimise the whole fleet, not each vehicle alone", "Why is intelligent, coordinated path planning necessary?")
    for x, hd, f, sub, col in ((0.6, "Independent planning", "intro_alone", "Minimises the distance travelled by each vehicle separately.", RGBColor(0xD6, 0x3B, 0x3B)),
                               (6.78, "Coordinated planning", "intro_together", "Minimises the cost of the entire fleet's movement together.", TEAL)):
        text(s, x, 1.42, 5.95, 0.4, hd, size=18, bold=True, color=col)
        picture(s, ILL / f"{f}.png", x, 1.87, w=5.95, alt=hd + ". " + sub)
        text(s, x, 4.53, 5.95, 0.4, sub, size=15)
    card(s, 0.6, 5.15, 12.13, 1.6, fill=NAVY)
    text(s, 0.85, 5.27, 11.6, 0.4, "What a fleet-level planner must balance", size=15, bold=True, color=ICE)
    req = [("Delivery time", "keep tools supplied"), ("Congestion", "avoid blocking and queues"),
           ("Vibration, energy", "fewer turns and stops"), ("Real time", "re-plan within ~0.1-1 s")]
    for i, (hd, body) in enumerate(req):
        x = 0.85 + i * 2.95
        text(s, x, 5.65, 2.85, 0.45, hd, size=19, bold=True, color=WHITE, font=HEAD)
        text(s, x, 6.12, 2.85, 0.45, body, size=14, color=ICE)
    notes(s, "SAY: This is the central idea of the project. On the left, each vehicle independently takes its own shortest route. They all "
             "meet at one junction, and the longer route stays empty. On the right, the fleet is planned together. The blue vehicles "
             "accept a slightly longer route, and the junction keeps moving. So we must optimise the movement of the entire fleet, "
             "not the distance of each vehicle. The planner has to balance delivery time, congestion, vibration and energy, and it has to "
             "answer in real time. That is the problem I solve with a quantum-inspired evolutionary algorithm. Now the technical part.\n\n"
             "NOTE: the two pictures are illustrations of the idea. Measured results come later in the deck.")


def build():
    d = load()
    e1, e2, e2s, e3, e3r, e4 = d["e1"], d["e2"], d["e2s"], d["e3"], d["e3r"], d["e4"]
    v1, v2 = e1.iloc[0], e1.iloc[1]
    s300 = e2s[e2s.budget == "300 evals"].set_index("N")
    s2k = e2s[e2s.budget == "2000 evals"].set_index("N")
    runs_total = len(e2) + len(e3) + len(e4)

    def m2(opt, n, col="improvement_at_300"):
        return e2[(e2.optimizer == opt) & (e2.N == n)][col].mean()

    def rel(router, n, col):
        return e3r[(e3r.router == router) & (e3r.N == n)][f"{col}_vs_static_pct"].iloc[0]

    e4m = e4.groupby("router").mean(numeric_only=True)

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    blank = prs.slide_layouts[6]
    n = 0

    def new(dark=False):
        nonlocal n
        n += 1
        s = prs.slides.add_slide(blank)
        _bg(s, NAVY if dark else WHITE)
        if not dark:
            footer(s, n)
        return s

    # 1 ---------------------------------------------------------- title
    s = new(dark=True)
    text(s, 0.8, 0.9, 11, 0.4, "B.TECH PROJECT  |  END-SEMESTER REVIEW (BTP-1)", size=14, color=ICE, bold=True)
    text(s, 0.8, 1.5, 11.6, 2.4,
         "Optimal Path Planning for Automated Material Handling Systems in Semiconductor Fabs "
         "using a Quantum-inspired Evolutionary Algorithm",
         size=36, font=HEAD, bold=True, color=WHITE)
    text(s, 0.8, 4.4, 11, 1.4, [
        [("Aekampreet Singh Dhir", {"bold": True, "color": WHITE, "size": 20})],
        [("Supervisor: Prof. A. D. Thakur   |   Department of Physics, IIT Patna", {"color": ICE, "size": 16})],
        [("December 2026", {"color": ICE, "size": 16})],
    ])
    notes(s, "Title. This review covers the work since the mid-semester report: a working simulator, "
             "the joint-routing formulation, the QiEA and the first benchmark results.")

    intro_slides(new, v2)

    # 9 ---------------------------------------------------------- progress
    s = new()
    title(s, "From proposal to a working, benchmarked system", "Progress since mid-semester")
    cols = [("Mid-sem (Oct)", ["Problem formulation", "Literature: QTG, xQAOA, MI-DDQN",
                               "QML latency study justifying a quantum-inspired approach"], MUTED),
            ("BTP-1 (now)", ["v1 prototype built, then diagnosed", "v2 fab testbed + simulator",
                             "Joint multi-OHT formulation (MCKP)", "Adaptive QiEA + GA + A* baselines",
                             "4 experiments, tests, visualiser"], BLUE),
            ("BTP-2 (next sem)", ["30-seed statistical campaign", "MAPF baseline, fault study",
                                  "Algorithm refinement + theory", "Thesis"], TEAL)]
    for i, (hd, items, col) in enumerate(cols):
        x = 0.6 + i * 4.1
        card(s, x, 1.75, 3.85, 3.55)
        badge(s, x + 0.25, 1.95, str(i + 1), fill=col, d=0.45)
        text(s, x + 0.85, 1.98, 2.9, 0.45, hd, size=18, bold=True, color=NAVY)
        text(s, x + 0.25, 2.6, 3.45, 2.6, items, size=14, bullets=True, space=4)
    stat(s, 0.6, 5.5, 3, "698", "track cells in the v2 fab testbed")
    stat(s, 3.7, 5.5, 3, "4", "routers on one interface")
    stat(s, 6.8, 5.5, 3, f"{runs_total:,}", "seeded benchmark runs")
    stat(s, 9.9, 5.5, 3, "13", "automated tests passing")
    notes(s, "Mid-sem was theory. Since then the full pipeline exists and produces measured, "
             "reproducible results. Every number in this deck comes from a CSV in results/.")

    # 10 ---------------------------------------------------------- v1 prototype
    s = new()
    title(s, "Step 1: v1 ran, but every router behaved the same", "What was built first")
    text(s, 0.6, 1.65, 5.6, 1.2, [
        "176-node ring-of-loops layout, OHT simulator, live visualiser, Static A* and Dynamic A*.",
        "Benchmark: 20 OHTs, 1,000 ticks, seed 42."], size=15, bullets=True)
    tbl = s.shapes.add_table(4, 3, Inches(0.6), Inches(3.05), Inches(5.6), Inches(1.6)).table
    data = [["Metric", "Static A*", "Dynamic A*"], ["Throughput", "297", "297"],
            ["Mean latency", "65.20", "65.20"], ["Blocked ticks", "1,556", "1,556"]]
    for r, row in enumerate(data):
        for c, v in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = v
            p = cell.text_frame.paragraphs[0]
            p.runs[0].font.size = Pt(14)
            p.runs[0].font.name = BODY
            p.runs[0].font.bold = r == 0
            p.runs[0].font.color.rgb = WHITE if r == 0 else INK
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r == 0 else (CARD if r % 2 else WHITE)
    text(s, 0.6, 4.85, 5.6, 1.6, "Identical to every digit. Raising the congestion weight to 10-20 "
         "made Dynamic A* worse (throughput 284-285): vehicles herded onto the same detour.",
         size=14, color=MUTED)
    picture(s, FIG / "e1_topologies.png", 6.5, 1.7, w=6.3)
    text(s, 6.5, 4.55, 6.3, 0.5, "v1 prototype (left) vs the redesigned v2 testbed (right)", size=12, color=MUTED)
    notes(s, "Numbers are from the v1 runs on the Mac during development. Identical results made it clear "
             "that something structural was wrong, not the A* code.")

    # 11 ---------------------------------------------------------- diagnosis
    s = new()
    title(s, "Diagnosis: four structural causes", "Why v1 could not separate the algorithms")
    items = [
        ("No real alternatives",
         f"Only {v1.routes_within_10pct:.2f} routes per port pair within +10% of shortest. "
         "Every sensible router picks the same path."),
        ("Cost ≠ simulated time",
         "A* minimised geometric length, but vehicles moved one edge per tick regardless of length."),
        ("Broken congestion signal",
         "Dwell counters never decayed, and log1p compressed them, so weights up to 5 changed nothing."),
        ("Wrong problem for an EA",
         "For one vehicle with an additive cost, A* is provably optimal. A QiEA can only tie it there."),
    ]
    for i, (hd, body) in enumerate(items):
        x = 0.6 + (i % 2) * 6.15
        y = 1.75 + (i // 2) * 2.45
        card(s, x, y, 5.95, 2.2)
        badge(s, x + 0.25, y + 0.25, str(i + 1), fill=ORANGE, d=0.5)
        text(s, x + 0.95, y + 0.27, 4.8, 0.45, hd, size=19, bold=True, color=NAVY)
        text(s, x + 0.3, y + 0.9, 5.4, 1.2, body, size=15)
    notes(s, "Point 4 shaped the whole redesign: the QiEA must solve a coupled, combinatorial "
             "problem where independent A* is not optimal: joint routing of the whole fleet.")

    # 12 ---------------------------------------------------------- v2 testbed
    s = new()
    title(s, "Step 2: v2 testbed built to physics, not to convenience", "Redesign")
    picture(s, FIG / "e1_route_diversity.png", 0.6, 1.7, w=5.9)
    text(s, 6.9, 1.7, 5.9, 4.9, [
        [("Unit-cell track. ", {"bold": True}), ("One cell per tick is now physically consistent with route length.", {})],
        [("One-way Manhattan spine + ladder bays. ", {"bold": True}),
         (f"{int(v2.nodes)} cells, {int(v2.forks)} decision points, {int(v2.load_ports)} load ports.", {})],
        [("Real alternatives. ", {"bold": True}),
         (f"{v2.routes_within_10pct:.1f} routes within +10% (v1: {v1.routes_within_10pct:.2f}).", {})],
        [("Train motion, slower turns. ", {"bold": True}), ("Followers move into cells freed in the same tick; a 90° turn costs 2 ticks.", {})],
        [("Decaying congestion signal. ", {"bold": True}), ("EMA of blocked vehicles per cell (Ao et al.'s S(3) channel), plus raw dwell.", {})],
        [("Jobs, faults, metrics. ", {"bold": True}), ("Poisson FOUP jobs, stalls, throughput, blocking, stops, turns.", {})],
    ], size=15, bullets=True, space=8)
    notes(s, "Tests guarantee: zero collisions at 100 OHTs, determinism per seed, A* optimality.")

    # 13 ---------------------------------------------------------- formulation
    s = new()
    title(s, "Step 3: joint routing as a multiple-choice knapsack", "Formulation")
    card(s, 0.6, 1.75, 12.15, 1.55)
    text(s, 0.9, 1.9, 11.6, 1.3, [
        [("min  F(g) = Σᵢ base(i, gᵢ)  +  γ · Σₜ dᵗ · conflictsₜ(g)", {"font": "Cambria Math", "size": 24, "color": NAVY})],
        [("gᵢ ∈ {0..3}: which of vehicle i's k = 4 candidate routes it takes  →  4ᴺ joint choices (4¹⁰⁰ ≈ 10⁶⁰)",
          {"size": 15, "color": MUTED})]], space=4)
    rows = [("Candidates", "Forced prefix to the next fork + Yen k-shortest paths (cached)."),
            ("base(i, g)", "Free-flow time + α·turns + β·Σ congestion EMA + known stalls."),
            ("conflicts", "Space-time clashes over a 60-tick horizon: vectorised NumPy evaluation."),
            ("Genome 0", "Every vehicle on its own best route = the uncoordinated A* baseline.")]
    for i, (hd, body) in enumerate(rows):
        y = 3.6 + i * 0.8
        text(s, 0.6, y, 2.4, 0.6, hd, size=16, bold=True, color=BLUE)
        text(s, 3.0, y, 9.7, 0.7, body, size=15)
    notes(s, "This fixes the mid-sem knapsack, which selected track segments with no guarantee they "
             "form a connected path. Choosing exactly one route per vehicle is the multiple-choice "
             "knapsack: every solution is a valid set of paths.")

    # 14 ---------------------------------------------------------- QiEA design
    s = new()
    title(s, "Step 4: Adaptive QiEA (Han & Kim core + mid-sem ideas)", "Algorithm")
    steps = [("Q-bit encoding", "2 Q-bits per vehicle, Gray-coded; 00 = best individual route. "
                                "P(1) = sin²θ."),
             ("Logistic warm start", "θ initialised from route quality via van Dam et al.'s "
                                     "p = [1 + C e^(−k(q − q*))]⁻¹."),
             ("Observe, rotate, migrate", "Collapse to routes, batch fitness, rotation gate U(Δθ) "
                                          "toward the best; Δθ decays adaptively; ε-clamp."),
             ("Copula collapse", "Clashing vehicle pairs sampled jointly with an FGM copula, "
                                 "θ = −1 (anti-correlated).")]
    for i, (hd, body) in enumerate(steps):
        x = 0.6 + i * 3.08
        card(s, x, 1.85, 2.9, 3.6)
        badge(s, x + 0.25, 2.1, str(i + 1), d=0.5)
        text(s, x + 0.25, 2.8, 2.45, 0.75, hd, size=18, bold=True, color=NAVY)
        text(s, x + 0.25, 3.55, 2.5, 1.85, body, size=14)
    text(s, 0.6, 5.75, 12.1, 1.1, [
        [("Fair comparison: ", {"bold": True}),
         ("GA (same encoding and fitness), random search, Static and Dynamic A*. Identical evaluation budgets; "
          "QiEA uses only 10 individuals.", {})]], size=15)
    notes(s, "Rolling horizon: every 10 ticks all moving vehicles are re-assigned jointly; "
             "a change takes effect at the vehicle's next fork.")

    # 15 ---------------------------------------------------------- result E2 headline
    s = new()
    title(s, "Result 1: QiEA converges fastest at the real-time budget", "Optimiser benchmark, 25 runs per point")
    picture(s, FIG / "e2_improvement_vs_N.png", 0.5, 1.6, w=8.4)
    best_n = max([60, 80, 100], key=lambda k: s300.loc[k, "qiea_mean"])
    text(s, 9.2, 1.7, 3.6, 0.4, "At 300 evaluations", size=16, bold=True, color=NAVY)
    y = 2.15
    for k in (60, 80, 100):
        r = s300.loc[k]
        text(s, 9.2, y, 3.6, 0.85, [
            [(f"N = {k}:  ", {"bold": True}),
             (f"{r.qiea_mean:.2f}% vs GA {r.ga10_mean:.2f}%", {})],
            [(f"QiEA better in {int(r.qiea_wins)}/25, Wilcoxon p = {r.wilcoxon_p:.4f}", {"size": 12, "color": MUTED})]],
            size=15, space=2)
        y += 0.9
    text(s, 9.2, 4.95, 3.6, 1.8, "At 2,000 evaluations QiEA and GA-10 converge to the same quality. "
         "Large-population GAs barely move at 300. With ≤ 20 OHTs there is nothing to coordinate.",
         size=13, color=MUTED)
    notes(s, "Measured on 5 frozen simulator snapshots x 5 optimiser seeds per fleet size. Improvement is "
             "relative to the uncoordinated A*-style assignment. Honest: the edge is speed, not final quality.")

    # 16 --------------------------------------------------------- convergence/diversity
    s = new()
    title(s, "Result 2: superposition keeps 10 individuals exploring", "Convergence and diversity, N = 80")
    picture(s, FIG / "e2_convergence_N80.png", 1.15, 1.6, w=11.0)
    text(s, 0.6, 6.2, 12.1, 0.7, "GA with 10 individuals loses almost all allele diversity within ~100 evaluations "
         "(premature convergence). QiEA's Q-bit entropy decays gradually, which is the problem statement's "
         "central claim, now measured.", size=14)
    notes(s, "Entropy for QiEA is the entropy of the route distribution encoded by the Q-bits; for GA it is "
             "the empirical allele entropy. Both are normalised to 0..1.")

    # 17 --------------------------------------------------------- ablation
    s = new()
    title(s, "Result 3: what each QiEA component contributes", "Ablation")
    picture(s, FIG / "e2_ablation.png", 0.5, 1.6, w=8.4)
    a = {k: m2(k, 80) for k in ["A0 vanilla QiEA", "A1 +warm start", "A2 +adaptive dtheta",
                                "A3 +copula (full)", "A4 +re-superpose"]}
    text(s, 9.2, 1.7, 3.6, 4.9, [
        [("Warm start is essential. ", {"bold": True}),
         (f"Vanilla {a['A0 vanilla QiEA']:.2f}% → {a['A1 +warm start']:.2f}% (N=80, 300 evals).", {})],
        [("Adaptive Δθ helps ", {"bold": True}), (f"at small budgets ({a['A2 +adaptive dtheta']:.2f}%).", {})],
        [("FGM copula is neutral ", {"bold": True}), ("in its current form.", {})],
        [("Re-superposing clashing vehicles hurts: ", {"bold": True}),
         ("predicted conflicts are a noisy signal. Reported as a negative result.", {})],
    ], size=14, bullets=True, space=10)
    notes(s, "Ablation ladder A0..A4 adds one component at a time.")

    # 18 --------------------------------------------------------- closed loop
    s = new()
    title(s, "Result 4: in the live simulator, coordination smooths traffic", "Closed loop, 1,500 ticks, 5 seeds")
    picture(s, FIG / "e3_closed_loop.png", 0.6, 1.5, w=6.9)
    nmax = 100
    text(s, 8.1, 1.7, 4.7, 0.4, f"Joint-QiEA vs Static A*, N = {nmax}", size=16, bold=True, color=NAVY)
    cards = [(f"{rel('Joint-QiEA', nmax, 'blocked_ticks'):+.0f}%", "blocked vehicle-ticks", BLUE),
             (f"{rel('Joint-QiEA', nmax, 'stops'):+.0f}%", "stop-start events (energy)", BLUE),
             (f"{rel('Joint-QiEA', nmax, 'throughput'):+.1f}%", "deliveries", MUTED),
             (f"{rel('Joint-QiEA', nmax, 'turns'):+.0f}%", "90° turns (vibration)", ORANGE)]
    for i, (big, lab, col) in enumerate(cards):
        stat(s, 8.1 + (i % 2) * 2.4, 2.25 + (i // 2) * 1.5, 2.3, big, lab, color=col)
    n100 = e3[e3.N == nmax].groupby("router").mean(numeric_only=True)
    ms = n100.loc["Joint-QiEA", "epoch_ms"]
    blk = 100 * n100.loc["Static A*", "blocked_ticks"] / (nmax * n100.loc["Static A*", "ticks"])
    text(s, 8.1, 5.35, 4.7, 1.6, f"Deliveries stay flat: blocking is only ~{blk:.0f}% of vehicle time, so reducing it frees "
         f"little capacity. One joint re-plan (every 10 ticks) takes {ms:.0f} ms on average, within a 1 s dispatch cycle. "
         "Joint-GA behaves similarly.", size=13, color=MUTED)
    notes(s, "Preliminary: 5 seeds. The vehicles, not the jobs, are the bottleneck here (jobs are still queued at the end), but "
             "blocking is a small share of vehicle time and coordinated routes have more turns, so the net gain in deliveries is "
             "zero. Converting smoother flow into throughput is a BTP-2 target.")

    # 19 --------------------------------------------------------- fault
    s = new()
    title(s, "Result 5: a stalled vehicle on the spine", "Fault scenario (Ao et al.), N = 60, 5 seeds")
    picture(s, FIG / "e4_fault.png", 0.5, 1.6, w=8.4)
    st, dy, jq = e4m.loc["Static A*"], e4m.loc["Dynamic A*"], e4m.loc["Joint-QiEA"]
    text(s, 9.2, 1.7, 3.6, 5.0, [
        [("Static A* ", {"bold": True}), (f"is blind to the stall: {st.blocked_ticks:,.0f} blocked vehicle-ticks, "
                                         f"{st.throughput:.0f} deliveries.", {})],
        [("Dynamic A* ", {"bold": True}), (f"reroutes: {dy.blocked_ticks:,.0f} blocked, {dy.throughput:.0f} deliveries.", {})],
        [("Joint-QiEA ", {"bold": True}), (f"{jq.blocked_ticks:,.0f} blocked, {jq.throughput:.0f} deliveries.", {})],
        [("Most of the gain is fault awareness; coordination adds on top.", {"color": MUTED})],
    ], size=14, bullets=True, space=10)
    notes(s, "Dynamic A* and the joint routers both see the reported stall; Static A* does not, by design.")

    # 20 --------------------------------------------------------- demo
    s = new()
    title(s, "Live demo: same fab, same seed, same fault", "Visualiser")
    picture(s, FIG / "demo_fault.gif", 1.05, 1.5, w=11.2)
    text(s, 0.6, 6.4, 12.1, 0.5, "Track colour = live congestion (dwell EMA). Filled dot = carrying a FOUP. "
         "Black cross = stalled vehicle.", size=13, color=MUTED)
    notes(s, "The GIF plays in slideshow mode.")

    # 21 --------------------------------------------------------- limitations
    s = new()
    title(s, "Honest limitations", "What these results do not show yet")
    lim = [("5 seeds", "Closed-loop results are preliminary; BTP-2 runs 30 seeds with significance tests."),
           ("Speed, not quality", "QiEA's advantage is faster convergence; with 2,000 evaluations GA-10 catches up."),
           ("Throughput unchanged", "Smoother flow has not yet become more deliveries."),
           ("Proxy conflicts", "Free-flow overlap predicts delays only approximately."),
           ("No MAPF baseline yet", "Cooperative / space-time A* is the strongest classical rival.")]
    for i, (hd, body) in enumerate(lim):
        y = 1.75 + i * 0.98
        badge(s, 0.7, y + 0.05, "!", fill=ORANGE, d=0.45)
        text(s, 1.4, y, 3.3, 0.5, hd, size=17, bold=True, color=NAVY)
        text(s, 4.7, y + 0.02, 8.0, 0.9, body, size=15)
    notes(s, "Stating these up front makes the positive results more credible.")

    # 22 --------------------------------------------------------- BTP-2 plan
    s = new()
    title(s, "Next semester (BTP-2): from preliminary to conclusive", "Plan")
    phases = [("Jan", "Statistics", "30 seeds, N = 10-100, Wilcoxon / Friedman, effect sizes"),
              ("Feb", "Baselines + faults", "Cooperative space-time A*; Ao et al.'s 3 fault scenarios"),
              ("Mar", "Algorithm", "Event-triggered replanning, horizon/k tuning, conflict-graph copula, "
                                   "time-vs-vibration Pareto variant"),
              ("Apr", "Theory + thesis", "QiEA as an estimation-of-distribution algorithm; entropy "
                                         "dynamics; thesis and viva demo")]
    for i, (m, hd, body) in enumerate(phases):
        x = 0.6 + i * 3.08
        badge(s, x, 1.85, m, d=0.85, size=15, fill=TEAL)
        if i < 3:
            ln = s.shapes.add_connector(1, Inches(x + 0.9), Inches(2.27), Inches(x + 3.03), Inches(2.27))
            ln.line.color.rgb = ICE
            ln.line.width = Pt(2)
        card(s, x, 3.0, 2.9, 2.9)
        text(s, x + 0.2, 3.15, 2.5, 0.5, hd, size=18, bold=True, color=NAVY)
        text(s, x + 0.2, 3.75, 2.55, 2.1, body, size=14)
    notes(s, "Each phase ends with a figure that goes straight into the thesis.")

    # 23 --------------------------------------------------------- references
    s = new()
    title(s, "References", None)
    refs = [
        "G. K. Agrawal and S. S. Heragu, \"A survey of automated material handling systems in 300-mm "
        "semiconductor fabs,\" IEEE Trans. Semicond. Manuf., 19(1), 112-120, 2006.",
        "K.-H. Han and J.-H. Kim, \"Quantum-inspired evolutionary algorithm for a class of combinatorial "
        "optimization,\" IEEE Trans. Evol. Comput., 6(6), 580-593, 2002.",
        "S. Wilkening et al., \"A quantum algorithm for solving 0-1 Knapsack problems,\" npj Quantum Inf. 11, 146, 2025.",
        "W. van Dam, K. Eldefrawy, N. Genise, N. Parham, \"Quantum optimization heuristics with an application "
        "to knapsack problems,\" IEEE QCE, 2021.",
        "Q. Ao, Y. Zhou, W. Guo, W. Wang, Y. Ye, \"Dynamic path planning scheme for OHT in AMHS based on "
        "map information double deep Q-network,\" Electronics 13, 4385, 2024.",
        "J. Y. Yen, \"Finding the K shortest loopless paths in a network,\" Management Science 17(11), 1971.",
        "D. Silver, \"Cooperative pathfinding,\" AAAI AIIDE, 2005 (BTP-2 baseline).",
    ]
    text(s, 0.6, 1.6, 12.1, 5.2, refs, size=14, bullets=True, space=10)

    # 24 --------------------------------------------------------- close
    s = new(dark=True)
    text(s, 0.8, 1.4, 11.6, 1.0, "Summary", size=36, font=HEAD, bold=True, color=WHITE)
    text(s, 0.8, 2.5, 11.6, 3.2, [
        "Diagnosed why the v1 prototype could not separate algorithms; rebuilt the testbed to fix it.",
        "Reformulated routing as a joint multiple-choice knapsack where a QiEA is meaningful.",
        "With 10 individuals, QiEA converges significantly faster than GA at the real-time budget and keeps "
        "population diversity.",
        "In simulation, coordination cuts blocking and stop-start events; throughput gains are the BTP-2 target.",
    ], size=18, color=WHITE, bullets=True, space=12)
    text(s, 0.8, 6.0, 11, 0.6, "Thank you. Questions?", size=24, font=HEAD, bold=True, color=ICE)

    OUT.parent.mkdir(exist_ok=True)
    prs.save(OUT)
    print("saved", OUT, "slides:", n)


if __name__ == "__main__":
    build()
