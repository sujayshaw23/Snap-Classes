import streamlit as st


def footer_home():
    st.markdown("""
        <style>
            [data-testid="stMainBlockContainer"]{
                padding-bottom: 0 !important;
            }
            [data-testid="stAppViewContainer"] > .main,
            [data-testid="stMain"]{
                padding-bottom: 0 !important;
            }
            footer, [data-testid="stBottom"]{
                display:none !important;
            }
        </style>
        <div style="
            margin-top:2rem;
            margin-bottom:0;
            width:100vw;
            margin-left:calc(50% - 50vw);
            background:#0F1B5C;
            color:#FFFFFF;
            padding:0.9rem 2rem;
            box-sizing:border-box;
            display:flex;
            justify-content:space-between;
            align-items:center;
            flex-wrap:wrap;
            gap:0.5rem;
            font-size:0.85rem;
        ">
            <div style="font-weight:700; letter-spacing:0.4px;">Snap Class <span style="font-weight:400; opacity:0.7;">&nbsp;·&nbsp; AI Attendance System</span></div>
            <div style="opacity:0.8;">© 2026 Snap Class. Built by Sujay Shaw.</div>
        </div>
    """, unsafe_allow_html=True)