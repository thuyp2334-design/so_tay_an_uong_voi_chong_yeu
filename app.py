import base64
import json
import os
import random
import re
import uuid
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Sổ Ăn Uống Với Chồng Yêu", page_icon="🍓", layout="wide")

WEBHOOK_URL_DEFAULT = (
    "https://script.google.com/macros/s/"
    "AKfycbzByHCfkMEw_YG4RqAcpx-c2x-85Dp5iwvO6ExVgAVljcUtENYLsKF3WPECe4_Owxuy/exec"
)
LOCAL_BACKUP = "local_backup.json"

SEED_PLACES = [
    {"id": "p01", "name": "Mỳ Quảng Nam Sơn", "area": "21 Đ. Lê Đức Thọ, Hạnh Thông", "price": "", "visited": True, "revisit": "Chắc chắn quay lại", "score_wife": 5, "score_husband": 5, "review_wife": "Siêu siêu yêu thích", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p02", "name": "Bún Bò Huế Cô Xuân - Chợ Đông Ba", "area": "149 Trương Văn Bang, Cát Lái, Hồ Chí Minh", "price": "50.000-100.000", "visited": True, "revisit": "Chắc chắn quay lại", "score_wife": 5, "score_husband": 5, "review_wife": "Siêu siêu yêu thích", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p03", "name": "Bún cá, bánh đa Hương Cảng", "area": "527A Nguyễn Duy Trinh, Bình Trưng, Hồ Chí Minh", "price": "45.000-75.000", "visited": True, "revisit": "Chắc chắn quay lại", "score_wife": 5, "score_husband": 5, "review_wife": "Siêu siêu yêu thích", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p04", "name": "Bocaxa beefsteak Gò Vấp", "area": "220/64 Nguyễn Oanh, Gò Vấp, Hồ Chí Minh", "price": "200.000-300.000", "visited": True, "revisit": "Chắc chắn quay lại", "score_wife": 5, "score_husband": 5, "review_wife": "Siêu siêu yêu thích", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p05", "name": "Ốc Tuyết", "area": "271 Nơ Trang Long, Bình Lợi Trung, Hồ Chí Minh", "price": "200.000-300.000", "visited": True, "revisit": "Chắc chắn quay lại", "score_wife": 5, "score_husband": 5, "review_wife": "Siêu siêu yêu thích", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p06", "name": "Ghiền Rau Plus", "area": "48B Đ. Phan Văn Trị, Hạnh Thông, Hồ Chí Minh", "price": "300.000-400.000", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p07", "name": "Truyền Thuyết ChamPong", "area": "62 Nguyễn Hoàng, An Phú, Quận 2", "price": "4-500.000", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p08", "name": "Tiệm cơm xèo xèo", "area": "34 Cao Đức Lân, An Phú, Quận 2", "price": "", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p09", "name": "Bảo bối", "area": "78 Song Hành, An Phú, Quận 2", "price": "", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p10", "name": "Miso ramen chikura", "area": "37 Đường Quốc Hương, Quận 2", "price": "", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p11", "name": "Tiệm lẩu Vườn Nhà Thị", "area": "24 Tống Hữu Định, phường An Khánh", "price": "", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p12", "name": "Xóm lẩu", "area": "62/8 Thân Văn Nhiếp, Bình Trưng", "price": "", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p13", "name": "Kin Neko", "area": "29 Tống Hữu Định, Thảo Điền", "price": "", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p14", "name": "Tiệm Lẩu Bà Hai", "area": "211 Nguyễn Thái Sơn, Hạnh Thông, Gò Vấp", "price": "150.000-200.000", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p15", "name": "Quán Thái Nhà Nhỏ", "area": "201 Đường số 8, Gò Vấp", "price": "", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p16", "name": "Cơm Nhật Agechan", "area": "814 Nguyễn Kiệm, Gò Vấp", "price": "2-300.000", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p17", "name": "UNAGI SHOUKUDO", "area": "537 Phan Văn Trị, Phường 5, Gò Vấp", "price": "4-500.000", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p18", "name": "Tan ka lên gas", "area": "282 Dương Quang Hàm, Gò vấp", "price": "4-500.000", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p19", "name": "Bánh mì bơ nướng Nhi Cao", "area": "80/49 Dương Quang Hàm, Gò Vấp", "price": "25-65.000", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p20", "name": "Kem dừa Siam", "area": "62 Nguyễn Văn Bảo, Phường 4, Gò Vấp", "price": "25-45.000", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p21", "name": "Mai Pizza", "area": "160 Lê Văn Thọ", "price": "3-500.000", "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": "", "dishes": []},
]

THEMES = {
    "🍓 Berry Dark": {"bg": "#120B10", "sidebar": "#1A1017", "card": "#23151F", "input": "#2D1B28", "accent": "#FF5C8A", "accent2": "#FF94B2", "soft": "#341C2B", "border": "#572D46", "text": "#FFF5F8", "muted": "#D8AFC0"},
    "🍵 Matcha Dark": {"bg": "#0D1511", "sidebar": "#131F19", "card": "#192921", "input": "#22362C", "accent": "#4CC38A", "accent2": "#8EE0B8", "soft": "#1F362B", "border": "#325C47", "text": "#F2FBF6", "muted": "#A8CCB8"},
    "🧈 Butter Dark": {"bg": "#15110B", "sidebar": "#1E1810", "card": "#282015", "input": "#342A1C", "accent": "#F0A23E", "accent2": "#FFD08A", "soft": "#3B2D1B", "border": "#634A29", "text": "#FFF9F0", "muted": "#DEC5A1"},
}

for k, v in [("places", []), ("picked", None), ("last_excel_name", ""), ("loaded", False), ("sync_msg", "")]:
    if k not in st.session_state:
        st.session_state[k] = v


def webhook_url() -> str:
    try:
        u = str(st.secrets.get("apps_script", {}).get("webhook_url", "")).strip()
        if u:
            return u
    except Exception:
        pass
    return WEBHOOK_URL_DEFAULT


def save_local(places: list[dict]):
    try:
        with open(LOCAL_BACKUP, "w", encoding="utf-8") as f:
            json.dump(places, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def load_local() -> list[dict]:
    if not os.path.exists(LOCAL_BACKUP):
        return []
    try:
        with open(LOCAL_BACKUP, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, list) else []
    except Exception:
        return []


def api_get() -> tuple[list[dict] | None, str]:
    try:
        r = requests.get(webhook_url(), timeout=25, allow_redirects=True)
        r.raise_for_status()
        d = r.json()
        if d.get("ok"):
            return d.get("places", []), ""
        return None, str(d.get("error", "Lỗi GET"))
    except Exception as e:
        return None, str(e)


def api_post(places: list[dict]) -> tuple[bool, str]:
    try:
        r = requests.post(webhook_url(), json={"places": places}, timeout=30, allow_redirects=True)
        r.raise_for_status()
        d = r.json()
        return (True, "") if d.get("ok") else (False, str(d.get("error", "Lỗi POST")))
    except Exception as e:
        return False, str(e)


def persist(places: list[dict], toast: bool = False):
    st.session_state.places = places
    save_local(places)
    ok, err = api_post(places)
    st.session_state.sync_msg = "OK" if ok else err
    if toast:
        st.toast("Đã lưu & đồng bộ Sheets!" if ok else f"Lưu local (chưa sync): {err}", icon="☁️" if ok else "⚠️")


def parse_price_max(raw) -> int:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return 0
    nums = [int(re.sub(r"[^\d]", "", x)) for x in re.split(r"[-–~]", str(raw).strip()) if re.sub(r"[^\d]", "", x)]
    if not nums:
        return 0
    val = nums[-1]
    if 0 < val < 1000:
        val *= 1000
    return val if val <= 10_000_000 else 0


def fmt_vnd(n: int | float) -> str:
    n = int(round(n or 0))
    return f"{n:,}".replace(",", ".") + "đ" if n > 0 else "—"


def load_excel(uploaded_file) -> list[dict]:
    df = pd.read_excel(uploaded_file)
    if df.shape[1] >= 6 and df.iloc[0].astype(str).str.contains("Tên Quán", case=False).any():
        df = df.iloc[1:].copy()
        df.columns = ["stt", "name", "area", "price", "visited", "pref"]
    else:
        rmap = {}
        for c in df.columns:
            cl = str(c).strip().lower()
            if "tên" in cl or cl == "name": rmap[c] = "name"
            elif "địa" in cl or "khu" in cl or cl == "area": rmap[c] = "area"
            elif "giá" in cl or cl == "price": rmap[c] = "price"
            elif "trạng" in cl or "đã đến" in cl or cl == "visited": rmap[c] = "visited"
            elif "sở thích" in cl or "ghi chú" in cl or cl == "pref": rmap[c] = "pref"
        df = df.rename(columns=rmap)
    if "name" not in df.columns:
        return []
    out = []
    for _, r in df.dropna(subset=["name"]).iterrows():
        name = str(r.get("name", "")).strip()
        if not name: continue
        visited = str(r.get("visited", "")).strip().lower() in ("true", "1", "có", "yes", "đã đến")
        pref = "" if pd.isna(r.get("pref")) else str(r.get("pref")).strip()
        out.append({"id": uuid.uuid4().hex[:8], "name": name, "area": "" if pd.isna(r.get("area")) else str(r.get("area")).strip(), "price": "" if pd.isna(r.get("price")) else str(r.get("price")).strip(), "visited": visited, "revisit": "Chắc chắn quay lại" if visited else "Chưa đánh giá", "score_wife": 5 if visited else 0, "score_husband": 5 if visited else 0, "review_wife": pref, "review_husband": "", "memory": "", "image": "", "dishes": []})
    return out


def vibe_badge(w, h) -> str:
    if not w and not h: return "Chưa chấm"
    if w and h:
        avg = (w + h) / 2
        if abs(w - h) >= 2: return f"⚖️ Lệch pha ({w} vs {h})"
        if avg >= 4.5: return f"💖 Chân ái ({avg:.1f}/5)"
        if avg >= 3.5: return f"✨ Ổn áp ({avg:.1f}/5)"
        return f"🙈 Sổ đen ({avg:.1f}/5)"
    return f"👩🏻 {w}/5" if w else f"👨🏻 {h}/5"


if not st.session_state.loaded:
    st.session_state.loaded = True
    remote, err = api_get()
    if remote:
        st.session_state.places = remote
        save_local(remote)
        st.session_state.sync_msg = "OK"
    else:
        local = load_local()
        st.session_state.places = local if local else [dict(x) for x in SEED_PLACES]
        st.session_state.sync_msg = err or "Dùng seed"

with st.sidebar:
    st.markdown("### 🎨 Mood sổ tay")
    t = THEMES[st.selectbox("Tông màu", list(THEMES.keys()), label_visibility="collapsed")]

    st.markdown("### ☁️ Apps Script Sync")
    if st.session_state.sync_msg == "OK":
        st.success("Đã đồng bộ Sheets")
    else:
        st.warning("Chưa sync Sheets (đang giữ dữ liệu)")
        if st.session_state.sync_msg:
            st.caption(st.session_state.sync_msg)

    c1, c2 = st.columns(2)
    if c1.button("🔄 Tải lại", use_container_width=True):
        remote, err = api_get()
        if remote is not None:
            st.session_state.places = remote
            save_local(remote)
            st.session_state.sync_msg = "OK"
            st.rerun()
        else:
            st.session_state.sync_msg = err
            st.error(err)
    if c2.button("⬆️ Đẩy lên", use_container_width=True):
        ok, err = api_post(st.session_state.places)
        st.session_state.sync_msg = "OK" if ok else err
        st.toast("Đã đẩy lên Sheets!" if ok else err)

    st.markdown("### 📥 Dữ liệu")
    excel_file = st.file_uploader("Nạp Excel (.xlsx)", type=["xlsx"])
    if excel_file and excel_file.name != st.session_state.last_excel_name:
        parsed = load_excel(excel_file)
        if parsed:
            st.session_state.last_excel_name = excel_file.name
            persist(parsed, toast=True)
            st.rerun()

    json_up = st.file_uploader("Nhập backup (.json)", type=["json"])
    if json_up:
        try:
            data = json.loads(json_up.getvalue().decode("utf-8"))
            if isinstance(data, list):
                persist(data, toast=True)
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
    revisit_filter = st.multiselect("Quay lại", ["Chắc chắn quay lại", "Có thể", "Không quay lại", "Chưa đánh giá"], default=["Chắc chắn quay lại", "Có thể", "Không quay lại", "Chưa đánh giá"])
    search_q = st.text_input("Tìm quán / địa chỉ / món").strip().lower()

st.markdown(f"""<style>
.stApp,[data-testid="stHeader"],[data-testid="stToolbar"]{{background:{t["bg"]}!important;color:{t["text"]}!important}}
section[data-testid="stSidebar"]{{background:{t["sidebar"]}!important;border-right:1px solid {t["border"]}!important}}
section[data-testid="stSidebar"] *,.stApp markdown,.stApp p,.stApp span,.stApp label,.stApp h1,.stApp h2,.stApp h3,.stApp small{{color:{t["text"]}!important}}
.hero-card{{background:linear-gradient(135deg,{t["card"]} 0%,{t["soft"]} 100%);border:1.5px solid {t["border"]};border-radius:22px;padding:20px 24px;margin-bottom:14px}}
.kpi-box{{background:{t["card"]};border:1.5px solid {t["border"]};border-radius:18px;padding:14px 16px;text-align:center}}
.kpi-val{{font-size:1.18rem;font-weight:800;color:{t["accent2"]}!important;white-space:nowrap}}
.kpi-lbl{{font-size:.84rem;color:{t["muted"]}!important;margin-top:4px}}
.chip-ok{{display:inline-block;background:#143A26;color:#7CF2AF!important;border:1px solid #2D8A57;font-weight:700;font-size:.78rem;padding:3px 10px;border-radius:999px}}
.chip-todo{{display:inline-block;background:{t["soft"]};color:{t["accent2"]}!important;border:1px solid {t["border"]};font-weight:700;font-size:.78rem;padding:3px 10px;border-radius:999px}}
div[data-testid="stVerticalBlockBorderWrapper"]{{background:{t["card"]}!important;border:1.5px solid {t["border"]}!important;border-radius:20px!important;padding:14px 16px!important}}
input,textarea,[data-baseweb="select"]>div{{background-color:{t["input"]}!important;color:{t["text"]}!important;border-color:{t["border"]}!important}}
.stButton>button,.stFormSubmitButton>button,[data-testid="stDownloadButton"]>button{{border-radius:999px!important;border:none!important;background:linear-gradient(90deg,{t["accent"]},{t["accent2"]})!important;color:#160910!important;font-weight:800!important}}
</style>""", unsafe_allow_html=True)

places = st.session_state.places
top_l, top_r = st.columns([3.8, 1.2])
with top_l:
    st.markdown(f'<div class="hero-card"><div style="font-size:1.7rem;font-weight:800;">🍓 Sổ Ăn Uống Với Chồng Yêu</div><div style="color:{t["muted"]};margin-top:4px;">Apps Script Sync · Có sẵn 21 quán gốc · Bốc thăm tối nay</div></div>', unsafe_allow_html=True)
with top_r:
    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    if st.button("🎲 Bốc thăm tối nay", use_container_width=True):
        todo = [p for p in places if not p.get("visited")]
        st.session_state.picked = random.choice(todo) if todo else {"name": "Hết quán chưa đi rồi!"}

if st.session_state.picked:
    pk = st.session_state.picked
    with st.container(border=True):
        c1, c2 = st.columns([5, 1])
        c1.markdown(f"🎲 **Tối nay chốt quán:** **{pk['name']}**" if "area" not in pk else f"🎲 **Tối nay chốt quán:** **{pk['name']}** — {pk.get('area') or '—'} · *{pk.get('price') or 'Chưa rõ giá'}*")
        if c2.button("Đóng", key="close_picked", use_container_width=True):
            st.session_state.picked = None
            st.rerun()

price_nums = [x for x in (parse_price_max(p.get("price")) for p in places) if x > 0]
avg_txt = fmt_vnd(sum(price_nums) / len(price_nums)) if price_nums else "—"
k1, k2, k3, k4 = st.columns(4)
for col, val, lbl in [
    (k1, str(len(places)), "Quán đã lưu"),
    (k2, str(sum(1 for p in places if p.get("visited"))), "Đã check-in"),
    (k3, str(sum(1 for p in places if p.get("revisit") == "Chắc chắn quay lại")), "Chắc chắn quay lại"),
    (k4, avg_txt, "Giá tham khảo TB"),
]:
    col.markdown(f'<div class="kpi-box"><div class="kpi-val">{val}</div><div class="kpi-lbl">{lbl}</div></div>', unsafe_allow_html=True)

tab_list, tab_add = st.tabs(["🌷 Danh sách & Check-in", "💌 Thêm quán mới"])
with tab_add:
    with st.form("add_place", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Tên quán*")
        area = c2.text_input("Địa chỉ / khu vực")
        c3, c4 = st.columns(2)
        price = c3.text_input("Khoảng giá (vd: 50.000-100.000)")
        photo = c4.file_uploader("Ảnh quán / món", type=["png", "jpg", "jpeg", "webp"])
        if st.form_submit_button("Lưu vào sổ") and name.strip():
            img = f"data:{photo.type};base64," + base64.b64encode(photo.getvalue()).decode("ascii") if photo else ""
            places.insert(0, {"id": uuid.uuid4().hex[:8], "name": name.strip(), "area": area.strip(), "price": price.strip(), "visited": False, "revisit": "Chưa đánh giá", "score_wife": 0, "score_husband": 0, "review_wife": "", "review_husband": "", "memory": "", "image": img, "dishes": []})
            persist(places, toast=True)
            st.rerun()

with tab_list:
    filtered = [
        p for p in places
        if not (status_filter == "Chưa đến" and p.get("visited"))
        and not (status_filter == "Đã đến" and not p.get("visited"))
        and p.get("revisit", "Chưa đánh giá") in revisit_filter
        and (not search_q or search_q in f"{p.get('name','')} {p.get('area','')} {p.get('review_wife','')} {p.get('review_husband','')} {' '.join(d.get('name','') for d in p.get('dishes',[]))}".lower())
    ]
    for i in range(0, len(filtered), 2):
        row_cols = st.columns(2)
        for j, p in enumerate(filtered[i:i + 2]):
            with row_cols[j], st.container(border=True):
                badge = '<span class="chip-ok">✅ Đã đến</span>' if p.get("visited") else '<span class="chip-todo">⏳ Chưa đến</span>'
                st.markdown(f"<div style='display:flex;justify-content:space-between;align-items:center;gap:8px;'><span style='font-size:1.15rem;font-weight:800;'>{p['name']}</span>{badge}</div>", unsafe_allow_html=True)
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
                    if st.button("+ Ghi món", key=f"dadd_{p['id']}") and dn.strip():
                        p.setdefault("dishes", []).append({"name": dn.strip(), "wife": sw_d, "husband": sh_d})
                        persist(places, toast=True)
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
                        p.update({"visited": visited, "revisit": revisit, "score_wife": score_w, "score_husband": score_h, "review_wife": rev_w.strip(), "review_husband": rev_h.strip(), "memory": mem.strip()})
                        persist(places, toast=True)
                        st.rerun()
