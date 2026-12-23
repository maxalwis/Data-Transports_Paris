"""Cartes des indicateurs clés, avec précisions et répartition facultative."""

from html import escape

import streamlit as st

from dashboard.components.charts import format_number
from dashboard.components.styles import RAIL, SURFACE


def metric_card(label, value, note="", detailed=False, split=None):
    variant = "tp-kpi-detail" if detailed else "tp-kpi-compact"
    content = (
        f'<div class="tp-kpi {variant}">'
        f'<div class="tp-kpi-label">{escape(label)}</div>'
        f'<div class="tp-kpi-value">{escape(format_number(value))}</div>'
    )
    if note:
        content += f'<div class="tp-kpi-note">{escape(note)}</div>'
    if split is not None:
        rail, surface = map(float, split)
        total = rail + surface
        if rail >= 0 and surface >= 0 and total > 0:
            rail_pct, surface_pct = 100 * rail / total, 100 * surface / total
            content += (
                '<div class="tp-split" aria-hidden="true">'
                f'<span class="tp-split-part" style="flex:{rail_pct};background:{RAIL}"></span>'
                f'<span class="tp-split-part" style="flex:{surface_pct};background:{SURFACE}"></span>'
                '</div><div class="tp-split-labels">'
                f'<span>Ferré · {rail_pct:.1f} %</span>'
                f'<span>Surface · {surface_pct:.1f} %</span></div>'
            )
    st.markdown(content + "</div>", unsafe_allow_html=True)


def metric_row(items):
    detailed = any(note for _, _, note in items)
    for col, (label, value, note) in zip(st.columns(len(items)), items):
        with col:
            metric_card(label, value, note, detailed=detailed)
