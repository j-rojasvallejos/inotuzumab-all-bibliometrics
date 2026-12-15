"""Rebuild the corpus summaries from a local Web of Science Excel export.

Python 3.10+, standard library only. Run from the repository root:
    python rebuild.py path/to/export.xlsx --output rebuilt
    python rebuild.py path/to/export.xlsx --references path/to/references.txt --output full

The input workbook stays local. No external services or network calls are used.
"""
from __future__ import annotations

import argparse
import csv
import re
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent

# Explicit abbreviations among the authors retained in the published table.
# Do not generalize initials or merge all names that share a surname.
AUTHOR_GROUPS = {
    'Kantarjian': ('HM', 'H'), 'Jabbour': ('EJ', 'E'), "O'Brien": ('SM', 'S'),
    'Vandendries': ('ER', 'E'), 'Advani': ('AS', 'A'), 'Stelljes': ('M',),
    'Ravandi': ('F',), 'Stock': ('W',), 'DeAngelo': ('DJ',), 'Jain': ('N',),
    'Short': ('NJ', 'N'), 'Kebriaei': ('P',), 'Garris': ('RS', 'R'),
    'Kadia': ('TM', 'T'), 'Sasaki': ('K',), 'Liedtke': ('M',), 'Gökbuget': ('N',)
}
JOURNALS = ['Molecular Cancer Therapeutics','Clinical Cancer Research',
            'Journal of Clinical Oncology','Blood','Cancer','Blood Advances',
            'Gynecologic Oncology','Leukemia','British Journal of Haematology',
            'Journal of Pharmaceutical and Biomedical Analysis','Haematologica',
            'Investigational New Drugs','Pediatric Blood & Cancer','Lancet Oncology']
INSTITUTIONS = ['Univ Texas MD Anderson Canc Ctr','Dana Farber Canc Inst',
                'Pfizer Inc','Cleveland Clin','Genentech Inc','Univ Chicago','NCI',
                'Univ Washington','Sarah Cannon Res Inst','ImmunoGen Inc',
                'Ohio State Univ','Mem Sloan Kettering Canc Ctr']

def norm(text):
    return unicodedata.normalize('NFC',text.strip()).casefold()

def read_excel(path):
    """Read cached cell values in the first sheet of a Strict or standard XLSX."""
    with ZipFile(path) as archive:
        strings = []
        if 'xl/sharedStrings.xml' in archive.namelist():
            strings = [''.join(t.text or '' for t in s.iterfind('.//{*}t'))
                       for s in ET.fromstring(archive.read('xl/sharedStrings.xml'))]
        data = ET.fromstring(archive.read('xl/worksheets/sheet1.xml')).find('{*}sheetData')
        raw = []
        for row in data:
            values = {}
            for c in row.findall('{*}c'):
                col = re.sub('[0-9]', '', c.attrib['r'])
                value = c.findtext('{*}v', '')
                if c.get('t') == 's' and value:
                    value = strings[int(value)]
                if c.get('t') == 'inlineStr':
                    value = ''.join(t.text or '' for t in c.iterfind('.//{*}t'))
                values[col] = value.strip()
            if any(values.values()):
                raw.append(values)
    cols = {label:col for col,label in raw[0].items()}
    labels = dict(ut='UT (Unique WOS ID)',authors='Authors',journal='Source Title',
                  cites='Times Cited, WoS Core',cats='WoS Categories',addresses='Addresses',
                  year='Publication Year',early='Early Access Date',date='Date of Export',
                  title='Article Title',doi='DOI')
    return [{k:row.get(cols[label],'') for k,label in labels.items()} for row in raw[1:]]

def affiliation_sets(addresses):
    orgs, countries = set(), set()
    for address in re.sub(r'\[.*?\]', '', addresses).split(';'):
        if not address.strip():
            continue
        parts = [x.strip() for x in address.split(',')]
        orgs.add(norm(parts[0]))
        last = parts[-1]
        if re.search(r'(?:^| )USA$', last):
            last='USA'
        if last=='Peoples R China':
            last="People's R China"
        countries.add(last)
    return orgs, countries

def write_csv(path, header, records):
    with path.open('w',encoding='utf-8',newline='') as handle:
        out=csv.writer(handle,lineterminator='\n')
        out.writerow(header)
        out.writerows(records)

def require(test, reason):
    if not test:
        raise ValueError(reason)

def network_tables(rows, references, output):
    """Aggregate direct citation links between distinct eligible entities."""
    membership = {}
    for r in rows:
        journal = norm(r['journal'])
        _, countries = affiliation_sets(r['addresses'])
        membership[r['ut']] = ({journal}, countries)
    eligible = [{k for k,n in Counter(key for v in membership.values()
                for key in v[i]).items() if n >= 5} for i in (0,1)]
    if references is not None:
        with references.open(encoding="utf-8-sig",newline='') as f:
            source = list(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE))
        refs = {r['UT']:r['CR'] for r in source if r['UT'] in membership}
        require(set(refs)==set(membership), 'Missing reference fields for some records.')
        doi = {norm(r['doi']):r['ut'] for r in rows if r['doi']}
        links = {(u, doi[d]) for u,cr in refs.items()
                 for d in re.findall(r'10\.\d{4,9}/[^\s,\];]+',cr.lower()) if d in doi}
        require(len(links)==735, 'Citation links differ from the archived input.')
    totals=[]
    for i,level in enumerate(('journals','countries')):
        name=f'links_{level}.csv'
        edges=Counter()
        if references is None:
            with (ROOT/'networks'/name).open(encoding='utf-8') as f:
                for r in csv.DictReader(f):
                    edges[r['entity_1'],r['entity_2']]=int(r['weight'])
        else:
            for src,dst in links:
                for a in membership[src][i] & eligible[i]:
                    for b in membership[dst][i] & eligible[i]:
                        if a!=b:
                            edges[tuple(sorted((a,b)))]+=1
        tls=Counter()
        for (a,b),weight in edges.items():
            require(a in eligible[i] and b in eligible[i] and a<b and weight>0,'Invalid edge.')
            tls[a]+=weight
            tls[b]+=weight
        totals.append(tls)
        write_csv(output/name,['entity_1','entity_2','weight'],
                  [[a,b,w] for (a,b),w in sorted(edges.items())])
    return totals

def rebuild(book, output, references=None):
    require(output.resolve() != (ROOT/'derived_tables').resolve(), 'Use a separate output folder.')
    rows=read_excel(book)
    with (ROOT/'record_identifiers.csv').open(encoding='utf-8-sig') as f:
        identifiers={r['WoS_accession_number'] for r in csv.DictReader(f)}
    require(len(rows)==len(identifiers)==311 and {r['ut'] for r in rows}==identifiers,
            'Expected the exact 311 distinct accession numbers in record_identifiers.csv.')
    require({r['date'] for r in rows}=={'2025-01-08'}, 'Expected the 8 January 2025 export date.')
    require(all(r['cites'].isdigit() for r in rows), 'Missing or non-integer citation counts.')
    n=len(rows)
    author_labels={norm(f'{name}, {variant}'):f'{name} {variants[0]}'
                   for name,variants in AUTHOR_GROUPS.items() for variant in variants}
    journal_labels={norm(j):j for j in JOURNALS}
    org_labels={norm(o):o for o in INSTITUTIONS}
    authors,journals,orgs,countries=(defaultdict(list) for _ in range(4))
    categories,year_counts,year_cites,first_online=(Counter() for _ in range(4))
    for r in rows:
        c=int(r['cites'])
        akeys={norm(a) for a in r['authors'].split(';')}
        for a in {author_labels[k] for k in akeys if k in author_labels}:
            authors[a].append(c)
        journal=norm(r['journal'])
        journals[journal_labels.get(journal,journal)].append(c)
        categories.update({a.strip() for a in r['cats'].split(';') if a.strip()})
        orgset,countryset=affiliation_sets(r['addresses'])
        for key in orgset:
            orgs[org_labels.get(key,key)].append(c)
        for country in countryset:
            countries[country].append(c)
        year=int(r['year'])
        year_counts[year]+=1
        year_cites[year]+=c
        first_online[int(r['early'][-4:]) if r['early'] else year]+=1
    def rank(groups,limit):
        return sorted(groups, key=lambda k:(-len(groups[k]),-sum(groups[k]),norm(k)))[:limit]
    def share(count):
        return f'{100*count/n:.2f}'
    def h_index(citations):
        return sum(c>=i for i,c in enumerate(sorted(citations,reverse=True),1))
    require(set(rank(journals,14))==set(JOURNALS),'Journal ranking changed.')
    require(set(rank(orgs,12))==set(INSTITUTIONS),'Organization ranking changed.')
    require(len(authors)==17 and min(map(len,authors.values()))>=10,'Inspect author variants.')
    output.mkdir(exist_ok=True,parents=True)
    journal_tls,tls=network_tables(rows,references,output)
    write_csv(output/'Table2_authors.csv',['Rank','Author','Records','Citations','Share (%)','Corpus h'],
              [[i,k,len(authors[k]),sum(authors[k]),share(len(authors[k])),h_index(authors[k])]
               for i,k in enumerate(rank(authors,17),1)])
    write_csv(output/'Table3_journals.csv',['Rank','Journal','Records','Citations','Share (%)','TLS'],
              [[i,k,len(journals[k]),sum(journals[k]),share(len(journals[k])),journal_tls[norm(k)]]
               for i,k in enumerate(rank(journals,14),1)])
    write_csv(output/'Table4_WoS_categories.csv',['R','Web of Science category','Record count','% of 311'],
              [[i,k,categories[k],share(categories[k])]
               for i,k in enumerate(sorted(categories,key=lambda k:(-categories[k],norm(k)))[:10],1)])
    write_csv(output/'Table5_organizations.csv',['R','Organization','Home country','Papers','Citations'],
              [[i,k,'United States',len(orgs[k]),sum(orgs[k])] for i,k in enumerate(rank(orgs,12),1)])
    write_csv(output/'Table6_countries.csv',['R','Country','Documents','Citations','Total link strength'],
              [[i,k,len(countries[k]),sum(countries[k]),tls[k]] for i,k in enumerate(rank(countries,10),1)])
    write_csv(output/'Annual_series.csv',['year','articles_by_first_online_year','articles_by_publication_year','WoS_Core_citations_by_publication_year'],
              [[y,first_online[y],year_counts[y],year_cites[y]] for y in range(2010,2025)])
    bounds=[(200,float('inf'),'>= 200 citations'),(150,200,'150-199 citations'),(100,150,'100-149 citations'),
            (50,100,'50-99 citations'),(0,50,'< 50 citations')]
    strata=[]
    for lo,hi,label in bounds:
        size=sum(lo<=int(r['cites'])<hi for r in rows)
        strata.append([label,size,share(size)+'%'])
    write_csv(output/'Table1_citation_distribution.csv',['Number of citations','Number of articles','% of articles (n = 311)'],
              strata+[['Total',n,'100.00%']])
    with (ROOT/'derived_tables'/'Table7_most_cited.csv').open(encoding='utf-8-sig') as f:
        cited=list(csv.reader(f))[1:]
    top=sorted(rows,key=lambda r:-int(r['cites']))[:10]
    require(len(cited)==10 and all((a[3],a[5],a[6])==(b['journal'],b['year'],b['cites'])
                                   for a,b in zip(cited,top)), 'Review the top ten against Table 7.')
    print(f'{n} records, {sum(year_cites.values())} citations. Table 7 journal, year and count checked.')
    return output

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('xlsx',type=Path)
    parser.add_argument('--output',type=Path,default=Path('rebuilt'))
    parser.add_argument('--references',type=Path,help='14 January tab-delimited WoS export with CR fields')
    args=parser.parse_args()
    rebuild(args.xlsx,args.output,args.references)
