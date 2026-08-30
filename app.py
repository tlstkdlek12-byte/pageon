import streamlit as st
import sqlite3
import base64
import html
import uuid
from pathlib import Path
from supabase import create_client, Client


# =========================================================
# PAGE SETTING
# =========================================================

st.set_page_config(
    page_title="PAGEON",
    page_icon="📖",
    layout="centered",
    initial_sidebar_state="collapsed"
)


# =========================================================
# PATH
# =========================================================

BASE_DIR = Path(__file__).parent
ASSET_DIR = BASE_DIR / "assets"
ASSET_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = BASE_DIR / "pageon.db"


# =========================================================
# SUPABASE
# 문의 데이터는 Supabase에 영구 저장
# =========================================================

def get_supabase_client():
    try:
        url = st.secrets["SUPABASE_URL"]
        secret_key = st.secrets["SUPABASE_SECRET_KEY"]

        return create_client(url, secret_key)

    except Exception as e:
        st.error(
            "Supabase 연결 정보를 확인해주세요. "
            ".streamlit/secrets.toml의 "
            "SUPABASE_URL / SUPABASE_SECRET_KEY가 필요합니다."
        )
        st.exception(e)
        st.stop()


supabase: Client = get_supabase_client()


# =========================================================
# ADMIN PASSWORD
# 개발 단계 임시 비밀번호
# 나중에 배포할 때 secrets로 변경
# =========================================================

ADMIN_PASSWORD = st.secrets["ADMIN_PASSWORD"]


# =========================================================
# DATABASE
# =========================================================

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS page_content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            section_key TEXT UNIQUE NOT NULL,
            title TEXT,
            subtitle TEXT,
            body TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            image_filename TEXT NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT 1,
            is_visible INTEGER NOT NULL DEFAULT 1
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inquiry_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            is_enabled INTEGER NOT NULL DEFAULT 1,
            title TEXT NOT NULL,
            intro TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            contact TEXT NOT NULL,
            inquiry_type TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT '접수'
        )
    """)

    conn.commit()
    conn.close()


def insert_default_content():
    default_data = [
        (
            "hero",
            "인천이라는\n페이지를 열어보자",
            "INCHEON · CULTURE · PEOPLE · LEARNING",
            "OPEN YOUR NEXT PAGE"
        ),
        (
            "who",
            "우리는 PAGEON입니다.",
            "",
            "인천을 좋아하는 것을 넘어\n인천을 직접 관찰하고,\n경험하고, 만들어갑니다."
        ),
        (
            "story",
            "하나의 질문에서\nPAGEON은 시작되었습니다.",
            "우리가 살아가는 인천을\n조금 다르게 바라보면 어떨까?",
            "미국 대학교에서 배웠던 새로운 관점과 문화를 경험한 구성원의 시선에서 시작되었습니다.\n\n익숙하게 지나쳤던 도시를 새로운 시선으로 바라보고, 직접 경험하면서 사람과 문화를 연결합니다."
        ),
        (
            "what",
            "생각에서\n끝나지 않습니다.",
            "IDEA → ACTION",
            "생각을 실제 경험으로 만듭니다."
        ),
        (
            "projects",
            "PAGEON이\n만들어온 경험",
            "",
            "다양한 주제와 방식으로 사람과 사람, 사람과 도시가 만나는 경험을 만들어왔습니다."
        ),
        (
            "real",
            "우리는\n직접 만듭니다.",
            "생각을\n실제 경험으로.",
            "POP-UP · COMMUNITY · EXPERIENCE"
        ),
        (
            "trust",
            "함께 만들어온 기록",
            "",
            "지역 기관과 언론을 통해 PAGEON의 활동과 프로젝트를 기록해왔습니다."
        ),
        (
            "people",
            "어떤 사람들이\n모이는 곳일까요?",
            "",
            "특별한 사람들이 모이는 곳이 아니라,\n\n새로운 것을 경험하고 배우고 싶은 사람들이\n\n만나는 곳."
        ),
        (
            "join",
            "새로운 페이지를\n함께 열어볼까요?",
            "COME EXPLORE WITH US.",
            "새로운 것을 배우고 싶다면,\n다른 사람의 생각을 만나고 싶다면,\n내가 사는 도시와 나 자신을\n조금 다르게 바라보고 싶다면."
        )
    ]

    conn = get_connection()
    cursor = conn.cursor()

    for section_key, title, subtitle, body in default_data:
        cursor.execute("""
            INSERT OR IGNORE INTO page_content
            (section_key, title, subtitle, body)
            VALUES (?, ?, ?, ?)
        """, (
            section_key,
            title,
            subtitle,
            body
        ))

    conn.commit()
    conn.close()


def get_content(section_key):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM page_content
        WHERE section_key = ?
    """, (section_key,))

    row = cursor.fetchone()

    conn.close()

    if row:
        return dict(row)

    return {
        "title": "",
        "subtitle": "",
        "body": ""
    }


def update_content(section_key, title, subtitle, body):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE page_content
        SET title = ?,
            subtitle = ?,
            body = ?
        WHERE section_key = ?
    """, (
        title,
        subtitle,
        body,
        section_key
    ))

    conn.commit()
    conn.close()


# =========================================================
# ADMIN IMAGE MANAGEMENT
# =========================================================

IMAGE_ITEMS = {
    "hero_group.png": "메인 대표사진",
    "who_activity.png": "WHO WE ARE 활동사진",
    "story_campus_1.png": "OUR STORY 사진 1",
    "story_board.png": "OUR STORY 사진 2",
    "story_campus_2.png": "OUR STORY 사진 3",
    "poster_dopamine.png": "PROJECT 01 · DOPAMINE FARMING",
    "poster_profit.png": "PROJECT 02 · PAGEON PROJECT",
    "poster_respect.png": "PROJECT 03 · RESPECT",
    "poster_destination.png": "PROJECT 04 · DESTINATION",
    "poster_chill.png": "PROJECT 05 · CHILL INSIGHT CLUB",
    "poster_cocktail.png": "PROJECT 06 · COCKTAIL PROJECT",
    "poster_book_salon.png": "PROJECT 07 · WOOD & BOOK SALON",
    "real_project_1.png": "REAL PROJECTS 사진 1",
    "real_project_2.png": "REAL PROJECTS 사진 2",
    "real_project_3.png": "REAL PROJECTS 사진 3",
    "real_project_4.png": "REAL PROJECTS 사진 4",
    "real_project_5.png": "REAL PROJECTS 사진 5",
    "trust_offline.png": "TRUST · 지역 기관 이미지",
    "media_article.png": "TRUST · 언론 이미지",
}


def save_uploaded_image(uploaded_file, target_filename):
    """업로드된 이미지를 기존 파일명으로 통일해 저장합니다."""
    from PIL import Image
    from io import BytesIO

    target_path = ASSET_DIR / target_filename

    image = Image.open(BytesIO(uploaded_file.getvalue()))
    image = image.convert("RGB")

    # 기존 페이지가 모두 PNG 파일명을 참조하므로 PNG로 통일합니다.
    image.save(target_path, format="PNG", optimize=True)

    return target_path



# =========================================================
# PROJECT DATABASE
# =========================================================

def insert_default_projects():
    defaults = [
        ("DOPAMINE FARMING", "poster_dopamine.png", 1, 1),
        ("PAGEON PROJECT", "poster_profit.png", 2, 1),
        ("RESPECT", "poster_respect.png", 3, 1),
        ("DESTINATION", "poster_destination.png", 4, 1),
        ("CHILL INSIGHT CLUB", "poster_chill.png", 5, 1),
        ("COCKTAIL PROJECT", "poster_cocktail.png", 6, 1),
        ("WOOD & BOOK SALON", "poster_book_salon.png", 7, 1),
    ]

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS cnt FROM projects")
    count = cursor.fetchone()["cnt"]

    if count == 0:
        cursor.executemany("""
            INSERT INTO projects
            (title, image_filename, sort_order, is_visible)
            VALUES (?, ?, ?, ?)
        """, defaults)

    conn.commit()
    conn.close()


def get_projects(include_hidden=False):
    conn = get_connection()
    cursor = conn.cursor()

    if include_hidden:
        cursor.execute("""
            SELECT *
            FROM projects
            ORDER BY sort_order ASC, id ASC
        """)
    else:
        cursor.execute("""
            SELECT *
            FROM projects
            WHERE is_visible = 1
            ORDER BY sort_order ASC, id ASC
        """)

    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


def get_project(project_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM projects WHERE id = ?",
        (project_id,)
    )

    row = cursor.fetchone()
    conn.close()

    return dict(row) if row else None


def add_project(title, image_filename, sort_order, is_visible):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO projects
        (title, image_filename, sort_order, is_visible)
        VALUES (?, ?, ?, ?)
    """, (
        title,
        image_filename,
        int(sort_order),
        1 if is_visible else 0
    ))

    conn.commit()
    conn.close()


def update_project(project_id, title, image_filename, sort_order, is_visible):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE projects
        SET title = ?,
            image_filename = ?,
            sort_order = ?,
            is_visible = ?
        WHERE id = ?
    """, (
        title,
        image_filename,
        int(sort_order),
        1 if is_visible else 0,
        project_id
    ))

    conn.commit()
    conn.close()


def delete_project(project_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM projects WHERE id = ?",
        (project_id,)
    )

    conn.commit()
    conn.close()


def next_project_order():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COALESCE(MAX(sort_order), 0) + 1 AS next_order
        FROM projects
    """)

    next_order = cursor.fetchone()["next_order"]
    conn.close()

    return int(next_order)


def save_project_image(uploaded_file):
    from PIL import Image
    from io import BytesIO

    filename = f"project_upload_{uuid.uuid4().hex}.png"
    target_path = ASSET_DIR / filename

    image = Image.open(BytesIO(uploaded_file.getvalue()))
    image = image.convert("RGB")
    image.save(target_path, format="PNG", optimize=True)

    return filename



# =========================================================
# INQUIRY DATABASE
# =========================================================

def insert_default_inquiry_settings():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO inquiry_settings
        (id, is_enabled, title, intro)
        VALUES (
            1,
            1,
            'PAGEON에 문의하기',
            '참여, 프로그램, 협업 등 궁금한 내용을 남겨주세요.'
        )
    """)

    conn.commit()
    conn.close()


def get_inquiry_settings():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM inquiry_settings
        WHERE id = 1
    """)

    row = cursor.fetchone()
    conn.close()

    if row:
        return dict(row)

    return {
        "id": 1,
        "is_enabled": 1,
        "title": "PAGEON에 문의하기",
        "intro": "참여, 프로그램, 협업 등 궁금한 내용을 남겨주세요."
    }


def update_inquiry_settings(is_enabled, title, intro):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE inquiry_settings
        SET is_enabled = ?,
            title = ?,
            intro = ?
        WHERE id = 1
    """, (
        1 if is_enabled else 0,
        title,
        intro
    ))

    conn.commit()
    conn.close()


def normalize_inquiry_row(row):
    if not row:
        return None

    result = dict(row)

    created_at = result.get("created_at", "")

    if created_at:
        try:
            from datetime import datetime
            from zoneinfo import ZoneInfo

            dt = datetime.fromisoformat(
                str(created_at).replace("Z", "+00:00")
            )

            dt = dt.astimezone(
                ZoneInfo("Asia/Seoul")
            )

            result["created_at"] = dt.strftime(
                "%Y-%m-%d %H:%M"
            )

        except Exception:
            result["created_at"] = str(created_at)

    return result


def add_inquiry(
    name,
    contact,
    inquiry_type,
    message,
    created_at=None
):
    payload = {
        "name": name,
        "contact": contact,
        "inquiry_type": inquiry_type,
        "message": message,
        "privacy_agreed": True,
        "status": "접수"
    }

    response = (
        supabase
        .table("pageon_inquiries")
        .insert(payload)
        .execute()
    )

    return response.data


def get_inquiries(status_filter="전체"):
    query = (
        supabase
        .table("pageon_inquiries")
        .select("*")
    )

    if status_filter != "전체":
        query = query.eq(
            "status",
            status_filter
        )

    response = (
        query
        .order("id", desc=True)
        .execute()
    )

    return [
        normalize_inquiry_row(row)
        for row in (response.data or [])
    ]


def get_inquiry(inquiry_id):
    response = (
        supabase
        .table("pageon_inquiries")
        .select("*")
        .eq("id", inquiry_id)
        .limit(1)
        .execute()
    )

    rows = response.data or []

    if not rows:
        return None

    return normalize_inquiry_row(rows[0])


def update_inquiry_status(
    inquiry_id,
    status
):
    response = (
        supabase
        .table("pageon_inquiries")
        .update({
            "status": status
        })
        .eq("id", inquiry_id)
        .execute()
    )

    return response.data


def delete_inquiry(inquiry_id):
    response = (
        supabase
        .table("pageon_inquiries")
        .delete()
        .eq("id", inquiry_id)
        .execute()
    )

    return response.data


def get_inquiry_counts():
    response = (
        supabase
        .table("pageon_inquiries")
        .select("id,status")
        .execute()
    )

    rows = response.data or []

    return {
        "total": len(rows),
        "received": sum(
            1
            for row in rows
            if row.get("status") == "접수"
        ),
        "checking": sum(
            1
            for row in rows
            if row.get("status") == "확인중"
        ),
        "completed": sum(
            1
            for row in rows
            if row.get("status") == "완료"
        )
    }


# =========================================================
# START DATABASE
# =========================================================

create_tables()
insert_default_content()
insert_default_projects()
insert_default_inquiry_settings()


# =========================================================
# IMAGE
# =========================================================

def image_to_base64(filename):
    image_path = ASSET_DIR / filename

    if not image_path.exists():
        return ""

    with open(image_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode()

    suffix = image_path.suffix.lower()

    if suffix == ".png":
        mime = "image/png"
    elif suffix in [".jpg", ".jpeg"]:
        mime = "image/jpeg"
    else:
        mime = "image/png"

    return f"data:{mime};base64,{encoded}"


hero_group = image_to_base64("hero_group.png")
who_activity = image_to_base64("who_activity.png")

story_campus_1 = image_to_base64("story_campus_1.png")
story_board = image_to_base64("story_board.png")
story_campus_2 = image_to_base64("story_campus_2.png")

poster_dopamine = image_to_base64("poster_dopamine.png")
poster_profit = image_to_base64("poster_profit.png")
poster_respect = image_to_base64("poster_respect.png")
poster_destination = image_to_base64("poster_destination.png")
poster_chill = image_to_base64("poster_chill.png")
poster_cocktail = image_to_base64("poster_cocktail.png")
poster_book_salon = image_to_base64("poster_book_salon.png")

real_project_1 = image_to_base64("real_project_1.png")
real_project_2 = image_to_base64("real_project_2.png")
real_project_3 = image_to_base64("real_project_3.png")
real_project_4 = image_to_base64("real_project_4.png")
real_project_5 = image_to_base64("real_project_5.png")

trust_offline = image_to_base64("trust_offline.png")
media_article = image_to_base64("media_article.png")


# =========================================================
# TEXT SAFE HTML
# =========================================================

def safe_text(value):
    if value is None:
        return ""

    return html.escape(str(value)).replace("\n", "<br>")


# =========================================================
# LOAD CONTENT
# =========================================================

hero = get_content("hero")
who = get_content("who")
story = get_content("story")
what = get_content("what")
projects = get_content("projects")
real = get_content("real")
trust = get_content("trust")
people = get_content("people")
join = get_content("join")


# =========================================================
# QUERY PARAMETER
# =========================================================

admin_mode = st.query_params.get("admin", "0") == "1"


# =========================================================
# ADMIN PAGE
# =========================================================

if admin_mode:

    st.markdown("""
    <style>

    .block-container {
        max-width: 850px;
        padding-top: 40px;
        padding-bottom: 80px;
    }

    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }

    .admin-title {
        font-size: 34px;
        font-weight: 900;
        letter-spacing: -1.5px;
        margin-bottom: 5px;
    }

    .admin-sub {
        color: #777777;
        font-size: 14px;
        margin-bottom: 30px;
    }

    </style>
    """, unsafe_allow_html=True)

    st.markdown(
        """
        <div class="admin-title">
            PAGEON 관리자
        </div>

        <div class="admin-sub">
            소개 페이지의 내용을 관리합니다.
        </div>
        """,
        unsafe_allow_html=True
    )

    if "admin_login" not in st.session_state:
        st.session_state.admin_login = False

    if not st.session_state.admin_login:

        password = st.text_input(
            "관리자 비밀번호",
            type="password"
        )

        if st.button(
            "로그인",
            use_container_width=True
        ):
            if password == ADMIN_PASSWORD:

                st.session_state.admin_login = True
                st.rerun()

            else:
                st.error("비밀번호가 올바르지 않습니다.")

        st.stop()


    col1, col2 = st.columns([4, 1])

    with col1:
        st.success("관리자 로그인 상태")

    with col2:
        if st.button(
            "로그아웃",
            use_container_width=True
        ):
            st.session_state.admin_login = False
            st.rerun()


    st.divider()


    admin_tab = st.radio(
        "관리 메뉴",
        ["문구 관리", "이미지 관리", "프로젝트 관리", "문의 관리"],
        horizontal=True,
        label_visibility="collapsed"
    )

    st.divider()

    if admin_tab == "문구 관리":

        section_names = {
            "hero": "메인 화면",
            "who": "WHO WE ARE",
            "story": "OUR STORY",
            "what": "WHAT WE DO",
            "projects": "PROJECTS",
            "real": "REAL PROJECTS",
            "trust": "TRUST",
            "people": "PAGEON PEOPLE",
            "join": "JOIN PAGEON"
        }

        selected_key = st.selectbox(
            "수정할 영역",
            options=list(section_names.keys()),
            format_func=lambda x: section_names[x]
        )

        selected_data = get_content(selected_key)

        title_value = st.text_area(
            "제목",
            value=selected_data["title"] or "",
            height=100
        )

        subtitle_value = st.text_area(
            "보조 문구",
            value=selected_data["subtitle"] or "",
            height=100
        )

        body_value = st.text_area(
            "본문",
            value=selected_data["body"] or "",
            height=180
        )

        if st.button(
            "내용 저장",
            type="primary",
            use_container_width=True
        ):
            update_content(
                selected_key,
                title_value,
                subtitle_value,
                body_value
            )

            st.success("저장되었습니다.")
            st.rerun()

    elif admin_tab == "이미지 관리":

        st.markdown("### 이미지 관리")
        st.caption(
            "바꿀 위치를 선택한 뒤 새 사진을 업로드하세요. "
            "JPG, JPEG, PNG 이미지를 사용할 수 있습니다."
        )

        selected_image = st.selectbox(
            "바꿀 이미지",
            options=list(IMAGE_ITEMS.keys()),
            format_func=lambda x: IMAGE_ITEMS[x]
        )

        current_image_path = ASSET_DIR / selected_image

        if current_image_path.exists():
            st.markdown("**현재 이미지**")
            st.image(
                str(current_image_path),
                use_container_width=True
            )
        else:
            st.warning("현재 이미지 파일을 찾을 수 없습니다.")

        uploaded_image = st.file_uploader(
            "새 이미지 선택",
            type=["png", "jpg", "jpeg"],
            key=f"image_upload_{selected_image}"
        )

        if uploaded_image is not None:
            st.markdown("**변경할 이미지 미리보기**")
            st.image(
                uploaded_image,
                use_container_width=True
            )

            if st.button(
                "이 이미지로 변경",
                type="primary",
                use_container_width=True
            ):
                try:
                    save_uploaded_image(
                        uploaded_image,
                        selected_image
                    )
                    st.success("이미지가 변경되었습니다.")
                    st.rerun()
                except Exception as e:
                    st.error(
                        f"이미지 저장 중 오류가 발생했습니다: {e}"
                    )

    elif admin_tab == "프로젝트 관리":

        st.markdown("### 프로젝트 관리")
        st.caption(
            "프로젝트를 추가하거나 수정하고, "
            "공개 여부와 노출 순서를 관리할 수 있습니다."
        )

        project_mode = st.radio(
            "프로젝트 작업",
            ["프로젝트 추가", "프로젝트 수정"],
            horizontal=True,
            key="project_mode"
        )

        st.divider()

        if project_mode == "프로젝트 추가":

            new_title = st.text_input(
                "프로젝트명",
                placeholder="예: BOOK TUTORIAL"
            )

            new_order = st.number_input(
                "노출 순서",
                min_value=1,
                step=1,
                value=next_project_order()
            )

            new_visible = st.checkbox(
                "일반 페이지에 공개",
                value=True
            )

            new_image = st.file_uploader(
                "프로젝트 포스터 이미지",
                type=["png", "jpg", "jpeg"],
                key="new_project_image"
            )

            if new_image is not None:
                st.markdown("**미리보기**")
                st.image(
                    new_image,
                    use_container_width=True
                )

            if st.button(
                "프로젝트 추가",
                type="primary",
                use_container_width=True
            ):
                if not new_title.strip():
                    st.error("프로젝트명을 입력해주세요.")

                elif new_image is None:
                    st.error("프로젝트 포스터 이미지를 선택해주세요.")

                else:
                    try:
                        filename = save_project_image(new_image)

                        add_project(
                            new_title.strip(),
                            filename,
                            new_order,
                            new_visible
                        )

                        st.success("프로젝트가 추가되었습니다.")
                        st.rerun()

                    except Exception as e:
                        st.error(
                            f"프로젝트 추가 중 오류가 발생했습니다: {e}"
                        )

        else:

            all_projects = get_projects(include_hidden=True)

            if not all_projects:
                st.info("등록된 프로젝트가 없습니다.")

            else:
                project_labels = {
                    p["id"]: (
                        f'{p["sort_order"]:02d} · {p["title"]}'
                        + ("" if p["is_visible"] else " · 비공개")
                    )
                    for p in all_projects
                }

                selected_project_id = st.selectbox(
                    "수정할 프로젝트",
                    options=list(project_labels.keys()),
                    format_func=lambda pid: project_labels[pid]
                )

                selected_project = get_project(
                    selected_project_id
                )

                st.markdown("**현재 포스터**")

                current_project_image = (
                    ASSET_DIR
                    / selected_project["image_filename"]
                )

                if current_project_image.exists():
                    st.image(
                        str(current_project_image),
                        use_container_width=True
                    )
                else:
                    st.warning(
                        "현재 포스터 이미지 파일을 찾을 수 없습니다."
                    )

                edit_title = st.text_input(
                    "프로젝트명",
                    value=selected_project["title"],
                    key=f"project_title_{selected_project_id}"
                )

                edit_order = st.number_input(
                    "노출 순서",
                    min_value=1,
                    step=1,
                    value=int(selected_project["sort_order"]),
                    key=f"project_order_{selected_project_id}"
                )

                edit_visible = st.checkbox(
                    "일반 페이지에 공개",
                    value=bool(selected_project["is_visible"]),
                    key=f"project_visible_{selected_project_id}"
                )

                edit_image = st.file_uploader(
                    "새 포스터 이미지 (변경하지 않으면 비워두세요)",
                    type=["png", "jpg", "jpeg"],
                    key=f"project_image_{selected_project_id}"
                )

                if edit_image is not None:
                    st.markdown("**새 포스터 미리보기**")
                    st.image(
                        edit_image,
                        use_container_width=True
                    )

                if st.button(
                    "프로젝트 수정 저장",
                    type="primary",
                    use_container_width=True
                ):
                    if not edit_title.strip():
                        st.error("프로젝트명을 입력해주세요.")

                    else:
                        try:
                            image_filename = (
                                selected_project["image_filename"]
                            )

                            if edit_image is not None:
                                image_filename = save_project_image(
                                    edit_image
                                )

                            update_project(
                                selected_project_id,
                                edit_title.strip(),
                                image_filename,
                                edit_order,
                                edit_visible
                            )

                            st.success(
                                "프로젝트가 수정되었습니다."
                            )
                            st.rerun()

                        except Exception as e:
                            st.error(
                                f"프로젝트 수정 중 오류가 발생했습니다: {e}"
                            )

                st.divider()

                st.warning(
                    "삭제하면 프로젝트 목록에서 제거됩니다."
                )

                confirm_delete = st.checkbox(
                    "이 프로젝트 삭제에 동의합니다.",
                    key=f"confirm_delete_{selected_project_id}"
                )

                if st.button(
                    "프로젝트 삭제",
                    use_container_width=True,
                    disabled=not confirm_delete
                ):
                    delete_project(selected_project_id)
                    st.success("프로젝트가 삭제되었습니다.")
                    st.rerun()

            st.divider()

            st.markdown("**현재 프로젝트 순서**")

            for item in get_projects(include_hidden=True):
                status = (
                    "공개"
                    if item["is_visible"]
                    else "비공개"
                )

                st.write(
                    f'{item["sort_order"]:02d} · '
                    f'{item["title"]} · {status}'
                )

    elif admin_tab == "문의 관리":

        st.markdown("### 문의 관리")
        st.caption(
            "일반 페이지의 문의 기능을 켜고 끄거나, "
            "접수된 문의를 확인하고 처리 상태를 관리합니다."
        )

        setting_tab, list_tab = st.tabs(
            ["문의 설정", "접수된 문의"]
        )

        with setting_tab:

            inquiry_setting = get_inquiry_settings()

            inquiry_enabled = st.checkbox(
                "일반 페이지에 문의하기 표시",
                value=bool(inquiry_setting["is_enabled"])
            )

            inquiry_title = st.text_input(
                "문의 영역 제목",
                value=inquiry_setting["title"]
            )

            inquiry_intro = st.text_area(
                "문의 안내 문구",
                value=inquiry_setting["intro"],
                height=100
            )

            if st.button(
                "문의 설정 저장",
                type="primary",
                use_container_width=True
            ):
                update_inquiry_settings(
                    inquiry_enabled,
                    inquiry_title,
                    inquiry_intro
                )

                st.success("문의 설정이 저장되었습니다.")
                st.rerun()

        with list_tab:

            counts = get_inquiry_counts()

            m1, m2, m3, m4 = st.columns(4)

            with m1:
                st.metric("전체", counts["total"])

            with m2:
                st.metric("접수", counts["received"])

            with m3:
                st.metric("확인중", counts["checking"])

            with m4:
                st.metric("완료", counts["completed"])

            status_filter = st.selectbox(
                "상태별 보기",
                ["전체", "접수", "확인중", "완료"]
            )

            inquiry_rows = get_inquiries(status_filter)

            if not inquiry_rows:
                st.info("해당 조건의 문의가 없습니다.")

            else:
                inquiry_labels = {
                    row["id"]: (
                        f'#{row["id"]} · {row["created_at"]} · '
                        f'{row["name"]} · {row["inquiry_type"]} · '
                        f'{row["status"]}'
                    )
                    for row in inquiry_rows
                }

                selected_inquiry_id = st.selectbox(
                    "확인할 문의",
                    options=list(inquiry_labels.keys()),
                    format_func=lambda inquiry_id: inquiry_labels[inquiry_id]
                )

                selected_inquiry = get_inquiry(
                    selected_inquiry_id
                )

                st.divider()

                st.markdown(
                    f"**이름:** {selected_inquiry['name']}"
                )
                st.markdown(
                    f"**연락처 / 이메일:** {selected_inquiry['contact']}"
                )
                st.markdown(
                    f"**문의 유형:** {selected_inquiry['inquiry_type']}"
                )
                st.markdown(
                    f"**접수일:** {selected_inquiry['created_at']}"
                )

                st.markdown("**문의 내용**")
                st.text_area(
                    "문의 내용",
                    value=selected_inquiry["message"],
                    height=180,
                    disabled=True,
                    label_visibility="collapsed"
                )

                status_options = [
                    "접수",
                    "확인중",
                    "완료"
                ]

                current_status_index = (
                    status_options.index(
                        selected_inquiry["status"]
                    )
                    if selected_inquiry["status"] in status_options
                    else 0
                )

                new_status = st.selectbox(
                    "처리 상태",
                    status_options,
                    index=current_status_index,
                    key=f"inquiry_status_{selected_inquiry_id}"
                )

                if st.button(
                    "처리 상태 저장",
                    type="primary",
                    use_container_width=True
                ):
                    update_inquiry_status(
                        selected_inquiry_id,
                        new_status
                    )

                    st.success("처리 상태가 변경되었습니다.")
                    st.rerun()

                st.divider()

                confirm_inquiry_delete = st.checkbox(
                    "이 문의를 삭제합니다.",
                    key=f"inquiry_delete_confirm_{selected_inquiry_id}"
                )

                if st.button(
                    "문의 삭제",
                    use_container_width=True,
                    disabled=not confirm_inquiry_delete
                ):
                    delete_inquiry(selected_inquiry_id)

                    st.success("문의가 삭제되었습니다.")
                    st.rerun()

    st.divider()

    st.caption(
        "일반 PAGEON 페이지는 주소에서 ?admin=1을 제거하면 확인할 수 있습니다."
    )

    st.stop()


# =========================================================
# VISITOR DESIGN
# =========================================================

st.html("""
<style>

/* STREAMLIT */

#MainMenu {
    visibility: hidden;
}

header {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

[data-testid="stToolbar"] {
    display: none;
}

[data-testid="stDecoration"] {
    display: none;
}

[data-testid="stStatusWidget"] {
    display: none;
}

.stApp {
    background: #F7F7F3;
    color: #151515;
}

.block-container {
    max-width: 760px;
    padding-top: 0;
    padding-bottom: 0;
    padding-left: 22px;
    padding-right: 22px;
}

html,
body,
div,
span,
p {
    font-family:
        -apple-system,
        BlinkMacSystemFont,
        "Apple SD Gothic Neo",
        "Noto Sans KR",
        "Segoe UI",
        sans-serif;
}


/* COMMON */

.section {
    padding: 105px 0;
}

.section-border {
    border-top: 1px solid #DFDFD9;
}

.eyebrow {
    display: inline-block;
    font-size: 10px;
    font-weight: 850;
    letter-spacing: 1.8px;
    color: #77776F;
    margin-bottom: 22px;
}

.section-title {
    font-size: 34px;
    line-height: 1.3;
    font-weight: 900;
    letter-spacing: -1.7px;
    word-break: keep-all;
}

.section-copy {
    margin-top: 28px;
    font-size: 16px;
    line-height: 1.9;
    color: #5F5F59;
    word-break: keep-all;
}

.big-message {
    margin-top: 34px;
    font-size: 23px;
    font-weight: 800;
    line-height: 1.65;
    letter-spacing: -0.8px;
    word-break: keep-all;
}

.accent-text {
    color: #718C3B;
}


/* HERO */

.hero {
    padding-top: 20px;
    padding-bottom: 90px;
}

.hero-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 24px 2px 30px 2px;
}

.hero-logo {
    font-size: 21px;
    font-weight: 950;
    letter-spacing: -1.2px;
}

.hero-index {
    font-size: 10px;
    color: #8E8E87;
    font-weight: 800;
    letter-spacing: 1.5px;
}

.hero-card {
    position: relative;
    height: 560px;
    border-radius: 30px;
    overflow: hidden;
    background: #151515;
}

.hero-card img {
    width: 100%;
    height: 100%;
    display: block;
    object-fit: cover;
}

.hero-overlay {
    position: absolute;
    inset: 0;
    background:
        linear-gradient(
            180deg,
            rgba(0,0,0,0.02) 15%,
            rgba(0,0,0,0.10) 42%,
            rgba(0,0,0,0.82) 100%
        );
}

.hero-content {
    position: absolute;
    left: 30px;
    right: 30px;
    bottom: 32px;
    color: white;
}

.hero-kicker {
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1.8px;
    opacity: 0.78;
    margin-bottom: 15px;
}

.hero-title {
    font-size: 44px;
    font-weight: 950;
    letter-spacing: -2.4px;
    line-height: 1.16;
}

.hero-meta {
    margin-top: 20px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.45px;
    opacity: 0.8;
}

.hero-bottom {
    display: flex;
    justify-content: space-between;
    margin-top: 22px;
    font-size: 10px;
    color: #8F8F88;
    font-weight: 750;
    letter-spacing: 1.1px;
}


/* WHO */

.who-image-wrap {
    position: relative;
    margin-top: 42px;
    overflow: hidden;
    border-radius: 24px;
}

.who-image-wrap img {
    display: block;
    width: 100%;
    max-height: 510px;
    object-fit: cover;
}

.photo-caption {
    position: absolute;
    left: 14px;
    bottom: 14px;
    padding: 8px 12px;
    background: rgba(255,255,255,0.92);
    border-radius: 999px;
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 1px;
    color: #555550;
}

.keyword-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-top: 16px;
}

.keyword-card {
    background: #ffffff;
    border: 1px solid #E4E4DE;
    border-radius: 20px;
    padding: 24px 18px;
}

.keyword-number {
    font-size: 9px;
    font-weight: 800;
    color: #A0A098;
}

.keyword-title {
    margin-top: 18px;
    font-size: 18px;
    font-weight: 900;
}

.keyword-copy {
    margin-top: 7px;
    font-size: 12px;
    line-height: 1.6;
    color: #666660;
}


/* STORY */

.story-quote {
    margin-top: 35px;
    padding: 28px 26px;
    border-radius: 22px;
    background: #1B1B19;
    color: #ffffff;
}

.story-small {
    font-size: 9px;
    color: #A9A99F;
    font-weight: 800;
    letter-spacing: 1.4px;
}

.story-main {
    margin-top: 16px;
    font-size: 23px;
    font-weight: 850;
    line-height: 1.6;
}

.story-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-top: 16px;
}

.story-grid img {
    width: 100%;
    height: 250px;
    object-fit: cover;
    border-radius: 18px;
}

.story-grid img:last-child {
    grid-column: 1 / -1;
    height: 310px;
}


/* ACTION */

.action-card {
    margin-top: 40px;
    background: #DCE7BD;
    border-radius: 25px;
    padding: 34px 28px;
}

.action-small {
    font-size: 9px;
    font-weight: 900;
    letter-spacing: 1.5px;
    color: #64773A;
}

.action-main {
    margin-top: 12px;
    font-size: 31px;
    font-weight: 950;
}

.action-copy {
    margin-top: 10px;
    font-size: 14px;
    color: #586637;
}

.action-list {
    margin-top: 18px;
    background: white;
    border: 1px solid #E3E3DD;
    border-radius: 22px;
    overflow: hidden;
}

.action-row {
    display: flex;
    padding: 23px 22px;
    border-bottom: 1px solid #ECECE7;
}

.action-row:last-child {
    border-bottom: 0;
}

.action-num {
    width: 48px;
    font-size: 10px;
    color: #888880;
    font-weight: 850;
}

.action-text {
    font-size: 17px;
    font-weight: 800;
}


/* PROJECT */

.project-help {
    margin-top: 14px;
    font-size: 11px;
    color: #777770;
}

.poster-scroll {
    display: flex;
    gap: 14px;
    overflow-x: auto;
    margin-top: 40px;
    padding-bottom: 14px;
    scroll-snap-type: x mandatory;
}

.poster-card {
    min-width: 220px;
    max-width: 220px;
    scroll-snap-align: start;
}

.poster-image {
    width: 100%;
    height: 310px;
    overflow: hidden;
    border-radius: 20px;
    background: white;
    border: 1px solid #E3E3DD;
}

.poster-image img {
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.poster-num {
    margin-top: 14px;
    font-size: 9px;
    font-weight: 850;
    color: #777770;
}

.poster-name {
    margin-top: 6px;
    font-size: 15px;
    font-weight: 850;
}


/* REAL */

.real-box {
    margin-top: 38px;
    background: #1A1A18;
    border-radius: 26px;
    padding: 40px 28px;
    color: white;
}

.real-small {
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 1.6px;
    color: #A7A79E;
}

.real-big {
    margin-top: 18px;
    font-size: 34px;
    line-height: 1.35;
    font-weight: 950;
}

.real-tags {
    margin-top: 28px;
    font-size: 10px;
    line-height: 2;
    color: #AFAFA6;
}

.gallery {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-top: 14px;
}

.gallery img {
    width: 100%;
    height: 220px;
    object-fit: cover;
    border-radius: 18px;
}

.gallery img:first-child {
    grid-column: 1 / -1;
    height: 330px;
}


/* TRUST */

.trust-card {
    overflow: hidden;
    margin-top: 18px;
    background: white;
    border-radius: 24px;
    border: 1px solid #E2E2DC;
}

.trust-card img {
    width: 100%;
    height: 330px;
    object-fit: cover;
    object-position: top;
}

.trust-body {
    padding: 25px 24px 27px 24px;
}

.trust-label {
    font-size: 9px;
    font-weight: 850;
    letter-spacing: 1.5px;
    color: #666660;
}

.trust-title {
    margin-top: 9px;
    font-size: 21px;
    font-weight: 900;
}

.trust-copy {
    margin-top: 10px;
    font-size: 13px;
    line-height: 1.75;
    color: #50504B;
}


/* PEOPLE */

.people-card {
    margin-top: 40px;
    border-radius: 27px;
    background: #E8E9DF;
    padding: 42px 30px;
}

.people-small {
    font-size: 9px;
    color: #666660;
    font-weight: 850;
    letter-spacing: 1.5px;
}

.people-main {
    margin-top: 20px;
    font-size: 27px;
    line-height: 1.58;
    font-weight: 900;
}


/* JOIN */

.join {
    padding: 120px 0 110px 0;
    border-top: 1px solid #DFDFD9;
}

.join-badge {
    display: inline-block;
    padding: 9px 13px;
    border-radius: 999px;
    background: #DCE7BD;
    color: #61753A;
    font-size: 9px;
    font-weight: 900;
}

.join-title {
    margin-top: 30px;
    font-size: 37px;
    font-weight: 950;
    line-height: 1.4;
}

.join-copy {
    margin-top: 40px;
    font-size: 17px;
    line-height: 2;
    color: #50504B;
}

.join-end {
    margin-top: 70px;
    padding-top: 25px;
    border-top: 1px solid #DCDCD5;
    display: flex;
    justify-content: space-between;
}

.join-end-main {
    font-size: 16px;
    font-weight: 900;
}

.join-end-num {
    font-size: 10px;
    color: #777770;
}


/* INQUIRY */

.inquiry-section {
    padding: 95px 0 105px 0;
    border-top: 1px solid #DFDFD9;
}

.inquiry-kicker {
    font-size: 9px;
    font-weight: 900;
    letter-spacing: 1.5px;
    color: #61753A;
}

.inquiry-title {
    margin-top: 16px;
    font-size: 31px;
    line-height: 1.4;
    font-weight: 950;
    letter-spacing: -1.4px;
}

.inquiry-intro {
    margin-top: 16px;
    font-size: 15px;
    line-height: 1.8;
    color: #5F5F59;
}

div[data-testid="stForm"] {
    margin-top: 22px;
    padding: 24px;
    background: #FFFFFF;
    border: 1px solid #E2E2DC;
    border-radius: 24px;
}

div[data-testid="stForm"] label {
    font-weight: 750;
}

div[data-testid="stFormSubmitButton"] button {
    min-height: 48px;
    border-radius: 14px;
    font-weight: 850;
}

div[data-testid="stButton"] button {
    min-height: 46px;
    border-radius: 14px;
    font-weight: 800;
}


/* FOOTER */

.page-footer {
    padding: 45px 0 55px;
    border-top: 1px solid #DFDFD9;
}

.footer-logo {
    font-size: 20px;
    font-weight: 950;
}

.footer-meta {
    margin-top: 9px;
    font-size: 9px;
    color: #777770;
    font-weight: 700;
    letter-spacing: 1.2px;
}


/* MOBILE */

@media (max-width: 600px) {

    .block-container {
        max-width: 100%;
        padding-left: 16px;
        padding-right: 16px;
    }

    .hero-card {
        height: 510px;
        border-radius: 24px;
    }

    .hero-content {
        left: 22px;
        right: 22px;
        bottom: 25px;
    }

    .hero-title {
        font-size: 35px;
    }

    .section {
        padding: 82px 0;
    }

    .section-title {
        font-size: 28px;
    }

    .big-message {
        font-size: 20px;
    }

    .section-copy {
        font-size: 15px;
    }

    .story-grid img {
        height: 180px;
    }

    .story-grid img:last-child {
        height: 245px;
    }

    .poster-card {
        min-width: 72%;
        max-width: 72%;
    }

    .poster-image {
        height: 355px;
    }

    .gallery img {
        height: 175px;
    }

    .gallery img:first-child {
        height: 270px;
    }

    .trust-card img {
        height: 280px;
    }

    .people-main {
        font-size: 23px;
    }

    .join {
        padding: 90px 0;
    }

    .join-title {
        font-size: 30px;
    }

    .join-copy {
        font-size: 16px;
    }
}

</style>
""")


# =========================================================
# HERO
# =========================================================

st.html(f"""
<div class="hero">

    <div class="hero-top">

        <div class="hero-logo">
            pageon
        </div>

        <div class="hero-index">
            INCHEON
        </div>

    </div>

    <div class="hero-card">

        <img src="{hero_group}">

        <div class="hero-overlay"></div>

        <div class="hero-content">

            <div class="hero-kicker">
                {safe_text(hero["body"])}
            </div>

            <div class="hero-title">
                {safe_text(hero["title"])}
            </div>

            <div class="hero-meta">
                {safe_text(hero["subtitle"])}
            </div>

        </div>

    </div>

    <div class="hero-bottom">
        <div>PAGEON COMMUNITY</div>
        <div>SCROLL ↓</div>
    </div>

</div>
""")


# =========================================================
# WHO
# =========================================================

st.html(f"""
<div class="section section-border">

    <div class="eyebrow">
        01 · WHO WE ARE
    </div>

    <div class="section-title">
        {safe_text(who["title"])}
    </div>

    <div class="big-message">
        {safe_text(who["body"])}
    </div>

    <div class="who-image-wrap">

        <img src="{who_activity}">

        <div class="photo-caption">
            PAGEON · PEOPLE
        </div>

    </div>

    <div class="keyword-grid">

        <div class="keyword-card">
            <div class="keyword-number">01</div>
            <div class="keyword-title">EXPLORE</div>
            <div class="keyword-copy">
                익숙한 것을 새로운 시선으로 바라봅니다.
            </div>
        </div>

        <div class="keyword-card">
            <div class="keyword-number">02</div>
            <div class="keyword-title">CREATE</div>
            <div class="keyword-copy">
                생각을 직접 기획하고 만들어봅니다.
            </div>
        </div>

        <div class="keyword-card">
            <div class="keyword-number">03</div>
            <div class="keyword-title">SHARE</div>
            <div class="keyword-copy">
                사람과 경험 그리고 생각을 나눕니다.
            </div>
        </div>

        <div class="keyword-card">
            <div class="keyword-number">04</div>
            <div class="keyword-title">LEARN</div>
            <div class="keyword-copy">
                함께 경험하며 새로운 것을 배웁니다.
            </div>
        </div>

    </div>

</div>
""")


# =========================================================
# STORY
# =========================================================

st.html(f"""
<div class="section section-border">

    <div class="eyebrow">
        02 · OUR STORY
    </div>

    <div class="section-title">
        {safe_text(story["title"])}
    </div>

    <div class="story-quote">

        <div class="story-small">
            A DIFFERENT POINT OF VIEW
        </div>

        <div class="story-main">
            {safe_text(story["subtitle"])}
        </div>

    </div>

    <div class="section-copy">
        {safe_text(story["body"])}
    </div>

    <div class="story-grid">

        <img src="{story_campus_1}">

        <img src="{story_board}">

        <img src="{story_campus_2}">

    </div>

</div>
""")


# =========================================================
# WHAT
# =========================================================

st.html(f"""
<div class="section section-border">

    <div class="eyebrow">
        03 · WHAT WE DO
    </div>

    <div class="section-title">
        {safe_text(what["title"])}
    </div>

    <div class="action-card">

        <div class="action-small">
            PAGEON METHOD
        </div>

        <div class="action-main">
            {safe_text(what["subtitle"])}
        </div>

        <div class="action-copy">
            {safe_text(what["body"])}
        </div>

    </div>

    <div class="action-list">

        <div class="action-row">
            <div class="action-num">01</div>
            <div class="action-text">직접 기획합니다.</div>
        </div>

        <div class="action-row">
            <div class="action-num">02</div>
            <div class="action-text">사람을 만납니다.</div>
        </div>

        <div class="action-row">
            <div class="action-num">03</div>
            <div class="action-text">공간을 만듭니다.</div>
        </div>

        <div class="action-row">
            <div class="action-num">04</div>
            <div class="action-text">경험을 나눕니다.</div>
        </div>

    </div>

</div>
""")


# =========================================================
# PROJECTS
# =========================================================

visible_projects = get_projects(include_hidden=False)

project_cards_html = ""

for index, project in enumerate(visible_projects, start=1):
    project_image = image_to_base64(
        project["image_filename"]
    )

    project_title_safe = html.escape(
        str(project["title"])
    )

    project_cards_html += f"""
        <div class="poster-card">

            <div class="poster-image">
                <img
                    src="{project_image}"
                    alt="{project_title_safe}"
                >
            </div>

            <div class="poster-num">
                PROJECT {index:02d}
            </div>

            <div class="poster-name">
                {project_title_safe}
            </div>

        </div>
    """

if not visible_projects:
    project_cards_html = """
        <div class="section-copy">
            현재 공개된 프로젝트가 없습니다.
        </div>
    """

st.html(f"""
<div class="section section-border">

    <div class="eyebrow">
        04 · PROJECTS
    </div>

    <div class="section-title">
        {safe_text(projects["title"])}
    </div>

    <div class="section-copy">
        {safe_text(projects["body"])}
    </div>

    <div class="project-help">
        ← 옆으로 넘겨 프로젝트를 살펴보세요 →
    </div>

    <div class="poster-scroll">
        {project_cards_html}
    </div>

</div>
""")


# =========================================================
# REAL PROJECT
# =========================================================

st.html(f"""
<div class="section section-border">

    <div class="eyebrow">
        05 · REAL PROJECTS
    </div>

    <div class="section-title">
        {safe_text(real["title"])}
    </div>

    <div class="real-box">

        <div class="real-small">
            WE DID IT.
        </div>

        <div class="real-big">
            {safe_text(real["subtitle"])}
        </div>

        <div class="real-tags">
            {safe_text(real["body"])}
        </div>

    </div>

    <div class="gallery">

        <img src="{real_project_1}">

        <img src="{real_project_2}">

        <img src="{real_project_3}">

        <img src="{real_project_4}">

        <img src="{real_project_5}">

    </div>

</div>
""")


# =========================================================
# TRUST
# =========================================================

st.html(f"""
<div class="section section-border">

    <div class="eyebrow">
        06 · TRUST
    </div>

    <div class="section-title">
        {safe_text(trust["title"])}
    </div>


    <div class="trust-card">

        <img src="{trust_offline}">

        <div class="trust-body">

            <div class="trust-label">
                LOCAL GOVERNMENT
            </div>

            <div class="trust-title">
                지역 기관과 함께한 프로젝트
            </div>

            <div class="trust-copy">
                실제 지역 기관과 함께 프로그램을 기획하고 운영하며
                PAGEON의 경험을 확장해왔습니다.
            </div>

        </div>

    </div>


    <div class="trust-card">

        <img src="{media_article}">

        <div class="trust-body">

            <div class="trust-label">
                MEDIA
            </div>

            <div class="trust-title">
                우리일보 · 북튜토리얼 소개
            </div>

            <div class="trust-copy">
                읽는 것을 넘어 함께 생각하고 성장하는
                PAGEON의 독서 프로젝트가 언론에 소개되었습니다.
            </div>

        </div>

    </div>

</div>
""")


# =========================================================
# PEOPLE
# =========================================================

st.html(f"""
<div class="section section-border">

    <div class="eyebrow">
        07 · PAGEON PEOPLE
    </div>

    <div class="section-title">
        {safe_text(people["title"])}
    </div>

    <div class="people-card">

        <div class="people-small">
            PEOPLE MAKE THE COMMUNITY
        </div>

        <div class="people-main">
            {safe_text(people["body"])}
        </div>

    </div>

</div>
""")


# =========================================================
# JOIN
# =========================================================

st.html(f"""
<div class="join">

    <div class="join-badge">
        JOIN PAGEON
    </div>

    <div class="join-title">
        {safe_text(join["title"])}
    </div>

    <div class="join-copy">
        {safe_text(join["body"])}
    </div>

    <div class="join-end">

        <div class="join-end-main">
            {safe_text(join["subtitle"])}
        </div>

        <div class="join-end-num">
            PAGE · 08
        </div>

    </div>

</div>
""")


# =========================================================
# INQUIRY
# =========================================================

inquiry_setting = get_inquiry_settings()

if bool(inquiry_setting["is_enabled"]):

    st.html(f"""
    <div class="inquiry-section">

        <div class="inquiry-kicker">
            CONTACT · PAGEON
        </div>

        <div class="inquiry-title">
            {safe_text(inquiry_setting["title"])}
        </div>

        <div class="inquiry-intro">
            {safe_text(inquiry_setting["intro"])}
        </div>

    </div>
    """)

    if "show_inquiry_form" not in st.session_state:
        st.session_state.show_inquiry_form = False

    if not st.session_state.show_inquiry_form:

        if st.button(
            "문의하기",
            type="primary",
            use_container_width=True
        ):
            st.session_state.show_inquiry_form = True
            st.rerun()

    else:

        with st.form(
            "pageon_inquiry_form",
            clear_on_submit=True
        ):

            inquiry_name = st.text_input(
                "이름",
                placeholder="이름을 입력해주세요."
            )

            inquiry_contact = st.text_input(
                "연락처 또는 이메일",
                placeholder="답변받을 연락처 또는 이메일을 입력해주세요."
            )

            inquiry_type = st.selectbox(
                "문의 유형",
                [
                    "참여 문의",
                    "프로그램 문의",
                    "협업 / 제휴",
                    "기타"
                ]
            )

            inquiry_message = st.text_area(
                "문의 내용",
                placeholder="궁금한 내용을 자유롭게 적어주세요.",
                height=160
            )

            privacy_agree = st.checkbox(
                "문의 답변을 위해 이름과 연락처를 저장하는 것에 동의합니다."
            )

            submitted = st.form_submit_button(
                "문의 보내기",
                type="primary",
                use_container_width=True
            )

            if submitted:

                if not inquiry_name.strip():
                    st.error("이름을 입력해주세요.")

                elif not inquiry_contact.strip():
                    st.error(
                        "연락처 또는 이메일을 입력해주세요."
                    )

                elif not inquiry_message.strip():
                    st.error("문의 내용을 입력해주세요.")

                elif not privacy_agree:
                    st.error(
                        "개인정보 저장 동의가 필요합니다."
                    )

                else:
                    try:
                        add_inquiry(
                            inquiry_name.strip(),
                            inquiry_contact.strip(),
                            inquiry_type,
                            inquiry_message.strip()
                        )

                        st.success(
                            "문의가 접수되었습니다. "
                            "PAGEON에서 확인 후 연락드리겠습니다."
                        )

                    except Exception as e:
                        st.error(
                            "문의 저장 중 오류가 발생했습니다. "
                            "잠시 후 다시 시도해주세요."
                        )
                        st.exception(e)

        if st.button(
            "문의 닫기",
            use_container_width=True
        ):
            st.session_state.show_inquiry_form = False
            st.rerun()


# =========================================================
# FOOTER
# =========================================================

st.html("""
<div class="page-footer">

    <div class="footer-logo">
        pageon
    </div>

    <div class="footer-meta">
        INCHEON · CULTURE · PEOPLE · LEARNING
        <br>
        OPEN YOUR NEXT PAGE
    </div>

</div>
""")