# -*- coding: utf-8 -*-
"""入口：登录后直接进「订货决策」。"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ui

ui.page("该订多少", "📦")
ui.guard()

st.title("该订多少")
st.caption("门店订货决策系统")

try:
    st.switch_page("pages/1_订货决策.py")
except Exception:
    st.page_link("pages/1_订货决策.py", label="进入订货决策", icon="🧮")
    st.page_link("pages/2_收银结算.py", label="去收银结算", icon="🧾")
    st.page_link("pages/4_经营分析.py", label="看经营分析", icon="📊")
