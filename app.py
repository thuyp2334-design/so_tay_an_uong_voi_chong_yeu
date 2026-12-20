import base64
import hashlib
import io
import json
import random
import re
import uuid
import pandas as pd
import requests
import streamlit as st

try:
    from streamlit_paste_image import paste_image_button
except Exception:
    paste_image_button = None

st.set_page_config(page_title="Sổ Ăn Uống Với Chồng Yêu", page_icon="🍓", layout="wide")

ROW_ID = "couple_main"

SEED_PLACES = [
    {"id": "p01", "name": "Mỳ Quảng Nam Sơn", "area": "21 Đ. Lê Đức Thọ, Hạnh Thông", "price": "", "visited": True, "revisit": "Chắc chắn quay lại", "score_wife": 5, "score_husband": 5, "review_wife": "Siêu siêu yêu thích", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p02", "name": "Bún Bò Huế Cô Xuân - Chợ Đông Ba", "area": "149 Trương Văn Bang, Cát Lái, Hồ Chí Minh", "price": "50.000-100.000", "visited": True, "revisit": "Chắc chắn quay lại", "score_wife": 5, "score_husband": 5, "review_wife": "Siêu siêu yêu thích", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p03", "name": "Bún cá, bánh đa Hương Cảng", "area": "527A Nguyễn Duy Trinh, Bình Trưng, Hồ Chí Minh", "price": "45.000-75.000", "visited": True, "revisit": "Chắc chắn quay lại", "score_wife": 5, "score_husband": 5, "review_wife": "Siêu siêu yêu thích", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p04", "name": "Bocaxa beefsteak Gò Vấp", "area": "220/64 Nguyễn Oanh, Gò Vấp, Hồ Chí Minh", "price": "200.000-300.000", "visited": True, "revisit": "Chắc chắn quay lại", "score_wife": 5, "score_husband": 5, "review_wife": "Siêu siêu yêu thích", "review_husband": "", "memory": "", "image": "", "dishes": []},
    {"id": "p05", "name": "Ốc Tuyết", "area": "271 Nơ Trang Long, Bình Lợi Trung, Hồ Chí Minh", "price": "200.000-300.000", "visited": True, "revisit": "Chắc chắn quay lại", "score_wife": 5, "score_husband": 5, "review_wife": "Siêu siêu yêu thích", "review_husband": "", "memory": "", "image": "", "dishes": []},
]

THEMES = {
    "🍓 Berry Dark": {"bg": "#120B10", "sidebar": "#1A1017", "card": "#23151F", "input": "#2D1B28", "accent": "#FF5C8A", "accent2": "#FF94B2", "soft": "#341C2B", "border": "#572D46", "text": "#FFF5F8", "muted": "#D8AFC0"},
    "🍵 Matcha Dark": {"bg": "#0D1511", "sidebar": "#131F19", "card": "#192921", "input": "#22362C", "accent": "#4CC38A", "accent2": "#8EE0B8", "soft": "#1F362B", "border": "#325C47", "text": "#F2FBF6", "muted": "#A8CCB8"},
    "🧈 Butter Dark": {"bg": "#15110B", "sidebar": "#1E1810", "card": "#282015", "input": "#342A1C", "accent": "#F0A23E", "accent2": "#FFD08A", "soft": "#3B2D1B", "border": "#634A29", "text": "#FFF9F0", "muted": "#DEC5A1"},
}

for k, v in [
    ("places", []),
    ("picked", None),
    ("last_excel_name", ""),
    ("loaded", False),
    ("cloud_msg", ""),
    ("show_add", False),
    ("show_bell", False),
    ("unread_bell", 0),
    ("last_updated_at", ""),
    ("last_hash", ""),
    ("alerts", []),
    ("actor", "👩🏻 Vợ"),
    ("auto_sync", True),
]:
    if k not in st.session_state:
        st.session_state[k] = v


def places_hash(places: list[dict]) -> str:
    raw = json.dumps(places, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def diff_places(old: list[dict], new: list[dict], actor_hint: str = "") -> list[str]:
    prefix = f"{actor_hint} " if actor_hint else ""
    old_map = {p.get("id"): p for p in old if p.get("id")}
    new_map = {p.get("id"): p for p in new if p.get("id")}
    msgs = []
    for pid, p in new_map.items():
        if pid not in old_map:
            msgs.append(f"{prefix}vừa thêm quán **{p.get('name', 'Quán mới')}**")
            continue
        op = old_map[pid]
        if op.get("name") != p.get("name"):
            msgs.append(f"{prefix}đổi tên quán thành **{p.get('name')}**")
        if op.get("area") != p.get("area") and p.get("area"):
            msgs.append(f"{prefix}cập nhật địa chỉ **{p.get('name')}**")
        if op.get("image") != p.get("image") and p.get("image"):
            msgs.append(f"{prefix}vừa cập nhật ảnh quán **{p.get('name')}**")
        if op.get("score_wife") != p.get("score_wife"):
            msgs.append(f"👩🏻 vừa đánh giá **{p.get('name')}** ({p.get('score_wife', 0)}/5)")
        if op.get("score_husband") != p.get("score_husband"):
            msgs.append(f"👨🏻 vừa đánh giá **{p.get('name')}** ({p.get('score_husband', 0)}/5)")
        if op.get("review_wife") != p.get("review_wife") and p.get("review_wife"):
            msgs.append(f"👩🏻 vừa nhận xét **{p.get('name')}**")
        if op.get("review_husband") != p.get("review_husband") and p.get("review_husband"):
            msgs.append(f"👨🏻 vừa nhận xét **{p.get('name')}**")
        old_dishes = op.get("dishes") or []
        new_dishes = p.get("dishes") or []
        if len(new_dishes) > len(old_dishes):
            last_d = new_dishes[-1]
            img_note = " kèm ảnh" if last_d.get("image") else ""
            msgs.append(f"{prefix}thêm món **{last_d.get('name', 'món mới')}**{img_note} tại **{p.get('name')}**")
    for pid, op in old_map.items():
        if pid not in new_map:
            msgs.append(f"{prefix}xoá quán **{op.get('name', 'Quán')}**")
    return msgs[:12]


def sb_cfg() -> tuple[str, str]:
    try:
        s = st.secrets.get("supabase", {})
        url = "".join(ch for ch in str(s.get("url", "")).strip() if ch.isascii() and not ch.isspace()).rstrip("/")
        key = "".join(ch for ch in str(s.get("key", "")).strip() if ch.isascii() and not ch.isspace())
        return url, key
    except Exception:
        return "", ""


def sb_headers(key: str) -> dict:
    safe_key = key.encode("ascii", "ignore").decode("ascii")
    return {
        "apikey": safe_key,
        "Authorization": f"Bearer {safe_key}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }


def sb_load_meta() -> tuple[dict | None, str]:
    url, key = sb_cfg()
    if not url or not key:
        return None, "Thiếu [supabase] url/key trong Secrets"
    try:
        r = requests.get(
            f"{url}/rest/v1/food_journal",
            params={"id": f"eq.{ROW_ID}", "select": "places,updated_at,updated_by,last_event"},
            headers=sb_headers(key),
            timeout=15,
        )
        if r.status_code == 400:
            r = requests.get(
                f"{url}/rest/v1/food_journal",
                params={"id": f"eq.{ROW_ID}", "select": "places,updated_at"},
                headers=sb_headers(key),
                timeout=15,
            )
        r.raise_for_status()
        rows = r.json()
        if not rows:
            return {"places": [], "updated_at": "", "updated_by": "", "last_event": ""}, ""
        row = rows[0]
        return {
            "places": row.get("places") if isinstance(row.get("places"), list) else [],
            "updated_at": str(row.get("updated_at") or ""),
            "updated_by": str(row.get("updated_by") or ""),
            "last_event": str(row.get("last_event") or ""),
        }, ""
    except Exception as e:
        return None, str(e)


def sb_save(places: list[dict], actor: str = "", event: str = "") -> tuple[bool, str]:
    url, key = sb_cfg()
    if not url or not key:
        return False, "Thiếu [supabase] url/key trong Secrets"
    payload = {"id": ROW_ID, "places": places, "updated_at": "now()"}
    try:
        r = requests.post(
            f"{url}/rest/v1/food_journal",
            params={"on_conflict": "id"},
            headers=sb_headers(key),
            json={**payload, "updated_by": actor, "last_event": event},
            timeout=20,
        )
        if r.status_code == 400 and ("updated_by" in r.text or "last_event" in r.text):
            r = requests.post(
                f"{url}/rest/v1/food_journal",
                params={"on_conflict": "id"},
                headers=sb_headers(key),
                json=payload,
                timeout=20,
            )
        r.raise_for_status()
        return True, ""
    except Exception as e:
        return False, str(e)


def persist(places: list[dict], event: str = "cập nhật sổ", toast: bool = False):
    st.session_state.places = places
    st.session_state.last_hash = places_hash(places)
    st.session_state.alerts = ([f"{st.session_state.actor} {event}"] + st.session_state.alerts)[:12]
    ok, err = sb_save(places, actor=st.session_state.actor, event=event)
    st.session_state.cloud_msg = "OK" if ok else err
    if toast:
        st.toast("Đã lưu & đồng bộ cho 2 vợ chồng!" if ok else f"Lỗi lưu cloud: {err}", icon="☁️" if ok else "⚠️")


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


def fmt_price_input(raw: str) -> str:
    s = str(raw or "").strip()
    if not s:
        return ""
    parts = re.split(r"\s*([-–~])\s*", s)
    out = []
    for part in parts:
        if part in ("-", "–", "~"):
            out.append(part)
        else:
            digits = re.sub(r"[^\d]", "", part)
            if digits:
                out.append(f"{int(digits):,}".replace(",", "."))
            elif part.strip():
                out.append(part.strip())
    return "".join(out)


def encode_image(uploaded_file) -> str:
    if not uploaded_file:
        return ""
    return f"data:{uploaded_file.type};base64," + base64.b64encode(uploaded_file.getvalue()).decode("ascii")


def encode_pil_image(img) -> str:
    if img is None:
        return ""
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def image_picker(label: str, key: str, state_key: str, existing: str = "") -> str:
    col_paste, col_up = st.columns([1.2, 1.8])
    with col_paste:
        if paste_image_button is not None:
            pasted = paste_image_button(label=f"📋 Dán Ctrl+V ({label})", key=f"paste_{key}")
            if pasted is not None and pasted.image_data is not None:
                st.session_state[state_key] = encode_pil_image(pasted.image_data)
        else:
            st.caption("Cài `streamlit-paste-image` để Ctrl+V")
    with col_up:
        up = st.file_uploader(label, type=["png", "jpg", "jpeg", "webp"], key=f"up_{key}")
        if up is not None:
            st.session_state[state_key] = encode_image(up)

    chosen = st.session_state.get(state_key, "")
    if chosen:
        c_prev, c_clr = st.columns([4, 1])
        c_prev.image(chosen, width=220)
        if c_clr.button("Xoá ảnh", key=f"clr_{key}"):
            st.session_state[state_key] = ""
            st.rerun()
        return chosen
    return existing


def is_rated(p: dict, who: str) -> bool:
    score = int(p.get(f"score_{who}") or 0)
    review = str(p.get(f"review_{who}") or "").strip()
    dishes = p.get("dishes") or []
    return score > 0 or bool(review) or any(int(d.get(who) or 0) > 0 for d in dishes)


def is_reviewed(p: dict, who: str) -> bool:
    return bool(str(p.get(f"review_{who}") or "").strip())


def summarize_ratings(places: list[dict]) -> dict[str, list[str]]:
    wife_done, husband_done, wife_reviews, husband_reviews = [], [], [], []
    for p in places:
        name = p.get("name", "Quán chưa tên")
        if is_rated(p, "wife"):
            sw = int(p.get("score_wife") or 0)
            wife_done.append(f"{name} ({sw}/5)" if sw > 0 else name)
        if is_rated(p, "husband"):
            sh = int(p.get("score_husband") or 0)
            husband_done.append(f"{name} ({sh}/5)" if sh > 0 else name)
        if is_reviewed(p, "wife"):
            wife_reviews.append(name)
        if is_reviewed(p, "husband"):
            husband_reviews.append(name)
    return {
        "wife_done": wife_done,
        "husband_done": husband_done,
        "wife_reviews": wife_reviews,
        "husband_reviews": husband_reviews,
    }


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
        if not name:
            continue
        visited = str(r.get("visited", "")).strip().lower() in ("true", "1", "có", "yes", "đã đến")
        pref = "" if pd.isna(r.get("pref")) else str(r.get("pref")).strip()
        out.append({
            "id": uuid.uuid4().hex[:8], "name": name,
            "area": "" if pd.isna(r.get("area")) else str(r.get("area")).strip(),
            "price": fmt_price_input("" if pd.isna(r.get("price")) else str(r.get("price")).strip()),
            "visited": visited, "revisit": "Chắc chắn quay lại" if visited else "Chưa đánh giá",
            "score_wife": 5 if visited else 0, "score_husband": 5 if visited else 0,
            "review_wife": pref, "review_husband": "", "memory": "", "image": "", "dishes": [],
        })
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
    meta, err = sb_load_meta()
    if meta is not None:
        places_init = meta["places"] if meta["places"] else [dict(x) for x in SEED_PLACES]
        if not meta["places"]:
            sb_save(places_init, actor="system", event="seed")
        st.session_state.places = places_init
        st.session_state.last_hash = places_hash(places_init)
        st.session_state.last_updated_at = meta["updated_at"]
        st.session_state.cloud_msg = "OK"
    else:
        st.session_state.places = [dict(x) for x in SEED_PLACES]
        st.session_state.last_hash = places_hash(st.session_state.places)
        st.session_state.cloud_msg = err

with st.sidebar:
    st.markdown("### 🎨 Mood sổ tay")
    t = THEMES[st.selectbox("Tông màu", list(THEMES.keys()), label_visibility="collapsed")]

    st.markdown("### 👤 Bạn là ai")
    st.session_state.actor = st.radio("Vai trò", ["👩🏻 Vợ", "👨🏻 Chồng"], horizontal=True, label_visibility="collapsed")
    st.session_state.auto_sync = st.toggle("⚡ Tự động đồng bộ (15s)", value=st.session_state.auto_sync)

    st.markdown("### ☁️ Đồng bộ 2 vợ chồng")
    if st.session_state.cloud_msg == "OK":
        st.success("Đã kết nối Supabase (dữ liệu chung)")
    else:
        st.warning("Chưa nối Supabase")
        if st.session_state.cloud_msg:
            st.caption(st.session_state.cloud_msg)

    if st.button("🔄 Tải bản mới nhất của chồng/vợ", use_container_width=True):
        meta, err = sb_load_meta()
        if meta is not None:
            who = meta.get("updated_by") or ""
            is_partner = (who != st.session_state.actor) if who else True
            msgs = diff_places(st.session_state.places, meta["places"], who if is_partner else "")
            st.session_state.places = meta["places"]
            st.session_state.last_hash = places_hash(meta["places"])
            st.session_state.last_updated_at = meta["updated_at"]
            st.session_state.cloud_msg = "OK"
            if msgs and is_partner:
                st.session_state.alerts = (msgs + st.session_state.alerts)[:12]
                st.session_state.unread_bell += len(msgs)
            st.rerun()
        else:
            st.error(err)

    st.markdown("### 📥 Nạp danh sách")
    excel_file = st.file_uploader("Upload Excel (.xlsx) để cập nhật chung", type=["xlsx"])
    if excel_file and excel_file.name != st.session_state.last_excel_name:
        parsed = load_excel(excel_file)
        if parsed:
            st.session_state.last_excel_name = excel_file.name
            persist(parsed, event=f"upload Excel {excel_file.name}", toast=True)
            st.rerun()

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


@st.fragment(run_every=15 if st.session_state.auto_sync else None)
def live_sync_poller():
    meta, _ = sb_load_meta()
    if meta is not None:
        new_hash = places_hash(meta["places"])
        if new_hash != st.session_state.last_hash:
            who = meta.get("updated_by") or ""
            is_partner = (who != st.session_state.actor) if who else True
            msgs = diff_places(st.session_state.places, meta["places"], who if is_partner else "")
            if not msgs and meta.get("last_event") and is_partner:
                msgs = [f"{who} {meta['last_event']}".strip()]
            st.session_state.places = meta["places"]
            st.session_state.last_hash = new_hash
            st.session_state.last_updated_at = meta["updated_at"]
            if msgs and is_partner:
                st.session_state.alerts = (msgs + st.session_state.alerts)[:12]
                st.session_state.unread_bell += len(msgs)
                st.toast("🔔 " + msgs[0].replace("**", ""), icon="🔔")
            st.rerun(scope="app")


live_sync_poller()

places = st.session_state.places
bell_label = f"🔔 ({st.session_state.unread_bell})" if st.session_state.unread_bell > 0 else "🔔"

top_l, top_bell, top_add, top_pick = st.columns([2.7, 0.75, 1.0, 1.15])
with top_l:
    st.markdown(f'<div class="hero-card"><div style="font-size:1.7rem;font-weight:800;">🍓 Sổ Ăn Uống Với Chồng Yêu</div><div style="color:{t["muted"]};margin-top:4px;">Tự đồng bộ 2 vợ chồng · Bấm chuông xem ai vừa thêm/chấm · Bốc thăm tối nay</div></div>', unsafe_allow_html=True)
with top_bell:
    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    if st.button(bell_label, use_container_width=True):
        st.session_state.show_bell = not st.session_state.show_bell
        st.session_state.unread_bell = 0
        st.rerun()
with top_add:
    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    if st.button("➕ Thêm quán", use_container_width=True):
        st.session_state.show_add = not st.session_state.show_add
        st.rerun()
with top_pick:
    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    if st.button("🎲 Bốc thăm tối nay", use_container_width=True):
        todo = [p for p in places if not p.get("visited")]
        st.session_state.picked = random.choice(todo) if todo else {"name": "Hết quán chưa đi rồi!"}

if st.session_state.show_bell:
    summary = summarize_ratings(places)
    with st.container(border=True):
        h1, h2 = st.columns([5, 1])
        h1.markdown("### 🔔 Ai vừa thao tác & đánh giá")
        if h2.button("Đóng", key="close_bell", use_container_width=True):
            st.session_state.show_bell = False
            st.rerun()
        if st.session_state.alerts:
            for m in st.session_state.alerts:
                st.markdown(f"- {m}")
        else:
            st.caption("Chưa có thao tác mới nào từ lúc mở sổ.")
        st.markdown("---")
        c_w, c_h = st.columns(2)
        c_w.markdown("👩🏻 **Vợ đã đánh giá:** " + (", ".join(summary["wife_done"]) if summary["wife_done"] else "Chưa có"))
        c_w.caption("Đã nhận xét: " + (", ".join(summary["wife_reviews"]) if summary["wife_reviews"] else "Chưa có"))
        c_h.markdown("👨🏻 **Chồng đã đánh giá:** " + (", ".join(summary["husband_done"]) if summary["husband_done"] else "Chưa có"))
        c_h.caption("Đã nhận xét: " + (", ".join(summary["husband_reviews"]) if summary["husband_reviews"] else "Chưa có"))

if st.session_state.show_add:
    with st.container(border=True):
        st.markdown("### ➕ Thêm quán mới & địa chỉ")
        add_img = image_picker("Ảnh quán / món", "add_place", "draft_add_img")
        with st.form("quick_add_place", clear_on_submit=True):
            c1, c2 = st.columns(2)
            name = c1.text_input("Tên quán*")
            area = c2.text_input("Địa chỉ / khu vực (vd: 123 Nguyễn Văn Cừ, Q.5)")
            c3, c4 = st.columns(2)
            price = c3.text_input("Khoảng giá (vd: 50000 hoặc 50000-100000)")
            visited_new = c4.checkbox("Đã đi ăn rồi", value=False)
            c5, c6 = st.columns(2)
            score_w_new = c5.selectbox("Điểm vợ", [0, 1, 2, 3, 4, 5], index=0)
            score_h_new = c6.selectbox("Điểm chồng", [0, 1, 2, 3, 4, 5], index=0)
            rev_w_new = st.text_input("👩🏻 Vợ ghi chú / món muốn ăn")
            rev_h_new = st.text_input("👨🏻 Chồng ghi chú / món muốn ăn")
            b_save, b_close = st.columns([3, 1])
            submitted = b_save.form_submit_button("Lưu vào sổ chung", use_container_width=True)
            closed = b_close.form_submit_button("Đóng", use_container_width=True)
            if closed:
                st.session_state.show_add = False
                st.session_state.pop("draft_add_img", None)
                st.rerun()
            if submitted and name.strip():
                places.insert(0, {
                    "id": uuid.uuid4().hex[:8], "name": name.strip(), "area": area.strip(), "price": fmt_price_input(price),
                    "visited": visited_new, "revisit": "Chắc chắn quay lại" if visited_new else "Chưa đánh giá",
                    "score_wife": score_w_new, "score_husband": score_h_new,
                    "review_wife": rev_w_new.strip(), "review_husband": rev_h_new.strip(),
                    "memory": "", "image": add_img, "dishes": [],
                })
                st.session_state.show_add = False
                st.session_state.pop("draft_add_img", None)
                persist(places, event=f"vừa thêm quán {name.strip()}", toast=True)
                st.rerun()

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
                    if d.get("image"):
                        st.image(d["image"], width=220)
                dn = st.text_input("Tên món", key=f"dn_{p['id']}")
                dw, dh = st.columns(2)
                sw_d = dw.selectbox("Vợ", [0, 1, 2, 3, 4, 5], index=4, key=f"dw_{p['id']}")
                sh_d = dh.selectbox("Chồng", [0, 1, 2, 3, 4, 5], index=4, key=f"dh_{p['id']}")
                dish_img = image_picker("Ảnh món", f"dish_{p['id']}", f"draft_dish_{p['id']}")
                if st.button("+ Ghi món", key=f"dadd_{p['id']}") and dn.strip():
                    p.setdefault("dishes", []).append({"name": dn.strip(), "wife": sw_d, "husband": sh_d, "image": dish_img})
                    st.session_state.pop(f"draft_dish_{p['id']}", None)
                    extra = " kèm ảnh" if dish_img else ""
                    persist(places, event=f"thêm món {dn.strip()}{extra} tại {p['name']}", toast=True)
                    st.rerun()

            edit_img = image_picker("Ảnh quán / món", f"edit_{p['id']}", f"draft_edit_{p['id']}", existing=p.get("image", ""))
            with st.form(f"edit_{p['id']}"):
                e_name = st.text_input("Tên quán", value=p.get("name", ""))
                e_area = st.text_input("Địa chỉ / khu vực", value=p.get("area", ""))
                e_price = st.text_input("Khoảng giá", value=p.get("price", ""))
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
                    old_rev_w = p.get("review_wife", "")
                    old_rev_h = p.get("review_husband", "")
                    old_sw = int(p.get("score_wife") or 0)
                    old_sh = int(p.get("score_husband") or 0)
                    old_img = p.get("image", "")
                    new_rev_w = rev_w.strip()
                    new_rev_h = rev_h.strip()
                    p.update({
                        "name": e_name.strip() or p.get("name", ""),
                        "area": e_area.strip(),
                        "price": fmt_price_input(e_price),
                        "visited": visited,
                        "revisit": revisit,
                        "score_wife": score_w,
                        "score_husband": score_h,
                        "review_wife": new_rev_w,
                        "review_husband": new_rev_h,
                        "memory": mem.strip(),
                        "image": edit_img,
                    })
                    st.session_state.pop(f"draft_edit_{p['id']}", None)
                    notes = []
                    if new_rev_w != old_rev_w and new_rev_w:
                        notes.append(f"nhận xét {p['name']}")
                    if new_rev_h != old_rev_h and new_rev_h:
                        notes.append(f"chồng nhận xét {p['name']}")
                    if score_w != old_sw:
                        notes.append(f"chấm {p['name']} {score_w}/5")
                    if score_h != old_sh:
                        notes.append(f"chồng chấm {p['name']} {score_h}/5")
                    if edit_img != old_img and edit_img:
                        notes.append(f"cập nhật ảnh món {p['name']}")
                    event_txt = ", ".join(notes) if notes else f"cập nhật {p['name']}"
                    persist(places, event=event_txt, toast=True)
                    st.rerun()
