import streamlit as st


def style_background_home():
    st.markdown("""
        <style>
            .stApp{
                background:#5865F2 !important;
                overflow-x:hidden;
            }
            .stApp div[data-testid="stColumn"]{
                background-color:#E0E3FF !important;
                padding: 1.5rem 2rem !important;
                border-radius: 1.2rem !important;
            }
            .stApp div[data-testid="stColumn"] img{
                height: 200px !important;
                width: 100% !important;
                object-fit: cover;
                border-radius: 0.8rem;
            }

            /* Home page: text on the blue background is light,
               text inside the light cards stays dark */
            .stApp h1, .stApp h2, .stApp h3,
            .stApp p, .stApp label{
                color:#E0E3FF !important;
            }
            .stApp div[data-testid="stColumn"] h1,
            .stApp div[data-testid="stColumn"] h2,
            .stApp div[data-testid="stColumn"] h3,
            .stApp div[data-testid="stColumn"] p,
            .stApp div[data-testid="stColumn"] label{
                color:#0F1B5C !important;
            }
            /* keep button text white everywhere */
            .stApp button p,
            .stApp div[data-testid="stColumn"] button p{
                color:#FFFFFF !important;
            }
        </style>
    """, unsafe_allow_html=True)


def style_background_dashboard():
    st.markdown("""
         <style>
            .stApp{
               background:#E0E3FF !important;
            }
         </style>
    """, unsafe_allow_html=True)


def style_base_layout():
    st.markdown("""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Climate+Crisis:YEAR@1979&family=Montserrat:ital,wght@0,100..900;1,100..900&family=Source+Code+Pro:ital,wght@0,200..900;1,200..900&display=swap');
            @import url('https://fonts.googleapis.com/css2?family=Climate+Crisis:YEAR@1979&family=Montserrat:ital,wght@0,100..900;1,100..900&family=Outfit:wght@100..900&family=Source+Code+Pro:ital,wght@0,200..900;1,200..900&display=swap');

            /* Force light colour scheme so phone dark mode cannot change it */
            :root, html, body{
                color-scheme: light !important;
            }

            /* Hide top bar of streamlit */
            #MainMenu, header, footer{
                visibility:hidden;
            }
            .block-container{
                padding-top:1.5rem !important;
            }

            /* Normal text, labels and captions: dark navy */
            .stApp p,
            .stApp label,
            .stApp li,
            [data-testid="stWidgetLabel"] p,
            [data-testid="stCameraInput"] label,
            [data-testid="stCaptionContainer"],
            [data-testid="stCaptionContainer"] *{
                color:#0F1B5C !important;
            }

            /* Headings */
            h1{
                font-family:'Climate Crisis',sans-serif !important;
                font-size: 3.5rem !important;
                line-height:1.1 !important;
                margin-bottom:0rem !important;
                color:#0F1B5C !important;
            }
            h2{
                font-family:'Climate Crisis',sans-serif !important;
                font-size: 2rem !important;
                line-height:0.9 !important;
                margin-bottom:0rem !important;
                color:#0F1B5C !important;
            }
            h3, h4{
                font-family:'Outfit',sans-serif !important;
                color:#0F1B5C !important;
            }
            [data-testid="stHeading"],
            [data-testid="stHeading"] *{
                color:#0F1B5C !important;
            }

            /* Inputs, dropdowns and text areas: white with dark text */
            input, textarea,
            [data-baseweb="input"],
            [data-baseweb="base-input"],
            [data-baseweb="select"] > div,
            [data-baseweb="textarea"]{
                background:#FFFFFF !important;
                color:#0F1B5C !important;
            }
            [data-baseweb="popover"] ul,
            [data-baseweb="popover"] li{
                background:#FFFFFF !important;
                color:#0F1B5C !important;
            }

            /* Info / success / warning / error boxes: light card, dark text */
            [data-testid="stAlert"]{
                background:#FFFFFF !important;
                border:1px solid #C7CCF5 !important;
                border-radius:1rem !important;
            }
            [data-testid="stAlert"] *{
                color:#0F1B5C !important;
            }

            /* Buttons (primary by default) */
            button{
                border-radius:1.5rem !important;
                background:#5865F2 !important;
                color:white !important;
                padding: 10px 20px !important;
                border:none !important;
                transition: transform 0.25s ease-in-out !important;
            }
            button[data-testid="stBaseButton-secondary"]{
                border-radius:1.5rem !important;
                background:#EB4593 !important;
                color:white !important;
                padding: 10px 20px !important;
                border:none !important;
                transition: transform 0.25s ease-in-out !important;
            }
            button[data-testid="stBaseButton-tertiary"]{
                border-radius:1.5rem !important;
                background:black !important;
                color:white !important;
                padding: 10px 20px !important;
                border:none !important;
                transition: transform 0.25s ease-in-out !important;
            }
            button:hover{
                transform:scale(1.05);
            }
            /* Button text always white */
            .stApp button p,
            .stApp button span{
                color:#FFFFFF !important;
            }

            /* Smaller headings on phones so they fit the screen */
            @media (max-width: 640px){
                h1{
                    font-size: 2.2rem !important;
                }
                h2{
                    font-size: 1.5rem !important;
                    line-height:1.1 !important;
                }
            }
        </style>
    """, unsafe_allow_html=True)