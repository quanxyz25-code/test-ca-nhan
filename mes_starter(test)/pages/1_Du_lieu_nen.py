import pandas as pd
import streamlit as st

from db import database as db
from services import master_data as M
from ui import require_role, show_error

st.set_page_config(page_title="Dữ liệu nền", layout="wide")
require_role("Quản trị hệ thống")
st.title("M1 Dữ liệu nền")

# ---------- Xem dữ liệu ----------
table = st.selectbox("Bảng dữ liệu", db.MASTER_TABLES)
df = db.list_rows(table)
st.dataframe(df, width="stretch", hide_index=True)
st.caption(f"Tổng số dòng: {len(df)}")

# Cột bắt buộc (NOT NULL hoặc khóa chính)
schema_df = db.query_df(f"PRAGMA table_info({table})")
required_cols = set(schema_df[(schema_df["notnull"] == 1) | (schema_df["pk"] > 0)]["name"])


def label_of(c):
    return f"{c} :red[*]" if c in required_cols else c


# ---------- Thêm ----------
with st.expander("Thêm một dòng"):
    with st.form(f"them_{table}"):
        values = {c: st.text_input(label_of(c)) for c in df.columns}
        if st.form_submit_button("Lưu"):
            data = {k: (v.strip() if v.strip() != "" else None) for k, v in values.items()}
            missing = [c for c in required_cols if data.get(c) is None]
            if missing:
                st.warning(f"Vui lòng nhập các trường bắt buộc (*): {', '.join(missing)}")
            elif show_error(db.insert_row, table, data) is not None:
                st.success("Đã thêm")
                st.rerun()

# ---------- Sửa ----------
with st.expander("Sửa một dòng"):
    if df.empty:
        st.info("Bảng hiện chưa có dữ liệu để sửa.")
    else:
        key_col = df.columns[0]
        key = st.selectbox(
            f"Chọn {key_col} cần sửa",
            df[key_col].astype(str).tolist(),
            key=f"edit_key_{table}",
        )
        old_row = df[df[key_col].astype(str) == key].iloc[0]

        with st.form(f"sua_{table}_{key}"):
            edit_values = {}
            for c in df.columns:
                old_str = "" if pd.isna(old_row[c]) else str(old_row[c])
                if c == key_col:
                    st.text_input(label_of(c), value=old_str, disabled=True)
                else:
                    edit_values[c] = st.text_input(label_of(c), value=old_str)

            if st.form_submit_button("Lưu"):
                data = {k: (v.strip() if v.strip() != "" else None) for k, v in edit_values.items()}
                missing = [c for c in required_cols if c in data and data[c] is None]
                if missing:
                    st.warning(f"Vui lòng nhập các trường bắt buộc (*): {', '.join(missing)}")
                elif show_error(db.update_row, table, key_col, key, data) is not None:
                    st.success("Đã cập nhật")
                    st.rerun()

# ---------- Xóa ----------
with st.expander("Xóa một dòng"):
    if df.empty:
        st.info("Bảng hiện chưa có dữ liệu để xóa.")
    else:
        key_col = df.columns[0]
        del_key = st.selectbox(
            f"Chọn {key_col} cần xóa",
            df[key_col].astype(str).tolist(),
            key=f"del_key_{table}",
        )
        confirm = st.checkbox(f"Tôi chắc chắn muốn xóa {del_key}", key=f"confirm_{table}")
        if st.button("Xóa", disabled=not confirm):
            # Không rerun ngay để người dùng còn đọc được thông báo lỗi (nếu có)
            if show_error(db.delete_row, table, key_col, del_key) is not None:
                st.success("Đã xóa")
                st.rerun()

# ---------- Kiểm tra dữ liệu nền ----------
st.subheader("Kiểm tra dữ liệu nền")
try:
    issues = M.validate_master_data()
    if issues.empty:
        st.success("Không phát hiện vấn đề")
    else:
        st.warning(f"Phát hiện {len(issues)} vấn đề")
        st.dataframe(issues, width="stretch", hide_index=True)
except NotImplementedError:
    st.info("Chưa viết validate_master_data (Buổi 2)")

# ---------- Tồn kho ----------
st.subheader("Tồn kho vật tư")
try:
    st.dataframe(M.get_stock(), width="stretch", hide_index=True)
except NotImplementedError:
    st.info("Chưa viết get_stock (Buổi 2)")
except Exception as e:
    st.error(f"Không tính được tồn kho: {e}")