
import base64
from html import escape
import io
import json
import re
from urllib.parse import urlencode, urlsplit, urlunsplit

import segno
import streamlit as st
import streamlit.components.v1 as components


app_domain = "https://snapclass-face-voice-ai-attendance.streamlit.app"


def get_app_base_url() -> str:
    """Return the deployed Streamlit app URL."""
    return app_domain


def build_class_join_url(subject_code: str) -> str:
    """Build the dynamic student joining URL for a given class join code."""
    base_url = get_app_base_url().rstrip("/")
    query = urlencode({"join": str(subject_code).strip()})
    return f"{base_url}/?{query}"


def generate_qr_base64(url: str) -> str:
    """Generate a dynamic QR code PNG as a base64 string for the joining URL."""
    qr = segno.make(url, error="m")
    buffer = io.BytesIO()
    qr.save(buffer, kind="png", scale=8, border=2, dark="#0F1B5C", light="#FFFFFF")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def _render_copy_link_button(join_url: str, button_id: str) -> None:
    """Render an interactive Copy Link button that writes the URL to the clipboard."""
    safe_url_js = json.dumps(join_url)
    safe_btn_id = json.dumps(button_id)
    components.html(
        f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                * {{
                    box-sizing: border-box;
                    margin: 0;
                    padding: 0;
                    font-family: 'Outfit', 'Montserrat', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
                }}
                body {{
                    background: transparent;
                    overflow: hidden;
                }}
                .copy-btn {{
                    width: 100%;
                    padding: 11px 20px;
                    border: none;
                    border-radius: 1.5rem;
                    background: #5865F2;
                    color: #FFFFFF;
                    font-size: 0.95rem;
                    font-weight: 600;
                    cursor: pointer;
                    display: inline-flex;
                    align-items: center;
                    justify-content: center;
                    gap: 8px;
                    transition: background 0.2s ease, transform 0.2s ease;
                }}
                .copy-btn:hover {{
                    background: #4752C4;
                    transform: translateY(-1px);
                }}
                .copy-btn:active {{
                    transform: scale(0.98);
                }}
                .copy-btn.copied {{
                    background: #16A34A;
                }}
                .copy-status {{
                    margin-top: 6px;
                    font-size: 0.78rem;
                    color: #16A34A;
                    text-align: center;
                    min-height: 16px;
                    font-weight: 500;
                }}
            </style>
        </head>
        <body>
            <button id={safe_btn_id} class="copy-btn" type="button" onclick="copyClassLink()">
                <span>&#128279;</span>
                <span class="btn-label">Copy Link</span>
            </button>
            <div id="status_{escape(button_id)}" class="copy-status"></div>
            <script>
                const JOIN_URL = {safe_url_js};
                const BTN_ID = {safe_btn_id};

                function fallbackCopy(text) {{
                    const ta = document.createElement("textarea");
                    ta.value = text;
                    ta.setAttribute("readonly", "");
                    ta.style.position = "fixed";
                    ta.style.top = "-9999px";
                    ta.style.left = "-9999px";
                    document.body.appendChild(ta);
                    ta.select();
                    ta.setSelectionRange(0, text.length);
                    let ok = false;
                    try {{
                        ok = document.execCommand("copy");
                    }} catch (e) {{
                        ok = false;
                    }}
                    document.body.removeChild(ta);
                    return ok;
                }}

                async function copyClassLink() {{
                    const btn = document.getElementById(BTN_ID);
                    const label = btn.querySelector(".btn-label");
                    const status = document.getElementById("status_" + BTN_ID);
                    let copied = false;

                    if (navigator.clipboard && window.isSecureContext) {{
                        try {{
                            await navigator.clipboard.writeText(JOIN_URL);
                            copied = true;
                        }} catch (e) {{
                            copied = fallbackCopy(JOIN_URL);
                        }}
                    }} else {{
                        copied = fallbackCopy(JOIN_URL);
                    }}

                    if (copied) {{
                        btn.classList.add("copied");
                        label.textContent = "Copied!";
                        status.style.color = "#16A34A";
                        status.textContent = "Joining link copied to clipboard";
                        setTimeout(() => {{
                            btn.classList.remove("copied");
                            label.textContent = "Copy Link";
                            status.textContent = "";
                        }}, 2500);
                    }} else {{
                        status.style.color = "#DC2626";
                        status.textContent = "Could not copy automatically — please copy the URL above.";
                    }}
                }}
            </script>
        </body>
        </html>
        """,
        height=74,
    )


@st.dialog("Share Class Link", width="medium")
def share_class_dialog(subject_name: str, subject_code: str, section: str | None = None) -> None:
    """Display the Share Class Link modal with copyable URL and dynamic QR code."""
    join_url = build_class_join_url(subject_code)
    qr_b64 = generate_qr_base64(join_url)

    st.markdown(
        """
        <style>
            [data-testid="stDialog"] div[role="dialog"] {
                background-color: #FFFFFF !important;
                border-radius: 22px !important;
                padding: 1.5rem 1.75rem !important;
                box-shadow: 0 24px 60px rgba(15, 27, 92, 0.18) !important;
                max-width: 95vw !important;
            }
            [data-testid="stDialog"] div[role="dialog"] h2,
            [data-testid="stDialog"] div[role="dialog"] h3 {
                font-family: 'Outfit', sans-serif !important;
                color: #0F1B5C !important;
            }
            [data-testid="stDialog"] div[role="dialog"] button[aria-label="Close"] {
                background: #F1F5F9 !important;
                color: #334155 !important;
                border-radius: 9999px !important;
                padding: 4px !important;
            }
            .share-subtitle {
                color: #64748B;
                font-size: 0.92rem;
                margin-top: -6px;
                margin-bottom: 16px;
            }
            .share-panel {
                background: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-radius: 16px;
                padding: 16px;
                margin-bottom: 12px;
            }
            .share-section-title {
                font-size: 1.05rem;
                font-weight: 700;
                color: #0F1B5C;
                margin-bottom: 12px;
            }
            .share-field-label {
                font-size: 0.78rem;
                font-weight: 600;
                color: #64748B;
                text-transform: uppercase;
                letter-spacing: 0.04em;
                margin-bottom: 4px;
            }
            .share-url-box {
                background: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 10px;
                padding: 10px 12px;
                font-family: 'Source Code Pro', monospace;
                font-size: 0.84rem;
                color: #1E293B;
                word-break: break-all;
                user-select: all;
                margin-bottom: 12px;
            }
            .share-code-pill {
                display: inline-block;
                background: #E0E3FF;
                color: #5865F2;
                font-family: 'Source Code Pro', monospace;
                font-weight: 700;
                font-size: 0.95rem;
                padding: 5px 12px;
                border-radius: 8px;
                letter-spacing: 0.04em;
            }
            .share-helper-msg {
                font-size: 0.82rem;
                color: #64748B;
                margin-top: 2px;
            }
            .qr-card {
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 16px;
                padding: 16px;
                text-align: center;
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
            }
            .qr-card img {
                width: 100%;
                max-width: 210px;
                height: auto;
                border-radius: 10px;
                display: block;
                margin: 6px auto 10px auto;
            }
            .qr-caption {
                font-size: 0.8rem;
                color: #64748B;
                font-weight: 500;
            }
            @media (max-width: 640px) {
                [data-testid="stDialog"] div[role="dialog"] {
                    padding: 1.1rem 1rem !important;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    section_part = f" · Section {escape(str(section))}" if section else ""
    st.markdown(
        f'<div class="share-subtitle">Invite students to <b>{escape(str(subject_name))}</b>{section_part}</div>',
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([1.25, 1], gap="large")

    with left_col:
        st.markdown(
            f"""
            <div class="share-panel">
                <div class="share-section-title">Copy Link</div>
                <div class="share-field-label">Class Joining URL</div>
                <div class="share-url-box">{escape(join_url)}</div>
                <div class="share-field-label">Unique Class Join Code</div>
                <div class="share-code-pill">{escape(str(subject_code))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        safe_dom_id = re.sub(r"[^a-zA-Z0-9_-]", "_", str(subject_code))
        _render_copy_link_button(join_url, f"copy_btn_{safe_dom_id}")
        st.markdown(
            '<p class="share-helper-msg">Copy this link to share on WhatsApp or Email.</p>',
            unsafe_allow_html=True,
        )

    with right_col:
        st.markdown(
            f"""
            <div class="qr-card">
                <div class="share-section-title" style="margin-bottom: 4px;">Scan to Join</div>
                <img src="data:image/png;base64,{qr_b64}" alt="QR Code for {escape(str(subject_code))}" />
                <div class="qr-caption">QR CODE for class joining</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()
    _, close_col = st.columns([3, 1])
    with close_col:
        if st.button("Close", type="secondary", width="stretch", key=f"close_share_{subject_code}"):
            st.rerun()
