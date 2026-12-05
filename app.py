import streamlit as st
import json
import os
import html
import base64
import time
import threading
from pathlib import Path
import streamlit.components.v1 as components

# ==========================================
# ALAPBEÁLLÍTÁSOK
# ==========================================

BASE_DIR = Path(__file__).parent
STATE_FILE = BASE_DIR / "vasalosor_allapot.json"
LOGO_FILE = BASE_DIR / "header_logo.png"

st.set_page_config(
    page_title="Vasalósor vezérlő",
    page_icon=str(LOGO_FILE) if LOGO_FILE.exists() else "🧺",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==========================================
# PARTNEREK
# ==========================================

CEGEK = [
    "1.0", "2.0", "Airport", "Ambassador", "Amberlyn",
    "Aurea", "BQA Apartman", "BQA Hotel", "BQA Spanyol",
    "City Home", "Császár", "Danube", "Flow", "Intercity",
    "Kimpton", "La Rouge", "Menza Futó", "Mika",
    "Netizen", "Noble", "President", "Stories", "Wonder"
]

CSAK_LEPEDO = ["Stories", "La Rouge"]

DEFAULT_LISTA = []

for ceg in CEGEK:
    if ceg in CSAK_LEPEDO:
        DEFAULT_LISTA.append(f"{ceg} – Lepedő")
    else:
        DEFAULT_LISTA.append(f"{ceg} – Paplan")
        DEFAULT_LISTA.append(f"{ceg} – Lepedő")


# ==========================================
# ÁLLAPOTKEZELÉS
# ==========================================

_SAVE_LOCK = threading.Lock()


def alap_allapot():
    return {
        "index": 0,
        "utolso_darab": False,
        "elvalasztott_ceg": "",
        "riasztas_id": 0,
        "lista": DEFAULT_LISTA
    }


def save_state(state):
    try:
        with _SAVE_LOCK:
            temp_file = f"{STATE_FILE}.{os.getpid()}.{threading.get_ident()}.tmp"

            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=4)

            os.replace(temp_file, STATE_FILE)

    except Exception as e:
        st.error(f"Mentési hiba: {e}")


def load_state():
    state = alap_allapot()

    try:
        if STATE_FILE.exists():
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                old_state = json.load(f)

            if isinstance(old_state, dict):
                state.update(old_state)

    except Exception:
        pass

    state["lista"] = DEFAULT_LISTA

    try:
        state["index"] = int(state.get("index", 0))
    except (ValueError, TypeError):
        state["index"] = 0

    state["index"] = max(0, min(state["index"], len(DEFAULT_LISTA) - 1))
    state["utolso_darab"] = bool(state.get("utolso_darab", False))
    state["elvalasztott_ceg"] = str(state.get("elvalasztott_ceg", ""))

    try:
        state["riasztas_id"] = int(state.get("riasztas_id", 0))
    except (ValueError, TypeError):
        state["riasztas_id"] = 0

    return state


def update_state(**kwargs):
    """Mindig a friss állapotot tölti be, és csak a megadott mezőket írja."""
    with _SAVE_LOCK:
        pass
    state = load_state()
    state.update(kwargs)
    save_state(state)
    return state


# ==========================================
# MEGJELENÉS
# ==========================================

st.markdown("""
<style>

.stApp {
    background:
        radial-gradient(
            circle at top,
            #26313a 0%,
            #111820 55%,
            #090d12 100%
        );
    color: #f2f4f5;
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 1rem;
    max-width: 1000px;
}

header[data-testid="stHeader"] {
    background: transparent;
}

footer,
#MainMenu {
    visibility: hidden;
}

html, body, .stApp {
    min-height: 100%;
}

div[data-baseweb="popover"] {
    max-height: 65vh !important;
}

div[data-baseweb="popover"] [role="listbox"],
div[data-baseweb="menu"] {
    max-height: 65vh !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
    -webkit-overflow-scrolling: touch !important;
    overscroll-behavior-y: contain !important;
    touch-action: pan-y !important;
}

div[data-baseweb="popover"] [role="option"],
div[data-baseweb="menu"] [role="option"] {
    touch-action: pan-y !important;
    min-height: 48px !important;
}

/* LOGÓ – VALÓDI KÉPERNYŐKÖZÉPRE IGAZÍTÁS */

.logo-wrap {
    width: 100%;
    display: flex;
    justify-content: center;
    align-items: center;
    margin: 0 auto 8px auto;
    text-align: center;
}

.logo-wrap img {
    display: block;
    width: min(400px, 60vw);
    max-width: 100%;
    height: auto;
    margin: 0 auto;
    object-fit: contain;
}

.main-title {
    text-align: center;
    font-size: clamp(25px, 4vw, 38px);
    font-weight: 900;
    letter-spacing: 2px;
    color: #f0bd55;
    margin-top: 12px;
    margin-bottom: 5px;
}

.sub-title {
    text-align: center;
    color: #9ba9b5;
    font-size: 13px;
    letter-spacing: 3px;
    margin-bottom: 30px;
}

.status-normal {
    text-align: center;
    color: #8be0a8;
    font-size: 20px;
    font-weight: 800;
    padding: 20px 5px;
    letter-spacing: 1px;
}

.wait-message {
    text-align: center;
    color: #9bd9ad;
    font-size: 17px;
    font-weight: 700;
    padding: 18px 5px;
}

.status-alert {
    text-align: center;
    color: #ff6262;
    font-size: clamp(25px, 5vw, 42px);
    font-weight: 900;
    padding: 15px 5px;
    animation: villogas 1s infinite;
}

@keyframes villogas {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.35; }
}

.work-label {
    text-align: center;
    color: #aeb9c3;
    font-size: 15px;
    letter-spacing: 2px;
    margin-top: 20px;
}

.work-name {
    text-align: center;
    color: #f0bd55;
    font-size: clamp(24px, 5vw, 42px);
    font-weight: 900;
    margin-top: 10px;
    margin-bottom: 25px;
}

div[data-testid="stSelectbox"] label {
    color: #f0bd55 !important;
    font-size: 18px !important;
    font-weight: 800 !important;
    margin-bottom: 10px !important;
}

div[data-testid="stSelectbox"] [data-baseweb="select"] > div,
div[data-testid="stSelectbox"] [data-baseweb="select"] > div:focus,
div[data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within,
div[data-testid="stSelectbox"] [data-baseweb="select"] > div:active {
    background: #263541 !important;
    border: 2px solid #d9ad50 !important;
    border-color: #d9ad50 !important;
    border-radius: 13px !important;
    min-height: 65px !important;
    color: #ffffff !important;
    box-shadow: none !important;
    outline: none !important;
}

div[data-testid="stSelectbox"] *,
div[data-testid="stSelectbox"] *:focus,
div[data-testid="stSelectbox"] *:focus-visible,
div[data-testid="stSelectbox"] *:active {
    outline: none !important;
    box-shadow: none !important;
}

div[data-testid="stSelectbox"] [data-baseweb="select"] span {
    color: #ffffff !important;
    font-size: 18px !important;
    font-weight: 700 !important;
}

div[data-testid="stSelectbox"] svg {
    fill: #f0bd55 !important;
}

.stButton > button {
    width: 100%;
    min-height: 68px;
    border-radius: 13px;
    border: none;
    font-size: 17px;
    font-weight: 900;
    letter-spacing: 1px;
    transition: 0.2s;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(
        135deg,
        #dba83f,
        #f2cb72
    );
    color: #171b20;
}

.stButton > button[kind="primary"]:hover {
    background: #ffdc8a;
    color: #111820;
    transform: scale(1.01);
}

.stButton > button:not([kind="primary"]) {
    background: #263641;
    color: #ffffff;
    border: 1px solid #536574;
}

.stButton > button:not([kind="primary"]):hover {
    background: #344957;
    border-color: #e0b65c;
}

.alert-box {
    background: #301d20;
    border: 2px solid #d94c52;
    border-radius: 16px;
    padding: 22px 12px;
    margin-top: 15px;
    margin-bottom: 20px;
    box-shadow: 0 0 18px rgba(220, 65, 65, 0.16);
}

.alert-box .work-label {
    color: #ffaaaa;
    margin-top: 0;
}

.alert-box .work-name {
    color: #ffffff;
    margin-bottom: 5px;
}

/* Heartbeat jelző – láthatatlan */
.vs-tick {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    opacity: 0;
    pointer-events: none;
    font-size: 1px;
}

/* ELÖL / HÁTUL KAPCSOLÓ – BAL FELSŐ SAROK */

.st-key-station_switcher {
    position: fixed !important;
    left: 12px !important;
    right: auto !important;
    top: calc(12px + env(safe-area-inset-top)) !important;
    bottom: auto !important;
    width: 133px !important;
    z-index: 999999 !important;
    background: rgba(17, 24, 32, 0.92) !important;
    border: 1px solid rgba(217, 173, 80, 0.3);
    border-radius: 10px;
    padding: 4px !important;
    box-shadow: 0 3px 12px rgba(0,0,0,0.3);
}

.st-key-station_switcher [data-testid="stHorizontalBlock"] {
    gap: 3px !important;
}

.st-key-station_switcher .stButton > button {
    min-height: 26px !important;
    height: 26px !important;
    padding: 1px 3px !important;
    font-size: 9px !important;
    letter-spacing: 0 !important;
    border-radius: 6px !important;
}

@media (max-width: 600px) {
    .st-key-station_switcher {
        left: 8px !important;
        top: calc(8px + env(safe-area-inset-top)) !important;
        width: 133px !important;
    }
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# LOGÓ ÉS CÍM
# ==========================================

def logo_megjelenites():

    if LOGO_FILE.exists():
        with open(LOGO_FILE, "rb") as f:
            logo_data = base64.b64encode(f.read()).decode("utf-8")

        st.markdown(
            f"""
            <div class="logo-wrap">
                <img
                    src="data:image/png;base64,{logo_data}"
                    alt="Vasalósor logó"
                >
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="main-title">VASALÓSOR</div>',
            unsafe_allow_html=True
        )


def cim_megjelenites():
    st.markdown(
        '<div class="main-title">VASALÓSOR VEZÉRLŐ</div>',
        unsafe_allow_html=True
    )


# ==========================================
# ELÜLSŐ KEZELŐÁLLOMÁS
# ==========================================

def elso_nezet():

    state = load_state()

    logo_megjelenites()
    cim_megjelenites()

    st.markdown(
        '<div class="sub-title">ELÜLSŐ KEZELŐÁLLOMÁS</div>',
        unsafe_allow_html=True
    )

    if state["utolso_darab"]:
        st.markdown(
            '<div class="wait-message">'
            'A hátulsó kezelőállomás nyugtázására vár.'
            '</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="status-normal">🟢 NORMÁL MENETBEN</div>',
            unsafe_allow_html=True
        )

    st.markdown(
        '<div class="work-label">AKTUÁLIS MUNKA</div>',
        unsafe_allow_html=True
    )

    selected = st.selectbox(
        "Kérlek válassz!",
        DEFAULT_LISTA,
        index=state["index"],
        key="aktualis_selectbox"
    )

    selected_index = DEFAULT_LISTA.index(selected)

    if selected_index != state["index"]:
        update_state(index=selected_index)

    st.markdown(
        f'<div class="work-name">{html.escape(selected)}</div>',
        unsafe_allow_html=True
    )

    if st.button(
        "🔔  UTOLSÓ DARAB / ELVÁLASZTÓ BEKÜLDVE",
        type="primary",
        use_container_width=True
    ):
        cur = load_state()
        update_state(
            index=DEFAULT_LISTA.index(selected),
            elvalasztott_ceg=selected,
            utolso_darab=True,
            riasztas_id=cur.get("riasztas_id", 0) + 1
        )
        st.rerun()


# ==========================================
# HÁTSÓ KEZELŐÁLLOMÁS
# ==========================================

def hatso_nezet():

    state = load_state()

    logo_megjelenites()
    cim_megjelenites()

    st.markdown(
        '<div class="sub-title">HÁTSÓ KEZELŐÁLLOMÁS</div>',
        unsafe_allow_html=True
    )

    aktualis_munka = DEFAULT_LISTA[state["index"]]

    st.markdown(
        '<div class="work-label">KÖVETKEZŐ AKTUÁLIS MUNKA</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="work-name">{html.escape(aktualis_munka)}</div>',
        unsafe_allow_html=True
    )

    if state["utolso_darab"]:

        st.markdown(
            '<div class="status-alert">'
            '⚠ ELVÁLASZTÓ ÉRKEZETT ⚠'
            '</div>',
            unsafe_allow_html=True
        )

        bekuldott_munka = html.escape(state["elvalasztott_ceg"])

        # A hangot a háttérben futó figyelő szólaltatja meg (lásd lent),
        # amíg ez a piros doboz látható. Nincs külső hangfájl.
        st.markdown(
            f"""
            <div class="alert-box" data-riasztas="{state.get('riasztas_id', 0)}">
                <div class="work-label">
                    ELVÁLASZTÓ BEKÜLDVE
                </div>
                <div class="work-name">
                    {bekuldott_munka}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        if st.button(
            "✓  KIVÉVE / NYUGTÁZÁS",
            type="primary",
            use_container_width=True
        ):
            update_state(utolso_darab=False, elvalasztott_ceg="")
            st.rerun()

    else:

        st.markdown(
            '<div class="status-normal">🟢 NORMÁL MENETBEN</div>',
            unsafe_allow_html=True
        )


# ==========================================
# HÁTTÉRFIGYELŐ: TELJES KÉPERNYŐ, BILLENTYŰZET-TILTÁS,
# KIJELZŐ ÉBREN TARTÁSA, RIASZTÓ HANG, ÖNGYÓGYÍTÓ ÚJRATÖLTÉS
# ==========================================

components.html("""
<script>
(function () {
    let parentDoc;
    try { parentDoc = window.parent.document; } catch (e) { return; }
    if (parentDoc.getElementById("vasalosor-core")) return;

    function core() {
        if (window.__vsCore) return;
        window.__vsCore = true;
        const doc = document;

        // ---------- Teljes képernyő gomb ----------
        const fb = doc.createElement("button");
        fb.type = "button";
        fb.innerHTML = "⛶";
        fb.title = "Teljes képernyő be / ki";
        fb.style.cssText = "position:fixed;left:12px;bottom:calc(12px + env(safe-area-inset-bottom));width:42px;height:42px;border-radius:50%;border:1px solid rgba(220,190,120,0.45);background:rgba(28,39,49,0.88);color:#e8bd62;font-size:25px;line-height:1;display:flex;align-items:center;justify-content:center;z-index:2147483647;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,0.35);";
        doc.body.appendChild(fb);
        fb.addEventListener("click", async function () {
            try {
                if (!doc.fullscreenElement) await doc.documentElement.requestFullscreen();
                else await doc.exitFullscreen();
            } catch (e) {}
        });

        // ---------- Billentyűzet soha ne ugorjon fel ----------
        const SEL = 'div[data-testid="stSelectbox"] input';
        function lockAll() {
            doc.querySelectorAll(SEL).forEach(function (m) {
                if (m.readOnly && m.getAttribute("inputmode") === "none") return;
                m.readOnly = true;
                m.setAttribute("readonly", "readonly");
                m.setAttribute("inputmode", "none");
                m.setAttribute("autocomplete", "off");
                m.setAttribute("autocorrect", "off");
                m.setAttribute("spellcheck", "false");
            });
        }
        lockAll();
        new MutationObserver(lockAll).observe(doc.body, {childList: true, subtree: true});
        doc.addEventListener("focusin", lockAll, true);

        // ---------- Kijelző ébren tartása ----------
        let wl = null;
        async function wake() {
            try {
                if (navigator.wakeLock && !doc.hidden && !wl) {
                    wl = await navigator.wakeLock.request("screen");
                    wl.addEventListener("release", function () { wl = null; });
                }
            } catch (e) { wl = null; }
        }
        wake();
        setInterval(wake, 20000);

        // ---------- Riasztó hang (beépített, internet nélkül) ----------
        let ctx = null;
        function getCtx() {
            if (!ctx) {
                const C = window.AudioContext || window.webkitAudioContext;
                if (!C) return null;
                ctx = new C();
            }
            return ctx;
        }
        function unlock() {
            try {
                const c = getCtx();
                if (c && c.state !== "running") c.resume();
            } catch (e) {}
        }
        ["pointerdown", "touchstart", "mousedown", "click", "keydown"].forEach(function (ev) {
            doc.addEventListener(ev, unlock, true);
        });
        function tone(c, freq, start, dur) {
            const o = c.createOscillator();
            const g = c.createGain();
            o.type = "square";
            o.frequency.value = freq;
            g.gain.setValueAtTime(0.0001, start);
            g.gain.exponentialRampToValueAtTime(0.35, start + 0.02);
            g.gain.exponentialRampToValueAtTime(0.0001, start + dur);
            o.connect(g);
            g.connect(c.destination);
            o.start(start);
            o.stop(start + dur + 0.05);
        }
        function beep() {
            try {
                const c = getCtx();
                if (!c) return;
                if (c.state !== "running") { c.resume(); }
                if (c.state !== "running") return;
                const t = c.currentTime;
                tone(c, 880, t, 0.25);
                tone(c, 660, t + 0.3, 0.25);
            } catch (e) {}
        }
        setInterval(function () {
            if (doc.querySelector(".alert-box")) beep();
        }, 800);

        // ---------- Heartbeat: ha elakad a frissítés, újratölt ----------
        let last = "", lastChange = Date.now();
        setInterval(function () {
            if (doc.hidden) return;
            const el = doc.querySelector(".vs-tick");
            const v = el ? (el.textContent || "").trim() : "";
            if (v && v !== last) { last = v; lastChange = Date.now(); return; }
            if (Date.now() - lastChange > 30000) {
                lastChange = Date.now();
                window.location.reload();
            }
        }, 5000);

        doc.addEventListener("visibilitychange", function () {
            if (!doc.hidden) {
                lastChange = Date.now();
                wake();
                unlock();
            }
        });
    }

    const s = parentDoc.createElement("script");
    s.id = "vasalosor-core";
    s.textContent = "(" + core.toString() + ")();";
    parentDoc.head.appendChild(s);
})();
</script>
""", height=0)


# ==========================================
# KEZELŐÁLLOMÁS VÁLTÁS (URL-BEN IS TÁROLT)
# ==========================================

qp_allomas = str(st.query_params.get("allomas", "")).strip().lower()

if "kezeloallomas" not in st.session_state:
    if qp_allomas in ("hatul", "back", "hátul"):
        st.session_state["kezeloallomas"] = "HÁTUL"
    elif qp_allomas in ("elol", "front", "elöl"):
        st.session_state["kezeloallomas"] = "ELÖL"
    else:
        st.session_state["kezeloallomas"] = "ELÖL"

cel_qp = "hatul" if st.session_state["kezeloallomas"] == "HÁTUL" else "elol"
if qp_allomas != cel_qp:
    st.query_params["allomas"] = cel_qp

with st.container(key="station_switcher"):

    bal, jobb = st.columns(2)

    with bal:
        if st.button(
            "◀ ELÖL",
            use_container_width=True,
            type="primary" if st.session_state["kezeloallomas"] == "ELÖL" else "secondary",
            key="station_front"
        ):
            st.session_state["kezeloallomas"] = "ELÖL"
            st.query_params["allomas"] = "elol"
            st.rerun()

    with jobb:
        if st.button(
            "HÁTUL ▶",
            use_container_width=True,
            type="primary" if st.session_state["kezeloallomas"] == "HÁTUL" else "secondary",
            key="station_back"
        ):
            st.session_state["kezeloallomas"] = "HÁTUL"
            st.query_params["allomas"] = "hatul"
            st.rerun()


# ==========================================
# AUTOMATIKUS FRISSÍTÉS
# ==========================================

@st.fragment(run_every=1)
def futo_nezet():
    # Heartbeat: minden másodpercben változik, a háttérfigyelő ezt nézi
    st.markdown(
        f'<div class="vs-tick">{time.time():.2f}</div>',
        unsafe_allow_html=True
    )

    aktualis_qp = str(st.query_params.get("allomas", "")).strip().lower()
    if aktualis_qp in ("hatul", "back", "hátul"):
        st.session_state["kezeloallomas"] = "HÁTUL"
    elif aktualis_qp in ("elol", "front", "elöl"):
        st.session_state["kezeloallomas"] = "ELÖL"

    if st.session_state.get("kezeloallomas") == "HÁTUL":
        hatso_nezet()
    else:
        elso_nezet()


futo_nezet()
