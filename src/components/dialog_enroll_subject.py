from html import escape
import streamlit as st

from src.database.db import (
    enroll_student_in_subject,
    get_all_subjects,
    get_subject_by_code,
    unenroll_student_from_subject,
)


def _apply_modal_theme() -> None:
    """Apply clean Snap Class white rounded modal styling."""
    st.markdown(
        """
        <style>
            [data-testid="stDialog"] div[role="dialog"] {
                background-color: #FFFFFF !important;
                border-radius: 22px !important;
                padding: 1.4rem 1.6rem !important;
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
            .enroll-row-card {
                background: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-left: 6px solid #5865F2;
                border-radius: 14px;
                padding: 12px 14px;
                margin-bottom: 8px;
            }
            .enroll-row-title {
                color: #0F1B5C;
                font-size: 1.02rem;
                font-weight: 700;
                margin: 0 0 4px 0;
            }
            .enroll-row-meta {
                color: #64748B;
                font-size: 0.85rem;
                margin: 0;
            }
            .enroll-code-pill {
                background: #E0E3FF;
                color: #5865F2;
                padding: 2px 8px;
                border-radius: 6px;
                font-weight: 600;
            }
            .enrolled-pill {
                display: inline-block;
                background: #DCFCE7;
                color: #15803D;
                font-size: 0.82rem;
                font-weight: 700;
                padding: 6px 12px;
                border-radius: 9999px;
                text-align: center;
                width: 100%;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _subject_identity(subject: dict) -> tuple[str, str]:
    """Return a comparable identity key for a subject."""
    if subject.get("subject_id") is not None:
        return ("id", str(subject["subject_id"]))
    return ("code", str(subject.get("subject_code", "")).strip().lower())


@st.dialog("Enroll in Subject", width="medium")
def enroll_subject_dialog(student_id: int, enrolled_subjects: list[dict]) -> None:
    """Modal allowing students to browse available subjects or join by code."""
    _apply_modal_theme()

    enrolled_keys = {_subject_identity(sub) for sub in (enrolled_subjects or [])}

    browse_tab, code_tab = st.tabs(["Browse Subjects", "Join by Code"])

    with browse_tab:
        query = st.text_input(
            "Search subjects",
            placeholder="Search by subject name, code, or section...",
            key="enroll_browse_search",
        ).strip().lower()

        try:
            all_subjects = get_all_subjects()
        except Exception as exc:
            st.error(f"Could not load available subjects: {exc}")
            all_subjects = []

        if query:
            filtered = [
                sub
                for sub in all_subjects
                if query in str(sub.get("name", "")).lower()
                or query in str(sub.get("subject_code", "")).lower()
                or query in str(sub.get("section", "")).lower()
            ]
        else:
            filtered = all_subjects

        if not filtered:
            st.info("No matching subjects found.")
        else:
            for idx, sub in enumerate(filtered):
                is_enrolled = _subject_identity(sub) in enrolled_keys
                c_info, c_btn = st.columns([2.3, 1], vertical_alignment="center")
                with c_info:
                    st.markdown(
                        f"""
                        <div class="enroll-row-card">
                            <p class="enroll-row-title">{escape(str(sub.get('name', 'Untitled')))}</p>
                            <p class="enroll-row-meta">
                                Code: <span class="enroll-code-pill">{escape(str(sub.get('subject_code', '')))}</span>
                                &nbsp;|&nbsp; Section: <b>{escape(str(sub.get('section', '-')))}</b>
                            </p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with c_btn:
                    if is_enrolled:
                        st.markdown(
                            '<span class="enrolled-pill">Enrolled</span>',
                            unsafe_allow_html=True,
                        )
                    else:
                        if st.button(
                            "Enroll",
                            type="primary",
                            width="stretch",
                            key=f"modal_enroll_{sub.get('subject_code', idx)}_{idx}",
                        ):
                            try:
                                _, status = enroll_student_in_subject(student_id, sub)
                                if status == "already_enrolled":
                                    st.session_state["join_feedback"] = (
                                        "info",
                                        f"You are already enrolled in {sub['name']} ({sub['subject_code']}).",
                                    )
                                else:
                                    st.session_state["join_feedback"] = (
                                        "success",
                                        f"Enrolled in {sub['name']} ({sub['subject_code']})!",
                                    )
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Failed to enroll: {exc}")

    with code_tab:
        code_input = st.text_input(
            "Enter Subject Join Code",
            placeholder="e.g. CSE2001",
            key="modal_manual_join_code",
        )
        if st.button(
            "Find & Enroll",
            type="primary",
            width="stretch",
            key="modal_manual_join_submit",
        ):
            code = code_input.strip()
            if not code:
                st.warning("Please enter a subject join code.")
            else:
                try:
                    subject = get_subject_by_code(code)
                except Exception as exc:
                    subject = None
                    st.error(f"Could not look up subject: {exc}")

                if not subject:
                    st.error(f"No subject found for join code `{code}`.")
                else:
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
                                f"Enrolled in {subject['name']} ({subject['subject_code']})!",
                            )
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Failed to enroll: {exc}")

    st.divider()
    _, close_col = st.columns([3, 1])
    with close_col:
        if st.button("Close", type="secondary", width="stretch", key="close_enroll_dialog"):
            st.rerun()


@st.dialog("Confirm Unenrollment", width="small")
def confirm_unenroll_dialog(student_id: int, subject: dict) -> None:
    """Ask for confirmation before unenrolling a student from a course."""
    _apply_modal_theme()

    st.markdown(
        f"""
        <div class="enroll-row-card" style="border-left-color:#EB459E;">
            <p class="enroll-row-title">{escape(str(subject.get('name', '')))}</p>
            <p class="enroll-row-meta">
                Code: <span class="enroll-code-pill">{escape(str(subject.get('subject_code', '')))}</span>
                &nbsp;|&nbsp; Section: <b>{escape(str(subject.get('section', '-')))}</b>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("Are you sure you want to unenroll from this course?")

    col_confirm, col_cancel = st.columns(2)
    with col_confirm:
        if st.button(
            "Yes, Unenroll",
            type="secondary",
            width="stretch",
            key=f"confirm_unenroll_yes_{subject.get('subject_id', '')}_{subject.get('subject_code', '')}",
        ):
            try:
                unenroll_student_from_subject(student_id, subject)
                st.session_state["join_feedback"] = (
                    "info",
                    f"Unenrolled from {subject['name']} ({subject['subject_code']}).",
                )
                st.rerun()
            except Exception as exc:
                st.error(f"Could not unenroll: {exc}")
    with col_cancel:
        if st.button(
            "Cancel",
            type="primary",
            width="stretch",
            key=f"confirm_unenroll_cancel_{subject.get('subject_id', '')}_{subject.get('subject_code', '')}",
        ):
            st.rerun()
