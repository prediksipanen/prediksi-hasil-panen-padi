# Prediksi Hasil Panen Padi Sumatera

Aplikasi Streamlit untuk memperkirakan **produktivitas padi (ton/ha)** dan **estimasi produksi (ton)** di 8 provinsi Pulau Sumatera, serta merekomendasikan **bulan mulai tanam** berdasarkan prediksi model machine learning.

## Fitur
| Halaman | Isi |
|---|---|
| Beranda | Ringkasan aplikasi, cakupan data, dan akurasi model |
| Prediksi Hasil Panen | Input provinsi, luas lahan, tahun, bulan mulai tanam, dan skenario iklim, lalu dapatkan prediksi produktivitas dan total produksi |
| Rekomendasi Waktu Tanam | Prediksi untuk 12 bulan mulai tanam, 3 bulan terbaik disorot |
| Eksplorasi Data | Grafik interaktif tren produksi, produktivitas, dan iklim bulanan |
| Performa Model | Perbandingan model, aktual vs prediksi, faktor paling berpengaruh |
| Tentang | Sumber data, metode, dan keterbatasan |

## Model
- Algoritma terbaik: **Extra Trees Regressor** (hasil tuning Optuna), dipilih dari 8 algoritma, 3 hasil tuning, dan 1 ensemble.
- Validasi GroupKFold per tahun: R² 0,909, MAE 0,107 ton/ha, MAPE 2,56%.
- Fitur: provinsi, tren tahun, penanda periode 2018+, dan 8 fitur iklim jendela tanam 4 bulan.

## Menjalankan secara lokal

### Windows (paling mudah)
1. Pastikan **Python 3.12** sudah terpasang (centang *Add python.exe to PATH* saat instalasi).
2. Klik dua kali **`setup.bat`**: membuat virtual environment `.venv` dan menginstall semua library di `requirements.txt` (sekali saja, butuh internet, sekitar 2-5 menit).
3. Klik dua kali **`run.bat`**: aplikasi menyala dan browser terbuka di `http://localhost:8501`. Tekan `Ctrl+C` di jendela hitam untuk berhenti.

`run.bat` otomatis menjalankan `setup.bat` jika belum pernah di-setup. Jika port 8501 sedang dipakai, jalankan dari Command Prompt: `run.bat 8502`.

### Manual (Windows/macOS/Linux)
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Struktur
```
streamlit_app.py        # titik masuk aplikasi + navigasi
halaman.py              # isi 6 halaman
utils.py                # pemuatan model/data, gaya tampilan, grafik
fitur.py                # perhitungan fitur jendela tanam (sama dengan notebook training)
assets/                 # model terlatih, metadata, dan data pendukung
.streamlit/config.toml  # tema warna
```

## Sumber data
- Kaggle: *Dataset Tanaman Padi Sumatera, Indonesia* (1993-2020), produksi dan luas panen.
- NASA POWER: curah hujan, suhu, dan kelembapan bulanan 1993-2020.

## Catatan
Prediksi adalah estimasi model untuk membantu perencanaan, bukan jaminan hasil panen. Data produksi bersifat tahunan per provinsi, sehingga rekomendasi waktu tanam merupakan estimasi berbasis skenario.
