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
        </style>
    """, unsafe_allow_html=True)
    
def style_background_dashboard():
    st.markdown("""
         <style>
            .stApp{
               background:#E0E3FF  !important
            }
         </style>
    """,unsafe_allow_html=True)

def style_base_layout():
        st.markdown("""
            <style>
                            @import url('https://fonts.googleapis.com/css2?family=Climate+Crisis:YEAR@1979&family=Montserrat:ital,wght@0,100..900;1,100..900&family=Source+Code+Pro:ital,wght@0,200..900;1,200..900&display=swap');
                            @import url('https://fonts.googleapis.com/css2?family=Climate+Crisis:YEAR@1979&family=Montserrat:ital,wght@0,100..900;1,100..900&family=Outfit:wght@100..900&family=Source+Code+Pro:ital,wght@0,200..900;1,200..900&display=swap');
                            /* Hide top bar of streamlit */
                            #MainMenu,header,footer{
                            visibility:hidden;
                            }
                            .block-container{
                            padding-top:1.5rem !important;
                            }
                            h1{
                                font-family:'Climate Crisis',sans-serif !important;
                                font-size: 3.5rem !important;
                                line-height:1.1 !important;
                                margin-bottom:0rem !important;
                                color:E0E3FF;
                            }
                            h2{
                              font-family:'Climate Crisis',sans-serif !important;
                              font-size: 2rem !important;
                              line-height:0.9 !important;
                              margin-bottom:0rem !important;
                              color:E0E3FF
                            }
                            h3,h4{
                            font=family:'Outfit',sans-serif;
                            }
                            button{  /*by default primary hota hai isiliye kinds likhna jaruru nhi hai*/
                            border-radius:1.5rem !important;
                            background:#5865F2 !important;
                            color:white !important;
                            padding: 10px 20px !important;
                            border:none !important;
                            transition: transform 0.25s ease-in-out !important
                            }
                                            
                            button[data-testid="stBaseButton-secondary"]{
                            border-radius:1.5rem !important;
                            background:#EB4593 !important;
                            color:white !important;
                            padding: 10px 20px !important;
                            border:none !important;
                            transition: transform 0.25s ease-in-out !important
                            }
                            button[data-testid="stBaseButton-tertiary"]{
                            border-radius:1.5rem !important;
                            background:black !important;
                            color:white !important;
                            padding: 10px 20px !important;
                            border:none !important;
                            transition: transform 0.25s ease-in-out !important
                            }
                            button:hover{
                            transform :scale(1.05)}
                                            
                            
                        
                            
                        </style>
                    """,unsafe_allow_html=True)