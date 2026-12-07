"""
UniGrade (Streamlit) — Quản lý điểm sinh viên đại học & Đề cử mục tiêu
Cài đặt (nếu chưa có): pip install streamlit
Chạy ứng dụng:       streamlit run app_streamlit.py
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Tuple

import streamlit as st

DATA_FILE = "unigrade_data.json"

st.set_page_config(
    page_title="StudyScore — Quản Lý Điểm & Đề Cử Mục Tiêu",
    page_icon="🎓",
    layout="wide",
)


@dataclass
class Weights:
    bt: float = 20.0
    gk: float = 30.0
    ck: float = 50.0

    def total(self) -> float:
        return max(0.0, self.bt) + max(0.0, self.gk) + max(0.0, self.ck)

    def normalized(self) -> Tuple[float, float, float]:
        t = self.total()
        if t <= 0:
            return (0.0, 0.0, 0.0)
        return (max(0.0, self.bt) / t, max(0.0, self.gk) / t, max(0.0, self.ck) / t)


@dataclass
class Scores:
    bt: Optional[float] = None
    gk: Optional[float] = None
    ck: Optional[float] = None


@dataclass
class Course:
    id: str
    name: str
    credits: int
    semester: str
    weights: Weights = field(default_factory=Weights)
    scores: Scores = field(default_factory=Scores)
    target: float = 8.5


def convert_grade_10_to_4(score: Optional[float]) -> Tuple[str, Optional[float]]:
    if score is None or math.isnan(score):
        return ("--", None)
    if score >= 9.0:
        return ("A+", 4.0)
    if score >= 8.5:
        return ("A", 4.0)
    if score >= 8.0:
        return ("B+", 3.5)
    if score >= 7.0:
        return ("B", 3.0)
    if score >= 6.5:
        return ("C+", 2.5)
    if score >= 5.5:
        return ("C", 2.0)
    if score >= 5.0:
        return ("D+", 1.5)
    if score >= 4.0:
        return ("D", 1.0)
    return ("F", 0.0)


def get_rank_label(gpa4: Optional[float]) -> str:
    if gpa4 is None:
        return "Chưa có dữ liệu"
    if gpa4 >= 3.6:
        return "Xuất sắc"
    if gpa4 >= 3.2:
        return "Giỏi"
    if gpa4 >= 2.5:
        return "Khá"
    if gpa4 >= 2.0:
        return "Trung bình"
    return "Yếu / Cảnh báo"


def get_feasibility_label(score_needed: float) -> str:
    if score_needed <= 0:
        return "Đã chắc chắn đạt"
    if score_needed <= 6.5:
        return "Rất khả thi"
    if score_needed <= 8.2:
        return "Vừa sức"
    if score_needed <= 10.0:
        return "Thử thách cao"
    return "Không khả thi (>10)"


def compute_course_stats(course: Course) -> Dict:
    n_bt, n_gk, n_ck = course.weights.normalized()
    parts = [
        {"key": "bt", "label": "Bài tập (BT)", "short": "BT", "weight": n_bt, "score": course.scores.bt},
        {"key": "gk", "label": "Giữa kỳ (GK)", "short": "GK", "weight": n_gk, "score": course.scores.gk},
        {"key": "ck", "label": "Cuối kỳ (CK)", "short": "CK", "weight": n_ck, "score": course.scores.ck},
    ]
    earned = 0.0
    remaining_max = 0.0
    entered = []
    missing = []
    for p in parts:
        if p["score"] is not None:
            earned += p["score"] * p["weight"]
            entered.append(p)
        else:
            remaining_max += 10.0 * p["weight"]
            missing.append(p)
    total_w = course.weights.total()
    is_complete = len(missing) == 0 and total_w > 0
    return {
        "total_w": total_w,
        "parts": parts,
        "entered": entered,
        "missing": missing,
        "earned": earned,
        "max_possible": earned + remaining_max,
        "is_complete": is_complete,
        "final_score": earned if is_complete else None,
    }


def get_sample_courses() -> List[Course]:
    return [
        Course("c1", "Cấu trúc dữ liệu & Giải thuật", 4, "HK1 2026", Weights(20, 30, 50), Scores(8.5, 7.5, 8.5), 8.5),
        Course("c2", "Cơ sở dữ liệu", 3, "HK1 2026", Weights(20, 30, 50), Scores(9.0, None, None), 8.5),
        Course("c3", "Mạng máy tính", 3, "HK1 2026", Weights(10, 30, 60), Scores(8.0, 7.0, None), 8.0),
        Course("c4", "Xác suất thống kê", 3, "HK2 2025", Weights(20, 20, 60), Scores(8.0, 7.5, 7.0), 7.0),
    ]


def load_data() -> List[Course]:
    if not os.path.exists(DATA_FILE):
        return get_sample_courses()
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        return [
            Course(
                id=item["id"],
                name=item["name"],
                credits=int(item["credits"]),
                semester=item.get("semester", "HK1 2026"),
                weights=Weights(**item["weights"]),
                scores=Scores(**item["scores"]),
                target=float(item.get("target", 8.5)),
            )
            for item in raw
        ]
    except Exception:
        return get_sample_courses()


def save_data(courses: List[Course]) -> None:
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump([asdict(c) for c in courses], f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def parse_optional_score(raw: str) -> Optional[float]:
    s = raw.strip().replace(",", ".")
    if s == "":
        return None
    try:
        val = float(s)
        return max(0.0, min(10.0, val))
    except ValueError:
        return None


if "courses" not in st.session_state:
    st.session_state.courses = load_data()

courses: List[Course] = st.session_state.courses

# Header & KPIs
st.title(" StudyScore — Quản Lý Điểm & Đề Cử Mục Tiêu")

total_w4 = 0.0
total_w10 = 0.0
completed_credits = 0
earned_credits = 0
total_credits = 0
completed_count = 0
in_progress_count = 0

for c in courses:
    total_credits += c.credits
    st_c = compute_course_stats(c)
    if st_c["is_complete"]:
        completed_count += 1
        completed_credits += c.credits
        _, g4 = convert_grade_10_to_4(st_c["final_score"])
        total_w10 += st_c["final_score"] * c.credits
        total_w4 += (g4 or 0.0) * c.credits
        if st_c["final_score"] >= 4.0:
            earned_credits += c.credits
    else:
        in_progress_count += 1

gpa4 = total_w4 / completed_credits if completed_credits > 0 else None
gpa10 = total_w10 / completed_credits if completed_credits > 0 else None

k1, k2, k3, k4 = st.columns(4)
k1.metric("GPA Tích lũy (Hệ 4)", f"{gpa4:.2f} / 4.00" if gpa4 is not None else "0.00 / 4.00", get_rank_label(gpa4))
k2.metric("Điểm TB (Hệ 10)", f"{gpa10:.2f} / 10.0" if gpa10 is not None else "0.00 / 10.0", f"{completed_count} môn đủ điểm")
k3.metric("Tín chỉ tích lũy", f"{earned_credits} / {total_credits} TC")
k4.metric("Môn đang theo dõi", f"{in_progress_count} môn", "Chưa nhập đủ BT, GK, CK")

tab_sim, tab_table = st.tabs([" Tính điểm & Đề cử mục tiêu", " Bảng điểm & Thống kê"])

with tab_sim:
    col_left, col_right = st.columns([5, 7], gap="large")

    with col_left:
        st.subheader("Nhập điểm & Công thức")
        options = ["-- Tạo môn mới / Tính nháp tự do --"] + [
            f"{c.name} ({c.credits} TC)" for c in courses
        ]
        selected_idx = st.selectbox("Chọn nhanh môn từ bảng điểm", range(len(options)), format_func=lambda i: options[i])
        selected_course = courses[selected_idx - 1] if selected_idx > 0 else None

        default_name = selected_course.name if selected_course else ""
        default_cr = selected_course.credits if selected_course else 3
        default_sem = selected_course.semester if selected_course else "HK1 2026"
        default_wbt = selected_course.weights.bt if selected_course else 20.0
        default_wgk = selected_course.weights.gk if selected_course else 30.0
        default_wck = selected_course.weights.ck if selected_course else 50.0
        default_bt = f"{selected_course.scores.bt}" if selected_course and selected_course.scores.bt is not None else ""
        default_gk = f"{selected_course.scores.gk}" if selected_course and selected_course.scores.gk is not None else ""
        default_ck = f"{selected_course.scores.ck}" if selected_course and selected_course.scores.ck is not None else ""
        default_target = selected_course.target if selected_course else 8.5

        c_name = st.text_input("Tên môn học", value=default_name, placeholder="VD: Cơ sở dữ liệu")
        c1, c2 = st.columns(2)
        c_credits = c1.number_input("Số tín chỉ", min_value=1, max_value=15, value=int(default_cr), step=1)
        c_sem = c2.text_input("Học kỳ", value=default_sem)

        st.markdown("**Công thức trọng số (%)**")
        w1, w2, w3 = st.columns(3)
        w_bt = w1.number_input("% BT", min_value=0.0, max_value=100.0, value=float(default_wbt), step=5.0)
        w_gk = w2.number_input("% GK", min_value=0.0, max_value=100.0, value=float(default_wgk), step=5.0)
        w_ck = w3.number_input("% CK", min_value=0.0, max_value=100.0, value=float(default_wck), step=5.0)

        total_w = w_bt + w_gk + w_ck
        if abs(total_w - 100.0) > 0.01:
            st.warning(f"Tổng trọng số đang là {total_w:.0f}% (hệ thống sẽ tự chuẩn hóa về 100% khi tính).")

        st.markdown("**Điểm thành phần (thang 10 — để trống nếu chưa thi)**")
        s1, s2, s3 = st.columns(3)
        bt_str = s1.text_input("Bài tập (BT)", value=default_bt, placeholder="Trống")
        gk_str = s2.text_input("Giữa kỳ (GK)", value=default_gk, placeholder="Trống")
        ck_str = s3.text_input("Cuối kỳ (CK)", value=default_ck, placeholder="Trống")

        target_val = st.number_input("Mục tiêu mong muốn (Hệ 10)", min_value=0.0, max_value=10.0, value=float(default_target), step=0.1)
        t_letter, t_gpa4 = convert_grade_10_to_4(target_val)
        st.caption(f"Mục tiêu tương đương: **{t_letter}** (Hệ 4: {t_gpa4:.1f})")

        if st.button(" Lưu vào bảng điểm", type="primary", use_container_width=True):
            if not c_name.strip():
                st.error("Vui lòng nhập tên môn học trước khi lưu.")
            elif total_w <= 0:
                st.error("Tổng trọng số phải lớn hơn 0%.")
            else:
                new_course = Course(
                    id=selected_course.id if selected_course else f"c_{len(courses) + 1}_{abs(hash(c_name)) % 10000}",
                    name=c_name.strip(),
                    credits=int(c_credits),
                    semester=c_sem.strip() or "HK1 2026",
                    weights=Weights(w_bt, w_gk, w_ck),
                    scores=Scores(parse_optional_score(bt_str), parse_optional_score(gk_str), parse_optional_score(ck_str)),
                    target=float(target_val),
                )
                if selected_course:
                    courses[selected_idx - 1] = new_course
                    st.success(f"Đã cập nhật môn '{new_course.name}'.")
                else:
                    courses.insert(0, new_course)
                    st.success(f"Đã thêm môn '{new_course.name}' vào bảng điểm.")
                save_data(courses)
                st.rerun()

    with col_right:
        sim_course = Course(
            id="sim",
            name=c_name or "Môn nháp",
            credits=int(c_credits),
            semester=c_sem,
            weights=Weights(w_bt, w_gk, w_ck),
            scores=Scores(parse_optional_score(bt_str), parse_optional_score(gk_str), parse_optional_score(ck_str)),
            target=float(target_val),
        )
        stats = compute_course_stats(sim_course)
        earned = stats["earned"]
        gap = max(0.0, target_val - earned)
        missing = stats["missing"]

        st.subheader("Phân tích & Đề cử điểm mục tiêu")
        m1, m2, m3 = st.columns(3)
        m1.metric("Đã tích lũy", f"{earned:.2f} / {target_val:.2f}")
        m2.metric("Còn thiếu", f"{gap:.2f} điểm quy đổi" if earned < target_val else "Đã đạt mục tiêu")
        m3.metric("Tối đa có thể đạt", f"{stats['max_possible']:.2f}")

        pct = min(1.0, earned / target_val) if target_val > 0 else 1.0
        st.progress(pct, text=f"Tiến độ đạt mục tiêu: {round(pct * 100)}%")

        if stats["total_w"] <= 0:
            st.error("Tổng trọng số phải lớn hơn 0%.")
        elif len(missing) == 0:
            final_s = stats["final_score"]
            letter, g4 = convert_grade_10_to_4(final_s)
            if final_s >= target_val:
                st.success(f"Tổng kết: **{final_s:.2f} ({letter} — Hệ 4: {g4:.1f})**. Bạn đã vượt mục tiêu +{final_s - target_val:.2f} điểm!")
            else:
                st.warning(f"Tổng kết: **{final_s:.2f} ({letter} — Hệ 4: {g4:.1f})**. Còn cách mục tiêu {target_val - final_s:.2f} điểm.")
        elif len(missing) == 1:
            m = missing[0]
            needed = (target_val - earned) / m["weight"] if m["weight"] > 0 else float("inf")
            feas = get_feasibility_label(needed)
            if needed <= 0:
                st.success(f"Bạn đã **chắc chắn đạt mục tiêu {target_val:.1f}** ngay cả khi {m['short']} = 0!")
            elif needed <= 10:
                st.info(f"Bạn cần tối thiểu **{needed:.2f} / 10** ở **{m['label']}** ({feas}).")
            else:
                st.error(f"Không thể đạt {target_val:.1f} (cần {needed:.2f} > 10). Mức tối đa có thể đạt là **{stats['max_possible']:.2f}**.")

            st.markdown("**Ngưỡng điểm cần đạt theo xếp loại:**")
            for lbl, val in [("Mục tiêu của bạn", target_val), ("Loại A (8.5)", 8.5), ("Loại B+ (8.0)", 8.0), ("Loại B (7.0)", 7.0), ("Qua môn D (4.0)", 4.0)]:
                req = (val - earned) / m["weight"] if m["weight"] > 0 else float("inf")
                req_s = "0.00" if req <= 0 else (f"{req:.2f} (Quá 10)" if req > 10 else f"{req:.2f}")
                st.write(f"- **{lbl}**: `{m['short']} >= {req_s}` — *{get_feasibility_label(req)}*")

        elif len(missing) == 2:
            p1, p2 = missing[0], missing[1]
            sum_w = p1["weight"] + p2["weight"]
            balanced = (target_val - earned) / sum_w if sum_w > 0 else float("inf")
            entered_names = ", ".join(e["short"] for e in stats["entered"])

            if balanced <= 0:
                st.success(f"Mới có {entered_names} nhưng bạn đã đủ điểm đạt mục tiêu {target_val:.1f}!")
            elif balanced <= 10:
                st.info(f"Mới có **{entered_names}** (thiếu {p1['short']} & {p2['short']}). Bạn cần trung bình **{balanced:.2f}** cho cả hai phần còn lại.")
            else:
                st.error(f"Không thể đạt {target_val:.1f} (tối đa chỉ đạt {stats['max_possible']:.2f}).")

            st.markdown(f"**4 phương án phối hợp ({p1['short']}, {p2['short']}) để đạt {target_val:.1f}:**")
            safe_p1 = min(9.0, max(7.5, math.ceil(balanced * 2) / 2 + 0.5))
            req_p2_safe = max(0.0, (target_val - earned - safe_p1 * p1["weight"]) / p2["weight"]) if p2["weight"] > 0 else 0.0
            mod_p1 = max(5.5, min(7.5, math.floor(balanced * 2) / 2 - 0.5))
            req_p2_mod = max(0.0, (target_val - earned - mod_p1 * p1["weight"]) / p2["weight"]) if p2["weight"] > 0 else 0.0
            min_p1 = max(0.0, (target_val - earned - 10.0 * p2["weight"]) / p1["weight"]) if p1["weight"] > 0 else 0.0

            scenarios = [
                ("1. Cân bằng (Đồng đều)", max(0.0, balanced), max(0.0, balanced)),
                (f"2. Làm tốt {p1['short']} (Gỡ áp lực {p2['short']})", safe_p1, req_p2_safe),
                (f"3. Bứt phá ở {p2['short']}", mod_p1, req_p2_mod),
                (f"4. Ngưỡng sàn {p1['short']} (nếu {p2['short']} = 10)", min_p1, 10.0),
            ]
            sc_cols = st.columns(2)
            for idx_s, (title, v1, v2) in enumerate(scenarios):
                with sc_cols[idx_s % 2]:
                    v1_s = ">10" if v1 > 10 else f"{v1:.2f}"
                    v2_s = ">10" if v2 > 10 else f"{v2:.2f}"
                    st.markdown(
                        f"> **{title}**  \n"
                        f"> `{p1['short']}: {v1_s}` + `{p2['short']}: {v2_s}` — *{get_feasibility_label(max(v1, v2))}*"
                    )
        else:
            st.info(f"Chưa nhập điểm nào. Để đạt **{target_val:.1f}**, bạn cần trung bình **{target_val:.2f}** cho cả BT, GK, CK.")

        if len(missing) > 0 and stats["total_w"] > 0:
            st.divider()
            st.markdown("** Mức độ bạn mong muốn**")
            sim_total = earned
            for m in missing:
                val_sim = st.slider(
                    f"Giả lập {m['label']} ({round(m['weight'] * 100)}%)",
                    min_value=0.0,
                    max_value=10.0,
                    value=min(10.0, round(target_val, 1)),
                    step=0.1,
                    key=f"slider_{m['key']}",
                )
                sim_total += val_sim * m["weight"]
            sim_letter, sim_g4 = convert_grade_10_to_4(sim_total)
            st.write(f"**Điểm tổng kết dự kiến:** `{sim_total:.2f}` — Xếp loại **{sim_letter}** (Hệ 4: `{sim_g4:.1f}`)")

with tab_table:
    st.subheader("Danh sách môn học")
    if not courses:
        st.info("Chưa có môn học nào. Hãy thêm ở tab 'Tính điểm & Đề cử mục tiêu'.")
    else:
        rows = []
        for c in courses:
            st_c = compute_course_stats(c)
            if st_c["is_complete"]:
                l, g4 = convert_grade_10_to_4(st_c["final_score"])
                tk_str = f"{st_c['final_score']:.2f} ({l})"
            else:
                tk_str = f"Đã có {st_c['earned']:.2f} / MT {c.target:.1f}"
            rows.append({
                "Môn học": c.name,
                "Học kỳ": c.semester,
                "Tín chỉ": c.credits,
                "Công thức": f"{c.weights.bt:.0f}-{c.weights.gk:.0f}-{c.weights.ck:.0f}",
                "BT": c.scores.bt if c.scores.bt is not None else "--",
                "GK": c.scores.gk if c.scores.gk is not None else "--",
                "CK": c.scores.ck if c.scores.ck is not None else "--",
                "Tổng kết / Tiến độ": tk_str,
            })
        st.dataframe(rows, use_container_width=True, hide_index=True)

        del_col1, del_col2 = st.columns([3, 1])
        del_idx = del_col1.selectbox(
            "Chọn môn cần xóa",
            range(len(courses)),
            format_func=lambda i: f"{courses[i].name} ({courses[i].semester})",
        )
        if del_col2.button(" Xóa môn đã chọn", use_container_width=True):
            removed = courses.pop(del_idx)
            save_data(courses)
            st.success(f"Đã xóa '{removed.name}'.")
            st.rerun()