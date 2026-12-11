# -*- coding: utf-8 -*-
"""博物馆讲解预约管理系统 —— Streamlit 公网版（SQLite 演示数据）。

本地运行：streamlit run streamlit_app.py
"""
import re
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path(__file__).with_name("museum.db")

TABLES = {
    "guide": {
        "label": "讲解员",
        "pk": "g_id",
        "id_prefix": "G",
        "columns": [
            {"name": "g_id", "label": "编号", "kind": "text", "pk": True},
            {"name": "g_name", "label": "姓名", "kind": "text"},
            {"name": "g_advan", "label": "专长", "kind": "text"},
            {"name": "g_tel", "label": "电话", "kind": "text"},
        ],
    },
    "exhibition": {
        "label": "展览",
        "pk": "e_id",
        "id_prefix": "E",
        "columns": [
            {"name": "e_id", "label": "编号", "kind": "text", "pk": True},
            {"name": "e_name", "label": "名称", "kind": "text"},
            {"name": "e_location", "label": "位置", "kind": "text"},
            {"name": "e_topic", "label": "主题", "kind": "text"},
            {"name": "e_capicity", "label": "容量", "kind": "number"},
        ],
    },
    "visitor": {
        "label": "游客",
        "pk": "v_id",
        "id_prefix": "V",
        "columns": [
            {"name": "v_id", "label": "编号", "kind": "text", "pk": True},
            {"name": "v_name", "label": "姓名", "kind": "text"},
            {"name": "v_sex", "label": "性别", "kind": "enum", "options": ["男", "女"]},
            {"name": "v_tel", "label": "电话", "kind": "text"},
        ],
    },
    "time_slot": {
        "label": "讲解场次",
        "pk": "t_id",
        "id_prefix": "T",
        "columns": [
            {"name": "t_id", "label": "场次号", "kind": "number", "pk": True},
            {"name": "e_id", "label": "展览", "kind": "fk", "fk_table": "exhibition", "fk_label": "e_name"},
            {"name": "g_id", "label": "讲解员", "kind": "fk", "fk_table": "guide", "fk_label": "g_name"},
            {"name": "slot_time", "label": "时段", "kind": "text"},
            {"name": "capacity", "label": "可约人数", "kind": "number"},
        ],
    },
    "reservation": {
        "label": "预约",
        "pk": "r_id",
        "id_prefix": "R",
        "columns": [
            {"name": "r_id", "label": "预约号", "kind": "number", "pk": True},
            {"name": "v_id", "label": "游客", "kind": "fk", "fk_table": "visitor", "fk_label": "v_name"},
            {"name": "t_id", "label": "场次", "kind": "fk", "fk_table": "time_slot", "fk_label": "t_id"},
            {"name": "r_time", "label": "参观日期", "kind": "text"},
            {"name": "creat_time", "label": "预约时间", "kind": "text"},
            {"name": "is_arrive", "label": "是否到场", "kind": "bool"},
        ],
    },
}


# ---------------------------------------------------------------------------
# 数据库
# ---------------------------------------------------------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def ensure_views():
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE VIEW IF NOT EXISTS v_slot_detail AS
            SELECT t.t_id, e.e_id, e.e_name, g.g_id, g.g_name, t.slot_time, t.capacity
            FROM time_slot t
            JOIN exhibition e ON t.e_id = e.e_id
            JOIN guide g ON t.g_id = g.g_id;

            CREATE VIEW IF NOT EXISTS v_reservation_detail AS
            SELECT r.r_id, v.v_id, v.v_name, v.v_tel, r.r_time, t.t_id, t.slot_time,
                   e.e_name, g.g_name, r.is_arrive, r.creat_time
            FROM reservation r
            JOIN visitor v ON r.v_id = v.v_id
            JOIN time_slot t ON r.t_id = t.t_id
            JOIN exhibition e ON t.e_id = e.e_id
            JOIN guide g ON t.g_id = g.g_id;

            CREATE VIEW IF NOT EXISTS v_guide_slot_count AS
            SELECT g.g_id, g.g_name, COUNT(t.t_id) AS slot_count
            FROM guide g
            LEFT JOIN time_slot t ON g.g_id = t.g_id
            GROUP BY g.g_id, g.g_name;
            """
        )
        conn.commit()


def fetch_rows(table, where="", params=()):
    sql = f"SELECT * FROM {table}"
    if where:
        sql += f" WHERE {where}"
    sql += " ORDER BY 1"
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def next_pk(conn, table):
    meta = TABLES[table]
    pk = meta["pk"]
    kind = next(c["kind"] for c in meta["columns"] if c["name"] == pk)
    if kind == "number":
        value = conn.execute(f"SELECT COALESCE(MAX({pk}), 0) + 1 FROM {table}").fetchone()[0]
        return int(value)
    row = conn.execute(f"SELECT {pk} FROM {table} ORDER BY {pk} DESC LIMIT 1").fetchone()
    last = row[0] if row else ""
    match = re.match(r"^([A-Za-z]*)(\d+)$", str(last or ""))
    if match:
        return f"{match.group(1)}{int(match.group(2)) + 1:0{len(match.group(2))}d}"
    return f"{meta.get('id_prefix', 'X')}001"


def insert_row(table, data):
    meta = TABLES[table]
    clean = {k: v for k, v in data.items() if v not in (None, "")}
    with get_conn() as conn:
        if meta["pk"] not in clean:
            clean[meta["pk"]] = next_pk(conn, table)
        names = list(clean)
        conn.execute(
            f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join(['?'] * len(names))})",
            [clean[n] for n in names],
        )
        conn.commit()
    return clean[meta["pk"]]


def update_row(table, pk_value, data):
    meta = TABLES[table]
    clean = {k: v for k, v in data.items() if k != meta["pk"] and v not in (None, "")}
    if not clean:
        raise ValueError("没有要修改的内容")
    sets = ", ".join(f"{k} = ?" for k in clean)
    with get_conn() as conn:
        conn.execute(
            f"UPDATE {table} SET {sets} WHERE {meta['pk']} = ?",
            list(clean.values()) + [pk_value],
        )
        conn.commit()


def delete_row(table, pk_value):
    meta = TABLES[table]
    with get_conn() as conn:
        conn.execute(f"DELETE FROM {table} WHERE {meta['pk']} = ?", (pk_value,))
        conn.commit()


def run_select(sql):
    text = (sql or "").strip().rstrip(";").strip()
    if not text:
        raise ValueError("请输入 SQL")
    if ";" in text:
        raise ValueError("只支持单条语句")
    if not re.match(r"^(select|with)\b", text, re.I):
        raise ValueError("公网版只允许 SELECT 查询")
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(text).fetchall()]


def coerce(table, data):
    kinds = {c["name"]: c["kind"] for c in TABLES[table]["columns"]}
    out = {}
    for key, value in data.items():
        value = str(value).strip() if value is not None else ""
        if value == "":
            continue
        if kinds.get(key) == "number":
            value = int(value)
        elif kinds.get(key) == "bool":
            value = int(value)
        out[key] = value
    return out


# ---------------------------------------------------------------------------
# 界面辅助
# ---------------------------------------------------------------------------
def show_rows(table, rows):
    if not rows:
        st.info("暂无数据")
        return
    meta = TABLES.get(table)
    df = pd.DataFrame(rows)
    if meta:
        for col in meta["columns"]:
            if col["kind"] == "bool" and col["name"] in df.columns:
                df[col["name"]] = df[col["name"]].map(
                    lambda v: "已到场" if int(v or 0) else "未到场"
                )
        df = df.rename(columns={c["name"]: c["label"] for c in meta["columns"]})
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_fields(table, prefix, defaults=None, include_pk=True):
    meta = TABLES[table]
    defaults = defaults or {}
    data = {}
    grid = st.columns(2)
    for index, col in enumerate(meta["columns"]):
        if not include_pk and col["name"] == meta["pk"]:
            continue
        box = grid[index % 2]
        name, label, kind = col["name"], col["label"], col["kind"]
        current = defaults.get(name, "")
        key = f"{prefix}_{name}"

        if kind == "enum":
            options = col["options"]
            index_value = options.index(current) if current in options else 0
            data[name] = box.selectbox(label, options, index=index_value, key=key)
        elif kind == "bool":
            value = str(int(current or 0))
            data[name] = box.selectbox(
                label, ["0", "1"], index=0 if value == "0" else 1,
                format_func=lambda x: "已到场" if x == "1" else "未到场", key=key,
            )
        elif kind == "fk":
            fk_meta = TABLES[col["fk_table"]]
            fk_rows = fetch_rows(col["fk_table"])
            options = [str(r[fk_meta["pk"]]) for r in fk_rows]
            labels = {
                str(r[fk_meta["pk"]]): f'{r[fk_meta["pk"]]} - {r.get(col.get("fk_label", ""), "")}'
                for r in fk_rows
            }
            if current != "" and str(current) not in options:
                options.insert(0, str(current))
            if not options:
                data[name] = box.text_input(label, str(current or ""), key=key)
            else:
                idx = options.index(str(current)) if str(current) in options else 0
                data[name] = box.selectbox(
                    label, options, index=idx,
                    format_func=lambda x, m=labels: m.get(x, x), key=key,
                )
        else:
            placeholder = "留空自动生成" if col.get("pk") and include_pk else ""
            data[name] = box.text_input(
                label, str(current or ""), placeholder=placeholder, key=key
            )
    return data


# ---------------------------------------------------------------------------
# 页面
# ---------------------------------------------------------------------------
st.set_page_config(page_title="博物馆讲解预约管理系统", page_icon="🏛️", layout="wide")

ensure_views()

st.title("🏛️ 博物馆讲解预约管理系统")
st.caption("您好，欢迎使用博物馆预约管理系统")

if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

st.sidebar.header("身份选择")
role = st.sidebar.radio("请选择身份", ["游客", "管理员"])

# ---------------------------------------------------------------------------
# 游客
# ---------------------------------------------------------------------------
if role == "游客":
    st.sidebar.markdown("---")
    feature = st.sidebar.radio("游客功能", ["查询讲解员", "查询展览", "查看个人信息"])

    if feature == "查询讲解员":
        st.subheader("讲解员列表")
        show_rows("guide", fetch_rows("guide"))
    elif feature == "查询展览":
        st.subheader("展览列表")
        show_rows("exhibition", fetch_rows("exhibition"))
    else:
        st.subheader("个人信息")
        key = st.text_input("请输入你的游客编号（如 V001）或手机号")
        if st.button("查询"):
            if not key.strip():
                st.warning("请输入编号或手机号")
            else:
                rows = fetch_rows(
                    "visitor", "v_id = ? OR v_tel = ?", (key.strip(), key.strip())
                )
                if rows:
                    show_rows("visitor", rows)
                else:
                    st.warning("未找到该游客信息，请检查编号或手机号")
    st.stop()

# ---------------------------------------------------------------------------
# 管理员
# ---------------------------------------------------------------------------
st.sidebar.markdown("---")
table = st.sidebar.selectbox(
    "数据表",
    list(TABLES),
    format_func=lambda t: f"{TABLES[t]['label']}（{t}）",
)
meta = TABLES[table]

st.subheader(f"{meta['label']}管理")

tab_view, tab_insert, tab_update, tab_delete, tab_sql = st.tabs(
    ["查看", "新增", "修改", "删除", "自定义查询"]
)

with tab_view:
    show_rows(table, fetch_rows(table))

with tab_insert:
    with st.form(f"insert_{table}"):
        values = render_fields(table, f"ins_{table}")
        submitted = st.form_submit_button("保存新增", type="primary")
    if submitted:
        try:
            new_pk = insert_row(table, coerce(table, values))
            st.session_state["flash"] = f"新增成功，主键：{new_pk}"
            st.rerun()
        except Exception as exc:
            st.error(f"新增失败：{exc}")

with tab_update:
    rows = fetch_rows(table)
    if not rows:
        st.info("暂无数据，无法修改")
    else:
        pk_options = [str(r[meta["pk"]]) for r in rows]
        selected = st.selectbox("选择要修改的记录", pk_options, key=f"upd_sel_{table}")
        current_row = next(r for r in rows if str(r[meta["pk"]]) == selected)
        with st.form(f"update_{table}"):
            values = render_fields(
                table, f"upd_{table}", defaults=current_row, include_pk=False
            )
            submitted = st.form_submit_button("保存修改", type="primary")
        if submitted:
            try:
                update_row(table, current_row[meta["pk"]], coerce(table, values))
                st.session_state["flash"] = "修改成功"
                st.rerun()
            except Exception as exc:
                st.error(f"修改失败：{exc}")

with tab_delete:
    rows = fetch_rows(table)
    if not rows:
        st.info("暂无数据，无法删除")
    else:
        pk_options = [str(r[meta["pk"]]) for r in rows]
        selected = st.selectbox("选择要删除的记录", pk_options, key=f"del_sel_{table}")
        with st.form(f"delete_{table}"):
            confirmed = st.checkbox("我确认删除这条记录")
            submitted = st.form_submit_button("删除", type="primary")
        if submitted:
            if not confirmed:
                st.warning("请先勾选确认")
            else:
                try:
                    delete_row(table, selected)
                    st.session_state["flash"] = "删除成功"
                    st.rerun()
                except Exception as exc:
                    st.error(f"删除失败（可能被其他表引用）：{exc}")

with tab_sql:
    sql = st.text_area(
        "SQL 查询（仅支持 SELECT）",
        "SELECT * FROM v_reservation_detail LIMIT 10",
        height=130,
    )
    if st.button("执行查询"):
        try:
            result = run_select(sql)
            if result:
                st.dataframe(pd.DataFrame(result), use_container_width=True, hide_index=True)
            else:
                st.info("查询结果为空")
        except Exception as exc:
            st.error(f"查询失败：{exc}")
