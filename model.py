"""VIIRS monthly screening, district radiance, and descriptive linear trend."""
import argparse
import csv
import math
from pathlib import Path
from statistics import linear_regression, mean

COLLECTION = 'NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG'
CRS = 'EPSG:4326'
GRID = [0.0041666667, 0, -180.00208525335, 0, -0.0041666667, 75.00208393335001]
DISTRICTS = {'3313': 'Karanganyar', '3314': 'Sragen'}
YEARS = range(2014, 2027)
CUTOFF = 95


def choose(coverage):
    return min((m for m, pct in coverage.items() if pct >= CUTOFF),
               key=lambda m: (-coverage[m], m), default=None)


def summarize(observed, valid, land, weighted):
    if not (all(map(math.isfinite, (observed, valid, land, weighted)))
            and land > 0 and 0 <= valid <= observed + 3 and 0 <= observed <= land + 3):
        raise ValueError('Invalid area partition or radiance sum')
    pct_obs, pct_rad = (min(100, 100 * a / land) for a in (observed, valid))
    return pct_obs, pct_rad, weighted / valid if pct_rad >= CUTOFF else None


def trend(points):
    years, values = zip(*points)
    if len(set(years)) != len(years):
        raise ValueError('Duplicate year in trend fit')
    center = years[0]
    x = [y - center for y in years]
    fit = linear_regression(x, values)
    rss = sum((v - (fit.intercept + fit.slope * dx)) ** 2 for dx, v in zip(x, values))
    sst = sum((v - mean(values)) ** 2 for v in values)
    return dict(n=len(points), first_year=center, last_year=years[-1],
                intercept_at_first_year=fit.intercept, slope_per_year=fit.slope,
                r2=1 - rss / sst if sst else None)


def read_table(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write_table(path, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def fit_table(rows):
    out = []
    for b, name in DISTRICTS.items():
        by_year = {}
        for r in rows:
            if r['bps'] != b or r['seri'] != 'mei_tetap':
                continue
            year = int(r['tahun'])
            if (year not in YEARS or year in by_year or r['bulan'] != f'{year}-05'
                    or r['status'] != 'lolos' or r['avg_rad_nw_cm2_sr'] in ('', None)):
                raise ValueError(f'Invalid fixed-May observation: {b} {year}')
            value = float(r['avg_rad_nw_cm2_sr'])
            if not math.isfinite(value):
                raise ValueError(f'Invalid radiance: {b} {year}')
            by_year[year] = value
        missing = sorted(set(YEARS) - by_year.keys())
        if missing:
            raise ValueError(f'Missing fixed-May observations: {b} {missing}')
        for end in (2025, 2026):
            points = [(y, by_year[y]) for y in YEARS if y <= end]
            out.append(dict(bps=b, wilayah=name, seri='mei_tetap', tahun_akhir_target=end,
                            **trend(points)))
    return out


def extract(project, coverage_rows):
    import ee

    coverage = {(r['bps'], r['bulan']): float(r['pct_valid']) for r in coverage_rows}
    expected = {(b, f'{y}-{m:02}') for b in DISTRICTS for y in YEARS
                for m in range(1, 10 if y == 2026 else 13)}
    if (len(coverage) != len(coverage_rows) or set(coverage) != expected or
            not all(0 <= pct <= 100 for pct in coverage.values())):
        raise ValueError('Unexpected monthly coverage calendar or values')
    ee.Initialize(project=project)
    ee.data.setDeadline(90000)
    # Source of Administrative boundaries: The Global Administrative Unit Layers (GAUL)
    # dataset, implemented by FAO within the CountrySTAT and Agricultural Market
    # Information System (AMIS) projects.
    boundaries = (ee.FeatureCollection('FAO/GAUL/2015/level2')
                  .filter(ee.Filter.eq('ADM0_NAME', 'Indonesia'))
                  .filter(ee.Filter.eq('ADM1_NAME', 'Jawa Tengah')))
    candidates = {b: boundaries.filter(ee.Filter.eq('ADM2_NAME', name))
                  for b, name in DISTRICTS.items()}
    counts = ee.Dictionary({b: fs.size() for b, fs in candidates.items()}).getInfo()
    if counts != {b: 1 for b in DISTRICTS}:
        raise ValueError(f'Unexpected district feature counts: {counts}')
    areas = ee.FeatureCollection([ee.Feature(fs.geometry(10), {'bps': b})
                                 for b, fs in candidates.items()])
    frac = (ee.Image('MODIS/006/MOD44W/2015_01_01').select('water_mask').eq(0).unmask(0).float()
            .reduceResolution(ee.Reducer.mean(), maxPixels=64).reproject(crs=CRS, crsTransform=GRID))
    land = ee.Image.pixelArea().multiply(frac).rename('land')
    rows = []
    for y in YEARS:
        selected: dict[tuple[str, str], str] = {}
        for b in DISTRICTS:
            best = choose({m: p for (code, m), p in coverage.items()
                           if code == b and m.startswith(f'{y}-')})
            may = f'{y}-05'
            if best is None or coverage[b, may] < CUTOFF:
                raise ValueError(f'Missing eligible month: {b} {y}')
            selected[b, 'bulan_terbaik'] = best
            selected[b, 'mei_tetap'] = may
        image = land
        for month in sorted(set(selected.values())):
            tag = month[-2:]
            asset = f'{COLLECTION}/{month.replace("-", "")}01'
            viirs = ee.Image(asset)
            rad = viirs.select('avg_rad')
            obs = viirs.select('cf_cvg').gt(0)
            valid = rad.mask().gt(0).And(obs).unmask(0, False)
            image = image.addBands(land.multiply(obs.unmask(0, False)).rename(f'obs_{tag}'))
            image = image.addBands(land.multiply(valid).rename(f'valid_{tag}'))
            image = image.addBands(land.multiply(rad.updateMask(obs).unmask(0, False)).rename(f'weighted_{tag}'))
        result = (image.reduceRegions(collection=areas, reducer=ee.Reducer.sum(), crs=CRS,
                                      crsTransform=GRID, tileScale=4)
                  .map(lambda f: ee.Feature(None, f.toDictionary())).getInfo()['features'])
        props = {f['properties']['bps']: f['properties'] for f in result}
        if len(result) != 2 or set(props) != set(DISTRICTS):
            raise ValueError(f'Unexpected aggregation keys: {y}')
        for (b, series), month in sorted(selected.items()):
            p, tag = props[b], month[-2:]
            obs, rad, value = summarize(p[f'obs_{tag}'], p[f'valid_{tag}'],
                                        p['land'], p[f'weighted_{tag}'])
            if abs(obs - coverage[b, month]) > 1e-4 or obs < CUTOFF:
                raise ValueError(f'Coverage disagrees with screening: {b} {month}')
            rows.append(dict(bps=b, wilayah=DISTRICTS[b], tahun=y, seri=series, bulan=month,
                             id_citra=f'{month.replace("-", "")}01', pct_observasi=obs,
                             pct_radiansi_valid=rad, avg_rad_nw_cm2_sr=value,
                             status='lolos' if value is not None else 'radiansi_di_bawah_95'))
        print(f'OK {y}', flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', help='Google Cloud project approved for Earth Engine; omit for local trend refit')
    parser.add_argument('--out', type=Path, default=Path('hasil'))
    parser.add_argument('--coverage', type=Path, default=Path('data/cakupan_bulanan.csv'))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    radiance = args.out / 'radiansi.csv'
    if args.project:
        rows = extract(args.project, read_table(args.coverage))
        write_table(radiance, rows)
    else:
        rows = read_table(radiance)
    write_table(args.out / 'tren_mei.csv', fit_table(rows))


if __name__ == '__main__':
    main()
