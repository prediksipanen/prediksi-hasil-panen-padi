"""Prediksi Hasil Panen Padi Sumatera - aplikasi Streamlit.
Jalankan lokal:  streamlit run streamlit_app.py
"""
import streamlit as st

st.set_page_config(page_title="Prediksi Hasil Panen Padi Sumatera", page_icon=":material/agriculture:",
                   layout="wide", initial_sidebar_state="auto")

import halaman  # noqa: E402  (impor setelah set_page_config)
from utils import pasang_gaya  # noqa: E402

pasang_gaya()

pages = [
    st.Page(halaman.beranda, title="Beranda", url_path="beranda", default=True),
    st.Page(halaman.prediksi, title="Prediksi Hasil Panen", url_path="prediksi"),
    st.Page(halaman.rekomendasi, title="Rekomendasi Waktu Tanam", url_path="rekomendasi"),
    st.Page(halaman.eksplorasi, title="Eksplorasi Data", url_path="eksplorasi"),
    st.Page(halaman.performa, title="Performa Model", url_path="performa"),
    st.Page(halaman.tentang, title="Tentang", url_path="tentang"),
]

with st.sidebar:
    st.markdown('<div class="brand"><i class="fa-solid fa-wheat-awn"></i>Panen Padi Sumatera</div>', unsafe_allow_html=True)
    st.caption("Prediksi produktivitas & rekomendasi bulan tanam berbasis machine learning.")

st.navigation(pages).run()
