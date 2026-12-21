# AITIP Security Dashboard - scan console + threat detail view.
# Runs against the FastAPI backend in backend/ (default http://127.0.0.1:8000).
#
# UI-only revision: every API endpoint, request payload and response field is
# unchanged. Only layout, styling and presentation were improved.

import os
from html import escape as esc

import pandas as pd
import requests
import streamlit as st


st.set_page_config(
    page_title="AAITIP Security Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------------- #
# Design tokens + global CSS
# --------------------------------------------------------------------------- #
INK = "#16222E"
MUTED = "#5B6B7A"
LINE = "#DDE3E9"
SURFACE = "#FFFFFF"
PAGE_BG = "#F3F5F7"
ACCENT = "#1F4E79"

STATUS_META = {
    "HIGH": {"fg": "#B42318", "bg": "#FDECEA", "icon": "🔴", "label": "High risk"},
    "MEDIUM": {"fg": "#B54708", "bg": "#FEF0C7", "icon": "🟠", "label": "Medium risk"},
    "SAFE": {"fg": "#067647", "bg": "#DCF5E7", "icon": "🟢", "label": "Safe"},
}

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, .stApp, .stMarkdown, p, label, h1, h2, h3, h4, h5, h6,
button, input, textarea, select {{
    font-family: 'Manrope', system-ui, -apple-system, 'Segoe UI', sans-serif;
}}

.stApp {{ background: {PAGE_BG}; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1280px; }}
#MainMenu, footer {{ visibility: hidden; }}

/* Hero band */
.hero {{
    background: {INK};
    color: #F4F7FA;
    border-radius: 14px;
    padding: 26px 30px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 24px;
    flex-wrap: wrap;
    margin-bottom: 22px;
}}
.hero-title {{ font-size: 1.85rem; font-weight: 800; letter-spacing: -0.02em; line-height: 1.15; }}
.hero-sub {{ color: #A9B8C6; margin-top: 6px; font-size: 0.98rem; max-width: 560px; }}
.hero-legend {{ display: flex; gap: 8px; flex-wrap: wrap; }}
.legend-chip {{
    font-size: 0.8rem; font-weight: 600; padding: 6px 12px; border-radius: 999px;
    background: rgba(255,255,255,0.08); color: #E6EDF3; border: 1px solid rgba(255,255,255,0.14);
}}
.legend-dot {{ display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:7px; }}

/* Section headings */
.section-title {{ font-size: 1.15rem; font-weight: 700; color: {INK}; margin: 8px 0 2px 0; }}
.section-sub {{ color: {MUTED}; font-size: 0.9rem; margin-bottom: 12px; }}

/* Metric cards */
.kpi {{
    background: {SURFACE}; border: 1px solid {LINE}; border-radius: 12px;
    padding: 16px 18px; border-left-width: 5px;
}}
.kpi-label {{ color: {MUTED}; font-size: 0.82rem; font-weight: 600; }}
.kpi-value {{ color: {INK}; font-size: 2rem; font-weight: 800; line-height: 1.15; margin-top: 2px; }}

/* Verdict card */
.verdict {{
    background: {SURFACE}; border: 1px solid {LINE}; border-radius: 14px;
    padding: 20px 22px; border-left-width: 6px;
}}
.verdict-top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; flex-wrap: wrap; }}
.verdict-title {{ font-size: 1.25rem; font-weight: 800; color: {INK}; }}
.verdict-meta {{ color: {MUTED}; font-size: 0.88rem; margin-top: 4px; }}
.verdict-score {{ text-align: right; }}
.verdict-score .num {{ font-size: 2.3rem; font-weight: 800; line-height: 1; }}
.verdict-score .cap {{ color: {MUTED}; font-size: 0.78rem; font-weight: 600; }}

.badge {{
    display: inline-block; font-size: 0.78rem; font-weight: 700;
    padding: 4px 11px; border-radius: 999px;
}}
.chip {{
    display: inline-block; font-size: 0.82rem; font-weight: 600; color: {INK};
    background: #EAEFF4; border: 1px solid {LINE}; padding: 4px 11px; border-radius: 8px;
}}
.chip-arrow {{ color: {MUTED}; margin: 0 8px; }}
.mono {{ font-family: 'JetBrains Mono', ui-monospace, Menlo, monospace; font-size: 0.85rem; }}

/* Risk meter with threshold ticks */
.meter {{ position: relative; height: 10px; background: #E7ECF1; border-radius: 999px; margin: 16px 0 6px 0; }}
.meter-fill {{ height: 100%; border-radius: 999px; }}
.meter-tick {{ position: absolute; top: -3px; width: 2px; height: 16px; background: {INK}; opacity: 0.35; }}
.meter-scale {{ position: relative; height: 16px; font-size: 0.72rem; color: {MUTED}; font-weight: 600; }}
.meter-scale span {{ position: absolute; transform: translateX(-50%); }}

/* Evidence rows */
.evidence {{
    background: {SURFACE}; border: 1px solid {LINE}; border-radius: 10px;
    padding: 11px 14px; margin-bottom: 8px; display: flex; gap: 12px; align-items: flex-start;
}}
.evidence-feature {{ font-weight: 700; color: {INK}; }}
.evidence-detail {{ color: {MUTED}; font-size: 0.9rem; margin-top: 2px; }}

/* Tabs + buttons */
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; border-bottom: 1px solid {LINE}; }}
.stTabs [data-baseweb="tab"] {{ font-weight: 700; padding: 10px 18px; }}
.stTabs [data-baseweb="tab-highlight"] {{ background-color: {ACCENT}; }}
.stTabs [aria-selected="true"] {{ color: {ACCENT}; }}

.stButton > button {{ border-radius: 9px; font-weight: 700; padding: 0.5rem 1.1rem; }}
.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"] {{
    background: {ACCENT}; border-color: {ACCENT}; color: #fff;
}}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {{
    background: #17405F; border-color: #17405F;
}}

[data-testid="stSidebar"] {{ background: #E9EEF3; border-right: 1px solid {LINE}; }}
[data-testid="stDataFrame"] {{ border: 1px solid {LINE}; border-radius: 10px; overflow: hidden; }}

@media (prefers-reduced-motion: no-preference) {{
    .meter-fill {{ transition: width .35s ease; }}
}}
</style>
""",
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------- #
# Sidebar (connection settings)
# --------------------------------------------------------------------------- #
st.sidebar.markdown("### 🛡️ AAITIP")
st.sidebar.caption("Threat intelligence console")

API = st.sidebar.text_input(
    "AITIP API",
    os.getenv("AITIP_API", "http://127.0.0.1:8000"),
    help="Base URL of the FastAPI backend.",
).rstrip("/")

api_status_slot = st.sidebar.empty()

HIGH_RISK_THRESHOLD = 0.70
MEDIUM_RISK_THRESHOLD = 0.40


# --------------------------------------------------------------------------- #
# API helpers (unchanged)
# --------------------------------------------------------------------------- #
def api_get(path: str, timeout: int = 10):
    response = requests.get(f"{API}{path}", timeout=timeout)
    response.raise_for_status()
    return response.json()


def api_post(path: str, timeout: int = 30, **kwargs):
    response = requests.post(f"{API}{path}", timeout=timeout, **kwargs)
    response.raise_for_status()
    return response.json()


def status_for(risk: float) -> str:
    if risk >= HIGH_RISK_THRESHOLD:
        return "HIGH"
    if risk >= MEDIUM_RISK_THRESHOLD:
        return "MEDIUM"
    return "SAFE"


def type_label(artifact_type: str) -> str:
    return {
        "url": "URL",
        "message": "SMS",
        "file": "File",
        "qr": "QR",
    }.get((artifact_type or "").lower(), (artifact_type or "—").upper())


def normalize_created_at(value):
    """Convert supported timestamp formats into a readable time."""
    if not value:
        return "—"

    try:
        if isinstance(value, (int, float)):
            return pd.to_datetime(value, unit="s").strftime("%I:%M %p")
        return pd.to_datetime(value).strftime("%I:%M %p")
    except Exception:
        return str(value)


def normalize_recent(items):
    """Map /scans/recent rows onto the dashboard table schema."""
    rows = []

    for item in items or []:
        try:
            risk = float(item.get("risk") or item.get("risk_score") or 0.0)
        except (TypeError, ValueError):
            risk = 0.0

        rows.append(
            {
                "Time": normalize_created_at(item.get("created_at")),
                "Type": type_label(item.get("artifact_type")),
                "Indicator": (
                    item.get("indicator_key")
                    or item.get("indicator")
                    or item.get("scan_id")
                    or ""
                ),
                "Risk": round(risk, 2),
                "Status": status_for(risk),
                "_scan_id": item.get("scan_id"),
                "_kind": item.get("artifact_type"),
                "_classification": item.get("classification"),
                "_confidence": item.get("confidence"),
                "_explanation": item.get("explanation") or [],
            }
        )

    return rows


# --------------------------------------------------------------------------- #
# UI helpers
# --------------------------------------------------------------------------- #
def to_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def fmt_confidence(value):
    """Show 0-1 confidences as a percentage; leave anything else as returned."""
    if value is None or value == "":
        return "—"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if 0.0 <= number <= 1.0:
        return f"{number:.0%}"
    return f"{number:g}"


def badge_html(status: str) -> str:
    meta = STATUS_META[status]
    return (
        f'<span class="badge" style="color:{meta["fg"]};background:{meta["bg"]}">'
        f'{meta["icon"]} {meta["label"]}</span>'
    )


def risk_meter_html(risk: float) -> str:
    """Horizontal meter with ticks at the medium and high thresholds."""
    status = status_for(risk)
    color = STATUS_META[status]["fg"]
    pct = max(0.0, min(risk, 1.0)) * 100
    med = MEDIUM_RISK_THRESHOLD * 100
    high = HIGH_RISK_THRESHOLD * 100
    return (
        '<div class="meter">'
        f'<div class="meter-fill" style="width:{pct:.0f}%;background:{color}"></div>'
        f'<div class="meter-tick" style="left:{med:.0f}%"></div>'
        f'<div class="meter-tick" style="left:{high:.0f}%"></div>'
        "</div>"
        '<div class="meter-scale">'
        '<span style="left:0%;transform:none">0</span>'
        f'<span style="left:{med:.0f}%">{MEDIUM_RISK_THRESHOLD:.2f}</span>'
        f'<span style="left:{high:.0f}%">{HIGH_RISK_THRESHOLD:.2f}</span>'
        '<span style="left:100%;transform:translateX(-100%)">1</span>'
        "</div>"
    )


def section_header(title: str, subtitle: str = ""):
    st.markdown(f'<div class="section-title">{esc(title)}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="section-sub">{esc(subtitle)}</div>', unsafe_allow_html=True)


def render_hero():
    legend = "".join(
        f'<span class="legend-chip"><span class="legend-dot" style="background:{color}"></span>{text}</span>'
        for color, text in [
            ("#4ADE80", f"Safe &lt; {MEDIUM_RISK_THRESHOLD:.2f}"),
            ("#FBBF24", f"Medium {MEDIUM_RISK_THRESHOLD:.2f}–{HIGH_RISK_THRESHOLD - 0.01:.2f}"),
            ("#F87171", f"High ≥ {HIGH_RISK_THRESHOLD:.2f}"),
        ]
    )
    st.markdown(
        '<div class="hero"><div>'
        '<div class="hero-title">AITIP Security Dashboard</div>'
        '<div class="hero-sub">Scan a URL, message, file or QR code, then review the evidence '
        "behind the verdict and record your decision.</div></div>"
        f'<div class="hero-legend">{legend}</div></div>',
        unsafe_allow_html=True,
    )


def render_metrics(rows):
    total = len(rows)
    threats = sum(1 for row in rows if row["Status"] in ("HIGH", "MEDIUM"))
    high = sum(1 for row in rows if row["Status"] == "HIGH")
    safe = sum(1 for row in rows if row["Status"] == "SAFE")

    cards = [
        ("Total scans", total, ACCENT),
        ("Threats detected", threats, STATUS_META["MEDIUM"]["fg"]),
        ("High risk", high, STATUS_META["HIGH"]["fg"]),
        ("Safe", safe, STATUS_META["SAFE"]["fg"]),
    ]

    for column, (label, value, color) in zip(st.columns(4), cards):
        column.markdown(
            f'<div class="kpi" style="border-left-color:{color}">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}</div></div>',
            unsafe_allow_html=True,
        )


def render_explanation(explanation):
    if not explanation:
        st.info("The backend returned no evidence items for this scan.")
        return

    icons = {
        "risk+": "🔴",
        "risk-": "🟢",
        "context": "🔵",
    }

    for item in explanation:
        if isinstance(item, dict):
            impact = item.get("impact", "context")
            feature = esc(str(item.get("feature", "feature")))
            detail = esc(str(item.get("detail", "")))
            icon = icons.get(impact, "🔵")
            st.markdown(
                f'<div class="evidence"><div>{icon}</div><div>'
                f'<div class="evidence-feature">{feature}</div>'
                f'<div class="evidence-detail">{detail}</div></div></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="evidence"><div>🔵</div><div>{esc(str(item))}</div></div>',
                unsafe_allow_html=True,
            )


def render_graph_context(scan_id, kind):
    try:
        summary = api_get("/api/v1/graph/summary")
    except Exception:
        summary = None

    if summary:
        st.caption(
            f"Graph holds {summary.get('nodes', 0)} nodes and "
            f"{summary.get('edges', 0)} edges."
        )

    kind_label = (kind or "artifact").capitalize()
    st.markdown(
        f'<span class="chip">{esc(kind_label)}</span><span class="chip-arrow">→</span>'
        '<span class="chip">Indicator</span><span class="chip-arrow">→</span>'
        '<span class="chip">Campaign</span>',
        unsafe_allow_html=True,
    )
    st.code(f"{kind or 'artifact'}:{scan_id or '—'}", language=None)


def record_feedback(scan_id, label, analyst):
    result = api_post(
        "/api/v1/feedback",
        json={
            "scan_id": scan_id,
            "verified_label": label,
            "analyst": analyst or None,
        },
    )

    st.success(
        f"Recorded **{label}** for scan `{scan_id}`. "
        "Graph context updated."
    )
    with st.expander("Backend response"):
        st.json(result)


def render_verdict_card(
    *, title, subtitle, risk, confidence, classification
):
    status = status_for(risk)
    color = STATUS_META[status]["fg"]
    cls_text = str(classification).title() if classification else STATUS_META[status]["label"]

    st.markdown(
        f'<div class="verdict" style="border-left-color:{color}">'
        '<div class="verdict-top"><div>'
        f'<div class="verdict-title">{esc(title)}</div>'
        f'<div class="verdict-meta">{subtitle}</div>'
        f'<div style="margin-top:10px">{badge_html(status)} '
        f'<span class="chip">Class: {esc(cls_text)}</span> '
        f'<span class="chip">Confidence: {esc(fmt_confidence(confidence))}</span></div>'
        "</div>"
        f'<div class="verdict-score"><div class="num" style="color:{color}">{risk:.2f}</div>'
        '<div class="cap">Risk score</div></div></div>'
        f"{risk_meter_html(risk)}</div>",
        unsafe_allow_html=True,
    )


def render_threat_details(row):
    scan_id = row.get("_scan_id")
    risk = to_float(row.get("Risk"))

    st.divider()
    section_header("🔎 Threat details", "Evidence, graph context and analyst decision for the selected scan.")

    render_verdict_card(
        title=str(row.get("Indicator") or scan_id or "Selected scan")[:90],
        subtitle=(
            f'Scan ID <span class="mono">{esc(str(scan_id))}</span> · '
            f'Type: {esc(str(row.get("Type", "—")))} · '
            f'Time: {esc(str(row.get("Time", "—")))}'
        ),
        risk=risk,
        confidence=row.get("_confidence"),
        classification=row.get("_classification"),
    )

    st.write("")
    left, right = st.columns([3, 2], gap="large")

    with left:
        st.markdown("#### Evidence")
        render_explanation(row.get("_explanation"))

        st.markdown("#### How to read this")
        st.caption(
            "Model-grounded SHAP / LIME contributions appear under Evidence "
            "when a trained model produced the score. 🔴 raises risk, "
            "🟢 lowers it, 🔵 is context."
        )

    with right:
        st.markdown("#### Graph context")
        render_graph_context(scan_id, row.get("_kind"))

        st.markdown("#### Analyst feedback")
        analyst = st.text_input(
            "Analyst identifier",
            key=f"analyst_{scan_id or 'unknown'}",
            placeholder="Your name or ID (optional)",
        )

        f1, f2 = st.columns(2)

        if f1.button(
            "Verify threat",
            key=f"verify_{scan_id or 'unknown'}",
            type="primary",
            use_container_width=True,
        ):
            try:
                record_feedback(scan_id, "malicious", analyst)
            except Exception as exc:
                st.error(f"Feedback failed: {exc}")

        if f2.button(
            "Mark benign",
            key=f"benign_{scan_id or 'unknown'}",
            use_container_width=True,
        ):
            try:
                record_feedback(scan_id, "benign", analyst)
            except Exception as exc:
                st.error(f"Feedback failed: {exc}")


# --------------------------------------------------------------------------- #
# Page
# --------------------------------------------------------------------------- #
render_hero()

section_header("Scan console", "Choose what to scan. Results appear below as soon as the scan finishes.")

with st.container(border=True):
    tab_url, tab_msg, tab_file, tab_qr = st.tabs(
        ["🔗 URL", "💬 SMS / Message", "📄 File", "▦ QR"]
    )

    with tab_url:
        url = st.text_input(
            "Scan URL",
            "http://verify-account.example/login",
        )

        if st.button("Scan URL", key="scan_url", type="primary"):
            try:
                with st.spinner("Scanning URL…"):
                    st.session_state["last_result"] = api_post(
                        "/api/v1/scan/url",
                        json={"url": url},
                    )
                st.success("URL scan completed.")
            except Exception as exc:
                st.error(f"URL scan failed: {exc}")

    with tab_msg:
        msg = st.text_area(
            "Scan message",
            "URGENT: verify your account now at "
            "http://verify-account.example/login",
            height=120,
        )

        if st.button("Scan message", key="scan_msg", type="primary"):
            try:
                # The current backend schema may use either "text" or "message".
                # "text" matches the current dashboard implementation.
                with st.spinner("Scanning message…"):
                    st.session_state["last_result"] = api_post(
                        "/api/v1/scan/message",
                        json={"text": msg},
                    )
                st.success("Message scan completed.")
            except Exception as exc:
                st.error(f"Message scan failed: {exc}")

    with tab_file:
        up = st.file_uploader(
            "Static file scan",
            key="file_up",
            help="The file is analysed statically; it is never executed.",
        )

        if up and st.button("Scan file", key="scan_file", type="primary"):
            try:
                with st.spinner(f"Scanning {up.name}…"):
                    st.session_state["last_result"] = api_post(
                        "/api/v1/scan/file",
                        files={"file": (up.name, up.getvalue())},
                    )
                st.success("File scan completed.")
            except Exception as exc:
                st.error(f"File scan failed: {exc}")

    with tab_qr:
        qr = st.file_uploader(
            "QR image scan",
            type=["png", "jpg", "jpeg"],
            key="qr_up",
        )

        if qr:
            st.image(qr, width=180, caption=qr.name)

        if qr and st.button("Scan QR", key="scan_qr", type="primary"):
            try:
                with st.spinner("Decoding and scanning QR…"):
                    st.session_state["last_result"] = api_post(
                        "/api/v1/scan/qr",
                        files={"file": (qr.name, qr.getvalue())},
                    )
                st.success("QR scan completed.")
            except Exception as exc:
                st.error(f"QR scan failed: {exc}")


last = st.session_state.get("last_result")

if last:
    st.write("")
    section_header("Latest result", "The most recent scan from this console.")

    last_risk = to_float(last.get("risk_score"))

    render_verdict_card(
        title="Scan result",
        subtitle=(
            f'Scan ID <span class="mono">{esc(str(last.get("scan_id", "—")))}</span>'
        ),
        risk=last_risk,
        confidence=last.get("confidence"),
        classification=last.get("classification"),
    )

    explanation = last.get("explanation", [])

    st.write("")
    if explanation:
        st.markdown("#### Evidence")
        render_explanation(explanation)
        with st.expander("View as table"):
            st.dataframe(
                pd.DataFrame(explanation),
                use_container_width=True,
                hide_index=True,
            )
    else:
        st.info("No explanation items returned.")


st.divider()
section_header("Recent scans", "Latest 100 scans recorded by the backend.")

if st.button("🔄 Refresh scans"):
    try:
        recent_response = api_get("/api/v1/scans/recent?limit=100")
        st.session_state["recent"] = recent_response.get("items", [])
        st.session_state["api_ok"] = True
    except Exception as exc:
        st.session_state["api_ok"] = False
        st.error(f"Could not refresh scans: {exc}")

recent = st.session_state.get("recent")

if recent is None:
    try:
        recent_response = api_get("/api/v1/scans/recent?limit=100")
        recent = recent_response.get("items", [])
        st.session_state["recent"] = recent
        st.session_state["api_ok"] = True
    except Exception as exc:
        st.session_state["api_ok"] = False
        st.warning(
            f"Could not load scans from the API: {exc}. "
            "Check that the backend is running and the API URL in the sidebar is correct."
        )
        recent = []


# Connection badge in the sidebar (reflects the last scan-list request).
api_ok = st.session_state.get("api_ok")
if api_ok is True:
    api_status_slot.success("Backend connected")
elif api_ok is False:
    api_status_slot.error("Backend unreachable")


rows = normalize_recent(recent)
render_metrics(rows)
st.write("")

if not rows:
    st.info("No scans recorded yet. Run a scan from the console above and it will appear here.")
else:
    # ---- Filters (display only) ------------------------------------------- #
    fc1, fc2, fc3 = st.columns([2, 2, 3])
    status_filter = fc1.multiselect(
        "Status",
        ["HIGH", "MEDIUM", "SAFE"],
        default=["HIGH", "MEDIUM", "SAFE"],
    )
    type_options = sorted({row["Type"] for row in rows})
    type_filter = fc2.multiselect("Type", type_options, default=type_options)
    search = fc3.text_input("Search indicator", placeholder="Filter by URL, text or scan ID")

    visible = [
        (index, row)
        for index, row in enumerate(rows)
        if row["Status"] in status_filter
        and row["Type"] in type_filter
        and (not search or search.lower() in str(row["Indicator"]).lower())
    ]

    st.caption(f"Showing {len(visible)} of {len(rows)} scans")

    if not visible:
        st.info("No scans match the current filters.")
    else:
        table = pd.DataFrame(
            [
                {
                    "Time": row["Time"],
                    "Type": row["Type"],
                    "Indicator": row["Indicator"],
                    "Risk": min(max(row["Risk"], 0.0), 1.0),
                    "Status": f'{STATUS_META[row["Status"]]["icon"]} {row["Status"]}',
                }
                for _, row in visible
            ]
        )

        st.dataframe(
            table,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Indicator": st.column_config.TextColumn("Indicator", width="large"),
                "Risk": st.column_config.ProgressColumn(
                    "Risk",
                    format="%.2f",
                    min_value=0.0,
                    max_value=1.0,
                ),
            },
        )

        # Index prefix keeps labels unique when two scans look identical.
        options = {
            f"#{position + 1}  {row['Time']} · {row['Type']} · "
            f"{str(row['Indicator'])[:40]}": index
            for position, (index, row) in enumerate(visible)
        }

        choice = st.selectbox(
            "Open a scan for details",
            ["—"] + list(options.keys()),
        )

        if choice != "—":
            selected = rows[options[choice]]

            if last and last.get("scan_id") == selected.get("_scan_id"):
                selected["_classification"] = last.get("classification")
                selected["_confidence"] = last.get("confidence")
                selected["_explanation"] = last.get("explanation") or []

            render_threat_details(selected)


with st.sidebar:
    st.divider()
    st.markdown("**Graph**")

    if st.button("Refresh graph summary", use_container_width=True):
        try:
            st.session_state["graph_summary"] = api_get(
                "/api/v1/graph/summary"
            )
        except Exception as exc:
            st.error(f"Graph refresh failed: {exc}")

    graph_summary = st.session_state.get("graph_summary")

    if graph_summary:
        g1, g2 = st.columns(2)
        g1.metric("Nodes", graph_summary.get("nodes", "—"))
        g2.metric("Edges", graph_summary.get("edges", "—"))
        with st.expander("Raw response"):
            st.json(graph_summary)