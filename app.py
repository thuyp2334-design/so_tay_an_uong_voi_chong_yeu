import base64
import json
import random
import re
import uuid
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Sổ Ăn Uống Với Chồng Yêu",
    page_icon="🍓",
    layout="wide",
)

THEMES = {
    "🍓 Berry Dark": {
        "bg": "#120B10",
        "sidebar": "#1A1017",
        "card": "#23151F",
        "input": "#2D1B28",
        "accent": "#FF5C8A",
        "accent2": "#FF94B2",
        "soft": "#341C2B",
        "border": "#572D46",
        "text": "#FFF5F8",
        "muted": "#D8AFC0",
    },
    "🍵 Matcha Dark": {
        "bg": "#0D1511",
        "sidebar": "#131F19",
        "card": "#192921",
        "input": "#22362C",
        "accent": "#4CC38A",
        "accent2": "#8EE0B8",
        "soft": "#1F362B",
        "border": "#325C47",
        "text": "#F2FBF6",
        "muted": "#A8CCB8",
    },
    "🧈 Butter Dark": {
        "bg": "#15110B",
        "sidebar": "#1E1810",
        "card": "#282015",
        "input": "#342A1C",
        "accent": "#F0A23E",
        "accent2": "#FFD08A",
        "soft": "#3B2D1B",
        "border": "#634A29",
        "text": "#FFF9F0",
        "muted": "#DEC5A1",
    },
}

if "places" not in st.session_state:
    st.session_state.places = []
if "picked" not in st.session_state:
    st.session_state.picked = None
if "last_excel_name" not in st.session_state:
    st.session_state.last_excel_name = ""
if "gs_loaded" not in st.session_state:
    st.session_state.gs_loaded = False


def get_gs_worksheet():
    """Kết nối Google Sheets qua st.secrets['gcp_service_account'] và st.secrets['gsheets']."""
    try:
        import gspread
        from google.oauth2.service_account import Credentials

        if "gcp_service_account" not in st.secrets or "gsheets" not in st.secrets:
            return None, "Thiếu [gcp_service_account] hoặc [gsheets] trong Secrets."

        sa_info = dict(st.secrets["gcp_service_account"])
        pk = sa_info.get("private_key", "")
        if isinstance(pk, str):
            pk = pk.strip()
            if "\n" not in pk and "\\n" in pk:
                pk = pk.replace("\\n", "\n")
            sa_info["private_key"] = pk

        sheet_id = str(st.secrets["gsheets"].get("sheet_id", "")).strip()
        if not sheet_id:
            return None, "Thiếu sheet_id trong [gsheets]."
        tab_name = str(st.secrets["gsheets"].get("tab_name", "places")).strip() or "places"

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_info(sa_info, scopes=scopes)
        client = gspread.authorize(creds)
        sh = client.open_by_key(sheet_id)
        try:
            ws = sh.worksheet(tab_name)
        except gspread.WorksheetNotFound:
            ws = sh.add_worksheet(title=tab_name, rows=500, cols=4)
            ws.update("A1", [["part", "payload_json"]])
        return ws, None
    except Exception as e:
        return None, str(e)


def load_from_gsheets() -> tuple[list[dict] | None, str | None]:
    ws, err = get_gs_worksheet()
    if err or ws is None:
        return None, err
    try:
        values = ws.get_all_values()
        if len(values) <= 1:
            return [], None
        header = [h.strip().lower() for h in values[0]]
        payload_idx = header.index("payload_json") if "payload_json" in header else 1
        chunks = [
            row[payload_idx]
            for row in values[1:]
            if payload_idx < len(row) and row[payload_idx]
        ]
        if not chunks:
            return [], None
        data = json.loads("".join(chunks))
        return data if isinstance(data, list) else [], None
    except Exception as e:
        return None, str(e)


def save_to_gsheets(places: list[dict]) -> tuple[bool, str | None]:
    ws, err = get_gs_worksheet()
    if err or ws is None:
        return False, err
    try:
        payload = json.dumps(places, ensure_ascii=False)
        chunk_size = 45000
        chunks = [payload[i : i + chunk_size] for i in range(0, len(payload), chunk_size)] or [""]
        rows = [["part", "payload_json"]] + [[str(i), ch] for i, ch in enumerate(chunks)]
        ws.clear()
        ws.update("A1", rows)
        return True, None
    except Exception as e:
        return False, str(e)


def persist_places(places: list[dict], show_toast: bool = False):
    st.session_state.places = places
    ok, err = save_to_gsheets(places)
    if show_toast:
        if ok:
            st.toast("Đã lưu đồng bộ lên Google Sheets!", icon="☁️")
        elif err:
            st.toast(f"Chưa lưu Sheets: {err}", icon="⚠️")


def parse_price_max(raw) -> int:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return 0
    s = str(raw).strip()
    if not s:
        return 0
    nums = [
        int(re.sub(r"[^\d]", "", x))
        for x in re.split(r"[-–~]", s)
        if re.sub(r"[^\d]", "", x)
    ]
    if not nums:
        return 0
    val = nums[-1]
    if 0 < val < 1000:
        val *= 1000
    return val if val <= 10_000_000 else 0


def fmt_vnd(n: int | float) -> str:
    n = int(round(n or 0))
    return f"{n:,}".replace(",", ".") + "đ" if n > 0 else "—"


def load_excel_places(uploaded_file):
    df = pd.read_excel(uploaded_file)
    if df.shape[1] >= 6 and df.iloc[0].astype(str).str.contains("Tên Quán", case=False).any():
        df = df.iloc[1:].copy()
        df.columns = ["stt", "name", "area", "price", "visited", "pref"]
    else:
        rename_map = {}
        for c in df.columns:
            cl = str(c).strip().lower()
            if "tên" in cl or cl == "name":
                rename_map[c] = "name"
            elif "địa" in cl or "khu" in cl or cl == "area":
                rename_map[c] = "area"
            elif "giá" in cl or cl == "price":
                rename_map[c] = "price"
            elif "trạng" in cl or "đã đến" in cl or cl == "visited":
                rename_map[c] = "visited"
            elif "sở thích" in cl or "ghi chú" in cl or cl == "pref":
                rename_map[c] = "pref"
        df = df.rename(columns=rename_map)

    if "name" not in df.columns:
        return []

    out = []
    for _, r in df.dropna(subset=["name"]).iterrows():
        name = str(r.get("name", "")).strip()
        if not name:
            continue
        visited = str(r.get("visited", "")).strip().lower() in ("true", "1", "có", "yes", "đã đến")
        pref = "" if pd.isna(r.get("pref")) else str(r.get("pref")).strip()
        out.append({
            "id": uuid.uuid4().hex[:8],
            "name": name,
            "area": "" if pd.isna(r.get("area")) else str(r.get("area")).strip(),
            "price": "" if pd.isna(r.get("price")) else str(r.get("price")).strip(),
            "visited": visited,
            "revisit": "Chắc chắn quay lại" if visited else "Chưa đánh giá",
            "score_wife": 5 if visited else 0,
            "score_husband": 5 if visited else 0,
            "review_wife": pref,
            "review_husband": "",
            "memory": "",
            "image": "",
            "dishes": [],
        })
    return out


def vibe_badge(w, h):
    if not w and not h:
        return "Chưa chấm"
    if w and h:
        avg = (w + h) / 2
        if abs(w - h) >= 2:
            return f"⚖️ Lệch pha ({w} vs {h})"
        if avg >= 4.5:
            return f"💖 Chân ái ({avg:.1f}/5)"
        if avg >= 3.5:
            return f"✨ Ổn áp ({avg:.1f}/5)"
        return f"🙈 Sổ đen ({avg:.1f}/5)"
    return f"👩🏻 {w}/5" if w else f"👨🏻 {h}/5"


if not st.session_state.gs_loaded:
    gs_data, _ = load_from_gsheets()
    st.session_state.gs_loaded = True
    if gs_data:
        st.session_state.places = gs_data

with st.sidebar:
    st.markdown("### 🎨 Mood sổ tay")
    theme_key = st.selectbox("Tông màu", list(THEMES.keys()), label_visibility="collapsed")
    t = THEMES[theme_key]

    st.markdown("### ☁️ Google Sheets")
    ws_check, ws_err = get_gs_worksheet()
    if ws_check is not None:
        st.success("Đã kết nối Sheets")
        if st.button("🔄 Tải lại từ Sheets", use_container_width=True):
            data, err = load_from_gsheets()
            if data is not None:
                st.session_state.places = data
                st.rerun()
            else:
                st.error(err)
    else:
        st.warning("Chưa kết nối Sheets")
        if ws_err:
            st.caption(f"Lý do: {ws_err}")

    st.markdown("### 📥 Dữ liệu")
    excel_file = st.file_uploader("Nạp Excel (.xlsx)", type=["xlsx"])
    if excel_file is not None and excel_file.name != st.session_state.last_excel_name:
        parsed = load_excel_places(excel_file)
        if parsed:
            st.session_state.last_excel_name = excel_file.name
            persist_places(parsed, show_toast=True)
            st.rerun()

    json_up = st.file_uploader("Nhập backup (.json)", type=["json"])
    if json_up is not None:
        try:
            data = json.loads(json_up.getvalue().decode("utf-8"))
            if isinstance(data, list):
                persist_places(data, show_toast=True)
                st.rerun()
        except Exception:
            st.error("JSON không hợp lệ.")

    st.download_button(
        "⬇️ Tải backup JSON",
        data=json.dumps(st.session_state.places, ensure_ascii=False, indent=2).encode("utf-8"),
        file_name="so-an-uong-chong-yeu.json",
        mime="application/json",
        use_container_width=True,
    )

    st.markdown("### 🔎 Bộ lọc")
    status_filter = st.radio("Trạng thái", ["Tất cả", "Chưa đến", "Đã đến"])
    revisit_filter = st.multiselect(
        "Quay lại",
        ["Chắc chắn quay lại", "Có thể", "Không quay lại", "Chưa đánh giá"],
        default=["Chắc chắn quay lại", "Có thể", "Không quay lại", "Chưa đánh giá"],
    )
    search_q = st.text_input("Tìm quán / địa chỉ / món").strip().lower()

st.markdown(
    f"""
    <style>
      .stApp, [data-testid="stHeader"], [data-testid="stToolbar"] {{
        background: {t["bg"]} !important;
        color: {t["text"]} !important;
      }}
      section[data-testid="stSidebar"] {{
        background: {t["sidebar"]} !important;
        border-right: 1px solid {t["border"]} !important;
      }}
      section[data-testid="stSidebar"] *,
      .stApp markdown, .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp small {{
        color: {t["text"]} !important;
      }}
      [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {{
        color: {t["muted"]} !important;
      }}
      .hero-card {{
        background: linear-gradient(135deg, {t["card"]} 0%, {t["soft"]} 100%);
        border: 1.5px solid {t["border"]};
        border-radius: 22px;
        padding: 20px 24px;
        margin-bottom: 14px;
      }}
      .kpi-box {{
        background: {t["card"]};
        border: 1.5px solid {t["border"]};
        border-radius: 18px;
        padding: 14px 16px;
        text-align: center;
      }}
      .kpi-val {{
        font-size: 1.18rem;
        font-weight: 800;
        color: {t["accent2"]} !important;
        white-space: nowrap;
      }}
      .kpi-lbl {{
        font-size: 0.84rem;
        color: {t["muted"]} !important;
        margin-top: 4px;
      }}
      .chip-ok {{
        display: inline-block;
        background: #143A26;
        color: #7CF2AF !important;
        border: 1px solid #2D8A57;
        font-weight: 700;
        font-size: 0.78rem;
        padding: 3px 10px;
        border-radius: 999px;
      }}
      .chip-todo {{
        display: inline-block;
        background: {t["soft"]};
        color: {t["accent2"]} !important;
        border: 1px solid {t["border"]};
        font-weight: 700;
        font-size: 0.78rem;
        padding: 3px 10px;
        border-radius: 999px;
      }}
      div[data-testid="stVerticalBlockBorderWrapper"] {{
        background: {t["card"]} !important;
        border: 1.5px solid {t["border"]} !important;
        border-radius: 20px !important;
        padding: 14px 16px !important;
      }}
      [data-testid="stExpander"] summary,
      [data-testid="stExpander"] details {{
        background: {t["input"]} !important;
        border-radius: 14px !important;
        border-color: {t["border"]} !important;
      }}
      input, textarea, [data-baseweb="select"] > div, [data-testid="stFileUploaderDropzone"] {{
        background-color: {t["input"]} !important;
        color: {t["text"]} !important;
        border-color: {t["border"]} !important;
      }}
      [data-baseweb="tag"] {{
        background-color: {t["soft"]} !important;
        border: 1px solid {t["border"]} !important;
      }}
      .stButton > button, .stFormSubmitButton > button, [data-testid="stDownloadButton"] > button {{
        border-radius: 999px !important;
        border: none !important;
        background: linear-gradient(90deg, {t["accent"]}, {t["accent2"]}) !important;
        color: #160910 !important;
        font-weight: 800 !important;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)

places = st.session_state.places

top_l, top_r = st.columns([3.8, 1.2])
with top_l:
    st.markdown(
        f"""
        <div class="hero-card">
          <div style="font-size:1.7rem;font-weight:800;">🍓 Sổ Ăn Uống Với Chồng Yêu</div>
          <div style="color:{t["muted"]};margin-top:4px;">
            Dark Mode · Đồng bộ Google Sheets · Bốc thăm tối nay · Chấm điểm quán &amp; từng món
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with top_r:
    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    if st.button("🎲 Bốc thăm tối nay", use_container_width=True):
        todo = [p for p in places if not p.get("visited")]
        st.session_state.picked = random.choice(todo) if todo else {"name": "Hết quán chưa đi rồi!"}

if st.session_state.picked:
    pk = st.session_state.picked
    with st.container(border=True):
        c1, c2 = st.columns([5, 1])
        with c1:
            if "area" in pk:
                st.markdown(f"🎲 **Tối nay chốt quán:** **{pk['name']}** — {pk.get('area') or '—'} · *{pk.get('price') or 'Chưa rõ giá'}*")
            else:
                st.markdown(f"🎉 **{pk['name']}**")
        with c2:
            if st.button("Đóng", key="close_picked", use_container_width=True):
                st.session_state.picked = None
                st.rerun()

total_cnt = len(places)
visited_cnt = sum(1 for p in places if p.get("visited"))
love_cnt = sum(1 for p in places if p.get("revisit") == "Chắc chắn quay lại")
price_nums = [parse_price_max(p.get("price")) for p in places]
price_nums = [x for x in price_nums if x > 0]
avg_txt = fmt_vnd(sum(price_nums) / len(price_nums)) if price_nums else "—"

k1, k2, k3, k4 = st.columns(4)
for col, val, lbl in [
    (k1, str(total_cnt), "Quán đã lưu"),
    (k2, str(visited_cnt), "Đã check-in"),
    (k3, str(love_cnt), "Chắc chắn quay lại"),
    (k4, avg_txt, "Giá tham khảo TB"),
]:
    col.markdown(
        f'<div class="kpi-box"><div class="kpi-val">{val}</div><div class="kpi-lbl">{lbl}</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
tab_list, tab_add = st.tabs(["🌷 Danh sách & Check-in", "💌 Thêm quán mới"])

with tab_add:
    with st.form("add_place", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Tên quán*")
        area = c2.text_input("Địa chỉ / khu vực")
        c3, c4 = st.columns(2)
        price = c3.text_input("Khoảng giá (vd: 50.000-100.000)")
        photo = c4.file_uploader("Ảnh quán / món", type=["png", "jpg", "jpeg", "webp"])
        if st.form_submit_button("Lưu vào sổ"):
            if name.strip():
                img = ""
                if photo is not None:
                    img = f"data:{photo.type};base64," + base64.b64encode(photo.getvalue()).decode("ascii")
                places.insert(0, {
                    "id": uuid.uuid4().hex[:8],
                    "name": name.strip(),
                    "area": area.strip(),
                    "price": price.strip(),
                    "visited": False,
                    "revisit": "Chưa đánh giá",
                    "score_wife": 0,
                    "score_husband": 0,
                    "review_wife": "",
                    "review_husband": "",
                    "memory": "",
                    "image": img,
                    "dishes": [],
                })
                persist_places(places, show_toast=True)
                st.rerun()

with tab_list:
    filtered = []
    for p in places:
        if status_filter == "Chưa đến" and p.get("visited"):
            continue
        if status_filter == "Đã đến" and not p.get("visited"):
            continue
        if p.get("revisit", "Chưa đánh giá") not in revisit_filter:
            continue
        dishes_str = " ".join(d.get("name", "") for d in p.get("dishes", []))
        hay = f"{p.get('name','')} {p.get('area','')} {p.get('review_wife','')} {p.get('review_husband','')} {dishes_str}".lower()
        if search_q and search_q not in hay:
            continue
        filtered.append(p)

    if not filtered:
        st.info("Chưa có quán nào — hãy nạp file Excel ở sidebar hoặc thêm quán mới nha 💕")

    for i in range(0, len(filtered), 2):
        row_cols = st.columns(2)
        for j, p in enumerate(filtered[i:i + 2]):
            with row_cols[j]:
                with st.container(border=True):
                    badge = '<span class="chip-ok">✅ Đã đến</span>' if p.get("visited") else '<span class="chip-todo">⏳ Chưa đến</span>'
                    st.markdown(
                        f"<div style='display:flex;justify-content:space-between;align-items:center;gap:8px;'>"
                        f"<span style='font-size:1.15rem;font-weight:800;'>{p['name']}</span>{badge}</div>",
                        unsafe_allow_html=True,
                    )
                    st.caption(f"📍 {p.get('area') or '—'} · 💸 {p.get('price') or 'Chưa rõ giá'} · {vibe_badge(p.get('score_wife',0), p.get('score_husband',0))}")
                    if p.get("image"):
                        st.image(p["image"], use_container_width=True)

                    with st.expander(f"🍽️ Món vừa ăn ({len(p.get('dishes', []))})"):
                        for d in p.get("dishes", []):
                            st.markdown(f"- **{d['name']}** — 👩🏻 {d.get('wife',0)}/5 · 👨🏻 {d.get('husband',0)}/5")
                        dn = st.text_input("Tên món", key=f"dn_{p['id']}")
                        dw, dh = st.columns(2)
                        sw_d = dw.selectbox("Vợ", [0, 1, 2, 3, 4, 5], index=4, key=f"dw_{p['id']}")
                        sh_d = dh.selectbox("Chồng", [0, 1, 2, 3, 4, 5], index=4, key=f"dh_{p['id']}")
                        if st.button("+ Ghi món", key=f"dadd_{p['id']}"):
                            if dn.strip():
                                p.setdefault("dishes", []).append({"name": dn.strip(), "wife": sw_d, "husband": sh_d})
                                persist_places(places, show_toast=True)
                                st.rerun()

                    with st.form(f"edit_{p['id']}"):
                        visited = st.checkbox("Đã đến ăn", value=bool(p.get("visited")))
                        rev_opts = ["Chưa đánh giá", "Chắc chắn quay lại", "Có thể", "Không quay lại"]
                        cur_rev = p.get("revisit", "Chưa đánh giá")
                        revisit = st.selectbox("Quay lại không?", rev_opts, index=rev_opts.index(cur_rev) if cur_rev in rev_opts else 0)
                        c_w, c_h = st.columns(2)
                        score_w = c_w.selectbox("Điểm vợ", [0, 1, 2, 3, 4, 5], index=int(p.get("score_wife") or 0))
                        score_h = c_h.selectbox("Điểm chồng", [0, 1, 2, 3, 4, 5], index=int(p.get("score_husband") or 0))
                        rev_w = st.text_input("👩🏻 Vợ nhận xét", value=p.get("review_wife", ""))
                        rev_h = st.text_input("👨🏻 Chồng nhận xét", value=p.get("review_husband", ""))
                        mem = st.text_input("💌 Khoảnh khắc", value=p.get("memory", ""))
                        if st.form_submit_button("Lưu cập nhật", use_container_width=True):
                            p["visited"] = visited
                            p["revisit"] = revisit
                            p["score_wife"] = score_w
                            p["score_husband"] = score_h
                            p["review_wife"] = rev_w.strip()
                            p["review_husband"] = rev_h.strip()
                            p["memory"] = mem.strip()
                            persist_places(places, show_toast=True)
                            st.rerun()
