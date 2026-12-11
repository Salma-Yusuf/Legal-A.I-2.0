"""
theme.py : the look shared by every page.

What lives here
  1. The logo
  2. The colours (Nigerian green and white), the one place to change them
  3. Loading the CSS files
  4. Sidebar pieces: brand, links to other pages, the "Back to home" button

How to use it from a page
  Chat page:        theme.inject(extra_css)  then  theme.brand() ...
  Other pages:      theme.setup("doc")  then  theme.back_to_home()
"""
from pathlib import Path
from urllib.parse import quote

import streamlit as st

STYLES_DIR = Path(__file__).resolve().parent / "styles"


# 1. LOGO  (a balanced scale on a green tile)
MARK_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
    '<defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#00A86B"/><stop offset="1" stop-color="#006B3F"/></linearGradient></defs>'
    '<rect width="48" height="48" rx="14" fill="url(#lg)"/>'
    '<g fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M24 10v28"/><path d="M16 38h16"/><path d="M11 15h26"/>'
    '<path d="M11 15 6.5 26M11 15l4.5 11M37 15l-4.5 11M37 15l4.5 11"/></g>'
    '<g fill="#fff"><circle cx="24" cy="9" r="2.2"/>'
    '<path d="M5.5 26h11a5.5 5.5 0 0 1-11 0zM31.5 26h11a5.5 5.5 0 0 1-11 0z"/></g></svg>'
)
# Same logo as an image address, used as the assistant's little avatar in the chat.
MARK_URI = "data:image/svg+xml;utf8," + quote(MARK_SVG, safe="")


# 2. COLOURS: change a colour here and it changes on every page.
#    Each line is  --name:#colour;  and the CSS files use it as var(--name).
VARS = """
    --bg:linear-gradient(180deg,#FBFDFC 0%,#F1F5F3 100%);  /* page background: calm near-white */
    --side:#FFFFFF;          /* sidebar background (white) */
    --surface:#FFFFFF;       /* solid boxes: message bubbles, cards, input bar */
    --surface-hover:#F1F5F3; /* a surface when the mouse is over it */
    --active:#E7F0EB;        /* highlighted item (current chat or page) */
    --active-ink:#0B3D24;    /* text on a highlighted item */
    --ink:#131815;           /* main text (near-black) */
    --muted:#5B655E;         /* quieter text */
    --line:#E4EAE6;          /* thin borders */
    --card:#FFFFFF; --field:#FFFFFF; --pop:#FFFFFF;   /* white boxes, input fields, dropdown menus */
    --focus-bg:#FFFFFF;      /* chat box while typing */
    --topic-bg:#F3F7F5;      /* the topics caption in the sidebar */
    --circle:#EEF3F0;        /* small round icon on a suggestion card */
    --link:#00794A;          /* links */
    --green:#008751; --green-dark:#006B3F;            /* accent (Nigerian flag green) and its hover */
    --urgent-bg:#FCECEA; --urgent-ink:#5F1812; --urgent-strong:#B3261E;   /* red "need help now" box */
    --info-bg:#EAF4EE; --info-ink:#0B3D24;             /* green notice */
    --warn-bg:#FBF3DF; --warn-ink:#4A3500;             /* amber notice */
    --shadow:rgba(16,24,20,.10);                       /* focus glow around the chat box */
    --card-shadow:0 1px 2px rgba(16,24,20,.04), 0 4px 18px rgba(16,24,20,.05);  /* soft card depth */
    color-scheme: light;
"""


# 3. LOADING THE CSS
FONT_IMPORT = ("@import url('https://fonts.googleapis.com/css2?"
               "family=Plus+Jakarta+Sans:wght@400;500;600;700;800"
               "&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&display=swap');")
FONT_STACK = "'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif"
FONT_SERIF = "'Source Serif 4', Georgia, 'Times New Roman', serif"   # authoritative display face


def inject(extra_css: str = "") -> None:
    """Put the shared look on the page.

    extra_css is CSS for one page only (the chat page passes the contents of chat.css).
    """
    base_css = (STYLES_DIR / "base.css").read_text(encoding="utf-8")
    # The font import must be the very first thing in the style block, then the colour list.
    head_css = f"{FONT_IMPORT}\n:root {{{VARS}\n    --font: {FONT_STACK};\n    --font-serif: {FONT_SERIF};}}\n"
    st.markdown(f"<style>{head_css}{base_css}\n{extra_css}</style>", unsafe_allow_html=True)


# 4. SIDEBAR PIECES AND PAGE HELPERS
# Pages shown in the sidebar: (key, file path relative to ui/app.py, label shown)
NAV = [
    ("home", "app.py", "Home"),
    ("doc", "pages/1_Explain_a_document.py", "Explain a document"),
    ("analytics", "pages/2_Analytics.py", "Analytics"),
]


def brand() -> None:
    """Logo and name at the top of the sidebar."""
    st.markdown(
        f"<div class='brand'><span class='mark'>{MARK_SVG}</span><div class='wordmark'>LegalAidGPT</div></div>",
        unsafe_allow_html=True,
    )


def nav_links(skip: str = "") -> None:
    """Links to the other pages. skip="home" leaves out the Home link."""
    for key, path, label in NAV:
        if key != skip:
            _link(path, label)


def setup(active: str) -> None:
    """Everything a secondary page needs. Call it right after st.set_page_config().

    active is the page's key from NAV, so that page is highlighted instead of linked.
    """
    inject()
    with st.sidebar:
        brand()
        for key, path, label in NAV:
            if key == active:
                st.markdown(f"<div class='hist-active'>{label}</div>", unsafe_allow_html=True)
            else:
                _link(path, label)


def back_to_home() -> None:
    """The '← Back to home' button at the top of a secondary page."""
    _link("app.py", "← Back to home")


def _link(path: str, label: str) -> None:
    """st.page_link, but a renamed or missing page file is skipped instead of crashing the page."""
    try:
        st.page_link(path, label=label)
    except Exception:
        pass
