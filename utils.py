"""Fungsi bantu aplikasi: memuat model & data, gaya tampilan, dan komponen grafik."""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from fitur import (URUTAN_PROVINSI, NAMA_BULAN, KEBUTUHAN_AIR_MM, iklim_skenario,
                   tabel_12_bulan, bulan_jendela, bulan_cukup_air, label_musim, nama_periode)

ASSETS = Path(__file__).parent / "assets"

HIJAU = "#2E7D32"
HIJAU_MUDA = "#A5D6A7"
ORANYE = "#EF6C00"
ORANYE_MUDA = "#FFCC80"
TEKS = "#1B2A1F"
TEKS2 = "#5F6B63"
ABU = "#D5DBD6"
WARNA_PROVINSI = dict(zip(URUTAN_PROVINSI, ["#257de0", "#f47230", "#00b894", "#f2a600",
                                             "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]))
SKENARIO = ["Rata-rata", "Basah", "Kering", "Tahun tertentu", "Atur manual"]
KET_SKENARIO = {
    "Rata-rata": "Iklim normal: rata-rata bulanan 1993-2020.",
    "Basah": "Tahun lebih basah: curah hujan tiap bulan di persentil 80.",
    "Kering": "Tahun lebih kering: curah hujan tiap bulan di persentil 20.",
    "Tahun tertentu": "Memakai iklim bulanan aktual dari satu tahun historis.",
    "Atur manual": "Atur sendiri persentase curah hujan dan perubahan suhu dari kondisi rata-rata.",
}


# ----------------------------------------------------------------- data & model
@st.cache_resource(show_spinner="Memuat model...")
def muat_model():
    return joblib.load(ASSETS / "model_terbaik.joblib")


@st.cache_data
def muat_metadata():
    return json.loads((ASSETS / "metadata_model.json").read_text(encoding="utf-8"))


@st.cache_data
def muat_csv(nama):
    return pd.read_csv(ASSETS / nama)


def iklim_bulanan():
    return muat_csv("iklim_bulanan_nasa.csv")


def data_model():
    return muat_csv("data_model.csv")


def iklim_untuk(provinsi, skenario, tahun_iklim=None):
    sk = "Tahun" if skenario == "Tahun tertentu" else ("Rata-rata" if skenario == "Atur manual" else skenario)
    return iklim_skenario(iklim_bulanan(), provinsi, sk, tahun_iklim)


def prediksi_12_bulan(provinsi, tahun, iklim12, faktor_hujan=1.0, tambah_suhu=0.0, lag=None):
    """Prediksi produktivitas untuk 12 bulan mulai tanam. Mengembalikan DataFrame terurut bulan."""
    meta = muat_metadata()
    if meta["pakai_lag"] and lag is None:
        lag = meta["lag_default"][provinsi]
    X = tabel_12_bulan(iklim12, provinsi, tahun, meta["kolom_input"], faktor_hujan, tambah_suhu,
                       lag if meta["pakai_lag"] else None)
    pred = muat_model().predict(X)
    out = pd.DataFrame({"Bulan_mulai": range(1, 13), "Bulan": NAMA_BULAN,
                        "Periode": [nama_periode(m) for m in range(1, 13)],
                        "Musim": [label_musim(m) for m in range(1, 13)],
                        "Prediksi": pred,
                        "Hujan_jendela": [float(iklim12.loc[bulan_jendela(m), "Curah_hujan_mm"].sum() * faktor_hujan)
                                          for m in range(1, 13)],
                        "Bulan_cukup_air": [bulan_cukup_air(iklim12, m, faktor_hujan) for m in range(1, 13)]})
    out["Selisih_pct"] = (out.Prediksi / out.Prediksi.mean() - 1) * 100
    out["Peringkat"] = out.Prediksi.rank(ascending=False, method="first").astype(int)
    return out


def rata_historis(provinsi):
    d = data_model()
    s = d[(d.Provinsi == provinsi) & d.Dipakai_training]
    return {"semua": s.Produktivitas_ton_ha.mean(),
            "terakhir3": s.sort_values("Tahun").Produktivitas_ton_ha.tail(3).mean()}


# ----------------------------------------------------------------- tampilan
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
@import url('https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.7.2/css/all.min.css');
html, body, [class*="css"], .stMarkdown, .stText, button, input, select, textarea {{
    font-family: 'Plus Jakarta Sans', sans-serif;
}}
.block-container {{ padding-top: 2rem; padding-bottom: 3rem; max-width: 1200px; }}
h1, h2, h3 {{ color: {TEKS}; letter-spacing: -0.01em; }}
.hero {{
    background: linear-gradient(120deg, #1B5E20 0%, {HIJAU} 45%, #F57C00 100%);
    border-radius: 22px; padding: 2.2rem 2.4rem; color: white; margin-bottom: 1.4rem;
    box-shadow: 0 12px 30px rgba(46,125,50,0.25);
}}
.hero h1 {{ color: white; font-size: 2.1rem; font-weight: 800; margin: 0 0 .4rem 0; line-height: 1.2; }}
.hero p {{ color: rgba(255,255,255,0.92); font-size: 1.02rem; margin: 0; max-width: 760px; }}
.hero .chip {{ display: inline-block; background: rgba(255,255,255,0.18); border: 1px solid rgba(255,255,255,0.35);
    padding: .25rem .75rem; border-radius: 999px; font-size: .78rem; font-weight: 600; margin-bottom: .8rem; }}
.page-title {{ display: flex; align-items: center; gap: .7rem; margin: 0 0 .2rem 0; }}
.page-title .ico {{ width: 46px; height: 46px; border-radius: 14px; display: flex; align-items: center;
    justify-content: center; background: linear-gradient(135deg, #E8F5E9 0%, #FFF3E0 100%); color: {HIJAU};
    font-size: 1.3rem; flex-shrink: 0; }}
.card .label i {{ color: {HIJAU}; margin-right: .4rem; }}
.card.oranye .label i {{ color: {ORANYE}; }}
.hero .chip i {{ margin-right: .35rem; }}
.infobox i.lead {{ color: {ORANYE}; margin-right: .4rem; }}
.brand {{ font-weight: 800; font-size: 1.15rem; color: {TEKS}; display: flex; align-items: center; gap: .55rem;
    margin: .2rem 0 .3rem 0; }}
.brand i {{ color: {HIJAU}; }}
/* ikon Font Awesome untuk menu navigasi sidebar (urutan = urutan halaman) */
[data-testid="stSidebarNav"] a::before {{ font-family: "Font Awesome 6 Free"; font-weight: 900; width: 1.3rem;
    text-align: center; color: {HIJAU}; font-size: .95rem; margin-right: .15rem; }}
[data-testid="stSidebarNav"] li:nth-child(1) a::before {{ content: "\\f015"; }}
[data-testid="stSidebarNav"] li:nth-child(2) a::before {{ content: "\\e2cd"; }}
[data-testid="stSidebarNav"] li:nth-child(3) a::before {{ content: "\\f073"; }}
[data-testid="stSidebarNav"] li:nth-child(4) a::before {{ content: "\\e0e3"; }}
[data-testid="stSidebarNav"] li:nth-child(5) a::before {{ content: "\\f5dc"; }}
[data-testid="stSidebarNav"] li:nth-child(6) a::before {{ content: "\\f05a"; }}
.page-title h2 {{ margin: 0; font-weight: 800; font-size: 1.7rem; }}
.page-sub {{ color: {TEKS2}; margin-bottom: 1.2rem; }}
.card {{
    background: white; border: 1px solid #E3EBE4; border-radius: 18px; padding: 1.1rem 1.2rem;
    box-shadow: 0 4px 14px rgba(27,42,31,0.05); height: 100%; box-sizing: border-box;
}}
.card .label {{ color: {TEKS2}; font-size: .82rem; font-weight: 600; text-transform: uppercase; letter-spacing: .04em; }}
.card .value {{ color: {TEKS}; font-size: 1.75rem; font-weight: 800; line-height: 1.25; margin-top: .25rem;
    font-variant-numeric: tabular-nums; }}
.card .value small {{ font-size: .95rem; font-weight: 600; color: {TEKS2}; }}
.card .note {{ color: {TEKS2}; font-size: .82rem; margin-top: .3rem; }}
.card.hijau {{ border-top: 5px solid {HIJAU}; }}
.card.oranye {{ border-top: 5px solid {ORANYE}; }}
.card.utama {{ background: linear-gradient(135deg, #E8F5E9 0%, #FFF3E0 100%); border: 1px solid #C8E6C9; }}
.step {{ display: flex; gap: .8rem; align-items: flex-start; margin-bottom: .8rem; }}
.step .num {{ background: {HIJAU}; color: white; border-radius: 50%; min-width: 30px; height: 30px; display: flex;
    align-items: center; justify-content: center; font-weight: 700; }}
.rank {{ display: inline-block; background: {HIJAU}; color: white; border-radius: 10px; padding: .1rem .55rem;
    font-weight: 700; font-size: .85rem; margin-right: .4rem; }}
.infobox {{ background: #FFF8E1; border-left: 5px solid {ORANYE}; border-radius: 12px; padding: .9rem 1.1rem;
    color: {TEKS}; font-size: .92rem; margin: .6rem 0 1rem 0; }}
[data-testid="stSidebar"] {{ background: linear-gradient(180deg, #F1F8F2 0%, #FFF8EF 100%); }}
[data-testid="stMetricValue"] {{ font-variant-numeric: tabular-nums; }}
div[data-testid="stForm"] {{ border-radius: 18px; border: 1px solid #E3EBE4; background: #FBFDFB; }}
.stTabs [data-baseweb="tab-list"] {{ gap: .4rem; }}
.stTabs [data-baseweb="tab"] {{ border-radius: 10px 10px 0 0; padding: .5rem 1rem; }}
/* Responsif untuk tablet/laptop kecil (Streamlit baru menumpuk kolom di bawah 640 px).
   Baris kartu: 2 per baris kalau ruang < 760 px, 1 per baris kalau < 420 px. */
[data-testid="stHorizontalBlock"]:has(.card):not(:has([data-testid="stHorizontalBlock"])) {{
    container-type: inline-size; flex-wrap: wrap; row-gap: 2rem !important; }}
@container (max-width: 760px) {{
    [data-testid="stColumn"] {{ flex: 1 1 calc(50% - 1rem) !important; min-width: calc(50% - 1rem) !important; }} }}
@container (max-width: 420px) {{
    [data-testid="stColumn"] {{ flex: 1 1 100% !important; min-width: 100% !important; }} }}
/* Baris luar yang berisi form + kartu (halaman Prediksi): turun ke bawah kalau sempit. */
[data-testid="stHorizontalBlock"]:has([data-testid="stHorizontalBlock"] .card) {{ flex-wrap: wrap; row-gap: 1rem !important; }}
[data-testid="stHorizontalBlock"]:has([data-testid="stHorizontalBlock"] .card) > [data-testid="stColumn"] {{
    min-width: min(280px, 100%); }}
@media (max-width: 640px) {{
    .hero {{ padding: 1.4rem 1.2rem; border-radius: 16px; }}
    .hero h1 {{ font-size: 1.45rem; }}
    .card .value {{ font-size: 1.4rem; }}
    .page-title h2 {{ font-size: 1.35rem; }}
}}
</style>
"""


def pasang_gaya():
    st.markdown(CSS, unsafe_allow_html=True)


def judul_halaman(ikon, judul, sub=""):
    st.markdown(f'<div class="page-title"><span class="ico"><i class="fa-solid fa-{ikon}"></i></span><h2>{judul}</h2></div>'
                f'<div class="page-sub">{sub}</div>', unsafe_allow_html=True)


def ikon(nama):
    """Ikon Font Awesome (solid), mis. ikon("seedling")."""
    return f'<i class="fa-solid fa-{nama}"></i>'


def kartu(label, nilai, catatan="", gaya="hijau", fa=None):
    label = (ikon(fa) + label) if fa else label
    st.markdown(f'<div class="card {gaya}"><div class="label">{label}</div>'
                f'<div class="value">{nilai}</div><div class="note">{catatan}</div></div>',
                unsafe_allow_html=True)


def kotak_info(teks):
    st.markdown(f'<div class="infobox">{teks}</div>', unsafe_allow_html=True)


def angka(x, des=2):
    """Format angka gaya Indonesia: 1.234,56"""
    s = f"{x:,.{des}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def persen(x, des=1):
    """Persentase bertanda gaya Indonesia: +1,5%"""
    return ("+" if x >= 0 else "-") + angka(abs(x), des) + "%"


def gaya_plotly(fig, tinggi=420, legenda=True):
    fig.update_layout(template="plotly_white", height=tinggi, font=dict(family="Plus Jakarta Sans, Arial", size=13, color=TEKS),
                      margin=dict(l=10, r=10, t=50, b=10), hoverlabel=dict(font_size=13),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0) if legenda else None,
                      showlegend=legenda, title_font=dict(size=16))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#EEF2EE")
    return fig


def grafik_bulan(hasil, judul):
    """Batang 12 bulan mulai tanam; 3 terbaik hijau, lainnya abu-abu."""
    warna = [HIJAU if p <= 3 else ABU for p in hasil.Peringkat]
    teks = [f"#{p}" if p <= 3 else "" for p in hasil.Peringkat]
    fig = go.Figure(go.Bar(
        x=hasil.Bulan, y=hasil.Prediksi, marker_color=warna, text=teks, textposition="outside",
        customdata=np.stack([hasil.Periode, hasil.Selisih_pct, hasil.Hujan_jendela, hasil.Musim], axis=1),
        hovertemplate="<b>Tanam %{x}</b> (%{customdata[0]})<br>Prediksi: %{y:.3f} ton/ha<br>"
                      "Selisih vs rata-rata: %{customdata[1]:+.2f}%<br>Hujan 4 bulan: %{customdata[2]:.0f} mm<br>"
                      "%{customdata[3]}<extra></extra>"))
    lo, hi = hasil.Prediksi.min(), hasil.Prediksi.max()
    pad = max((hi - lo) * 0.6, 0.05)
    fig.update_yaxes(range=[lo - pad, hi + pad], title="Prediksi produktivitas (ton/ha)")
    fig.update_xaxes(title="Bulan mulai tanam")
    fig.add_hline(y=hasil.Prediksi.mean(), line_dash="dot", line_color=TEKS2,
                  annotation_text="rata-rata 12 bulan", annotation_position="top left")
    fig.update_layout(title=judul)
    return gaya_plotly(fig, 430, legenda=False)


def grafik_iklim(iklim12, bulan_mulai=None, faktor_hujan=1.0, tambah_suhu=0.0):
    """Dua grafik terpisah (tanpa sumbu ganda): curah hujan bulanan dan suhu bulanan."""
    jendela = set(bulan_jendela(bulan_mulai)) if bulan_mulai else set()
    hujan = iklim12.Curah_hujan_mm.values * faktor_hujan
    warna = [ORANYE if (i + 1) in jendela else "#90CAF9" for i in range(12)]
    f1 = go.Figure(go.Bar(x=NAMA_BULAN, y=hujan, marker_color=warna,
                          hovertemplate="%{x}: %{y:.0f} mm<extra></extra>"))
    f1.add_hline(y=KEBUTUHAN_AIR_MM, line_dash="dot", line_color=TEKS2,
                 annotation_text="acuan kebutuhan air ±200 mm", annotation_position="top right",
                 annotation_font=dict(size=11, color=TEKS2), annotation_bgcolor="rgba(255,255,255,0.85)")
    f1.update_layout(title="Curah hujan bulanan" + (" (oranye = jendela tanam)" if jendela else ""))
    f1.update_yaxes(title="mm/bulan", rangemode="tozero")
    f2 = go.Figure(go.Scatter(x=NAMA_BULAN, y=iklim12.Suhu.values + tambah_suhu, mode="lines+markers",
                              line=dict(color=ORANYE, width=3), marker=dict(size=8),
                              hovertemplate="%{x}: %{y:.2f} °C<extra></extra>"))
    f2.update_layout(title="Suhu rata-rata bulanan")
    f2.update_yaxes(title="°C")
    return gaya_plotly(f1, 330, False), gaya_plotly(f2, 330, False)


def footer():
    st.markdown("---")
    st.caption("Data: Kaggle (Dataset Tanaman Padi Sumatera 1993-2020) dan NASA POWER. "
               "Hasil prediksi adalah estimasi model untuk membantu perencanaan, bukan jaminan hasil panen.")
