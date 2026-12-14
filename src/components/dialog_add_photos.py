import hashlib
from html import escape
import streamlit as st


def _ensure_modal_state() -> None:
    if "modal_draft_photos" not in st.session_state:
        st.session_state["modal_draft_photos"] = []
    if "photo_modal_mode" not in st.session_state:
        st.session_state["photo_modal_mode"] = "camera"
    if "photo_modal_top_toggle" not in st.session_state:
        st.session_state["photo_modal_top_toggle"] = (
            st.session_state["photo_modal_mode"] == "camera"
        )
    if "modal_camera_idx" not in st.session_state:
        st.session_state["modal_camera_idx"] = 0
    if "modal_uploader_idx" not in st.session_state:
        st.session_state["modal_uploader_idx"] = 0


def init_add_photos_modal() -> None:
    """Initialize modal draft state from confirmed attendance photos."""
    st.session_state["modal_draft_photos"] = [
        dict(item) for item in st.session_state.get("attendance_photos", [])
    ]
    st.session_state["photo_modal_mode"] = "camera"
    st.session_state["photo_modal_top_toggle"] = True
    st.session_state.pop("photo_modal_error", None)


def _set_mode(mode: str) -> None:
    st.session_state["photo_modal_mode"] = mode
    st.session_state["photo_modal_top_toggle"] = mode == "camera"
    st.session_state.pop("photo_modal_error", None)


def _on_top_toggle_change() -> None:
    is_camera = bool(st.session_state.get("photo_modal_top_toggle", True))
    st.session_state["photo_modal_mode"] = "camera" if is_camera else "upload"
    st.session_state.pop("photo_modal_error", None)


def _add_photo_bytes(raw_bytes: bytes, name: str, source: str) -> None:
    if not raw_bytes:
        return
    digest = hashlib.sha256(raw_bytes).hexdigest()
    drafts = st.session_state.setdefault("modal_draft_photos", [])
    if any(item.get("digest") == digest for item in drafts):
        return
    drafts.append(
        {
            "name": name,
            "bytes": raw_bytes,
            "source": source,
            "digest": digest,
        }
    )
    st.session_state.pop("photo_modal_error", None)


def _on_camera_capture(cam_key: str) -> None:
    captured = st.session_state.get(cam_key)
    if captured is not None:
        raw_bytes = captured.getvalue()
        count = len(st.session_state.get("modal_draft_photos", [])) + 1
        _add_photo_bytes(raw_bytes, f"Snapshot {count}.jpg", "camera")
        st.session_state["modal_camera_idx"] = (
            st.session_state.get("modal_camera_idx", 0) + 1
        )


def _on_files_uploaded(uploader_key: str) -> None:
    uploaded_files = st.session_state.get(uploader_key) or []
    if uploaded_files:
        for file_obj in uploaded_files:
            _add_photo_bytes(file_obj.getvalue(), file_obj.name, "upload")
        st.session_state["modal_uploader_idx"] = (
            st.session_state.get("modal_uploader_idx", 0) + 1
        )


def _remove_draft_photo(digest: str) -> None:
    drafts = st.session_state.get("modal_draft_photos", [])
    st.session_state["modal_draft_photos"] = [
        item for item in drafts if item.get("digest") != digest
    ]


def _clear_draft_photos() -> None:
    st.session_state["modal_draft_photos"] = []
    st.session_state.pop("photo_modal_error", None)


def _apply_add_photos_modal_css() -> None:
    st.markdown(
        """
        <style>
            [data-testid="stDialog"] {
                background-color: rgba(15, 27, 92, 0.45) !important;
                backdrop-filter: blur(4px);
            }
            [data-testid="stDialog"] div[role="dialog"] {
                background-color: #FFFFFF !important;
                border-radius: 22px !important;
                padding: 1.4rem 1.6rem !important;
                box-shadow: 0 24px 60px rgba(15, 27, 92, 0.22) !important;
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
            [data-testid="stDialog"] div[role="dialog"] button[data-testid="stBaseButton-tertiary"] {
                background: #E0E3FF !important;
                color: #0F1B5C !important;
                border: 1px solid #C7D2FE !important;
            }
            .add-photos-subtitle {
                color: #64748B;
                font-size: 0.94rem;
                margin: 0;
            }
            .snapshot-header {
                display: flex;
                align-items: center;
                justify-content: space-between;
                margin: 0.4rem 0 0.6rem 0;
            }
            .snapshot-title {
                font-family: 'Outfit', sans-serif;
                color: #0F1B5C;
                font-size: 1.05rem;
                font-weight: 700;
                margin: 0;
            }
            .snapshot-count-pill {
                background: #E0E3FF;
                color: #5865F2;
                font-size: 0.8rem;
                font-weight: 700;
                padding: 3px 10px;
                border-radius: 9999px;
            }
            .snapshot-empty {
                background: #F8FAFC;
                border: 1px dashed #CBD5E1;
                border-radius: 14px;
                padding: 1.2rem;
                text-align: center;
                color: #64748B;
                font-size: 0.9rem;
                margin-bottom: 0.75rem;
            }
            .snapshot-caption {
                font-size: 0.78rem;
                color: #475569;
                margin: 4px 0 6px 0;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }
            @media (max-width: 640px) {
                [data-testid="stDialog"] div[role="dialog"] {
                    padding: 1.05rem 1rem !important;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.dialog("Capture or upload photos", width="medium")
def add_photos_dialog() -> None:
    """Modal popup to capture live camera snapshots or upload classroom photos."""
    _ensure_modal_state()
    _apply_add_photos_modal_css()

    sub_col, toggle_col = st.columns([2.6, 1], vertical_alignment="center")
    with sub_col:
        st.markdown(
            '<p class="add-photos-subtitle">Add classroom photos to scan for attendance</p>',
            unsafe_allow_html=True,
        )
    with toggle_col:
        st.toggle(
            "Camera",
            key="photo_modal_top_toggle",
            on_change=_on_top_toggle_change,
        )

    mode = st.session_state["photo_modal_mode"]

    btn_cam_col, btn_up_col = st.columns(2, gap="medium")
    with btn_cam_col:
        st.button(
            "Camera",
            type="primary" if mode == "camera" else "tertiary",
            width="stretch",
            icon=":material/photo_camera:",
            key="modal_mode_camera_btn",
            on_click=_set_mode,
            args=("camera",),
        )
    with btn_up_col:
        st.button(
            "Upload photos",
            type="primary" if mode == "upload" else "tertiary",
            width="stretch",
            icon=":material/upload_file:",
            key="modal_mode_upload_btn",
            on_click=_set_mode,
            args=("upload",),
        )

    st.space()

    if mode == "camera":
        cam_idx = st.session_state["modal_camera_idx"]
        cam_key = f"modal_camera_input_{cam_idx}"
        st.camera_input(
            "Take Photo",
            key=cam_key,
            on_change=_on_camera_capture,
            args=(cam_key,),
            help="Allow camera access and click Take Photo to capture one or more classroom snapshots.",
        )
    else:
        up_idx = st.session_state["modal_uploader_idx"]
        up_key = f"modal_multi_uploader_{up_idx}"
        st.file_uploader(
            "Upload classroom photos",
            type=["png", "jpg", "jpeg", "webp"],
            accept_multiple_files=True,
            key=up_key,
            on_change=_on_files_uploaded,
            args=(up_key,),
        )

    drafts = st.session_state.get("modal_draft_photos", [])
    st.markdown(
        f"""
        <div class="snapshot-header">
            <h4 class="snapshot-title">Take Snapshot</h4>
            <span class="snapshot-count-pill">{len(drafts)} selected</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not drafts:
        st.markdown(
            '<div class="snapshot-empty">No photos added yet. Capture a snapshot with Camera or select files via Upload photos.</div>',
            unsafe_allow_html=True,
        )
    else:
        for row_start in range(0, len(drafts), 3):
            cols = st.columns(3, gap="small")
            for offset, item in enumerate(drafts[row_start : row_start + 3]):
                with cols[offset]:
                    st.image(item["bytes"], width="stretch")
                    st.markdown(
                        f'<div class="snapshot-caption" title="{escape(item["name"])}">{escape(item["name"])}</div>',
                        unsafe_allow_html=True,
                    )
                    st.button(
                        "Remove",
                        type="secondary",
                        width="stretch",
                        key=f"remove_draft_{item['digest'][:12]}_{row_start + offset}",
                        on_click=_remove_draft_photo,
                        args=(item["digest"],),
                    )

    st.divider()
    if drafts:
        footer_col1, footer_col2 = st.columns(2, gap="medium")
        with footer_col1:
            st.button(
                "Clear All Photos",
                type="secondary",
                width="stretch",
                icon=":material/delete_sweep:",
                key="modal_clear_all_photos_btn",
                on_click=_clear_draft_photos,
            )
        with footer_col2:
            done_clicked = st.button(
                "Done",
                type="primary",
                width="stretch",
                key="add_photos_done_btn",
            )
    else:
        done_clicked = st.button(
            "Done",
            type="primary",
            width="stretch",
            key="add_photos_done_btn",
        )

    if done_clicked:
        if not st.session_state.get("modal_draft_photos"):
            st.error(
                "Please capture or upload at least one classroom photo before continuing."
            )
        else:
            st.session_state["attendance_photos"] = [
                dict(item) for item in st.session_state["modal_draft_photos"]
            ]
            st.session_state.pop("attendance_analysis_result", None)
            st.session_state.pop("photo_modal_error", None)
            st.rerun()
