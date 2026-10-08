"""Optional refresh; normal runs use the bundled, hashed offline snapshot."""
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
import hashlib
import json

RAW = Path(__file__).resolve().parent / 'system_data' / 'raw'
QUERY = {'api_key': 'DEMO_KEY', 'frequency': 'hourly', 'data[0]': 'value',
         'facets[respondent][]': 'ISNE', 'facets[type][]': 'D',
         'start': '2026-01-23T05', 'end': '2026-02-11T05',
         'sort[0][column]': 'period', 'sort[0][direction]': 'asc', 'length': 5000}
SOURCES = {
    'eia_load.json': 'https://api.eia.gov/v2/electricity/rto/region-data/data/?' + urlencode(QUERY),
    'noaa_lcd_2026.csv': 'https://www.ncei.noaa.gov/oa/local-climatological-data/v2/access/2026/LCD_USW00014739_2026.csv',
    'recs_january_total.pdf': 'https://www.eia.gov/consumption/residential/data/2020/c%26e/pdf/CE8.1.M.2020.TotalSiteElectricityConsumption.pdf',
    'recs_january_heating.pdf': 'https://www.eia.gov/consumption/residential/data/2020/c%26e/pdf/CE8.2.M.2020.TotalSpaceHeatingElectricityConsumption.pdf',
}


def refresh(names=None):
    RAW.mkdir(parents=True, exist_ok=True)
    for name in names or SOURCES:
        data = urlopen(Request(SOURCES[name], headers={'User-Agent': 'ColdSnapCourseDemo/1.0'}), timeout=60).read()
        if name.endswith('.pdf') and not data.startswith(b'%PDF'):
            raise ValueError('Source returned non-PDF content')
        if name.endswith('.json'):
            json.loads(data)
        (RAW / name).write_bytes(data)
    manifest = {name: {'url': url, 'sha256': hashlib.sha256((RAW / name).read_bytes()).hexdigest(),
                       'bytes': (RAW / name).stat().st_size} for name, url in SOURCES.items()}
    (RAW.parent / 'source_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')


if __name__ == '__main__':
    refresh()
