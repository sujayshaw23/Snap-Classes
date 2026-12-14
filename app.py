
import streamlit as st
from src.screens.home_screen import home_screen
from src.screens.teacher_screen import teacher_screen
from src.screens.student_screen import student_screen


def main():
    st.set_page_config(
        page_title="SnapClass - Making Attendance Faster Using AI",
        page_icon="https://i.ibb.co/YTYGn5qV/logo.png"
    )

    join_code = st.query_params.get("join")
    if isinstance(join_code, list):
        join_code = join_code[0] if join_code else None
    if join_code and str(join_code).strip():
        st.session_state["pending_join_code"] = str(join_code).strip()
        st.session_state["login_type"] = "student"

    if 'login_type' not in st.session_state:
        st.session_state['login_type'] = None
    match st.session_state['login_type']:
        case 'teacher':
            teacher_screen()
        case 'student':
            student_screen()
        case None:
            home_screen()


main()
