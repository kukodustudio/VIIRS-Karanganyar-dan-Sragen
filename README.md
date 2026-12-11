# VIIRS Karanganyar dan Sragen

Analisis deskriptif radiansi cahaya malam, 2014–2026. Inventaris 2026 hanya Januari–September; model tren memakai **Mei** di setiap tahun, termasuk 2026.

## Hasil

| Kabupaten | Tren Mei 2014–2026 (nW/cm²/sr per tahun) | R² | n |
|---|---:|---:|---:|
| Karanganyar | +0,207 | 0,973 | 13 |
| Sragen | +0,184 | 0,974 | 13 |

Tanpa 2026, kemiringannya +0,208 dan +0,181. Ini tren linear deskriptif, bukan prakiraan, uji perbedaan tren, atau ukuran pertumbuhan ekonomi. R² mengukur kecocokan pada data yang dipakai untuk model, bukan akurasi di luar sampel.

- [Koefisien tren dan sensitivitas tanpa 2026](hasil/tren_mei.csv)
- [Radiansi bulan terbaik dan Mei tetap](hasil/radiansi.csv): 26 kabupaten–tahun per seri (52 baris; 12 observasi bulan yang sama muncul di kedua seri).
- [Cakupan bulanan yang dipakai untuk seleksi](data/cakupan_bulanan.csv): 306 kabupaten–bulan.

## Metode

1. Gunakan komposit bulanan `VCMSLCFG` dari NOAA VIIRS DNB.[1] Untuk screening, hitung persentase luas daratan dengan `cf_cvg > 0`, mengikuti indikator World Bank; pembobotan berdasarkan luas dan fraksi daratan adalah adaptasi proyek.[2] Persentase ini bukan proporsi waktu bebas awan.
2. Pilih bulan dengan cakupan tertinggi di setiap kabupaten–tahun dari kandidat ≥95%; jika seri, pilih bulan paling awal. Hitung rerata `avg_rad` berbobot luas daratan pada grid native, dengan `cf_cvg > 0` dan mask `avg_rad` sama-sama aktif. Radiansi hanya dilaporkan jika cakupannya sendiri ≥95%. Gunakan batas tetap GAUL 2015 dan mask daratan MOD44W 2015.[3]
3. Tampilkan seri bulan terbaik, tetapi jangan memakainya sebagai komposit tahunan atau untuk membandingkan tren antarmusim. Untuk regresi OLS `radiansi ~ tahun − 2014` per kabupaten, pakai bulan kalender yang konsisten. Mei adalah bulan paling awal yang lolos screening di kedua kabupaten pada seluruh tahun; seluruh radiansi Mei juga lolos ambang 95%.

## Reproduksi

Python 3.10+; tidak perlu Earth Engine untuk mengestimasi ulang tren dari CSV agregat:

```sh
python -m unittest -v
python model.py
```

Untuk mengulang ekstraksi atas bulan yang dipilih dari tabel screening yang disediakan, gunakan `earthengine-api` (diuji dengan 1.7.56), kredensial lokal dan Cloud Project Earth Engine yang memiliki akses ke sumber:

```sh
python model.py --project PROJECT_ID --out hasil_ulangan
```

Repo memuat kode dan statistik agregat VIIRS tingkat kabupaten, tanpa raster, geometri GAUL, atau kredensial. Batas GAUL 2015 dipertahankan untuk konsistensi dengan screening; katalog menandainya sebagai versi lama.[3]

Source of Administrative boundaries: The Global Administrative Unit Layers (GAUL) dataset, implemented by FAO within the CountrySTAT and Agricultural Market Information System (AMIS) projects.

## Sources

[1] https://developers.google.com/earth-engine/datasets/catalog/NOAA_VIIRS_DNB_MONTHLY_V1_VCMSLCFG
[2] https://worldbank.github.io/pacific-observatory/ntl/ch3_dq.html
[3] https://developers.google.com/earth-engine/datasets/catalog/FAO_GAUL_2015_level2
