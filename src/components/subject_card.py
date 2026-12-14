from html import escape
import streamlit as st


def subject_card(name, code, section, stats=None, footer_callback=None, status_badge=None):
    """Render a subject card with optional stats badges, status pill, and footer callback."""
    stats_html = ""
    if stats:
        badges = "".join(
            f'<div style="background:#EB459E10; color:#1E293B; padding:6px 12px; border-radius:12px; font-size:0.88rem">{escape(str(icon))} <b>{escape(str(value))}</b> {escape(str(label))}</div>'
            for icon, label, value in stats
        )
        stats_html = f'<div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:10px;">{badges}</div>'

    status_html = ""
    if status_badge:
        label, bg_color, text_color = status_badge
        status_html = (
            f'<span style="background:{escape(bg_color)}; color:{escape(text_color)}; '
            'padding:4px 12px; border-radius:9999px; font-size:0.8rem; font-weight:700; '
            'white-space:nowrap; display:inline-flex; align-items:center; gap:5px;">'
            f'&#9679; {escape(str(label))}</span>'
        )

    card_html = (
        '<div style="background:#FFFFFF;border:1px solid #CBD5E1;border-left:8px solid #EB459E;padding:22px 24px;border-radius:20px;margin-bottom:14px;box-shadow:0 8px 24px rgba(15,27,92,0.08);">'
        '<div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:10px;">'
        f'<h3 style="margin:0; color:#0F1B5C; font-size:1.4rem; font-weight:700;">{escape(str(name))}</h3>'
        f'{status_html}'
        '</div>'
        f'<p style="color:#64748b; margin:10px 0 4px 0; font-size:0.95rem;">Code: <span style="background:#E0E3FF; color:#5865F2; padding:2px 9px; border-radius:6px; font-weight:600;">{escape(str(code))}</span> &nbsp;|&nbsp; Section: <span style="background:#E0E3FF; color:#5865F2; padding:2px 9px; border-radius:6px; font-weight:600;">{escape(str(section))}</span></p>'
        f'{stats_html}'
        '</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)
    if footer_callback is not None:
        footer_callback()
