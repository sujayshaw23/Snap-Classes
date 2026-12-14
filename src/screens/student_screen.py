from html import escape
import time
import numpy as np
import streamlit as st
from PIL import Image

from src.ui.base_layout import style_background_dashboard, style_base_layout
from src.components.header import header_dashboard
from src.components.subject_card import subject_card
from src.components.dialog_enroll_subject import (
    confirm_unenroll_dialog,
    enroll_subject_dialog,
)
from src.components.dialog_voice_attendance import voice_attendance_dialog
from src.pipelines.face_pipeline import predict_attendence, get_face_embedding, train_classifier
from src.pipelines.voice_pipeline import get_voice_embedding
from src.database.db import (
    get_all_students,
    create_student,
    get_subject_by_code,
    enroll_student_in_subject,
    get_student_enrolled_subjects_with_stats,
)


def _clear_pending_join():
    st.session_state.pop("pending_join_code", None)
    if "join" in st.query_params:
        del st.query_params["join"]


def _render_pending_join_banner():
    pending_code = st.session_state.get("pending_join_code")
    if not pending_code:
        return
    try:
        subject = get_subject_by_code(pending_code)
    except Exception:
        subject = None

    if subject:
        st.info(
            f"Joining Class: **{subject['name']}** "
            f"(Code: `{subject['subject_code']}` · Section {subject['section']}). "
            "Sign in with FaceID or register below to join."
        )
    else:
        st.warning(
            f"Class code `{pending_code}` could not be found. "
            "You can still sign in below."
        )


_STATUS_STYLES = {
    "Good Standing": ("Good Standing", "#DCFCE7", "#15803D"),
    "Needs Attention": ("Needs Attention", "#FEF3C7", "#B45309"),
    "Low Attendance": ("Low Attendance", "#FEE2E2", "#B91C1C"),
    "No Classes Yet": ("No Classes Yet", "#F1F5F9", "#475569"),
}


def _apply_student_dashboard_styles():
    st.markdown(
        """
        <style>
            .stApp {
                background: #F5F7FF !important;
            }
            .student-welcome {
                font-family: 'Outfit', sans-serif;
                color: #0F1B5C;
                font-size: 1.4rem;
                font-weight: 700;
                margin: 0 0 0.65rem 0;
            }
            .student-section-heading {
                font-family: 'Outfit', sans-serif !important;
                color: #0F1B5C !important;
                font-size: 1.8rem !important;
                font-weight: 800 !important;
                line-height: 1.2 !important;
                margin: 0 !important;
            }
            .student-empty-card {
                background: #FFFFFF;
                border: 1px dashed #CBD5E1;
                border-radius: 20px;
                padding: 2rem 1.5rem;
                text-align: center;
                color: #475569;
                box-shadow: 0 6px 18px rgba(15, 27, 92, 0.05);
                margin-top: 0.75rem;
            }
            .student-empty-card h4 {
                color: #0F1B5C;
                font-family: 'Outfit', sans-serif;
                margin: 0 0 0.4rem 0;
                font-size: 1.2rem;
            }
            button[data-testid="stBaseButton-tertiary"] {
                background: #0F1B5C !important;
                color: #FFFFFF !important;
                border-radius: 1.5rem !important;
                font-weight: 600 !important;
            }
            @media (max-width: 768px) {
                .student-welcome {
                    font-size: 1.2rem;
                }
                .student-section-heading {
                    font-size: 1.45rem !important;
                    margin-bottom: 0.5rem !important;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _format_percentage(pct: float) -> str:
    if float(pct).is_integer():
        return f"{int(pct)}%"
    return f"{pct:.1f}%"


def student_dashboard():
    _apply_student_dashboard_styles()
    student = st.session_state.get("student_data", {})
    student_id = student.get("student_id")
    student_name = student.get("name") or "Student"

    c1, c2 = st.columns([1.4, 1], vertical_alignment="center", gap="large")
    with c1:
        header_dashboard()
    with c2:
        st.markdown(
            f'<div class="student-welcome">Welcome, {escape(str(student_name))}</div>',
            unsafe_allow_html=True,
        )
        if st.button(
            "Logout",
            type="secondary",
            key="student_logout_btn",
            shortcut="control+backspace",
            icon=":material/logout:",
        ):
            for key in [
                "is_logged_in",
                "user_role",
                "student_data",
                "scanned_photo_key",
                "scan_result",
                "show_registration",
                "login_type",
                "pending_join_code",
                "join_feedback",
            ]:
                st.session_state.pop(key, None)
            if "join" in st.query_params:
                del st.query_params["join"]
            st.rerun()

    st.divider()

    feedback = st.session_state.pop("join_feedback", None)
    if feedback:
        level, msg = feedback
        if level == "success":
            st.success(msg)
        elif level == "info":
            st.info(msg)
        else:
            st.error(msg)

    pending_code = st.session_state.get("pending_join_code")
    if pending_code:
        st.markdown(
            '<h3 style="color:#0F1B5C; font-family:Outfit, sans-serif; margin-bottom:0.5rem;">Join Class</h3>',
            unsafe_allow_html=True,
        )
        try:
            subject = get_subject_by_code(pending_code)
        except Exception as exc:
            subject = None
            st.error(f"Could not look up class `{pending_code}`: {exc}")

        if subject:
            subject_card(
                name=subject["name"],
                code=subject["subject_code"],
                section=subject["section"],
            )
            btn_col1, btn_col2 = st.columns(2)
            with btn_col1:
                if st.button("Join Class", type="primary", width="stretch", key="confirm_join_class"):
                    try:
                        _, status = enroll_student_in_subject(student_id, subject)
                        if status == "already_enrolled":
                            st.session_state["join_feedback"] = (
                                "info",
                                f"You are already enrolled in {subject['name']} ({subject['subject_code']}).",
                            )
                        else:
                            st.session_state["join_feedback"] = (
                                "success",
                                f"Successfully joined {subject['name']} ({subject['subject_code']})!",
                            )
                        _clear_pending_join()
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Failed to join class: {exc}")
            with btn_col2:
                if st.button("Cancel", type="tertiary", width="stretch", key="cancel_join_class"):
                    _clear_pending_join()
                    st.rerun()
        else:
            st.warning(f"No class found for join code `{pending_code}`.")
            if st.button("Dismiss", type="tertiary", key="dismiss_invalid_join"):
                _clear_pending_join()
                st.rerun()
        st.divider()

    try:
        enrolled_subjects = (
            get_student_enrolled_subjects_with_stats(student_id) if student_id else []
        )
    except Exception as exc:
        st.error(f"Could not load enrolled subjects: {exc}")
        enrolled_subjects = []

    sec_col1, sec_col2 = st.columns([2.2, 1], vertical_alignment="center", gap="medium")
    with sec_col1:
        st.markdown(
            '<h2 class="student-section-heading">Your Enrolled Subjects</h2>',
            unsafe_allow_html=True,
        )
    with sec_col2:
        if st.button(
            "Enroll in Subject",
            type="primary",
            width="stretch",
            icon=":material/add_circle:",
            key="open_enroll_subject_modal",
        ):
            enroll_subject_dialog(student_id, enrolled_subjects)

    st.space()

    if enrolled_subjects:
        for row_start in range(0, len(enrolled_subjects), 2):
            row_cols = st.columns(2, gap="large")
            for offset, sub in enumerate(enrolled_subjects[row_start : row_start + 2]):
                idx = row_start + offset
                with row_cols[offset]:
                    pct_text = _format_percentage(sub.get("attendance_pct", 0.0))
                    stats = [
                        ("🕒", "Total Classes", sub.get("total_classes", 0)),
                        ("✅", "Attended", sub.get("attended_classes", 0)),
                        ("📊", "Attendance", pct_text),
                    ]
                    status_label = sub.get("attendance_status", "No Classes Yet")
                    status_badge = _STATUS_STYLES.get(
                        status_label,
                        (status_label, "#F1F5F9", "#475569"),
                    )

                    def card_actions(sub=sub, idx=idx, student=student):
                        act_col1, act_col2 = st.columns(2, gap="small")
                        with act_col1:
                            if st.button(
                                "Give Voice Attendance",
                                type="primary",
                                width="stretch",
                                icon=":material/mic:",
                                key=f"voice_att_{sub.get('subject_id', '')}_{sub['subject_code']}_{idx}",
                            ):
                                voice_attendance_dialog(student, sub)
                        with act_col2:
                            if st.button(
                                "Unenroll from this course",
                                type="tertiary",
                                width="stretch",
                                icon=":material/person_remove:",
                                key=f"unenroll_{sub.get('subject_id', '')}_{sub['subject_code']}_{idx}",
                            ):
                                confirm_unenroll_dialog(student_id, sub)
                        st.space()

                    subject_card(
                        name=sub["name"],
                        code=sub["subject_code"],
                        section=sub["section"],
                        stats=stats,
                        footer_callback=card_actions,
                        status_badge=status_badge,
                    )
    else:
        st.markdown(
            """
            <div class="student-empty-card">
                <h4>No Enrolled Subjects Yet</h4>
                <p>Click <b>Enroll in Subject</b> above to browse available classes or enter a subject join code.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _login(student):
    st.session_state.is_logged_in = True
    st.session_state.user_role = "student"
    st.session_state.student_data = student


def student_screen():
    style_background_dashboard()
    style_base_layout()

    # Already logged in: show the dashboard and stop (this ends the scan loop)
    if st.session_state.get("is_logged_in") and st.session_state.get("user_role") == "student":
        student_dashboard()
        return

    c1, c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")
    with c1:
        header_dashboard()
    with c2:
        if st.button("Go back to Home", type="secondary", key="loginbackbtn",
                     shortcut="control+backspace"):
            st.session_state["login_type"] = None
            st.session_state.pop("scanned_photo_key", None)
            st.session_state.pop("scan_result", None)
            st.session_state.pop("show_registration", None)
            _clear_pending_join()
            st.rerun()

    _render_pending_join_banner()
    st.header("Login using FaceID", text_alignment="center")
    st.space()
    st.space()

    photo_source = st.camera_input("Position your face in the center")

    if not photo_source:
        st.session_state.show_registration = False
        st.session_state.pop("scanned_photo_key", None)
        return

    img = np.array(Image.open(photo_source).convert("RGB"))

    # Scan only once per photo, not on every rerun
    photo_key = hash(photo_source.getvalue())
    if st.session_state.get("scanned_photo_key") != photo_key:
        with st.spinner("AI is scanning..."):
            detected, all_ids, num_faces = predict_attendence(img)
        st.session_state.scanned_photo_key = photo_key
        st.session_state.scan_result = (detected, num_faces)
        st.session_state.show_registration = False

        if num_faces == 1 and detected:
            student_id = list(detected.keys())[0]
            student = next(
                (s for s in get_all_students() if s["student_id"] == student_id),
                None,
            )
            if student:
                _login(student)
                st.toast(f"Welcome back, {student['name']}!")
                time.sleep(1)
                st.rerun()
        elif num_faces == 1:
            st.session_state.show_registration = True

    detected, num_faces = st.session_state.scan_result

    if num_faces == 0:
        st.warning("Face not found!")
    elif num_faces > 1:
        st.warning("Multiple faces found")
    elif not detected:
        st.info("Face not recognized! You might be a new student!")

    if st.session_state.get("show_registration"):
        registration_form(img)


def registration_form(img):
    with st.container(border=True):
        st.header("Register new profile")
        new_name = st.text_input("Enter your name", placeholder="E.g. Sujay Shaw")

        st.subheader("Optional: Voice Enrollment")
        st.info("Enroll your voice for voice-only attendance")
        audio_data = st.audio_input("Record a short phrase like: I am present. My name is Sujay.")

        if st.button("Create Account", type="primary"):
            if not new_name.strip():
                st.warning("Please enter your name!")
                return

            with st.spinner("Creating profile..."):
                encodings = get_face_embedding(img)
                if len(encodings) == 0:
                    st.error("Couldn't capture your facial features for registration")
                    return

                face_emb = encodings[0].tolist()
                voice_emb = get_voice_embedding(audio_data.getvalue()) if audio_data else None

                response_data = create_student(
                    new_name, face_embedding=face_emb, voice_embedding=voice_emb
                )
                if not response_data:
                    st.error("Could not create your profile. Please try again.")
                    return

                train_classifier()
                _login(response_data[0])
                st.toast(f"Profile created! Hi {new_name}!")
                time.sleep(1)
                st.rerun()