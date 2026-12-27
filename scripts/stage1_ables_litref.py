# -*- coding: utf-8 -*-
"""Write stage 1 literature-search record, reference verification record, and copy official docs."""
import json, shutil, hashlib
from pathlib import Path

BASE = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_ables')
CACHE = BASE / '_cache'
OUT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-血铅监测测量审计')
OCACHE = OUT / '_cache'
OCACHE.mkdir(parents=True, exist_ok=True)

# copy official documents and extracts
for fn in ['ables_data_submission_2024.pdf', 'ables_2008_annual_report.pdf', 'ables_2020_2021_lead_report.pdf',
           'ables_federal_register_2024.pdf', 'cdc_trends_workplace_lead.html', 'mmwr_1994_2012.html',
           'mmwr_1994_2012.txt', 'ables_data_submission_2024.txt', 'ables_federal_register_2024.txt',
           'official_docs_meta.json', 'jomt_doaj.json', 'ijomeh_doaj.json', 'medicine_doaj.json',
           'jomt_selfcite_crossref_raw.json', 'jomt_selfcite_epmc.json', 'workbook_meta.json']:
    p = CACHE / fn
    if p.exists():
        shutil.copy2(p, OCACHE / fn)

# exact excerpt from MMWR 2016 page fetched 2026-12-27 via web_fetch (official CDC page)
excerpt = """Source: https://www.cdc.gov/mmwr/volumes/63/wr/mm6355a5.htm
Retrieved: 2026-12-27 via web_fetch (HTTP 200). Exact sentences copied from the CDC page.
Title: Elevated Blood Lead Levels Among Employed Adults — United States, 1994–2013
MMWR Morb Mortal Wkly Rep 2016;63(55):59–65. DOI: 10.15585/mmwr.mm6355a5

"Prevalence rates of adults with BLLs ≥25 μg/dL are available since 1994. Beginning in 2002, state ABLES programs reported individual BLL laboratory test results and state of residence. Formerly, state resident and nonresident data could not be separated. When an adult has multiple blood lead tests in a given year, only the highest BLL for that adult in that year is counted. Prevalence rates of BLLs ≥10 μg/dL are available for 2010 forward."

"Although federal funding for state ABLES programs was discontinued in September 2013, a total of 30 states continue to collaborate with NIOSH (down from a peak of 41 states) to provide data. In August 2015, funding to support adult BLL surveillance was resumed at a reduced level."

"In 2013, a total of 30 states submitted data on 5,504 adults with BLLs ≥25 μg/dL, and 29 states submitted data on 20,880 adults with BLLs ≥10 μg/dL (Table 1)."

"Overall, the national prevalence rate of BLLs ≥10 μg/dL declined from 26.6 adults per 100,000 employed in 2010 (among 37 states) to 20.4 in 2013 (among 29 reporting states)."

"Cases meet the publication criteria if the employed adult (aged ≥ 16 years) had a venous BLL ≥25 μg/dL during 1994–2013 or a venous BLL ≥10 μg/dL during 2010–2013. When an adult had multiple blood lead tests in a given year, only the highest BLL for that adult in that year was counted."

"Information is provided by geographic division and reporting state, for 'all cases' reported by a state (these include cases among adult residents in the reporting state plus cases identified by the reporting state but occurring among persons who reside in another state) and 'state-residents' only, by exposure source, for BLLs ≥10 μg/dL (definition of elevated BLL from 2009 until 2014) ... and for BLLs ≥25 μg/dL (previous definition of elevated BLL)."
"""
(OCACHE / 'mmwr_2016_2013_excerpt.txt').write_text(excerpt, encoding='utf-8')

# exact excerpt from CDC programs page fetched 2026-12-27
prog_excerpt = """Source: https://www.cdc.gov/niosh/lead/programs/ (fetched 2026-12-27 via web_fetch, HTTP 200)
"Any state can participate - currently, 37 states contribute data."
"Each year, participating states submit: All blood lead levels (BLLs); Workplace data; Demographic information."
"Data submission to the ABLES Program is voluntary and completed through data sharing agreements with state agencies or their bona fide agents." (Federal Register 2024-11589, cached)
"""
(OCACHE / 'cdc_programs_excerpt.txt').write_text(prog_excerpt, encoding='utf-8')
# exact excerpt from CDC trends page cached
import re
html = (CACHE / 'cdc_trends_workplace_lead.html').read_text(encoding='utf-8', errors='replace')
t = re.sub(r'<script.*?</script>', ' ', html, flags=re.S)
t = re.sub(r'<style.*?</style>', ' ', t, flags=re.S)
t = re.sub(r'<[^>]+>', ' ', t)
t = re.sub(r'\s+', ' ', t)
for sentence in ['In 2011, the case definition for elevated BLL was reduced from 25', 'The data from the visuals below are available in an Excel workbook', 'Among adults with known lead exposures and blood lead levels of 10']:
    i = t.find(sentence)
    if i >= 0:
        (OCACHE / 'cdc_trends_excerpt.txt').open('a', encoding='utf-8').write(t[i:i+700] + '\n\n')
(OCACHE / 'cdc_trends_excerpt.txt').open('a', encoding='utf-8').write('Source: https://www.cdc.gov/niosh/lead/data/index.html (cached 2026-12-27, HTTP 200)\n')

lit = {
    'stage': '阶段1-B-血铅监测测量审计',
    'date': '2026-12-27',
    'purpose': 'Formal novelty search for ABLES 2010-2024 measurement audit',
    'queries': [
        {'source': 'PubMed', 'query': '"Adult Blood Lead Epidemiology and Surveillance" OR ABLES blood lead', 'results': 52, 'notes': 'Top 20 screened; historical MMWR surveillance reports and Egan 2019; no 2010-2024 national coverage audit found.'},
        {'source': 'PubMed', 'query': '("blood lead" OR "blood lead level") AND (surveillance OR ABLES) AND (state OR states OR national) AND 2010:2024[dp]', 'results': 752, 'notes': 'Top 20 screened; dominated by NHANES, childhood lead, Flint; no ABLES coverage audit.'},
        {'source': 'PubMed', 'query': 'Abasilim blood lead Illinois 2016 2023 ABLES', 'results': 1, 'notes': 'Abasilim 2025 AJIM state-level Illinois linkage study.'},
        {'source': 'Semantic Scholar', 'query': 'Adult Blood Lead Epidemiology and Surveillance ABLES', 'results': 146, 'notes': 'Top 20 screened; ABLES annual progress reports 2012/2013/2016 and MMWR series; no 2010-2024 coverage audit.'},
        {'source': 'Semantic Scholar', 'query': 'blood lead surveillance data quality state participation adult', 'results': 447, 'notes': 'Top 20 screened; Egan 2019, Baser 1992, MMWR series; no 2024 coverage audit.'},
        {'source': 'Google Scholar', 'query': '"Adult Blood Lead Epidemiology and Surveillance" 2010 2024 state participation', 'results': 1, 'notes': 'Returned 1994 ABLES report only; tool truncated/time limited.'},
        {'source': 'Google Scholar', 'query': 'ABLES blood lead surveillance state participation 2010 2024', 'results': 10, 'notes': 'Michigan 2023/2024/2025 annual reports, Abasilim 2025, PLEA 2024, Alarcon 2016.'},
        {'source': 'Google Scholar', 'query': '"blood lead" surveillance ABLES 2024 states', 'results': 10, 'notes': 'Michigan annual reports, Abasilim 2025, PLEA 2024, childhood surveillance; no national 2010-2024 coverage audit.'},
        {'source': 'CNKI', 'query': '成人血铅监测', 'search_type': '主题', 'results': 0, 'notes': 'No records.'},
        {'source': 'CNKI', 'query': '血铅监测', 'search_type': '主题', 'results': 20, 'notes': 'Top 20: Chinese occupational health examinations, lead battery workers, children blood lead; no US ABLES national audit.'},
        {'source': 'CNKI', 'query': '职业性铅中毒', 'search_type': '主题', 'results': 20, 'notes': 'Top 20: clinical/biomarker/occupational disease diagnosis studies; no US ABLES surveillance audit.'},
        {'source': 'OpenAlex', 'query': 'Adult Blood Lead Epidemiology and Surveillance ABLES blood lead state participation', 'results': None, 'status': 'rate limited', 'notes': 'paper_search returned retry after 47,697 s; direct API timed out; second paper_search returned retry after 47,356 s. No OpenAlex result; absence not claimed.'},
        {'source': 'OpenAlex', 'query': 'elevated blood lead levels employed adults ABLES surveillance', 'results': None, 'status': 'rate limited', 'notes': 'Same retry-after window; no result.'},
    ],
    'closest_works': [
        {'citation': 'Alarcon WA. Elevated Blood Lead Levels Among Employed Adults — United States, 1994–2013. MMWR Morb Mortal Wkly Rep. 2016;63(55):59–65.', 'doi': '10.15585/mmwr.mm6355a5', 'relation': 'National ABLES series 1994–2013; closest benchmark for national counts/rates and 2010–2013 start-year definition.'},
        {'citation': 'Abasilim C, Shannon B, Madigan D, Friedman LS. Medical Surveillance of Occupational Lead Exposure Using the EPA’s Toxics Release Inventory and Adult Blood Lead Epidemiology and Surveillance Program: Illinois, 2016–2023. Am J Ind Med. 2025;68(8):688–697.', 'doi': '10.1002/ajim.23738', 'relation': 'State-level ABLES linkage in Illinois; does not audit national state participation, 2024 coverage, or residence/threshold series.'},
        {'citation': 'Egan KB, Tsai RJ, Chuke SO. Integrating Childhood and Adult Blood Lead Surveillance to Improve Identification and Intervention Efforts. J Public Health Manag Pract. 2019;25(1):S98–S104.', 'doi': '10.1097/PHH.0000000000000872', 'relation': 'Describes separate CBLS/ABLES systems and integration needs; no 2010–2024 state-year coverage audit.'},
        {'citation': 'Baser ME. The development of registries for surveillance of adult lead exposure, 1981 to 1992. Am J Public Health. 1992;82(8):1113–1118.', 'doi': '10.2105/AJPH.82.8.1113', 'relation': 'Early registry development history; historical anchor, not a 2024 coverage analysis.'},
        {'citation': 'CDC. Adult blood lead epidemiology and surveillance—United States, 2008–2009. MMWR Morb Mortal Wkly Rep. 2011;60(25):841–844. PMID 21716198.', 'pmid': '21716198', 'relation': 'Earlier MMWR surveillance summary; shows the long-running reporting series but stops before 2010–2024.'},
        {'citation': 'Roscoe RJ, Ball W, Curran JJ, et al. Adult blood lead epidemiology and surveillance—United States, 1998–2001. MMWR Surveill Summ. 2002;51(11):1–10. PMID 12528812.', 'pmid': '12528812', 'relation': 'Early surveillance summary; historical baseline.'},
    ],
    'gaps': [
        'OpenAlex blocked by rate limit at search time; no OpenAlex result was obtained.',
        'Google Scholar results are metadata snippets; full text not read through Google Scholar.',
        'Semantic Scholar/PubMed/Google Scholar results were screened at title/abstract level; full text not read for all hits.',
        'CNKI returned Chinese clinical/occupational-medicine studies, not a US ABLES coverage audit.',
        'No 2010–2024 national ABLES measurement audit was identified in the searched indexes; this does not prove absence because OpenAlex was unavailable and full texts were not searched.',
    ],
}
(OUT / 'stage1_ables_lit_search.json').write_text(json.dumps(lit, ensure_ascii=False, indent=1), encoding='utf-8')

ref = {
    'stage': '阶段1-B-血铅监测测量审计',
    'date': '2026-12-27',
    'reference_verify': {
        'n_refs': 11, 'verified': 10, 'check': 1, 'not_found': 0,
        'check_note': 'Montaño vs Montano ASCII accent only; DOI and metadata verified via Crossref/paper_get. Use Montano D in machine-readable reference.',
        'records': [
            {'doi': '10.15585/mmwr.mm6355a5', 'status': 'VERIFIED'},
            {'doi': '10.1002/ajim.23738', 'status': 'VERIFIED'},
            {'doi': '10.1097/PHH.0000000000000872', 'status': 'VERIFIED'},
            {'doi': '10.2105/AJPH.82.8.1113', 'status': 'VERIFIED'},
            {'doi': '10.1186/s12995-024-00422-9', 'status': 'VERIFIED'},
            {'doi': '10.1186/s12995-015-0046-9', 'status': 'VERIFIED'},
            {'doi': '10.1186/1745-6673-9-28', 'status': 'VERIFIED (accent-normalized CHECK)'},
            {'doi': '10.1186/s12995-025-00481-6', 'status': 'VERIFIED'},
            {'doi': '10.1186/s12995-023-00386-2', 'status': 'VERIFIED'},
            {'doi': '10.1186/s12995-021-00325-z', 'status': 'VERIFIED'},
            {'doi': '10.1186/s12995-024-00423-8', 'status': 'VERIFIED'},
        ],
    },
    'retraction_check': {
        'records': [
            {'doi': '10.15585/mmwr.mm6355a5', 'status': 'clear'},
            {'doi': '10.1002/ajim.23738', 'status': 'clear'},
            {'doi': '10.1097/PHH.0000000000000872', 'status': 'clear'},
            {'doi': '10.2105/AJPH.82.8.1113', 'status': 'clear'},
            {'doi': '10.1186/s12995-024-00422-9', 'status': 'clear'},
            {'doi': '10.1186/s12995-015-0046-9', 'status': 'clear'},
            {'doi': '10.1186/1745-6673-9-28', 'status': 'clear'},
            {'doi': '10.1186/s12995-025-00481-6', 'status': 'clear'},
            {'doi': '10.1186/s12995-023-00386-2', 'status': 'clear'},
            {'doi': '10.1186/s12995-021-00325-z', 'status': 'clear'},
            {'doi': '10.1186/s12995-024-00423-8', 'status': 'clear'},
        ],
        'note': 'clear means no Crossref registered retraction/correction notice; not proof of validity.',
    },
    'journal_self_citations_JOMT': {
        'selected': 7,
        'required_min': 3,
        'records': [
            {'doi': '10.1186/s12995-024-00422-9', 'year': 2024, 'title': 'Assessment of occupational exposure to lead among workers engaged in a city bus garage in Addis Ababa, Ethiopia: a comparative cross-sectional study', 'topic': 'lead exposure among garage workers'},
            {'doi': '10.1186/s12995-015-0046-9', 'year': 2015, 'title': 'Lead toxicity among traffic wardens: a high risk group exposed to atmospheric lead, is it still a cause for concern?', 'topic': 'lead exposure among traffic wardens'},
            {'doi': '10.1186/1745-6673-9-28', 'year': 2014, 'title': 'Chemical and biological work-related risks across occupations in Europe: a review', 'topic': 'occupational exposure burden across occupations'},
            {'doi': '10.1186/s12995-025-00481-6', 'year': 2025, 'title': 'Referral criteria for occupational musculo-skeletal diseases: analysis of 7-year (2012–2018) NODIS data', 'topic': 'occupational disease surveillance/registry (NODIS)'},
            {'doi': '10.1186/s12995-023-00386-2', 'year': 2023, 'title': 'Disparities in occupational health services: an international comparative study', 'topic': 'occupational health services capacity/comparison'},
            {'doi': '10.1186/s12995-021-00325-z', 'year': 2021, 'title': 'Misdiagnosis in occupational and environmental medicine: a scoping review', 'topic': 'diagnostic accuracy/recognition in occupational medicine'},
            {'doi': '10.1186/s12995-024-00423-8', 'year': 2024, 'title': 'Physical working conditions over time: a repeated cross-sectional study in German employees', 'topic': 'time trends in working conditions/reporting'},
        ],
        'recent_2021_2026': 5,
    },
}
(OUT / 'stage1_ables_ref_verify.json').write_text(json.dumps(ref, ensure_ascii=False, indent=1), encoding='utf-8')
print('written lit/ref and copied cache docs', len(list(OCACHE.glob('*'))))
for fn in ['stage1_ables_lit_search.json', 'stage1_ables_ref_verify.json']:
    p = OUT / fn
    print(fn, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())
