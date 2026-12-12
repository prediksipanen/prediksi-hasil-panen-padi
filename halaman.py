"""Isi enam halaman aplikasi."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from fitur import URUTAN_PROVINSI, NAMA_BULAN, FITUR_JENDELA, fitur_dari_iklim, nama_periode, label_musim
from utils import (HIJAU, ORANYE, TEKS2, ABU, WARNA_PROVINSI, SKENARIO, KET_SKENARIO,
                   muat_metadata, muat_csv, iklim_bulanan, data_model, iklim_untuk, prediksi_12_bulan,
                   rata_historis, judul_halaman, kartu, kotak_info, angka, gaya_plotly, grafik_bulan,
                   grafik_iklim, footer, persen)

NAMA_FITUR = {
    "W_hujan_total": "Total hujan 4 bulan (mm)", "W_hujan_rata2": "Rata-rata hujan per bulan (mm)",
    "W_hujan_cv": "Variasi hujan (CV)", "W_bulan_kering": "Bulan kering (< 100 mm)",
    "W_bulan_sangat_basah": "Bulan sangat basah (> 400 mm)", "W_suhu_rata2": "Suhu rata-rata (°C)",
    "W_suhu_maks": "Suhu bulanan tertinggi (°C)", "W_lembap_rata2": "Kelembapan rata-rata (%)",
    "Tahun": "Tahun (tren)", "post2018": "Penanda periode 2018+", "Provinsi": "Provinsi",
    "Prod_lag1": "Produktivitas tahun sebelumnya",
}


def pilih_skenario(key, provinsi):
    """Widget skenario iklim. Mengembalikan (iklim12, faktor_hujan, tambah_suhu, label)."""
    sk = st.selectbox("Skenario iklim", SKENARIO, key=f"sk_{key}", help="Kondisi iklim yang diasumsikan.")
    st.caption(KET_SKENARIO[sk])
    faktor, tambah, tahun_iklim = 1.0, 0.0, None
    if sk == "Tahun tertentu":
        tahun_iklim = st.selectbox("Tahun iklim", list(range(2020, 1992, -1)), key=f"ti_{key}")
    if sk == "Atur manual":
        faktor = st.slider("Curah hujan (% dari normal)", 50, 150, 100, 5, key=f"fh_{key}") / 100
        tambah = st.slider("Perubahan suhu (°C)", -2.0, 2.0, 0.0, 0.1, key=f"ts_{key}")
    label = f"{sk} {tahun_iklim}" if tahun_iklim else sk
    return iklim_untuk(provinsi, sk, tahun_iklim), faktor, tambah, label


# =================================================================== 1. Beranda
def beranda():
    meta = muat_metadata()
    d = data_model()
    st.markdown(
        '<div class="hero"><span class="chip"><i class="fa-solid fa-seedling"></i>Machine Learning untuk Pertanian</span>'
        '<h1>Prediksi Hasil Panen Padi Sumatera</h1>'
        '<p>Perkirakan produktivitas dan produksi padi di 8 provinsi Sumatera, lalu temukan bulan mulai tanam '
        'yang iklimnya paling mendukung. Dibangun dari data produksi 1993-2020 dan data iklim bulanan NASA POWER.</p></div>',
        unsafe_allow_html=True)

    c = st.columns(4)
    with c[0]:
        kartu("Cakupan", "8 <small>provinsi</small>", "Aceh s.d. Lampung", fa="map-location-dot")
    with c[1]:
        kartu("Rentang data", f"{meta['rentang_tahun_data'][0]}-{meta['rentang_tahun_data'][1]}",
              f"{len(d)} baris provinsi-tahun", "oranye", fa="calendar")
    with c[2]:
        kartu("Model terbaik", meta["nama_model"].replace(" (tuned)", ""), "dipilih dari 8+ model", fa="trophy")
    with c[3]:
        kartu("Akurasi (validasi)", f"R² {angka(meta['metrik_cv']['R2'], 2)}",
              f"MAPE {angka(meta['metrik_cv']['MAPE'], 1)}% · MAE {angka(meta['metrik_cv']['MAE'], 2)} ton/ha", "oranye", fa="bullseye")

    st.write("")
    kiri, kanan = st.columns([1, 1.25], gap="large")
    with kiri:
        st.markdown("#### Cara memakai aplikasi")
        langkah = [
            ("Prediksi Hasil Panen", "pilih provinsi, isi luas lahan, bulan mulai tanam, dan skenario iklim."),
            ("Rekomendasi Waktu Tanam", "lihat 3 bulan mulai tanam dengan prediksi produktivitas tertinggi."),
            ("Eksplorasi Data", "telusuri tren produksi, produktivitas, dan pola iklim tiap provinsi."),
            ("Performa Model", "cek seberapa akurat model dan faktor apa yang paling berpengaruh."),
        ]
        for i, (j, t) in enumerate(langkah, 1):
            st.markdown(f'<div class="step"><div class="num">{i}</div><div><b>{j}</b>: {t}</div></div>',
                        unsafe_allow_html=True)
    with kanan:
        s = d[d.Dipakai_training].groupby("Tahun", as_index=False).agg(
            Produksi=("Produksi", "sum"), Produktivitas=("Produktivitas_ton_ha", "mean"))
        fig = go.Figure(go.Scatter(x=s.Tahun, y=s.Produktivitas, mode="lines+markers",
                                   line=dict(color=HIJAU, width=3), marker=dict(size=7),
                                   hovertemplate="%{x}: %{y:.2f} ton/ha<extra></extra>"))
        fig.update_layout(title="Rata-rata produktivitas padi 8 provinsi (ton/ha)")
        fig.update_yaxes(title="ton/ha")
        st.plotly_chart(gaya_plotly(fig, 330, False), width="stretch", config={"displayModeBar": False})
        st.caption("Tahun 2016-2017 tidak ditampilkan karena datanya tidak wajar (lihat halaman Tentang).")
    footer()


# =================================================================== 2. Prediksi
def prediksi():
    meta = muat_metadata()
    judul_halaman("wheat-awn", "Prediksi Hasil Panen",
                  "Masukkan rencana tanam untuk memperkirakan produktivitas (ton/ha) dan total produksi (ton).")
    kiri, kanan = st.columns([1, 1.7], gap="large")
    with kiri:
        with st.container(border=True):
            prov = st.selectbox("Provinsi", URUTAN_PROVINSI, index=6)
            luas = st.number_input("Luas lahan (ha)", min_value=0.01, max_value=1_000_000.0, value=10.0, step=1.0,
                                   format="%.2f", help="Luas sawah yang direncanakan untuk ditanami.")
            tahun = st.number_input("Tahun acuan", min_value=2000, max_value=2035, value=int(meta["tahun_acuan"]) + 1,
                                    step=1, help="Tahun panen yang ingin diperkirakan.")
            bulan = st.selectbox("Bulan mulai tanam", list(range(1, 13)), index=10,
                                 format_func=lambda m: f"{NAMA_BULAN[m-1]} (panen ±{nama_periode(m).split('-')[1]})")
            iklim12, faktor, tambah, label_sk = pilih_skenario("pred", prov)
            lag = None
            if meta["pakai_lag"]:
                lag = st.number_input("Produktivitas tahun sebelumnya (ton/ha)", 1.0, 10.0,
                                      float(meta["lag_default"][prov]), 0.05)
    if iklim12.shape[0] != 12 or iklim12.isna().any().any():
        st.error("Data iklim untuk pilihan ini tidak lengkap. Silakan pilih skenario lain.")
        return
    hasil = prediksi_12_bulan(prov, tahun, iklim12, faktor, tambah, lag)
    p = float(hasil.loc[hasil.Bulan_mulai == bulan, "Prediksi"].iloc[0])
    mae = meta["metrik_cv"]["MAE"]
    hist = rata_historis(prov)
    with kanan:
        c = st.columns(2)
        with c[0]:
            kartu("Prediksi produktivitas", f"{angka(p, 2)} <small>ton/ha</small>",
                  f"rentang ± {angka(mae, 2)} ton/ha: {angka(p - mae, 2)} s.d. {angka(p + mae, 2)}", "utama", fa="seedling")
        with c[1]:
            kartu("Estimasi produksi", f"{angka(p * luas, 1)} <small>ton</small>",
                  f"{angka(luas, 2)} ha × {angka(p, 2)} ton/ha · rentang {angka((p - mae) * luas, 1)}-{angka((p + mae) * luas, 1)} ton",
                  "utama", fa="warehouse")
        st.write("")
        c = st.columns(3)
        with c[0]:
            kartu("vs rata-rata 1993-2020", persen((p / hist['semua'] - 1) * 100),
                  f"rata-rata {prov}: {angka(hist['semua'], 2)} ton/ha (tanpa 2016-2017)", fa="chart-line")
        with c[1]:
            kartu("vs 3 tahun terakhir", persen((p / hist['terakhir3'] - 1) * 100),
                  f"rata-rata 2018-2020: {angka(hist['terakhir3'], 2)} ton/ha", "oranye", fa="clock-rotate-left")
        with c[2]:
            r = int(hasil.loc[hasil.Bulan_mulai == bulan, "Peringkat"].iloc[0])
            kartu("Peringkat bulan ini", f"#{r} <small>dari 12</small>", f"{label_musim(bulan)} · skenario {label_sk}", fa="ranking-star")
        st.write("")
        f1, f2 = grafik_iklim(iklim12, bulan, faktor, tambah)
        st.plotly_chart(f1, width="stretch", config={"displayModeBar": False})
    with st.expander("Lihat fitur iklim jendela tanam yang dipakai model"):
        f = fitur_dari_iklim(iklim12, bulan, faktor, tambah)
        st.dataframe(pd.DataFrame({"Fitur": [NAMA_FITUR[k] for k in FITUR_JENDELA],
                                   "Nilai": [round(f[k], 2) for k in FITUR_JENDELA]}),
                     hide_index=True, width="stretch")
        st.plotly_chart(f2, width="stretch", config={"displayModeBar": False})
    kotak_info(f"<b>Catatan:</b> satuan produksi mengikuti data sumber (ton). Rentang ± {angka(mae, 2)} ton/ha "
               "adalah rata-rata kesalahan model (MAE) pada validasi per tahun. Tahun acuan di luar 2020 memakai pola tren "
               "terakhir yang dipelajari model.")
    footer()


# =================================================================== 3. Rekomendasi
def rekomendasi():
    meta = muat_metadata()
    judul_halaman("calendar-days", "Rekomendasi Waktu Tanam",
                  "Model memprediksi produktivitas untuk setiap bulan mulai tanam, lalu menyorot 3 bulan terbaik.")
    c = st.columns([1, 1, 1])
    with c[0]:
        prov = st.selectbox("Provinsi", URUTAN_PROVINSI, index=6, key="prov_rek")
    with c[1]:
        iklim12, faktor, tambah, label_sk = pilih_skenario("rek", prov)
    with c[2]:
        tahun = st.number_input("Tahun acuan", 2000, 2035, int(meta["tahun_acuan"]) + 1, 1, key="th_rek")
    hasil = prediksi_12_bulan(prov, tahun, iklim12, faktor, tambah)
    top = hasil.sort_values("Peringkat").head(3)

    cols = st.columns(3)
    for col, r in zip(cols, top.itertuples()):
        with col:
            kartu(f"Peringkat #{r.Peringkat}", f"Tanam {r.Bulan}",
                  f"{r.Periode} · {r.Musim}<br><b>{angka(r.Prediksi, 3)} ton/ha</b> ({persen(r.Selisih_pct, 2)} vs rata-rata) · "
                  f"{r.Bulan_cukup_air}/4 bulan hujan ≥ 200 mm", "utama" if r.Peringkat == 1 else "hijau", fa="medal")
    st.write("")
    st.plotly_chart(grafik_bulan(hasil, f"Prediksi produktivitas per bulan mulai tanam: {prov} (skenario {label_sk})"),
                    width="stretch", config={"displayModeBar": False})
    rentang = (hasil.Prediksi.max() / hasil.Prediksi.min() - 1) * 100
    kotak_info(f"Selisih antara bulan terbaik dan terburuk di {prov} sekitar <b>{angka(rentang, 1)}%</b>. "
               "Karena pengaruh iklim terhadap produktivitas tahunan relatif kecil, gunakan rekomendasi ini sebagai "
               "<b>pertimbangan tambahan</b> bersama kalender tanam setempat, ketersediaan irigasi, dan saran penyuluh.")
    if int(top.Bulan_cukup_air.min()) <= 1:
        kotak_info("<i class='fa-solid fa-droplet lead'></i><b>Perhatikan air.</b> Sebagian bulan terbaik versi model jatuh di periode yang curah hujannya "
                   "di bawah acuan kebutuhan air padi sawah (±200 mm/bulan). Model mempelajari pola dari data tahunan "
                   "(bukan percobaan per bulan), sehingga hasil ini mengasumsikan kebutuhan air tercukupi, misalnya "
                   "lewat <b>irigasi</b>. Untuk sawah tadah hujan, pilih bulan dengan lebih banyak bulan hujan ≥ 200 mm "
                   "di tabel di bawah.")
    t1, t2 = st.tabs(["Tabel 12 bulan", "Semua provinsi (iklim rata-rata)"])
    with t1:
        tab = hasil.sort_values("Peringkat")[["Peringkat", "Bulan", "Periode", "Musim", "Prediksi", "Selisih_pct",
                                              "Hujan_jendela", "Bulan_cukup_air"]]
        st.dataframe(tab.rename(columns={"Prediksi": "Prediksi (ton/ha)", "Selisih_pct": "Selisih vs rata-rata (%)",
                                         "Hujan_jendela": "Hujan 4 bulan (mm)", "Bulan_cukup_air": "Bulan hujan ≥ 200 mm",
                                         "Periode": "Tanam-panen"}),
                     hide_index=True, width="stretch",
                     column_config={"Prediksi (ton/ha)": st.column_config.NumberColumn(format="%.3f"),
                                    "Selisih vs rata-rata (%)": st.column_config.NumberColumn(format="%+.2f"),
                                    "Hujan 4 bulan (mm)": st.column_config.NumberColumn(format="%.0f")})
    with t2:
        rek = muat_csv("rekomendasi_waktu_tanam.csv")
        pv = rek.pivot(index="Provinsi", columns="Bulan_mulai", values="Selisih_vs_rata2_pct").reindex(URUTAN_PROVINSI)
        pv.columns = NAMA_BULAN
        b = float(np.abs(pv.values).max())
        fig = px.imshow(pv, color_continuous_scale=[[0, "#c0392b"], [0.5, "#f2f2f2"], [1, HIJAU]],
                        zmin=-b, zmax=b, text_auto=".1f", aspect="auto",
                        labels=dict(x="Bulan mulai tanam", y="", color="Selisih (%)"))
        fig.update_layout(title=f"Selisih prediksi vs rata-rata 12 bulan tiap provinsi (%), tahun acuan {meta['tahun_acuan']}")
        st.plotly_chart(gaya_plotly(fig, 420, False), width="stretch", config={"displayModeBar": False})
        t3 = (rek[rek.Top3].sort_values(["Provinsi", "Peringkat"]).groupby("Provinsi", sort=False)
              .apply(lambda g: ", ".join(f"{r.Nama_bulan} ({r.Selisih_vs_rata2_pct:+.1f}%)" for r in g.itertuples()))
              .reindex(URUTAN_PROVINSI).rename("3 bulan mulai tanam terbaik").reset_index())
        st.dataframe(t3, hide_index=True, width="stretch")
    footer()


# =================================================================== 4. Eksplorasi
def eksplorasi():
    judul_halaman("chart-column", "Eksplorasi Data", "Telusuri data produksi padi dan iklim 8 provinsi Sumatera, 1993-2020.")
    d = data_model()
    iklim = iklim_bulanan()
    pilih = st.multiselect("Provinsi", URUTAN_PROVINSI, default=URUTAN_PROVINSI)
    if not pilih:
        st.info("Pilih minimal satu provinsi.")
        return
    t1, t2, t3 = st.tabs(["Tren", "Iklim bulanan", "Peta panas"])
    with t1:
        ukuran = st.radio("Ukuran", ["Produktivitas (ton/ha)", "Produksi (ton)", "Luas panen (ha)"], horizontal=True)
        kol = {"Produktivitas (ton/ha)": "Produktivitas_ton_ha", "Produksi (ton)": "Produksi",
               "Luas panen (ha)": "Luas Panen"}[ukuran]
        sembunyi = st.toggle("Sembunyikan 2016-2017 (data tidak wajar)", value=True)
        s = d[d.Provinsi.isin(pilih)]
        if sembunyi:
            s = s[s.Periode_data != "2016-2017"]
        fig = px.line(s, x="Tahun", y=kol, color="Provinsi", markers=True, color_discrete_map=WARNA_PROVINSI,
                      category_orders={"Provinsi": URUTAN_PROVINSI}, labels={kol: ukuran})
        fig.add_vrect(x0=2017.5, x1=2020.5, fillcolor="#9e9e9e", opacity=0.12, line_width=0,
                      annotation_text="2018-2020", annotation_position="top left")
        fig.update_layout(title=f"{ukuran} per provinsi")
        st.plotly_chart(gaya_plotly(fig, 460), width="stretch", config={"displayModeBar": False})
    with t2:
        prov = st.selectbox("Provinsi", pilih, key="prov_iklim")
        mode = st.radio("Periode", ["Rata-rata 1993-2020", "Tahun tertentu"], horizontal=True)
        if mode == "Tahun tertentu":
            th = st.slider("Tahun", 1993, 2020, 2020)
            ik = iklim_untuk(prov, "Tahun tertentu", th)
        else:
            ik = iklim_untuk(prov, "Rata-rata")
        f1, f2 = grafik_iklim(ik)
        c = st.columns(2)
        c[0].plotly_chart(f1, width="stretch", config={"displayModeBar": False})
        c[1].plotly_chart(f2, width="stretch", config={"displayModeBar": False})
        st.caption("Sumber: NASA POWER, satu titik di perkiraan sentra padi tiap provinsi. Suhu satelit bisa lebih "
                   "rendah dari stasiun lokal karena grid mencakup dataran tinggi.")
    with t3:
        pv = d[d.Provinsi.isin(pilih)].pivot(index="Provinsi", columns="Tahun", values="Produktivitas_ton_ha")
        pv = pv.reindex([p for p in URUTAN_PROVINSI if p in pilih])
        fig = px.imshow(pv, color_continuous_scale="Greens", zmax=8, aspect="auto",
                        labels=dict(color="ton/ha", x="Tahun", y=""))
        fig.update_layout(title="Produktivitas provinsi × tahun (warna dibatasi 8 ton/ha)")
        st.plotly_chart(gaya_plotly(fig, 380, False), width="stretch", config={"displayModeBar": False})
        kl = iklim[iklim.Provinsi.isin(pilih)].groupby(["Provinsi", "Bulan"]).Curah_hujan_mm.mean().unstack()
        kl = kl.reindex([p for p in URUTAN_PROVINSI if p in pilih]); kl.columns = NAMA_BULAN
        fig = px.imshow(kl, color_continuous_scale="Blues", text_auto=".0f", aspect="auto",
                        labels=dict(color="mm/bulan", x="Bulan", y=""))
        fig.update_layout(title="Rata-rata curah hujan bulanan (mm)")
        st.plotly_chart(gaya_plotly(fig, 380, False), width="stretch", config={"displayModeBar": False})
    footer()


# =================================================================== 5. Performa
def performa():
    meta = muat_metadata()
    judul_halaman("brain", "Performa Model",
                  "Perbandingan model, akurasi model terbaik, dan faktor yang paling memengaruhi prediksi.")
    cv, ho = meta["metrik_cv"], meta["metrik_holdout_2014_2020"]
    c = st.columns(4)
    with c[0]:
        kartu("R² validasi", angka(cv["R2"], 3), f"± {angka(meta['metrik_cv_std']['R2'], 3)} antar fold", fa="bullseye")
    with c[1]:
        kartu("MAE", f"{angka(cv['MAE'], 3)} <small>ton/ha</small>", "rata-rata kesalahan absolut", "oranye", fa="ruler")
    with c[2]:
        kartu("RMSE", f"{angka(cv['RMSE'], 3)} <small>ton/ha</small>", "kesalahan kuadrat rata-rata", fa="ruler-combined")
    with c[3]:
        kartu("MAPE", f"{angka(cv['MAPE'], 2)}%", "kesalahan relatif rata-rata", "oranye", fa="percent")
    st.caption(f"Model: **{meta['nama_model']}** · Validasi utama: GroupKFold per tahun (5 fold). "
               f"Uji ketahanan holdout 2014-2020: R² {angka(ho['R2'], 3)}, MAE {angka(ho['MAE'], 3)} ton/ha, "
               f"MAPE {angka(ho['MAPE'], 2)}%.")

    t1, t2, t3, t4 = st.tabs(["Perbandingan model", "Aktual vs prediksi", "Faktor berpengaruh", "Jendela tanam"])
    with t1:
        pb = muat_csv("perbandingan_model.csv").sort_values("CV_RMSE_mean")
        warna = [HIJAU if m == meta["nama_model"] else "#9dc8f7" for m in pb.Model]
        fig = go.Figure(go.Bar(y=pb.Model, x=pb.CV_RMSE_mean, orientation="h", marker_color=warna,
                               error_x=dict(type="data", array=pb.CV_RMSE_std, color=TEKS2),
                               hovertemplate="%{y}<br>RMSE %{x:.3f} ton/ha<extra></extra>"))
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(title="RMSE GroupKFold (ton/ha), lebih kecil lebih baik", showgrid=True, gridcolor="#EEF2EE")
        fig.update_layout(title="RMSE rata-rata 5 fold (garis = simpangan baku)")
        st.plotly_chart(gaya_plotly(fig, 60 + 34 * len(pb), False), width="stretch", config={"displayModeBar": False})
        tampil = pb[["Model", "Tahap", "CV_R2_mean", "CV_MAE_mean", "CV_RMSE_mean", "CV_MAPE_mean",
                     "Holdout_R2", "Holdout_MAE"]].rename(columns={
            "CV_R2_mean": "R² CV", "CV_MAE_mean": "MAE CV", "CV_RMSE_mean": "RMSE CV", "CV_MAPE_mean": "MAPE CV (%)",
            "Holdout_R2": "R² holdout", "Holdout_MAE": "MAE holdout"})
        st.dataframe(tampil.round(3), hide_index=True, width="stretch")
    with t2:
        pt = muat_csv("prediksi_test.csv")
        lo, hi = pt[["Aktual", "Prediksi_CV"]].min().min() - 0.2, pt[["Aktual", "Prediksi_CV"]].max().max() + 0.2
        fig = px.scatter(pt, x="Aktual", y="Prediksi_CV", color="Provinsi", color_discrete_map=WARNA_PROVINSI,
                         category_orders={"Provinsi": URUTAN_PROVINSI}, hover_data=["Tahun"],
                         labels={"Aktual": "Aktual (ton/ha)", "Prediksi_CV": "Prediksi out-of-fold (ton/ha)"})
        fig.add_shape(type="line", x0=lo, y0=lo, x1=hi, y1=hi, line=dict(color=TEKS2, dash="dash"))
        fig.update_traces(marker=dict(size=9, line=dict(width=1, color="white")))
        fig.update_layout(title="Aktual vs prediksi (garis putus-putus = prediksi sempurna)")
        st.plotly_chart(gaya_plotly(fig, 500), width="stretch", config={"displayModeBar": False})
        prov = st.selectbox("Lihat sepanjang waktu untuk provinsi", URUTAN_PROVINSI, key="prov_perf")
        s = pt[pt.Provinsi == prov]
        fig = go.Figure([go.Scatter(x=s.Tahun, y=s.Aktual, name="Aktual", mode="lines+markers", line=dict(color="#263238")),
                         go.Scatter(x=s.Tahun, y=s.Prediksi_CV, name="Prediksi", mode="lines+markers",
                                    line=dict(color=WARNA_PROVINSI[prov], dash="dash"))])
        fig.update_yaxes(title="ton/ha")
        fig.update_layout(title=f"{prov}: aktual vs prediksi out-of-fold")
        st.plotly_chart(gaya_plotly(fig, 360), width="stretch", config={"displayModeBar": False})
    with t3:
        fi = muat_csv("feature_importance.csv").sort_values("Permutation_mean")
        fi["Nama"] = fi.Fitur.map(lambda f: NAMA_FITUR.get(f, f))
        fig = go.Figure(go.Bar(y=fi.Nama, x=fi.Permutation_mean, orientation="h",
                               marker_color=[ORANYE if f.startswith("W_") else "#9dc8f7" for f in fi.Fitur],
                               error_x=dict(type="data", array=fi.Permutation_std, color=TEKS2),
                               hovertemplate="%{y}<br>kenaikan MAE %{x:.4f} ton/ha<extra></extra>"))
        fig.update_xaxes(title="Kenaikan MAE jika fitur diacak (ton/ha)", showgrid=True, gridcolor="#EEF2EE")
        fig.update_layout(title="Permutation importance (oranye = fitur iklim jendela tanam)")
        st.plotly_chart(gaya_plotly(fig, 470, False), width="stretch", config={"displayModeBar": False})
        st.caption("Semakin panjang batang, semakin besar kesalahan model ketika informasi fitur itu dihilangkan.")
    with t4:
        ej = muat_csv("eksperimen_jendela_tanam.csv")
        fig = go.Figure(go.Scatter(x=[f"{NAMA_BULAN[m-1]} ({p})" for m, p in zip(ej.Bulan_mulai, ej.Periode)],
                                   y=ej.CV_RMSE, mode="lines+markers", line=dict(color="#257de0", width=3),
                                   marker=dict(size=10), hovertemplate="%{x}<br>RMSE %{y:.4f}<extra></extra>"))
        fig.update_yaxes(title="RMSE GroupKFold (ton/ha)")
        fig.update_layout(title="Skor validasi per jendela tanam (lebih rendah = iklim jendela lebih menjelaskan produktivitas)")
        st.plotly_chart(gaya_plotly(fig, 400, False), width="stretch", config={"displayModeBar": False})
        st.caption(f"Model utama memakai fitur iklim jendela mulai **{meta['periode_jendela_training']}**, "
                   "jendela dengan skor validasi terbaik.")
    footer()


# =================================================================== 6. Tentang
def tentang():
    meta = muat_metadata()
    judul_halaman("circle-info", "Tentang Aplikasi", "Sumber data, metode, dan keterbatasan yang perlu diketahui.")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("#### Sumber data")
        st.markdown(
            "- **Kaggle: Dataset Tanaman Padi Sumatera, Indonesia (1993-2020)**: produksi (ton) dan luas panen (ha) "
            "8 provinsi.\n"
            "- **NASA POWER**: curah hujan, suhu, dan kelembapan bulanan 1993-2020, satu titik di perkiraan sentra "
            "padi tiap provinsi.")
        st.markdown("#### Metode")
        st.markdown(
            f"1. Data dibersihkan: salah ketik produksi Riau 2006 dan Jambi 2007 dikoreksi, data iklim lama diganti NASA POWER.\n"
            f"2. Target model: **produktivitas (ton/ha)**. Estimasi produksi = produktivitas × luas lahan.\n"
            f"3. Fitur: provinsi, tren tahun, penanda periode 2018+, dan 8 fitur iklim **jendela tanam 4 bulan** "
            f"(total & sebaran hujan, bulan kering/sangat basah, suhu, kelembapan).\n"
            f"4. Delapan algoritma dibandingkan dengan validasi **GroupKFold per tahun**, tiga terbaik di-tuning "
            f"dengan Optuna. Model terpilih: **{meta['nama_model']}**.\n"
            f"5. Rekomendasi waktu tanam: model memprediksi produktivitas untuk tiap bulan mulai tanam (1-12) "
            f"memakai iklim skenario, lalu bulan diurutkan dari prediksi tertinggi.")
    with c2:
        st.markdown("#### Keterbatasan")
        st.markdown(
            "- Data produksi bersifat **tahunan per provinsi**, bukan per musim atau per bulan tanam. Rekomendasi waktu "
            "tanam adalah **estimasi berbasis skenario** dari pola yang dipelajari model, bukan hasil uji lapangan.\n"
            "- Data iklim berasal dari satelit/reanalisis (resolusi sekitar 0,5°) dengan satu titik per provinsi, "
            "sehingga tidak mewakili variasi lokal kabupaten/desa. Suhu satelit di beberapa provinsi lebih rendah "
            "dari pengukuran stasiun lokal karena grid mencakup dataran tinggi; yang dipakai model adalah variasinya "
            "antar tahun, bukan nilai suhu absolutnya.\n"
            "- Rekomendasi bulan tanam mengasumsikan kebutuhan air tercukupi (irigasi). Untuk sawah tadah hujan, "
            "perhatikan jumlah bulan dengan hujan ≥ 200 mm di halaman Rekomendasi.\n"
            "- Data **2016-2017 tidak wajar** (produktivitas rata-rata sekitar 8,5 ton/ha) sehingga tidak dipakai melatih model.\n"
            "- Sejak **2018** produksi turun tajam di semua provinsi, diduga karena perubahan metode penghitungan "
            "(metode Kerangka Sampel Area). Model diberi penanda periode ini.\n"
            "- Pengaruh iklim terhadap produktivitas tahunan relatif kecil dibanding faktor provinsi dan tren, "
            "sehingga perbedaan antar bulan tanam juga kecil.")
        st.markdown("#### Detail model")
        st.dataframe(pd.DataFrame({
            "Item": ["Model", "Jumlah data latih", "Validasi", "R² CV", "MAE CV", "MAPE CV", "R² holdout 2014-2020",
                     "Jendela iklim training"],
            "Nilai": [meta["nama_model"], f"{meta['n_baris_training']} provinsi-tahun", meta["validasi"],
                      angka(meta["metrik_cv"]["R2"], 3), f"{angka(meta['metrik_cv']['MAE'], 3)} ton/ha",
                      f"{angka(meta['metrik_cv']['MAPE'], 2)}%", angka(meta["metrik_holdout_2014_2020"]["R2"], 3),
                      meta["periode_jendela_training"]]}), hide_index=True, width="stretch")
    footer()
