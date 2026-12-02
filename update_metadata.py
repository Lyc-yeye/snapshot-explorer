"""Refresh public TNG/Illustris metadata; never access account-only catalogs."""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

import requests

ROOT=Path(__file__).parent


class SnapshotTable(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active=False
        self.rows=[]
        self.row=None
        self.cell=None

    def handle_starttag(self,tag,attrs):
        if tag=='table' and dict(attrs).get('id')=='snaptable':self.active=True
        if self.active and tag=='tr':self.row=[]
        if self.active and tag=='td':self.cell=''

    def handle_data(self,data):
        if self.cell is not None:self.cell+=data

    def handle_endtag(self,tag):
        if self.active and tag=='td' and self.cell is not None:
            self.row.append(self.cell.strip());self.cell=None
        if self.active and tag=='tr' and self.row:
            self.rows.append(self.row);self.row=None
        if tag=='table':self.active=False


def fetch(run):
    url=f'https://www.tng-project.org/data/downloads/{run}/'
    response=requests.get(url,timeout=(10,45));response.raise_for_status()
    parser=SnapshotTable();parser.feed(response.text)
    if not parser.rows:raise ValueError(f'{run}: no public snapshot table')
    rows=[]
    for row in parser.rows:
        rows.append(dict(snapshot=int(row[0]),redshift=float(row[1]),age_gyr=float(row[2]),lookback_gyr=float(row[3])))
    stamp=datetime.now(timezone.utc).strftime('%Y-%m-%d UTC')
    return run,dict(family='TNG',source=url,catalog_url=url,snapshot_url=url,snapshots=rows,
                    note=f'官方公开网页快照表，采集于 {stamp}；红移/时间为网页显示精度。实际数据访问需要本人账号。')


def main():
    response=requests.get('https://www.tng-project.org/data/',timeout=(10,45));response.raise_for_status()
    runs=list(dict.fromkeys(re.findall(r'/data/downloads/([A-Za-z0-9_-]+)/',response.text)))
    if not runs:raise ValueError('Official overview returned no simulation links')
    catalog=json.loads((ROOT/'catalog.json').read_text(encoding='utf8'))
    with ThreadPoolExecutor(max_workers=4) as pool:
        for run,entry in pool.map(fetch,runs):
            # Keep more detailed original public counts if snapshot epochs agree.
            previous={r['snapshot']:r for r in catalog.get(run,{}).get('snapshots',[])}
            for row in entry['snapshots']:
                old=previous.get(row['snapshot'],{})
                if old.get('redshift')==row['redshift']:
                    row.update({k:v for k,v in old.items() if k not in row})
            catalog[run]=entry
            print(run,len(entry['snapshots']),flush=True)
    target=ROOT/'catalog.json'
    temporary=target.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf8')
    temporary.replace(target)
    print('Updated public run tables:',len(runs),flush=True)


if __name__=='__main__':main()
