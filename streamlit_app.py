"""Prediksi Hasil Panen Padi Sumatera - aplikasi Streamlit.
Jalankan lokal:  streamlit run streamlit_app.py
"""
import streamlit as st

st.set_page_config(page_title="Prediksi Hasil Panen Padi Sumatera", page_icon="🌾",
                   layout="wide", initial_sidebar_state="auto")

import halaman  # noqa: E402  (impor setelah set_page_config)
from utils import pasang_gaya  # noqa: E402

pasang_gaya()

pages = [
    st.Page(halaman.beranda, title="Beranda", icon="🏠", url_path="beranda", default=True),
    st.Page(halaman.prediksi, title="Prediksi Hasil Panen", icon="🌾", url_path="prediksi"),
    st.Page(halaman.rekomendasi, title="Rekomendasi Waktu Tanam", icon="📅", url_path="rekomendasi"),
    st.Page(halaman.eksplorasi, title="Eksplorasi Data", icon="📊", url_path="eksplorasi"),
    st.Page(halaman.performa, title="Performa Model", icon="🧠", url_path="performa"),
    st.Page(halaman.tentang, title="Tentang", icon="ℹ️", url_path="tentang"),
]

with st.sidebar:
    st.markdown("### 🌾 Panen Padi Sumatera")
    st.caption("Prediksi produktivitas & rekomendasi bulan tanam berbasis machine learning.")

st.navigation(pages).run()
