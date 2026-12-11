"""Fungsi fitur jendela tanam dan skenario iklim.
Kode ini disalin apa adanya ke notebook dan ke app/fitur.py supaya
perhitungan fitur di training dan di aplikasi identik.
"""
import numpy as np
import pandas as pd

URUTAN_PROVINSI = ["Aceh", "Sumatera Utara", "Sumatera Barat", "Riau",
                   "Jambi", "Bengkulu", "Sumatera Selatan", "Lampung"]
NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
              "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
PANJANG_JENDELA = 4          # perkiraan umur padi sawah: tanam s.d. panen sekitar 4 bulan
BATAS_KERING_MM = 100        # bulan kering: curah hujan < 100 mm/bulan
BATAS_SANGAT_BASAH_MM = 400  # bulan sangat basah: curah hujan > 400 mm/bulan
KEBUTUHAN_AIR_MM = 200       # acuan umum kebutuhan air padi sawah sekitar 200 mm/bulan
FITUR_JENDELA = ["W_hujan_total", "W_hujan_rata2", "W_hujan_cv", "W_bulan_kering",
                 "W_bulan_sangat_basah", "W_suhu_rata2", "W_suhu_maks", "W_lembap_rata2"]


def ringkas_jendela(hujan, suhu, lembap):
    """Ubah deret bulanan (panjang = PANJANG_JENDELA) menjadi 8 fitur jendela tanam."""
    hujan = np.asarray(hujan, dtype=float)
    suhu = np.asarray(suhu, dtype=float)
    lembap = np.asarray(lembap, dtype=float)
    rata = hujan.mean()
    return {
        "W_hujan_total": hujan.sum(),
        "W_hujan_rata2": rata,
        "W_hujan_cv": float(hujan.std() / rata) if rata > 0 else 0.0,
        "W_bulan_kering": int((hujan < BATAS_KERING_MM).sum()),
        "W_bulan_sangat_basah": int((hujan > BATAS_SANGAT_BASAH_MM).sum()),
        "W_suhu_rata2": suhu.mean(),
        "W_suhu_maks": suhu.max(),
        "W_lembap_rata2": lembap.mean(),
    }


def bulan_jendela(bulan_mulai, panjang=PANJANG_JENDELA):
    """Daftar bulan (1-12) dalam jendela, boleh menyeberang tahun (misal Nov-Feb)."""
    return [((bulan_mulai - 1 + i) % 12) + 1 for i in range(panjang)]


def klimatologi(df_bulanan):
    """Rata-rata bulanan 1993-2020 per provinsi (iklim 'normal')."""
    return (df_bulanan.groupby(["Provinsi", "Bulan"], as_index=False)
            [["Curah_hujan_mm", "Suhu", "Kelembapan"]].mean())


def window_features(df_bulanan, provinsi, tahun, bulan_mulai, panjang=PANJANG_JENDELA, klim=None):
    """Fitur jendela tanam untuk produksi tahun `tahun` dengan tanam mulai `bulan_mulai`.

    Jendela yang menyeberang tahun (misal mulai Nov) dianggap ditanam di tahun sebelumnya
    dan dipanen di tahun `tahun` (pola MT1). Bulan yang datanya tidak tersedia
    (sebelum 1993) diisi rata-rata bulanan provinsi (klimatologi).
    """
    bulan = bulan_jendela(bulan_mulai, panjang)
    nyeberang = bulan_mulai + panjang - 1 > 12
    sub = df_bulanan[df_bulanan.Provinsi == provinsi].set_index(["Tahun", "Bulan"])
    if klim is None:
        klim = klimatologi(df_bulanan)
    kp = klim[klim.Provinsi == provinsi].set_index("Bulan")
    h, s, l = [], [], []
    for b in bulan:
        th = tahun - 1 if (nyeberang and b >= bulan_mulai) else tahun
        if (th, b) in sub.index:
            row = sub.loc[(th, b)]
        else:
            row = kp.loc[b]
        h.append(row["Curah_hujan_mm"]); s.append(row["Suhu"]); l.append(row["Kelembapan"])
    return ringkas_jendela(h, s, l)


def iklim_skenario(df_bulanan, provinsi, skenario="Rata-rata", tahun_iklim=None):
    """Deret iklim 12 bulan per provinsi menurut skenario.

    Rata-rata  : rata-rata bulanan 1993-2020
    Basah      : persentil 80 curah hujan tiap bulan (suhu & kelembapan rata-rata)
    Kering     : persentil 20 curah hujan tiap bulan (suhu & kelembapan rata-rata)
    Tahun      : iklim bulanan aktual tahun `tahun_iklim`
    """
    sub = df_bulanan[df_bulanan.Provinsi == provinsi]
    if skenario == "Tahun" and tahun_iklim is not None:
        out = sub[sub.Tahun == tahun_iklim].set_index("Bulan")[["Curah_hujan_mm", "Suhu", "Kelembapan"]]
        return out.sort_index()
    g = sub.groupby("Bulan")
    out = g[["Curah_hujan_mm", "Suhu", "Kelembapan"]].mean()
    if skenario == "Basah":
        out["Curah_hujan_mm"] = g["Curah_hujan_mm"].quantile(0.8)
    elif skenario == "Kering":
        out["Curah_hujan_mm"] = g["Curah_hujan_mm"].quantile(0.2)
    return out.sort_index()


def fitur_dari_iklim(iklim12, bulan_mulai, faktor_hujan=1.0, tambah_suhu=0.0, panjang=PANJANG_JENDELA):
    """Fitur jendela dari deret iklim 12 bulan (siklik), dengan penyesuaian manual opsional."""
    bulan = bulan_jendela(bulan_mulai, panjang)
    w = iklim12.loc[bulan]
    return ringkas_jendela(w["Curah_hujan_mm"].values * faktor_hujan,
                           w["Suhu"].values + tambah_suhu,
                           w["Kelembapan"].values)


def bulan_cukup_air(iklim12, bulan_mulai, faktor_hujan=1.0, panjang=PANJANG_JENDELA):
    """Jumlah bulan dalam jendela yang curah hujannya >= acuan kebutuhan air padi sawah."""
    w = iklim12.loc[bulan_jendela(bulan_mulai, panjang)]
    return int((w["Curah_hujan_mm"].values * faktor_hujan >= KEBUTUHAN_AIR_MM).sum())


def tabel_12_bulan(iklim12, provinsi, tahun, kolom, faktor_hujan=1.0, tambah_suhu=0.0, lag=None):
    """Susun 12 baris input model (satu per bulan mulai tanam) untuk satu provinsi."""
    rows = []
    for m in range(1, 13):
        f = fitur_dari_iklim(iklim12, m, faktor_hujan, tambah_suhu)
        f.update(Provinsi=provinsi, Tahun=int(tahun), post2018=int(tahun >= 2018))
        if lag is not None:
            f["Prod_lag1"] = float(lag)
        rows.append(f)
    return pd.DataFrame(rows)[kolom]


def nama_periode(bulan_mulai, panjang=PANJANG_JENDELA):
    """Contoh: 10 -> 'Okt-Jan' (bulan tanam s.d. perkiraan bulan panen)."""
    b = bulan_jendela(bulan_mulai, panjang)
    return f"{NAMA_BULAN[b[0] - 1]}-{NAMA_BULAN[b[-1] - 1]}"


def label_musim(bulan_mulai):
    """MT1 = musim hujan (tanam Okt-Mar), MT2 = musim kemarau (tanam Apr-Sep)."""
    return "MT1 (Okt-Mar)" if bulan_mulai in (10, 11, 12, 1, 2, 3) else "MT2 (Apr-Sep)"
