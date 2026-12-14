
import streamlit as st
import os

def header_home():

    logo_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "assets",
        "logo.png"
    )

    st.markdown(f"""
        <div style="display:flex;flex-direction:column;align-items:center;justify-content:center">
            <img src="data:image/png;base64,{__import__('base64').b64encode(open(logo_path, 'rb').read()).decode()}" style="height:300px;">
            <h1 style="text-align:center; color:#E0E3FF;"> SNAP<br>CLASS</h1>
        </div>
    """, unsafe_allow_html=True)

def header_dashboard():

    logo_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "assets",
        "logo.png"
    )

    st.markdown(f"""
        <style>
            .stApp h1.snap-title{{
                color:#1F7AE0 !important;
                font-size:2.2rem !important;
                line-height:1.05 !important;
                white-space:nowrap !important;
                text-align:left !important;
                margin:0 !important;
                padding:0 !important;
            }}
        </style>
        <div style="display:flex;align-items:center;justify-content:center;gap:12px; margin-top:30px">
            <img src="data:image/png;base64,{__import__('base64').b64encode(open(logo_path, 'rb').read()).decode()}" style="height:110px;">
            <h1 class="snap-title">SNAP<br>CLASS</h1>
        </div>
    """, unsafe_allow_html=True)