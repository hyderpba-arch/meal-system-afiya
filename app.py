
# ============================================
# نظام المتابعة والتقييم – مشروع عافية (GBV)
# نسخة جاهزة للنشر على Streamlit Cloud
# ============================================

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime, timedelta
import sqlite3
import base64
import hashlib
import os
import time
import warnings

warnings.filterwarnings('ignore')

# ============================================
# إعدادات الصفحة
# ============================================
st.set_page_config(
    page_title="نظام MEAL – مشروع عافية",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================
# CSS مخصص
# ============================================
st.markdown("""
<style>
.main { direction: rtl; text-align: right; }
.main-header {
    background: linear-gradient(135deg, #2c7be5 0%, #1a5fb4 100%);
    color: white;
    padding: 25px;
    border-radius: 15px;
    text-align: center;
    margin-bottom: 30px;
}
.stat-card {
    background: white;
    padding: 20px;
    border-radius: 12px;
    text-align: center;
    box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    border-top: 4px solid #2c7be5;
}
.stat-value { font-size: 2rem; font-weight: 800; color: #2c7be5; }
</style>
""", unsafe_allow_html=True)

# ============================================
# البيانات الثابتة
# ============================================
AREAS = [
    "نيالا","عد الفرسان","رهيد البردي","تلس",
    "برام","قريضة","المناطق المتنقلة","مخيمات النازحين"
]

GOALS = {
    1: "نشر آليات حماية النساء والفتيات",
    2: "حصول الناجين على خدمات الدعم",
    3: "تعزيز مبادرات بناء السلام"
}

INDICATORS = {
    "1.1": {"goal": 1, "name": "عدد المتدربين"},
    "1.2": {"goal": 1, "name": "عدد البعثات الميدانية"},
    "2.1": {"goal": 2, "name": "عدد مقدمي الخدمات"},
    "2.2": {"goal": 2, "name": "عدد الناجين المستفيدين"},
    "3.1": {"goal": 3, "name": "عدد الجهات المبحوثة"},
}

# ============================================
# قاعدة البيانات
# ============================================
DB_PATH = "meal_system.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS activities (
            id TEXT PRIMARY KEY,
            activity_name TEXT,
            date TEXT,
            area TEXT,
            goal INTEGER,
            indicator TEXT,
            women INTEGER,
            men INTEGER,
            children INTEGER,
            total INTEGER
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT,
            full_name TEXT
        )
    """)
    c.execute("SELECT COUNT(*) FROM users WHERE username='admin'")
    if c.fetchone()[0] == 0:
        c.execute(
            "INSERT INTO users VALUES (?,?,?)",
            ("admin", hashlib.sha256("admin123".encode()).hexdigest(), "مدير النظام")
        )
    conn.commit()
    conn.close()

init_db()

# ============================================
# تسجيل الدخول
# ============================================
def login(username, password):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT password_hash, full_name FROM users WHERE username=?", (username,))
    row = c.fetchone()
    conn.close()
    if row and row[0] == hashlib.sha256(password.encode()).hexdigest():
        return True, row[1]
    return False, None

# ============================================
# الواجهة
# ============================================
st.markdown("""
<div class="main-header">
<h1>نظام المتابعة والتقييم – مشروع عافية</h1>
</div>
""", unsafe_allow_html=True)

if "user" not in st.session_state:
    st.session_state.user = None

if not st.session_state.user:
    st.subheader("🔐 تسجيل الدخول")
    u = st.text_input("اسم المستخدم")
    p = st.text_input("كلمة المرور", type="password")
    if st.button("دخول"):
        ok, name = login(u, p)
        if ok:
            st.session_state.user = name
            st.rerun()
        else:
            st.error("بيانات الدخول غير صحيحة")
else:
    st.success(f"مرحباً {st.session_state.user}")
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM activities", conn)
    conn.close()

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"<div class='stat-card'><div class='stat-value'>{len(df)}</div>إجمالي الأنشطة</div>", unsafe_allow_html=True)
    with c2:
        st.markdown(f"<div class='stat-card'><div class='stat-value'>{df['total'].sum() if not df.empty else 0}</div>إجمالي المستفيدين</div>", unsafe_allow_html=True)

    st.subheader("📝 إضافة نشاط")
    with st.form("add"):
        name = st.text_input("اسم النشاط")
        date = st.date_input("التاريخ")
        area = st.selectbox("المنطقة", AREAS)
        goal = st.selectbox("الهدف", list(GOALS.keys()), format_func=lambda x: GOALS[x])
        indicator = st.selectbox(
            "المؤشر",
            [k for k,v in INDICATORS.items() if v["goal"]==goal],
            format_func=lambda x: INDICATORS[x]["name"]
        )
        w = st.number_input("نساء", 0)
        m = st.number_input("رجال", 0)
        ch = st.number_input("أطفال", 0)
        if st.form_submit_button("حفظ"):
            total = w+m+ch
            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                "INSERT INTO activities VALUES (?,?,?,?,?,?,?,?,?,?)",
                (f"ACT{int(time.time())}", name, str(date), area, goal, indicator, w, m, ch, total)
            )
            conn.commit()
            conn.close()
            st.success("تم الحفظ")
            st.rerun()

    st.subheader("📊 الأنشطة")
    st.dataframe(df, use_container_width=True)
