import base64
import json
import random
import uuid
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Sổ Ăn Uống Với Chồng Yêu", page_icon="🍓", layout="wide")

st.markdown(
    """
    <style>
      .stApp { background: #fff6f8; color: #3f2830; }
      div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #ffffff;
        border: 1.5px solid #fad2de !important;
        border-radius: 18px !important;
        padding: 10px 14px !important;
      }
      .stButton > button, .stFormSubmitButton > button {
        border-radius: 999px !important;
        background: #e56b8a !important;
        color: #fff !important;
        border: none !important;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

if "places" not in st.session_state:
    st.session_state.places = []

st.title("🍓 Sổ Ăn Uống Với Chồng Yêu")

with st.sidebar:
    st.header("Dữ liệu & Bộ lọc")
    excel_file = st.file_uploader("Nạp file Excel (.xlsx)", type=["xlsx"])
    if excel_file is not None and st.button("Đọc danh sách từ Excel"):
        df = pd.read_excel(excel_file)
        # Nếu file có dòng tiêu đề phụ ở hàng đầu như file của bạn
        if "Unnamed: 0" in df.columns and df.iloc[0].astype(str).str.contains("Tên Quán", case=False).any():
            df = df.iloc[1:].copy()
            df.columns = ["stt", "name", "area", "price", "visited", "pref"]
        places = []
        for _, r in df.dropna(subset=["name"]).iterrows():
            visited = str(r.get("visited", "")).strip().lower() in ("true", "1", "có", "yes")
            pref = "" if pd.isna(r.get("pref")) else str(r.get("pref")).strip()
            places.append({
                "id": uuid.uuid4().hex[:8],
                "name": str(r.get("name", "")).strip(),
                "area": "" if pd.isna(r.get("area")) else str(r.get("area")).strip(),
                "price": "" if pd.isna(r.get("price")) else str(r.get("price")).strip(),
                "visited": visited,
                "revisit": "Chắc chắn quay lại" if visited else "Chưa đánh giá",
                "score_wife": 5 if visited else 0,
                "score_husband": 5 if visited else 0,
                "review_wife": pref,
                "review_husband": "",
                "image": "",
                "dishes": [],
            })
        st.session_state.places = places
        st.success(f"Đã nạp {len(places)} quán!")

    status = st.radio("Trạng thái", ["Tất cả", "Chưa đến", "Đã đến"])
    search = st.text_input("Tìm quán / địa chỉ").strip().lower()

    st.download_button(
        "Tải backup JSON",
        data=json.dumps(st.session_state.places, ensure_ascii=False, indent=2).encode("utf-8"),
        file_name="so-an-uong.json",
        mime="application/json",
    )

col_title, col_spin = st.columns([4, 1])
with col_spin:
    if st.button("🎲 Bốc thăm quán chưa đi"):
        todo = [p for p in st.session_state.places if not p["visited"]]
        if todo:
            pick = random.choice(todo)
            st.info(f"Tối nay ăn: **{pick['name']}** ({pick['area'] or '—'})")
        else:
            st.warning("Hết quán chưa đi rồi!")

tab_list, tab_add = st.tabs(["📍 Danh sách", "➕ Thêm quán"])

with tab_add:
    with st.form("add_form", clear_on_submit=True):
        name = st.text_input("Tên quán*")
        area = st.text_input("Địa chỉ")
        price = st.text_input("Giá (vd: 50.000-100.000)")
        photo = st.file_uploader("Ảnh quán / món", type=["png", "jpg", "jpeg", "webp"])
        if st.form_submit_button("Lưu"):
            if name.strip():
                img = ""
                if photo is not None:
                    img = f"data:{photo.type};base64," + base64.b64encode(photo.getvalue()).decode("ascii")
                st.session_state.places.insert(0, {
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
                    "image": img,
                    "dishes": [],
                })
                st.rerun()

with tab_list:
    for p in st.session_state.places:
        if status == "Chưa đến" and p["visited"]:
            continue
        if status == "Đã đến" and not p["visited"]:
            continue
        if search and search not in f"{p['name']} {p['area']}".lower():
            continue

        with st.container(border=True):
            c1, c2 = st.columns([1, 2])
            with c1:
                if p.get("image"):
                    st.image(p["image"], use_container_width=True)
                st.subheader(p["name"])
                st.caption(f"{p['area'] or '—'} · {p['price'] or 'Chưa rõ giá'}")
                st.write("✅ Đã đến" if p["visited"] else "⏳ Chưa đến")
            with c2:
                with st.form(f"f_{p['id']}"):
                    visited = st.checkbox("Đã đến ăn", value=p["visited"])
                    revisit_opts = ["Chưa đánh giá", "Chắc chắn quay lại", "Có thể", "Không quay lại"]
                    revisit = st.selectbox("Quay lại không?", revisit_opts, index=revisit_opts.index(p["revisit"]))
                    sw, sh = st.columns(2)
                    score_w = sw.selectbox("Điểm vợ", [0, 1, 2, 3, 4, 5], index=p["score_wife"])
                    score_h = sh.selectbox("Điểm chồng", [0, 1, 2, 3, 4, 5], index=p["score_husband"])
                    rev_w = st.text_input("Vợ nhận xét", value=p["review_wife"])
                    rev_h = st.text_input("Chồng nhận xét", value=p["review_husband"])
                    dish_name = st.text_input("Thêm món vừa ăn (tùy chọn)")
                    if st.form_submit_button("Lưu cập nhật"):
                        p["visited"] = visited
                        p["revisit"] = revisit
                        p["score_wife"] = score_w
                        p["score_husband"] = score_h
                        p["review_wife"] = rev_w.strip()
                        p["review_husband"] = rev_h.strip()
                        if dish_name.strip():
                            p["dishes"].append(dish_name.strip())
                        st.rerun()
                if p["dishes"]:
                    st.caption("Món đã ghi: " + ", ".join(p["dishes"]))