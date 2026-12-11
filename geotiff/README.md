# GeoTIFF VIIRS — Mei 2014–2026

Tiga belas GeoTIFF, satu untuk bulan Mei setiap tahun, sesuai bulan sumber regresi seri `mei_tetap`. Ini **bukan** komposit tahunan atau mosaik bulan terbaik.

- **Cakupan:** satu jendela persegi panjang tetap yang meliputi Karanganyar, Sragen, dan area sekitarnya. Bukan hasil potong batas administratif. Tidak ada geometri atau mask GAUL; pembatasan daratan dan pembobotan yang dipakai pada regresi tidak diterapkan pada GeoTIFF ini.
- **Nilai:** `avg_rad` Float32, satu band, nW/cm²/sr. Hanya piksel dengan `cf_cvg > 0` dan `avg_rad` valid; NoData `−9999`, bukan nol. Nilai nol dan negatif yang valid dipertahankan.
- **Grid:** EPSG:4326, 131 × 142 piksel, sejajar dengan grid asli VIIRS (sekitar 15 detik busur). [Manifest](manifest.csv) memuat ID citra, batas grid, jumlah piksel valid, dan SHA-256 setiap berkas.
- **Sumber:** [VIIRS DNB Monthly V1 VCMSLCFG](https://developers.google.com/earth-engine/datasets/catalog/NOAA_VIIRS_DNB_MONTHLY_V1_VCMSLCFG) melalui Earth Engine. Lihat *Terms of Use* katalog untuk status domain publik.
