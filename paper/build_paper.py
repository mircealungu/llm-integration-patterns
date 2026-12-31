#!/usr/bin/env python3
"""Build an ACM (acmart) PDF from the SAME vault Markdown that feeds the website.

Single source: the chapter Markdown in content/ (the in-repo mirror of the
Obsidian vault; pass --vault to read the live vault directly instead). The
website (build.py) and this paper build are two *views* of that one source.
This script adds only a thin, paper-only layer on top:

  - MANIFEST      : which chapters, in what order, go in the paper (the site
                    includes a few extra meta pages this omits).
  - metadata      : ACM title block (title, author, abstract, keywords) — lives
                    here, never in the shared Markdown body.
  - callouts      : `> [!draft]` blocks are stripped; other callouts are
                    unwrapped to plain text. (Acknowledgments are an ordinary
                    `13 Acknowledgments.md` prose section in the MANIFEST, not a
                    hoisted callout.)
  - `<!-- paper-skip -->…<!-- /paper-skip -->` regions are dropped (website-only
    framing such as the "What is this?" intro). `<!-- site-skip -->` regions
    are the mirror: kept here, dropped from the website.
  - Obsidian `![[img|width]]` embeds -> pandoc figures.

Pipeline:  vault .md  ->  assemble one body.md  ->  pandoc -t latex  ->
           wrap in acmart main.tex  ->  xelatex x2  ->  paper.pdf
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "build")
BIB = os.path.join(HERE, "references.bib")

# Source defaults to the in-repo content/ mirror, so contributors and CI can
# build the PDF without the Obsidian vault. `--vault` reads the live vault
# (AIPAT_VAULT) instead — handy for a local preview of not-yet-synced edits.
CONTENT = os.path.normpath(os.path.join(HERE, os.pardir, "content"))
if "--vault" in sys.argv:
    SRC = os.environ.get(
        "AIPAT_VAULT",
        "/Users/mircea/Library/Mobile Documents/iCloud~md~obsidian/Documents/"
        "Megavault/writing/26 - AI Patterns",
    ).rstrip("/")
else:
    SRC = CONTENT

# --- PAPER-ONLY METADATA (edit here; never touches the shared Markdown) -------
META = {
    "title": "Design Patterns for Integrating LLMs "
             "into User-Facing Applications",
    "subtitle": "Lessons from a language-learning platform",
    "author": "Mircea Lungu",
    "institution": "IT University of Copenhagen",
    "city": "Copenhagen",
    "country": "Denmark",
    "email": "mircea.lungu@gmail.com",  # <- swap for institutional address
    "author2": "Cesare Pautasso",
    "institution2": "University of Lugano",
    "city2": "Lugano",
    "country2": "Switzerland",
    "email2": "",  # <- Cesare's email (institutional/IEEE)
    "keywords": "large language models, software architecture, design patterns, "
                "LLM integration, cost, latency, quality assurance",
    "abstract": (
        "An LLM placed behind a feature in an existing user-facing application "
        "has to meet expectations it was not designed for: an answer in the "
        "time a user will wait, at a cost the feature can carry, in a form "
        "the surrounding code can consume. How to reconcile a slow, costly, "
        "and non-deterministic model with those expectations is little "
        "documented. "
        "Most guidance focuses on products built around the model, such as "
        "chatbots, agents, and retrieval-augmented pipelines. However, "
        "integrating an LLM into an existing user-facing application is a "
        "different problem. We present a catalog of ten design patterns for "
        "this setting, grounded in nearly two years of LLM integration work "
        "on Zeeguu, an open-source language-learning platform with several "
        "hundred monthly active users. The patterns are organized into three "
        "themes: using the LLM efficiently, trusting its output, and managing "
        "change over time. Each pattern traces its origin to specific Zeeguu "
        "features and documents external evidence from published work, "
        "developer tools, or other engineering teams, noting openly where we "
        "found none outside Zeeguu."
    ),
}

# --- MANIFEST: ordered paper chapters (relative to VAULT) ---------------------
# ('intro'|'prose'|'category', relpath, section_title_for_category)
MANIFEST = [
    ("intro",    "00 Intro.md", None),
    ("prose",    "01 Methodology.md", None),
    ("prose",    "00a Case Study - Zeeguu.md", None),
    ("category", "01 Using the LLM Efficiently", "Patterns for Using the LLM Efficiently"),
    ("category", "02 Trusting LLM Output", "Patterns for Trusting LLM Output"),
    ("category", "03 Managing Change Over Time", "Patterns for Managing Change Over Time"),
    ("prose",    "08 LLM-Specific.md", None),
    ("prose",    "07 Related Work.md", None),
    ("prose",    "11 Limitations and Future Work.md", None),
    ("prose",    "12 Conclusion.md", None),
    ("prose",    "13 Acknowledgments.md", None),
]
# NOTE: '09 Candidate Patterns' (provisional, site-only) and '10 Possible Paper
# Contributions.md' (repo/site meta) are intentionally excluded from the paper.

# Unicode symbols that pdf/xelatex + acmart fonts may lack a glyph for; route
# them through inline math so they always render, regardless of engine/font.
# Paper figures render smaller than the web embeds: the screenshots carry UI
# text that otherwise looks oversized next to 10pt body type. 0.5 = half the
# width the Obsidian embed asks for (web/vault sizes are unaffected).
PAPER_FIG_SCALE = 0.5

# Vertical breathing room before each pattern subsection in the PDF, so patterns
# read as distinct units and the pages are less dense. Emitted as a pandoc raw
# LaTeX block (PDF-only; the website is built separately and is unaffected).
PATTERN_LEADING_SPACE = "```{=latex}\n\\vspace{0.5cm}\n```"

# Patterns (by slug) that start on a new page in the PDF instead of after the
# leading space.
NEW_PAGE_BEFORE = set()
# While drafting, every pattern starts on a new page, so each one can be read,
# printed and annotated as a unit. Set to False for the submitted paper, where
# only NEW_PAGE_BEFORE does.
DRAFT_NEW_PAGE_EACH = True
PATTERN_NEW_PAGE = "```{=latex}\n\\newpage\n```"

# A small centred ornament closing each pattern (rule, diamond, rule, in the
# theme colour), so a pattern that ends mid-page ends visibly rather than just
# stopping. While every pattern starts on a new page, it sits centred in the
# white space left below the pattern; otherwise three blank lines set it apart
# from the last paragraph. If the pattern fills its last page, the ornament is
# left out rather than set alone on a new page.
PATTERN_ORNAMENT = ("\\centerline{"
                    "\\textcolor{themecolor!80}{\\rule[0.6ex]{1.5cm}{0.4pt}\\enspace"
                    "{\\scriptsize ◆}\\enspace\\rule[0.6ex]{1.5cm}{0.4pt}}}")
PATTERN_GAP = "\\vspace*{\\fill}" if DRAFT_NEW_PAGE_EACH else "\\vspace{3\\baselineskip}"
PATTERN_END = ("```{=latex}\n\\par\\ifdim\\dimexpr\\pagegoal-\\pagetotal\\relax"
               "<4\\baselineskip\\else\\nopagebreak" + PATTERN_GAP + "\n"
               + PATTERN_ORNAMENT + "\n"
               + ("\\vspace*{\\fill}\\newpage" if DRAFT_NEW_PAGE_EACH else "")
               + "\\fi\n```")

# A pill naming the pattern's theme, set right after each pattern's title,
# so patterns (and their theme) stand out when skimming the PDF. It is raw
# inline LaTeX closing the heading, which pandoc leaves out of the label and the
# PDF bookmark. \patternpill is defined in main_tex().
PATTERN_TAG = r"`\quad\patternpill{THEME PATTERN}`{=latex}"
THEME_TAGS = {
    "Patterns for Using the LLM Efficiently": "EFFICIENCY",
    "Patterns for Trusting LLM Output": "TRUSTING OUTPUT",
    "Patterns for Managing Change Over Time": "MANAGING CHANGE",
}

SYMBOL_MATH = {
    "→": r"$\rightarrow$",   # →
    "←": r"$\leftarrow$",    # ←
    "≥": r"$\ge$",           # ≥
    "≤": r"$\le$",           # ≤
    "×": r"$\times$",        # ×
    "≈": r"$\approx$",       # ≈
}


def strip_paper_skip(text):
    # <!-- site-skip --> marks PDF-only content: keep it, drop the markers.
    text = re.sub(r"<!--\s*/?site-skip\s*-->", "", text)
    return re.sub(r"<!--\s*paper-skip\s*-->.*?<!--\s*/paper-skip\s*-->",
                  "", text, flags=re.S)


def process_callouts(text):
    """Drop [!draft] callouts; unwrap every other callout to plain text."""
    lines = text.split("\n")
    out, i = [], 0
    while i < len(lines):
        m = re.match(r"^>\s*\[!(\w+)\][-+]?\s?(.*)$", lines[i])
        if m:
            ctype = m.group(1).lower()
            block = [lines[i]]
            i += 1
            while i < len(lines) and lines[i].startswith(">"):
                block.append(lines[i])
                i += 1
            body = [re.sub(r"^>\s?", "", b) for b in block[1:]]
            if ctype == "draft":
                continue                       # stripped everywhere
            out.extend(body)                   # any other callout -> plain text
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def convert_embeds(text):
    """Obsidian ![[file|width]] (+ optional italic caption line) -> pandoc figure."""
    embed = re.compile(
        r"!\[\[([^\]]+)\]\]"
        r"(?:[ \t]*\n[ \t]*\*([^\n*][^\n]*?)\*[ \t]*(?=\n|$))?")

    def repl(m):
        parts = [p.strip() for p in m.group(1).split("|")]
        fname, width, pipe_cap = parts[0], None, None
        pct = None
        for p in parts[1:]:
            m2 = re.match(r"^(\d+)%$", p)
            w = re.match(r"^(\d+)(?:x\d+)?$", p)
            if m2:
                pct = m2.group(1)
            elif w:
                width = w.group(1)
            elif p:
                pipe_cap = p
        caption = (m.group(2) or pipe_cap or "").strip()
        # Inline links in the caption would nest brackets inside the ![...] alt
        # text and break pandoc's parse (it mangles and duplicates the caption);
        # keep the link text, drop the target.
        caption = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", caption)
        vector = fname.lower().endswith(".svg")
        if vector:
            # xelatex cannot include SVG; a .pdf sibling is committed beside it.
            fname = fname[:-4] + ".pdf"
        if pct:
            # A percentage means the same thing in both media: that share of the
            # text block in the PDF, of the content column on the web. One number
            # serves both, and PAPER_FIG_SCALE does not apply. Prefer it.
            attr = f"{{ width={pct}% }}"
        elif width:
            w = int(width) if vector else max(1, round(int(width) * PAPER_FIG_SCALE))
            attr = f"{{ width={w}px }}"
        else:
            attr = ""
        return f"![{caption}](images/{fname}){attr}"

    return embed.sub(repl, text)


def demote(md, by):
    out = []
    for ln in md.split("\n"):
        m = re.match(r"^(#{1,6})(\s.*)$", ln)
        out.append("#" * min(6, len(m.group(1)) + by) + m.group(2) if m else ln)
    return "\n".join(out)


def process_file(path):
    text = open(path, encoding="utf-8").read()
    text = strip_paper_skip(text)
    text = process_callouts(text)
    text = convert_embeds(text)
    return text.strip()


def load_bib_urls(path):
    """Map every `url = {...}` in the .bib to its citekey, so a Markdown link to
    that URL can be turned into a \\cite in the paper (framework-doc links, which
    have no bib entry, stay as hyperlinks)."""
    if not os.path.exists(path):
        return {}
    text = open(path, encoding="utf-8").read()
    url2key = {}
    for key, body in re.findall(r"@\w+\s*\{\s*([^,]+),(.*?)\n\}", text, re.S):
        m = re.search(r"url\s*=\s*[{\"]([^}\"]+)[}\"]", body)
        if m:
            url2key[m.group(1).strip().rstrip("/")] = key.strip()
    return url2key


def linkify_citations(md, url2key):
    """`[Anchor](url)` -> `Anchor [@key]` when url has a bib entry; else unchanged.
    The negative lookbehind for `!` leaves image embeds alone."""
    def repl(m):
        key = url2key.get(m.group(2).rstrip("/"))
        return f"{m.group(1)} [@{key}]" if key else m.group(0)
    return re.sub(r"(?<!\!)\[([^\]]+)\]\((https?://[^)]+)\)", repl, md)


def load_paper_set():
    """Slugs of the patterns that go in the workshop paper (one per line)."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paper-set.txt")
    with open(p, encoding="utf-8") as f:
        return {ln.strip() for ln in f if ln.strip() and not ln.startswith("#")}


PAPER_SET = load_paper_set()


def pattern_slug(path):
    name = re.sub(r"\.md$", "", re.sub(r"^\d+\s+", "", os.path.basename(path)))
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def assemble():
    parts = []
    pattern_map_sec = None
    pattern_titles = {}
    for kind, rel, title in MANIFEST:
        full = os.path.join(SRC, rel)
        if kind == "intro":
            t = process_file(full)
            t = re.sub(r"^#\s+.*$", "", t, count=1, flags=re.M)   # drop H1 title
            t = t.replace("### The Idea", "# Introduction")
            # Move "How the Patterns Fit Together" out of Introduction so the
            # PDF order is Introduction -> Methodology -> Zeeguu -> Pattern Map -> Catalog,
            # introducing the catalog visually right before the first theme.
            marker = "### How the Patterns Fit Together"
            if marker in t:
                t, rest = t.split(marker, 1)
                pattern_map_sec = "# How the Patterns Fit Together" + rest
            # Any remaining H3s in Intro become subsections (1.1, ...).
            t = re.sub(r"^###\s", "## ", t, flags=re.M)
            parts.append(t.strip())
        elif kind == "prose":
            parts.append(process_file(full))
            if rel == "00a Case Study - Zeeguu.md" and pattern_map_sec is not None:
                parts.append(pattern_map_sec.strip())
                pattern_map_sec = None
        elif kind == "category":
            files = sorted(glob.glob(os.path.join(full, "*.md")))
            # Emit the theme heading as raw LaTeX so it starts cleanly on a new
            # page in a dark accent colour, with its first pattern flowing right
            # below the overview instead of wasting a whole page on the intro.
            # The optional [title] keeps the ToC, running head, and PDF bookmark
            # in plain text; nothing cross-references these sections by label.
            parts.append(
                "```{=latex}\n\\newpage\n"
                "\\section[" + title + "]{\\textcolor{themecolor}{" + title + "}}\n"
                "```")
            # A `00 …`-prefixed file is the section overview, not a pattern: keep
            # its body at section level (drop its H1); everything else is a pattern.
            for f in [f for f in files if os.path.basename(f).startswith("00")]:
                t = re.sub(r"^#\s+.*$", "", process_file(f), count=1,
                           flags=re.M).strip()
                parts.append(t)
            patterns = [f for f in files if not os.path.basename(f).startswith("00")
                        and pattern_slug(f) in PAPER_SET]
            for idx, pf in enumerate(patterns):
                t = demote(process_file(pf), 1)
                m_title = re.match(r"^## (.*)$", t, flags=re.M)
                if m_title:
                    pattern_titles[m_title.group(1).strip()] = pattern_slug(pf)
                tag = PATTERN_TAG.replace("THEME", THEME_TAGS[title])
                t = re.sub(r"^## (.*)$",
                           lambda m: f"## {m.group(1)} {tag}",
                           t, count=1, flags=re.M)
                lead = (PATTERN_NEW_PAGE
                        if (idx > 0 and DRAFT_NEW_PAGE_EACH) or pattern_slug(pf) in NEW_PAGE_BEFORE
                        else PATTERN_LEADING_SPACE)
                parts.append(lead + "\n\n" + t.strip() + "\n\n" + PATTERN_END)
    body = "\n\n".join(p.strip() for p in parts) + "\n"
    body = linkify_citations(body, load_bib_urls(BIB))
    for sym, rep in SYMBOL_MATH.items():
        body = body.replace(sym, rep)
    # Web links to another page's anchor ([x](../slug/#anchor)) are one document
    # in the PDF, so rewrite them to intra-document anchors ([x](#anchor));
    # pandoc then renders them as internal cross-references, not dead web URLs.
    # Case-study glossary references render as "term (Section N.N)" with the
    # section number hyperlinked, instead of hyperlinking the term itself.
    # PDF-only; the website keeps the plain hyperlink on the term.
    body = re.sub(r"\[([^\]]+)\]\(\.\./zeeguu/#([a-z0-9-]+)\)",
                  r"\1 (Section \\ref{\2})", body)
    body = re.sub(r"\]\(\.\./[^)#]*#", "](#", body)
    # Stray trailing whitespace (a 2-space markdown "hard break") on a list item
    # becomes \\ in LaTeX and spaces bullets far apart; strip it line by line.
    body = "\n".join(line.rstrip() for line in body.split("\n"))
    return body, pattern_titles


def link_related_patterns(tex, pattern_titles):
    """Append clickable (Section \\ref{slug}) to pattern references inside each
    \\subsubsection{Related Patterns} block (using ', Section \\ref{slug}' when
    already inside parentheses to avoid nested parens)."""
    if not pattern_titles:
        return tex
    # Match longest titles first to prevent partial matches.
    ordered = sorted(pattern_titles.items(), key=lambda kv: -len(kv[0]))
    names_re = "|".join(re.escape(name) for name, _ in ordered)
    # Match either \textbf{\emph{Name.}} or \emph{Name}
    ref_re = re.compile(
        r"(\\textbf\{\\emph\{(" + names_re + r")(\.?)\}\}|\\emph\{(" + names_re + r")\})"
    )

    def link_block(bm):
        block = bm.group(0)
        def repl(m):
            full = m.group(0)
            start = m.start()
            inside_parens = start > 0 and block[start - 1] == "("
            if m.group(2):  # \textbf{\emph{Name.}}
                name, dot = m.group(2), m.group(3)
                slug = pattern_titles[name]
                return rf"\textbf{{\emph{{{name}}}}} (Section~\ref{{{slug}}}){dot}"
            name = m.group(4)
            slug = pattern_titles[name]
            if inside_parens:
                return rf"\emph{{{name}}}, Section~\ref{{{slug}}}"
            return rf"\emph{{{name}}} (Section~\ref{{{slug}}})"
        return ref_re.sub(repl, block)

    block_re = re.compile(
        r"\\subsubsection\{Related Patterns\}.*?(?=\\par\\ifdim|\\subsection|\\section|\Z)",
        re.S,
    )
    return block_re.sub(link_block, tex)


def tex_escape_meta(s):
    return s  # META strings are pre-escaped (use --- for em-dash etc.)


HL_STYLE = "tango"


def highlighting_macros():
    """The LaTeX macros pandoc's highlighted code needs, taken from pandoc's own
    standalone output so they always match the pandoc that writes body.tex.
    Adjusted to match the plain code blocks: caption size and single-spaced,
    on a very light grey box that stays inside the text width. A code block
    without a language can opt into the box with ```text."""
    r = subprocess.run(["pandoc", "-s", "-t", "latex",
                        f"--syntax-highlighting={HL_STYLE}"],
                       input="```python\nx = 1\n```\n",
                       capture_output=True, text=True, check=True)
    m = re.search(r"\\usepackage\{color\}.*?\\newcommand\{\\WarningTok\}[^\n]*\n",
                  r.stdout, re.S)
    if not m:
        sys.exit("could not find pandoc's highlighting macros")
    macros = m.group(0).replace(
        r"{Highlighting}{Verbatim}{commandchars=\\\{\}}",
        r"{Highlighting}{Verbatim}{commandchars=\\\{\},fontsize=\small,baselinestretch=1}")
    macros = re.sub(r"\\definecolor\{shadecolor\}[^\n]*\n",
                    lambda _: "\\definecolor{shadecolor}{RGB}{246,246,246}\n", macros)
    # framed's `shaded`, but shrunk by its own padding so the box does not
    # stick out into the margins the way `shaded` does
    shaded = (r"\newenvironment{Shaded}{\def\FrameCommand{\fboxsep=5pt"
              r"\colorbox{shadecolor}}\MakeFramed{\advance\hsize-\width"
              r"\FrameRestore}}{\endMakeFramed}" "\n")
    return re.sub(r"\\newenvironment\{Shaded\}[^\n]*\n", lambda _: shaded, macros)


SITE_URL = "https://llm-patterns.mircealungu.com"


def link_figures(tex):
    """Lay hyperlinks over a figure whose labels are links (diagrams/links.py
    wrote images/<name>.links.json beside it). A link to a pattern in this
    paper jumps to its section; any other pattern opens its page on the site.
    The image becomes a TikZ node, and each link a \linkbox placed by its
    fractions of the image, so the links follow the image at any scale."""
    def repl(m):
        name = m.group(2)
        path = os.path.join(SRC, "images", name + ".links.json")
        if not os.path.exists(path):
            return m.group(0)
        boxes = []
        for l in json.load(open(path))["links"]:
            slug = l["slug"]
            action = (rf"/A << /S/GoTo /D (\getrefbykeydefault{{{slug}}}{{anchor}}{{}}) >>"
                      if rf"\label{{{slug}}}" in tex
                      else rf"/A << /S/URI /URI ({SITE_URL}/{slug}/) >>")
            boxes.append(
                rf"\path let \p1=({l['x0']},{round(1 - l['y1'], 5)}), "
                rf"\p2=({l['x1']},{round(1 - l['y0'], 5)}) in"
                rf" node[anchor=south west, inner sep=0pt] at (\p1)"
                rf" {{\linkbox{{\the\dimexpr\x2-\x1\relax}}{{\the\dimexpr\y2-\y1\relax}}{{{action}}}}};")
        return ("\\begin{tikzpicture}\n"
                rf"\node[anchor=south west, inner sep=0pt] (linkedimg) at (0,0) {{{m.group(0)}}};" "\n"
                r"\begin{scope}[x={(linkedimg.south east)}, y={(linkedimg.north west)}]" "\n"
                + "\n".join(boxes) +
                "\n\\end{scope}\n\\end{tikzpicture}")
    return re.sub(r"\\includegraphics(\[(?:[^\[\]{}]|\{[^{}]*\})*\])?"
                  r"\{images/([^}]+?)\.pdf\}", repl, tex)


def main_tex():
    m = META
    hl = highlighting_macros()
    sub = f"\\subtitle{{{m['subtitle']}}}\n" if m.get("subtitle") else ""
    email2 = f"\\email{{{m['email2']}}}\n" if m.get("email2") else ""
    return rf"""\documentclass[manuscript,nonacm,screen]{{acmart}}
\settopmatter{{printacmref=false, printccs=false, printfolios=true}}
% pandoc emits \includegraphics[width=..,height=\textheight] with no
% keepaspectratio, which stretches every figure to fill the text height.
\setkeys{{Gin}}{{keepaspectratio}}
% pandoc emits a bare \begin{{figure}}; pin every figure where it is in the text
% ([H], float package) so it stays in its section. [h!] is not enough: a figure
% that does not fit in what is left of the page floats to the next page's top,
% past the following subsections.
\usepackage{{float}}
\makeatletter\def\fps@figure{{H}}\makeatother
\usepackage{{needspace}}
\clubpenalty=10000
\widowpenalty=10000
\displaywidowpenalty=10000
\setcopyright{{none}}
% Code blocks at caption size (\small), so code adds no third text size. Not
% indented: a block that should sit in from the margin carries its own spaces.
\makeatletter\g@addto@macro\@verbatim\small\makeatother
% Highlighted code (a code block with a language) goes through fancyvrb instead.
{hl}\providecommand{{\tightlist}}{{\setlength{{\itemsep}}{{0pt}}\setlength{{\parskip}}{{0pt}}}}
\providecommand{{\passthrough}}[1]{{#1}}
\providecommand{{\pandocbounded}}[1]{{#1}}
\graphicspath{{{{images/}}}}
\definecolor{{themecolor}}{{RGB}}{{31,73,125}}
\definecolor{{benefitcolor}}{{HTML}}{{2E7D32}}
\definecolor{{liabilitycolor}}{{HTML}}{{DF6F0A}}
\DeclareRobustCommand{{\benefitmark}}{{\tikz[baseline=-0.65ex]{{
  \node[fill=benefitcolor!14, rounded corners=2.2pt,
        minimum size=2.9mm, inner sep=0pt] (b) {{}};
  \draw[benefitcolor, line width=0.85pt, line cap=round]
    ([xshift=-0.72mm]b.center) -- ([xshift=0.72mm]b.center)
    ([yshift=-0.72mm]b.center) -- ([yshift=0.72mm]b.center);
}}}}
\DeclareRobustCommand{{\liabilitymark}}{{\tikz[baseline=-0.65ex]{{
  \node[fill=liabilitycolor!14, rounded corners=2.2pt,
        minimum size=2.9mm, inner sep=0pt] (b) {{}};
  \draw[liabilitycolor, line width=0.85pt, line cap=round]
    ([xshift=-0.72mm]b.center) -- ([xshift=0.72mm]b.center);
}}}}
\DeclareRobustCommand{{\caveatmark}}{{\tikz[baseline=-0.65ex]{{
  \node[fill=themecolor!14, rounded corners=2.2pt,
        minimum size=2.9mm, inner sep=0pt] (b) {{}};
  \draw[themecolor, line width=0.85pt, line cap=round]
    ([yshift=0.75mm]b.center) -- ([yshift=-0.15mm]b.center);
  \fill[themecolor] ([yshift=-0.72mm]b.center) circle (0.36pt);
}}}}
\usepackage{{tikz}}
\usetikzlibrary{{calc}}
% A link area of a given size, for the clickable labels laid over a figure
% (see link_figures). An explicit pdf:ann, because xdvipdfmx sizes a \href
% to the glyphs inside it, and these areas have none.
\usepackage{{refcount}}
\newcommand\linkbox[3]{{\hbox to #1{{\special{{pdf:ann width #1 height #2 depth 0pt
  << /Type/Annot /Subtype/Link /Border[0 0 0] #3 >>}}\vrule width 0pt height #2\hfil}}}}
% Theme pill on pattern titles (see PATTERN_TAG). A TikZ node because a
% \colorbox cannot round its corners; robust so it survives inside \subsection.
% A pale tint rather than a solid fill, so it labels without drawing the eye;
% its text sits on the title's baseline.
\DeclareRobustCommand{{\patternpill}}[1]{{\tikz[baseline=(t.base)]
  \node(t)[fill=themecolor!12,text=themecolor,rounded corners=3.5pt,inner xsep=4pt,
  inner ysep=1.8pt]{{\sffamily\scriptsize\bfseries #1}};}}
\begin{{document}}
\title{{{m['title']}}}
{sub}\author{{{m['author']}}}
\affiliation{{%
  \institution{{{m['institution']}}}
  \city{{{m['city']}}}
  \country{{{m['country']}}}}}
\email{{{m['email']}}}
\author{{{m['author2']}}}
\affiliation{{%
  \institution{{{m['institution2']}}}
  \city{{{m['city2']}}}
  \country{{{m['country2']}}}}}
{email2}\begin{{abstract}}
{m['abstract']}
\end{{abstract}}
\keywords{{{m['keywords']}}}
\maketitle
\input{{body.tex}}
\bibliographystyle{{ACM-Reference-Format}}
\bibliography{{references}}
\end{{document}}
"""


def run(cmd, **kw):
    print("+", " ".join(cmd))
    return subprocess.run(cmd, **kw)


def main():
    if shutil.which("pandoc") is None:
        sys.exit("pandoc not found")
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "images"))

    # images from the source (basenames, no spaces in the build dir)
    for img in glob.glob(os.path.join(SRC, "images", "*")):
        if os.path.isfile(img):
            shutil.copy(img, os.path.join(OUT, "images", os.path.basename(img)))

    body_md = os.path.join(OUT, "body.md")
    body_text, pattern_titles = assemble()
    open(body_md, "w", encoding="utf-8").write(body_text)

    lua_filter = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "links-to-footnotes.lua")
    r = run(["pandoc", body_md, "-f",
             "markdown+tex_math_dollars+footnotes+pipe_tables",
             "-t", "latex", "--natbib", "--wrap=preserve",
             # main.tex defines the Shaded/Highlighting macros this emits
             # (see highlighting_macros)
             f"--syntax-highlighting={HL_STYLE}",
             "--lua-filter", lua_filter,
             "-o", os.path.join(OUT, "body.tex")])
    if r.returncode:
        sys.exit("pandoc failed")
    body_tex = os.path.join(OUT, "body.tex")
    tex = open(body_tex, encoding="utf-8").read()
    tex = link_figures(tex)
    # Keep pattern subsection headings (e.g. Consequences.) with what follows,
    # without redefining \subsubsection (which acmart forbids).
    tex = re.sub(r"(?m)^(?=\\subsubsection\{)", r"\\Needspace{5\\baselineskip}\n", tex)
    # Merge Benefits / Liabilities / Caveats under Consequences into a single
    # PLoP-style flat list with green (+), warm orange (-), and navy (!) pills.
    conseq_block_re = re.compile(
        r"(\\subsubsection\{Consequences\}(?:\\label\{[^}]*\})?\s*)"
        r"((?:\\paragraph\{(?:Benefits|Liabilities|Caveats)\}(?:\\label\{[^}]*\})?\s*"
        r"\\begin\{itemize\}\s*(?:\\tightlist\s*)?.*?\\end\{itemize\}\s*)+)",
        re.S,
    )
    sublist_re = re.compile(
        r"\\paragraph\{(Benefits|Liabilities|Caveats)\}(?:\\label\{[^}]*\})?\s*"
        r"\\begin\{itemize\}\s*(?:\\tightlist\s*)?(.*?)\\end\{itemize\}",
        re.S,
    )
    marks = {
        "Benefits": r"\benefitmark",
        "Liabilities": r"\liabilitymark",
        "Caveats": r"\caveatmark",
    }
    def merge_consequences(m):
        items = []
        for sm in sublist_re.finditer(m.group(2)):
            mark = marks[sm.group(1)]
            chunk = re.sub(r"(?m)^\\item\b", lambda _: f"\\item[{mark}]", sm.group(2).strip())
            items.append(chunk)
        return m.group(1) + "\\begin{itemize}\n\\tightlist\n" + "\n".join(items) + "\n\\end{itemize}\n\n"
    tex = conseq_block_re.sub(merge_consequences, tex)
    tex = link_related_patterns(tex, pattern_titles)
    # Subtle formatting for audio-lesson script blocks (bold speaker labels and
    # muted comment lines inside plain-text Highlighting blocks).
    tex = re.sub(
        r"(?m)^\\NormalTok\{((?:TeacherL2|Teacher|Man|Woman):)( .*)\}$",
        r"\\textbf{\\textcolor{themecolor}{\1}}\\NormalTok{\2}",
        tex,
    )
    tex = re.sub(r"(?m)^\\NormalTok\{(\\# .*)\}$", r"\\CommentTok{\1}", tex)
    open(body_tex, "w", encoding="utf-8").write(tex)

    open(os.path.join(OUT, "main.tex"), "w", encoding="utf-8").write(main_tex())
    if os.path.exists(BIB):
        shutil.copy(BIB, os.path.join(OUT, "references.bib"))

    engine = "xelatex" if shutil.which("xelatex") else "pdflatex"
    tex = [engine, "-interaction=nonstopmode", "-halt-on-error", "main.tex"]
    # xelatex -> bibtex -> xelatex x2 resolves \cite and the References section.
    # bibtex takes the .aux basename and NONE of the tex engine flags.
    for cmd in (tex, ["bibtex", "main"], tex, tex):
        r = run(cmd, cwd=OUT, capture_output=True, text=True)
    pdf = os.path.join(OUT, "main.pdf")
    # -halt-on-error still leaves a PDF of the pages before the error, so a
    # failed last pass must fail the build, or a cut-off paper gets published.
    if r.returncode or not os.path.exists(pdf):
        # surface the last ~40 lines of the log for debugging
        log = os.path.join(OUT, "main.log")
        if os.path.exists(log):
            print("\n".join(open(log, encoding="utf-8", errors="replace")
                            .read().splitlines()[-45:]))
        sys.exit(f"{engine} did not produce a PDF")

    dest = os.path.join(HERE, "paper.pdf")
    shutil.copy(pdf, dest)
    print(f"\nOK -> {dest}")


if __name__ == "__main__":
    main()
