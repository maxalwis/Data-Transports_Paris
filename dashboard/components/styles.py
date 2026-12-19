"""Palette et composants de navigation."""

from html import escape

import streamlit as st

PRIMARY = "#5145E5"
SURFACE = "#0D9488"
RAIL = PRIMARY
ALERT = "#D45D48"
TEXT = "#151923"
MUTED = "#475569"
PALETTE = [PRIMARY, SURFACE, "#E4A11B", "#8067D1", ALERT,
           "#3F91C6", "#8191A6", "#A9BD83"]


def apply_styles():
    st.markdown("""
        <style>
        .stApp {
            background: #F0F2F5;
            color: #151923;
        }
        [data-testid="stHeader"] { background: transparent; }
        .block-container {
            max-width: 1560px;
            padding: 3.2rem 2rem 2.5rem;
        }
        /* Espacement des colonnes du contenu principal. */
        [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] {
            column-gap: 1.25rem !important;
        }
        h1, h2, h3 {
            color: #151923 !important;
            letter-spacing: -.035em;
        }
        [data-testid="stHeading"] h3 {
            font-size: 1.15rem;
            line-height: 1.35;
            font-weight: 650;
            padding-top: 0;
            padding-bottom: .15rem;
        }
        [data-testid="stCaptionContainer"],
        [data-testid="stCaptionContainer"] p {
            color: #475569 !important;
            opacity: 1 !important;
            font-size: .83rem;
            line-height: 1.5;
        }

        /* Navigation sombre, séparée du fond principal. */
        [data-testid="stSidebar"] {
            background: #151923;
            border: none;
            color: #FFFFFF;
        }
        [data-testid="stSidebarContent"] { background: transparent; }
        [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
            padding: 1rem 1rem 1.25rem;
        }
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            gap: .55rem;
        }
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"],
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
            color: #B5BDCD !important;
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
            color: #E8EBF3;
        }
        [data-testid="stSidebar"] hr {
            border-color: #333846 !important;
            margin: 1.15rem 0;
        }
        [data-testid="stSidebarHeader"] button {
            color: #D9DEE8 !important;
        }
        [data-testid="stSidebar"] [data-testid="stButton"] > button {
            width: 100%;
            min-height: 46px;
            padding: .65rem .85rem;
            border: 0;
            border-radius: 12px;
            background: transparent;
            color: #D9DEE8 !important;
            justify-content: flex-start;
            text-align: left;
            font-weight: 550;
            transition: background .15s ease;
        }
        [data-testid="stSidebar"] [data-testid="stButton"] > button p {
            color: inherit !important;
            font-size: .9rem;
        }
        [data-testid="stSidebar"] [data-testid="stButton"] > button:hover {
            background: #272D39;
            color: #FFFFFF !important;
        }
        [data-testid="stSidebar"] button[kind="primary"],
        [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
            background: #5145E5 !important;
            color: #FFFFFF !important;
        }
        [data-testid="stSidebar"] button:focus-visible {
            outline: 2px solid #C4BFFF;
            outline-offset: 3px;
        }
        .tp-brand {
            display: flex;
            justify-content: center;
            text-align: center;
            align-items: center;
            gap: .75rem;
            margin: .25rem 0 .4rem;
            color: #FFFFFF;
            font-size: 1.05rem;
            font-weight: 650;
            letter-spacing: -.03em;
        }
        .tp-logo {
            background: #5145E5;
            color: #FFFFFF;
            min-width: 36px;
            height: 36px;
            border-radius: 11px;
            display: grid;
            place-items: center;
            font-size: .8rem;
            font-weight: 700;
            letter-spacing: .01em;
        }

        /* En-tête compact, sans bandeau décoratif. */
        .tp-heading { margin: 0 0 .25rem; }
        .tp-heading h1 {
            font-size: clamp(1.7rem, 3vw, 2.45rem);
            font-weight: 700;
            line-height: 1.15;
            margin: 0 0 .35rem;
            padding: 0;
        }
        .tp-heading p {
            color: #475569;
            font-size: .94rem;
            margin: 0;
        }

        /* Panneaux et indicateurs. */
        div[class*="st-key-panel_"] {
            background: #FFFFFF;
            border: 1px solid #E6E9EF;
            border-radius: 20px;
            padding: 1.05rem 1.15rem;
            box-shadow: 0 2px 8px rgba(21, 25, 35, .035);
            min-width: 0;
            margin-bottom: 1.25rem;
        }
        /* Le conteneur Markdown englobe les marges de la carte. */
        [data-testid="stMarkdownContainer"]:has(> .tp-kpi) {
            display: flow-root;
        }
        .tp-kpi {
            background: #FFFFFF;
            border: 1px solid #E6E9EF;
            border-radius: 20px;
            padding: 1.15rem 1.2rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 2px 8px rgba(21, 25, 35, .035);
        }
        .tp-kpi-compact { min-height: 105px; }
        .tp-kpi-detail { min-height: 185px; }
        .tp-kpi-label {
            color: #475569;
            font-size: .86rem;
            font-weight: 550;
            margin-bottom: .45rem;
        }
        .tp-kpi-value {
            color: #151923;
            font-size: clamp(1.45rem, 2.4vw, 2.15rem);
            font-weight: 700;
            line-height: 1.2;
            letter-spacing: -.045em;
            font-variant-numeric: tabular-nums;
            overflow-wrap: anywhere;
        }
        .tp-kpi-note {
            color: #475569;
            font-size: .78rem;
            margin-top: .6rem;
            line-height: 1.5;
        }
        .tp-split {
            display: flex;
            gap: 4px;
            height: 8px;
            border-radius: 999px;
            overflow: hidden;
            margin-top: .8rem;
            background: #E6E9EF;
        }
        .tp-split-part { min-width: 0; border-radius: 999px; }
        .tp-split-labels {
            display: flex;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: .4rem;
            margin-top: .45rem;
            font-size: .75rem;
            color: #475569;
        }

        [data-testid="stDataFrame"] {
            background: #FFFFFF;
            border-radius: 12px;
            overflow: hidden;
        }
        [data-testid="stPlotlyChart"] {
            border-radius: 14px;
            overflow: hidden;
            min-width: 0;
        }
        @media (min-width: 1050px) {
            [data-testid="stSidebar"][aria-expanded="true"] {
                margin: 12px 0 12px 12px;
                height: calc(100dvh - 24px);
                width: 250px;
                min-width: 250px;
                max-width: 250px;
                border-radius: 24px;
                overflow: hidden;
            }
        }
        @media (max-width: 900px) {
            .block-container { padding: 3rem 1rem 1.5rem; }
            .tp-kpi-value { font-size: 1.55rem; }
            div[class*="st-key-panel_"] { padding: .9rem; }
        }
        
        /* Selecteur du pipeline de monitoring */
        .st-key-monitoring_pipeline label p {
            color: #475569 !important;
            font-size: .85rem !important;
            font-weight: 600 !important;
        }

        .st-key-monitoring_pipeline [data-baseweb="select"] > div {
            background: #F8FAFC !important;
            border: 1px solid #ABB4C4 !important;
            border-radius: 10px !important;
            min-height: 46px;
            cursor: pointer !important;
            transition: border-color .15s, box-shadow .15s;
        }

        .st-key-monitoring_pipeline [data-baseweb="select"] > div:hover {
            background: #FFFFFF !important;
            border-color: #5145E5 !important;
            box-shadow: 0 0 0 3px rgba(81, 69, 229, .08);
        }

        .st-key-monitoring_pipeline [data-baseweb="select"]:focus-within > div {
            border-color: #5145E5 !important;
            box-shadow: 0 0 0 3px rgba(81, 69, 229, .12);
        }

        /* Alignement des boutons de navigation */
        [data-testid="stSidebar"] [data-testid="stButton"] > button {
            display: flex !important;
            justify-content: flex-start !important;
            align-items: center !important;
            text-align: left !important;
            padding-left: 1rem !important;
            gap: .65rem !important;
        }

        [data-testid="stSidebar"] [data-testid="stButton"] > button > div,
        [data-testid="stSidebar"] [data-testid="stButton"] > button > span {
            justify-content: flex-start !important;
            text-align: left !important;
        }

        [data-testid="stSidebar"] button [data-testid="stMarkdownContainer"],
        [data-testid="stSidebar"] button [data-testid="stMarkdownContainer"] p {
            text-align: left !important;
            margin: 0 !important;
        }

        </style>
    """, unsafe_allow_html=True)


def page_heading(title, description):
    st.markdown(
        f'<div class="tp-heading"><h1>{escape(title)}</h1>'
        f'<p>{escape(description)}</p></div>',
        unsafe_allow_html=True,
    )


def set_page(page):
    st.session_state["dashboard_page"] = page


def sidebar_navigation():
    pages = [
        ("Vue d’ensemble", ":material/dashboard:"),
        ("Fréquentation", ":material/bar_chart:"),
        ("Perturbations", ":material/warning:"),
        ("Qualité des données", ":material/verified:"),
    ]
    if st.session_state.get("dashboard_page") not in [name for name, _ in pages]:
        set_page(pages[0][0])

    with st.sidebar:
        st.markdown(
            '<div class="tp-brand">'
            '<span>Transport Paris Data</span></div>',
            unsafe_allow_html=True,
        )
        st.divider()
        for index, (name, icon) in enumerate(pages):
            active = st.session_state["dashboard_page"] == name
            st.button(
                name,
                key=f"navigate_{index}",
                icon=icon,
                type="primary" if active else "secondary",
                use_container_width=True,
                on_click=set_page,
                args=(name,),
            )
        st.divider()
        st.caption("Sources")

        sources = [
            ("Île-de-France Mobilités", ""),
            ("GTFS", "(Lignes, arrêts et horaires théoriques)"),
            ("PRIM", "(Signalements et perturbations du réseau)")
        ]

        for name, description in sources:
            html = (
                '<div style="display:flex;align-items:flex-start;'
                'gap:8px;font-size:.8rem;line-height:1.5;padding-bottom:12px;">'
                '<span style="color:#A49BFF;flex-shrink:0;">●</span>'
                '<span style="color:#E8EBF3;">'
                f'<strong>{escape(name)}</strong>'
            )

            if description:
                html += (
                    '<br><span style="color:#B5BDCD;">'
                    f'{escape(description)}</span>'
                )

            html += '</span></div>'

            st.markdown(html, unsafe_allow_html=True)

    return st.session_state["dashboard_page"]
