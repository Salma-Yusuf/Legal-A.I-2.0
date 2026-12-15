"""
LegalAidGPT : the chat page.   Run from the project root:   streamlit run ui/app.py

Streamlit runs this whole file again from the top every time you click or type.
Anything that must survive between runs (the chats) is kept in st.session_state.

How the file is organised, top to bottom:
  1. Page setup            tab title, icon, layout
  2. Look and feel         loads the green and white colours and chat.css
  3. Chat history          how chats are stored and how "New chat" works
  4. Helpers               small functions that draw an answer
  5. Sidebar (top)         logo, New chat, topics caption
  6. The question handler  sends a question to the backend and shows the answer
  7. Main area             welcome screen, past messages, the message box
  8. Sidebar (bottom)      recent chats, links to other pages

The backend is only touched in two places: `ask(...)` in section 6, and the values
read from assistant/config.py (topics, sample questions, disclaimer).
"""
import html
import json
import re
import sys
import time
import uuid
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # lets us import `assistant` and `ui`

import streamlit as st

from assistant import config
from assistant.multilingual_wrapper import ask_in_language
from ui import theme

HERE = Path(__file__).resolve().parent
MAX_STARTER_CARDS = 4          # suggestion cards on the welcome screen (cards are laid out in one row)


# 1. PAGE SETUP (must be the first Streamlit call)
_favicon = HERE / "assets" / "favicon.png"
st.set_page_config(
    page_title="LegalAidGPT",
    page_icon=str(_favicon) if _favicon.exists() else "⚖️",
    layout="centered",
    initial_sidebar_state="expanded",
)


# 2. LOOK AND FEEL
#    Colours and shared styling: ui/theme.py and ui/styles/base.css
#    Chat-page styling:          ui/styles/chat.css
# Small icons drawn on the suggestion cards (in order: arrest, home, work, money).
_ICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#008751" '
         'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{}</svg>')
CARD_ICONS = [
    _ICON.format('<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/>'),
    _ICON.format('<path d="M4 11l8-7 8 7v9H4z"/><path d="M10 20v-6h4v6"/>'),
    _ICON.format('<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5h6v2M3 13h18"/>'),
    _ICON.format('<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18M7 15h4"/>'),
]
# One CSS rule per card: "card number N gets icon N".
CARD_ICON_CSS = "".join(
    f'[data-testid="stHorizontalBlock"] > div:nth-child({i + 1}) .stButton button::after'
    f'{{background-image: url("data:image/svg+xml;utf8,{quote(svg, safe="")}");}}\n'
    for i, svg in enumerate(CARD_ICONS)
)

chat_css = (HERE / "styles" / "chat.css").read_text(encoding="utf-8")
_disclaimer = config.DISCLAIMER.replace("\\", "\\\\").replace('"', '\\"')
dynamic_css = (
    f':root {{--disclaimer: "{_disclaimer}";}}\n'                                              # text under the message box
    f'[data-testid="stChatMessageAvatarAssistant"] {{background-image: url("{theme.MARK_URI}") !important;}}\n'  # logo avatar
    f"{CARD_ICON_CSS}"                                                                         # icons on the cards
)
theme.inject(chat_css + "\n" + dynamic_css)


# 3. CHAT HISTORY
#    st.session_state.chats   all chats, e.g. {"a1b2c3d4": {"title": ..., "messages": [...]}}
#    st.session_state.order   chat ids, newest first
#    st.session_state.current id of the chat being shown
#    History is persisted to data/chat_history.json so it survives a page refresh/restart.
HISTORY_PATH = Path(__file__).resolve().parent.parent / "data" / "chat_history.json"


def _save_history() -> None:
    """Persist chats to disk. Best-effort: never break the app over it."""
    try:
        HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
        HISTORY_PATH.write_text(json.dumps({
            "chats": st.session_state.chats,
            "order": st.session_state.order,
            "current": st.session_state.current,
        }), encoding="utf-8")
    except Exception:
        pass


def _load_history():
    """Load persisted chats as (chats, order, current), or None if absent/corrupt."""
    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        chats, order = data["chats"], data["order"]
        if not isinstance(chats, dict) or not isinstance(order, list):
            return None
        order = [cid for cid in order if cid in chats]       # drop any dangling ids
        if not order:
            return None
        current = data.get("current")
        return chats, order, (current if current in chats else order[0])
    except Exception:
        return None


def start_new_chat() -> None:
    """Switch to an empty chat, creating one only if there is no empty chat already."""
    chats = st.session_state.chats
    for chat_id in st.session_state.order:
        if not chats[chat_id]["messages"]:
            st.session_state.current = chat_id
            _save_history()
            return
    chat_id = uuid.uuid4().hex[:8]
    chats[chat_id] = {"title": "New chat", "messages": []}
    st.session_state.order.insert(0, chat_id)
    st.session_state.current = chat_id
    _save_history()


def delete_chat(chat_id: str) -> None:
    """Remove a chat; if it was the open one, fall back to another (or a fresh chat)."""
    st.session_state.chats.pop(chat_id, None)
    st.session_state.order = [c for c in st.session_state.order if c != chat_id]
    if st.session_state.current == chat_id:
        if st.session_state.order:
            st.session_state.current = st.session_state.order[0]
        else:
            start_new_chat()
    _save_history()


if "chats" not in st.session_state:        # first run of this browser session
    loaded = _load_history()
    if loaded:
        st.session_state.chats, st.session_state.order, st.session_state.current = loaded
    else:
        st.session_state.chats, st.session_state.order = {}, []
        start_new_chat()

chat = st.session_state.chats[st.session_state.current]
messages = chat["messages"]                # [{"role": "user" | "assistant", "content": ...}, ...]


# 4. HELPERS THAT DRAW AN ANSWER
def stream_words(text: str):
    """Hand the answer out a word at a time so it appears as if it is being typed."""
    for part in re.split(r"(\s+)", text):
        yield part
        time.sleep(0.008)


def show_notice(text: str, kind: str = "info") -> None:
    """A soft coloured box. kind is "info" (green) or "warn" (amber)."""
    st.markdown(f"<div class='callout {kind}'>{html.escape(text)}</div>", unsafe_allow_html=True)


def show_answer(m: dict, stream: bool = False) -> None:
    """Draw one assistant message: urgent box, text, warnings, sources.

    stream=True types the answer out (used for a brand-new answer);
    stream=False just shows it (used when redrawing earlier messages).
    """
    if m.get("urgent"):
        st.markdown(
            "<div class='urgent'><strong>Need help right now?</strong><br>"
            "If you are in danger, contact the emergency services. If you have been arrested, "
            "ask to speak to a lawyer or a legal aid office as soon as you can.</div>",
            unsafe_allow_html=True,
        )

    if stream:
        st.write_stream(stream_words(m["content"]))
    else:
        st.markdown(m["content"])

    for warning in m.get("warnings", []):
        show_notice(warning, "warn")

    # If the typed language didn't match the selection, offer to re-ask in the detected language.
    _mismatch = m.get("lang_mismatch")
    if _mismatch and m.get("source_question") and _mismatch in config.LANGUAGES.values():
        import hashlib
        _labels = {code: label for label, code in config.LANGUAGES.items()}
        _rk = "relang_" + hashlib.md5((m.get("content", "")[:40] + m["source_question"] + _mismatch)
                                      .encode("utf-8")).hexdigest()[:10]
        if st.button(f"Answer in {_labels.get(_mismatch, _mismatch)} instead", key=_rk):
            st.session_state["langpills"] = _labels.get(_mismatch, "English")   # switch the language pill
            st.session_state["pending"] = m["source_question"]                  # re-ask the same question
            st.rerun()

    conf = m.get("confidence")
    if conf is not None:
        level, kind = ("Strong", "info") if conf >= 0.75 else (("Moderate", "info") if conf >= 0.62 else ("Weak", "warn"))
        st.markdown(
            f"<div class='callout {kind}'><strong>Source match: {level}</strong> ({int(round(conf * 100))}%)"
            " — how closely the cited law matches your question. Reflects retrieval similarity,"
            " not a guarantee the law is applied correctly.</div>",
            unsafe_allow_html=True,
        )

    if m.get("citations"):
        st.markdown(
            f"<div class='src-label'>Sources<span class='count'>{len(m['citations'])}</span></div>",
            unsafe_allow_html=True,
        )
        for number, c in enumerate(m["citations"], 1):
            with st.expander(f"[{number}] {c['doc_title']}, {c['section']}"):
                st.write(c["excerpt"])
                st.caption(f"Reference: {c['chunk_id']}")
    elif not m.get("grounded", True):
        show_notice("No matching source was found, so no answer was generated from the law.", "info")

    # Verify the translation: reveal the English this answer was translated from.
    _lang = (m.get("language") or "english").lower()
    if config.MULTILINGUAL_ENABLED and _lang != "english" and (m.get("content") or "").strip():
        import hashlib
        _tkey = "eng_" + hashlib.md5(m["content"].encode("utf-8")).hexdigest()[:10]
        if st.button("Show English", key=_tkey + "_btn",
                     help="See the English behind this exchange — to check both translations"):
            eng = m.get("english_answer")
            if not eng:                                  # not stored (older message): translate live
                from assistant import translate
                try:
                    with st.spinner("Translating…"):
                        eng = translate.translate_to_english(m["content"], _lang)
                except translate.NatlasUnavailable as exc:
                    show_notice(f"Translation is unavailable right now ({exc}).", "warn")
            st.session_state[_tkey] = eng or ""
        if st.session_state.get(_tkey):
            with st.container(border=True):
                if m.get("english_question"):
                    st.caption("Your question in English (what the engine searched on)")
                    st.markdown(f"*{m['english_question']}*")
                st.caption("Answer in English — compare with the translated answer above")
                st.markdown(st.session_state[_tkey])

    # Read the answer aloud. A brand-new answer (stream=True) is synthesised automatically;
    # older answers keep a Listen button so we don't regenerate all history. For a translated
    # answer we also produce the English audio, so the English version can be heard too.
    if config.TTS_ENABLED and m.get("grounded") and (m.get("content") or "").strip():
        import hashlib

        def _audio_player(text, lang, tag, autoplay, button_label, caption=None):
            key = f"tts_{tag}_" + hashlib.md5(text.encode("utf-8")).hexdigest()[:10]
            if key not in st.session_state:
                if stream or st.button(button_label, key=key + "_btn", help="Read aloud"):
                    from assistant import tts
                    try:
                        with st.spinner("Preparing audio…"):
                            st.session_state[key] = tts.synthesize(text, lang)
                    except tts.TtsUnavailable as exc:
                        show_notice(f"Audio is unavailable right now ({exc}).", "warn")
            if st.session_state.get(key):
                if caption:
                    st.caption(caption)
                st.audio(st.session_state[key], format="audio/wav", autoplay=autoplay)

        _lang = (m.get("language") or "english").lower()
        _audio_player(m["content"], _lang, "main", autoplay=False, button_label="Listen")
        if m.get("english_answer") and _lang != "english":          # translated answer -> English audio too
            _audio_player(m["english_answer"], "english", "en", autoplay=False,
                          button_label="Listen (English)", caption="English audio")


# 5. SIDEBAR (TOP PART)
#    The recent chats are filled in later,
#    in section 8, through the empty containers created here.
with st.sidebar:
    theme.brand()
    if st.button("+  New chat", use_container_width=True, type="primary"):
        start_new_chat()
        st.rerun()

    history_slot = st.container()          # "Recent" chats go here (section 8)

    # No topic picker: every question is searched across all topics (no filter).
    topic_tag = None
    topic_names = [t for t in config.TOPICS if config.TOPICS[t]]
    st.markdown("<div class='side-title'>Topics covered</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='topic-note'>All the information from every topic is included in your answers: "
        + html.escape(", ".join(topic_names)) + ".</div>",
        unsafe_allow_html=True,
    )

    links_slot = st.container()            # links to the other pages go here (section 8)


# 6. THE QUESTION HANDLER  (the only place that calls the backend)
def answer_question(question: str) -> None:
    """Show the question, ask the backend, show and remember the answer."""
    history = [{"role": m["role"], "content": m["content"]} for m in messages]   # earlier turns, for context
    if not messages:                                                             # first message names the chat
        chat["title"] = question.strip()[:40] + ("…" if len(question.strip()) > 40 else "")

    messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching the legal documents..."):
            result = ask_in_language(                                                       # <- BACKEND
                question, language_code, history, {"topic": topic_tag} if topic_tag else None)

        answer = {
            "role": "assistant",
            "content": result["answer"],
            "citations": result["citations"],
            "grounded": result["grounded"],
            "warnings": result["warnings"],
            "urgent": result.get("urgent", False),
            "confidence": result.get("confidence"),
            "language": result.get("language"),
            "english_answer": result.get("english_answer"),       # English source, for the Show English button
            "english_question": result.get("english_question"),   # the question as the RAG engine saw it
        }

        # Language check: run the typed text through GlotLID and warn if it doesn't
        # match the selected language (detect() returns None when it can't tell).
        from assistant import language_detect
        detected = language_detect.detect(question)
        if detected and detected != language_code:
            labels = {code: label for label, code in config.LANGUAGES.items()}
            answer["warnings"] = list(answer["warnings"]) + [
                f"You selected {labels.get(language_code, language_code)}, but your question looks like "
                f"{labels.get(detected, detected)}. Answering in "
                f"{labels.get(language_code, language_code)} as selected — switch the language if that's wrong."
            ]
            answer["lang_mismatch"] = detected        # offer a one-click re-ask in this language
            answer["source_question"] = question

        show_answer(answer, stream=True)
    messages.append(answer)
    _save_history()                          # keep history across refreshes


# 7. MAIN AREA
# Active language comes from the pill selection (the pills widget lives in the input bar below;
# its choice persists in session_state, so we can read it before rendering it).
_show_lang = config.MULTILINGUAL_ENABLED and len(config.LANGUAGES) > 1
_show_mic = config.ASR_ENABLED and config.NATLAS_BASE_URL
language_code = config.LANGUAGES.get(st.session_state.get("langpills") or "English",
                                     "english") if _show_lang else "english"

# A sample card, a voice transcript, or a typed/sent question arrives via "pending".
pending = st.session_state.pop("pending", None)

# --- Welcome screen: only for an empty chat -----------------------------------
if not messages and not pending:
    st.markdown(
        f"<div class='welcome'><div class='w-mark'>{theme.MARK_SVG}</div>"
        "<div class='w-hi'>Hi, I'm LegalAidGPT</div>"
        "<div class='w-sub'>How can I help with your legal situation today?</div></div>",
        unsafe_allow_html=True,
    )
    starters = config.SAMPLE_QUESTIONS[:MAX_STARTER_CARDS]
    cards = st.columns(len(starters))
    for i, starter in enumerate(starters):
        with cards[i]:
            if st.button(starter, use_container_width=True, key=f"sample_{i}"):
                st.session_state.pending = starter
                st.rerun()
    st.markdown(
        "<div class='w-note'>Answers come from Nigerian legal texts and show where they are from.</div>",
        unsafe_allow_html=True,
    )

# --- Messages already in this chat ---------------------------------------------
for m in messages:
    with st.chat_message(m["role"]):
        if m["role"] == "assistant":
            show_answer(m)
        else:
            st.markdown(m["content"])

# --- The new question (renders above the input bar) ---------------------------
if pending:
    answer_question(pending)


# --- Input bar (normal flow): language pills above, then [ text | mic | send ] -----
def _flag_submit():
    st.session_state["_submit"] = True

with st.container(key="inputbar"):
    if _show_lang:
        st.columns([1, 3, 1])[1].pills("Language", list(config.LANGUAGES),
            default="English", key="langpills", label_visibility="collapsed")
    _nonce = st.session_state.get("qnonce", 0)
    _qkey = f"qbox_{_nonce}"
    _row = st.columns([6, 1, 1] if _show_mic else [7, 1], vertical_alignment="center")
    _row[0].text_input("Ask", key=_qkey, label_visibility="collapsed", on_change=_flag_submit,
                       placeholder="Ask anything about your legal situation")
    _mnonce = st.session_state.get("micnonce", 0)
    audio = _row[1].audio_input("Record", key=f"mic_{_mnonce}", label_visibility="collapsed") if _show_mic else None
    _send = _row[-1].button("", key="sendbtn")   # arrow drawn via CSS (font-independent)

# Typed or clicked-send question -> stash in "pending" and rerun (clears the box via a new key).
_text = (st.session_state.get(_qkey) or "").strip()
if (st.session_state.pop("_submit", False) or _send) and _text:
    st.session_state["pending"] = _text
    st.session_state["qnonce"] = _nonce + 1
    st.rerun()

# Voice question -> transcribe -> pending -> rerun.
if _show_mic and audio is not None:
    import hashlib
    _bytes = audio.getvalue()
    _fp = hashlib.md5(_bytes).hexdigest()
    if _fp and _fp != st.session_state.get("last_audio"):
        st.session_state["last_audio"] = _fp
        from assistant import asr
        try:
            with st.spinner("Transcribing your speech..."):
                _tr = asr.transcribe(_bytes, language_code)
            if _tr:
                st.session_state["pending"] = _tr
                st.session_state["micnonce"] = _mnonce + 1   # reset the mic to a fresh button
                st.rerun()
            else:
                show_notice("I couldn't make out any speech — please try again.", "warn")
        except asr.AsrUnavailable as exc:
            show_notice(f"Voice transcription is unavailable right now ({exc}).", "warn")


# 8. SIDEBAR (BOTTOM PART)
#    Runs after the answer so it always shows the latest chat.
RECENT_LIMIT = 5
with history_slot:
    chats_with_messages = [cid for cid in st.session_state.order if st.session_state.chats[cid]["messages"]]
    if chats_with_messages:
        st.markdown("<div class='side-title'>Recent</div>", unsafe_allow_html=True)
        show_all = st.session_state.get("show_all_chats", False)
        visible = chats_with_messages if show_all else chats_with_messages[:RECENT_LIMIT]
        if st.session_state.current in chats_with_messages and st.session_state.current not in visible:
            visible = [st.session_state.current] + visible          # keep the open chat visible
        for chat_id in visible:
            title = re.sub(r"[*_`#\[\]]", "", st.session_state.chats[chat_id]["title"])
            row, delcol = st.columns([5, 1])
            with row:
                if chat_id == st.session_state.current:
                    st.markdown(f"<div class='hist-active'>{html.escape(title)}</div>", unsafe_allow_html=True)
                elif st.button(title, key=f"chat_{chat_id}", use_container_width=True):
                    st.session_state.current = chat_id
                    _save_history()
                    st.rerun()
            with delcol:
                if st.button("✕", key=f"del_{chat_id}", help="Delete this chat"):
                    delete_chat(chat_id)
                    st.rerun()
        if len(chats_with_messages) > RECENT_LIMIT:
            if show_all and st.button("Show fewer", key="recent_fewer", use_container_width=True):
                st.session_state.show_all_chats = False
                st.rerun()
            elif not show_all and st.button(f"Show all ({len(chats_with_messages)})",
                                            key="recent_all", use_container_width=True):
                st.session_state.show_all_chats = True
                st.rerun()

with links_slot:
    st.markdown("<div class='side-title' style='margin-top:1.2rem'>More</div>", unsafe_allow_html=True)
    theme.nav_links(skip="home")           # links to Analytics

    st.markdown(
        "<div class='side-note' style='margin-top:1.2rem'>Please do not enter ID numbers, bank details or "
        "other sensitive personal information.</div>",
        unsafe_allow_html=True,
    )
