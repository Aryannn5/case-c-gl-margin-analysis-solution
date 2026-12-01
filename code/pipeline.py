"""Case C: auditable GL analysis. Python 3.10+, standard library only.

Run from the submission folder: python code/pipeline.py
Amounts stay Decimal through aggregation. Source CSVs are never edited.
Strict USD results withhold invalid FX. Separate scenarios are NOT approved rates.
"""
import argparse
import calendar
import csv
import hashlib
import json
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

D = Decimal
ZERO = D('0')
ROOT = Path(__file__).resolve().parents[1]
COMMIT = 'a33aede32cab785a23c4d7eaa3e332e181e23c65'

def money(x):
    return float(x.quantize(D('.01'), rounding=ROUND_HALF_UP)) if x is not None else None

def number(x):
    return float(x) if x is not None else None

def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def write_csv(path, rows):
    if not rows:
        path.write_text('', encoding='utf-8')
        return
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def cutoff(period, day=5):
    y, m = map(int, period.split('-'))
    return datetime(y + (m == 12), 1 if m == 12 else m + 1, day)

def canonical_amounts(debit, credit):
    """Move a negative debit to credit (and vice versa); preserve debit-credit."""
    d, c = D(debit), D(credit)
    return max(d, ZERO) + max(-c, ZERO), max(c, ZERO) + max(-d, ZERO)

def margin(revenue, cost):
    return (revenue - cost) / revenue if revenue else None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, default=ROOT / 'input_data')
    parser.add_argument('--output', type=Path, default=ROOT / 'outputs')
    parser.add_argument('--late-day', type=int, default=5, choices=range(1,29))
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    tables = {n: read_csv(args.input / (n + '.csv')) for n in
              ['gl_journal_lines','company_codes','chart_of_accounts','cost_centers','fx_rates']}
    companies = {r['company_code']: r for r in tables['company_codes']}
    centers = {r['cost_center']: r for r in tables['cost_centers']}
    assert len(companies) == len(tables['company_codes']), 'Duplicate company key'
    assert len(centers) == len(tables['cost_centers']), 'Duplicate cost center key'
    coa = {}
    for raw in tables['chart_of_accounts']:
        r = dict(raw)
        r['fs_line'] = r['fs_line'].strip().lower()
        key = r['gl_account']
        if key in coa:
            assert all(coa[key][c] == r[c] for c in ['fs_line','account_type','is_intercompany']), 'Conflicting account classification'
            # Only the display name differs. Prefer the name without the explicit old marker.
            if '(old)' not in r['account_name'].lower(): coa[key] = r
        else:
            coa[key] = r

    rates = defaultdict(list)
    for r in tables['fx_rates']:
        assert r['to_currency'] == 'USD' and D(r['avg_rate']) > 0
        rates[(r['from_currency'], r['rate_month'])].append(D(r['avg_rate']))
    # Explicit diagnostic assumptions; these never populate the strict view.
    scenario_rates = {('INR','2026-04'): D(1)/D('73.828'),
                      ('EUR','2026-03'): D('1.070357'),
                      ('BRL','2026-05'): D('0.188053')}
    suspect_key = ('INR','2026-04')
    fx_audit = []
    active_keys = sorted({(r['local_currency'],f'2026-{m:02}') for r in companies.values() for m in range(1,7)})
    for key in active_keys:
        candidates = rates.get(key, [])
        status = 'MISSING' if not candidates else 'CONFLICT' if len(set(candidates))>1 else 'SUSPECT_DIRECTION' if key==suspect_key else 'SOURCE_OK'
        fx_audit.append({'currency':key[0],'fiscal_period':key[1], 'source_rates':'; '.join(map(str,candidates)),
                         'status':status,'scenario_rate':number(scenario_rates.get(key, candidates[0] if candidates else None)),
                         'scenario_basis':{'MISSING':'Prior month carry-forward, illustrative only','CONFLICT':'Lower source candidate, illustrative only',
                         'SUSPECT_DIRECTION':'Reciprocal hypothesis, requires Treasury approval','SOURCE_OK':'Unique source rate'}[status]})
    fx_status = {(r['currency'],r['fiscal_period']):r['status'] for r in fx_audit}

    clean, duplicates, issues, seen = [], [], [], {}
    def flag(row, issue, treatment):
        issues.append({'source_row':row['source_row'],'journal_id':row['journal_id'],'line_no':row['line_no'],
                       'company_code':row['company_code'],'fiscal_period':row['fiscal_period'],
                       'issue':issue,'treatment':treatment})
    for rownum, raw in enumerate(tables['gl_journal_lines'], start=2):
        r = dict(raw, source_row=rownum)
        key = (r['journal_id'],r['line_no'])
        if key in seen:
            assert raw == seen[key][0], f'Conflicting journal line key {key}; no arbitrary winner'
            duplicates.append(dict(r, retained_source_row=seen[key][1]))
            flag(r,'EXACT_DUPLICATE','Exclude extra copy only; retain duplicate and original row IDs')
            continue
        seen[key] = (raw,rownum)
        account = re.sub(r'\.0$', '', r['gl_account'].strip())
        if account != r['gl_account']: flag(r,'ACCOUNT_FORMAT','Trim whitespace and integral .0 suffix')
        r['raw_gl_account'], r['gl_account'] = r['gl_account'], account
        assert r['company_code'] in companies
        company = companies[r['company_code']]
        r.update({k:company[k] for k in ['segment','local_currency','source_erp']})
        if not r['currency']:
            flag(r,'BLANK_CURRENCY','Fill from company master; dictionary defines local-currency amounts')
            r['currency'] = company['local_currency']
        assert r['currency'] == company['local_currency'], 'Currency/company mismatch'
        posted = date.fromisoformat(r['posting_date'])
        entered = datetime.fromisoformat(r['entry_timestamp'])
        if posted.strftime('%Y-%m') != r['fiscal_period']: flag(r,'POSTING_PERIOD_MISMATCH','Retain dates and report by fiscal_period')
        if entered.date() < posted: flag(r,'ENTRY_BEFORE_POSTING_DATE','Flag chronology; do not fabricate a replacement date')
        r['late'] = int(entered >= cutoff(r['fiscal_period'],args.late_day))
        r['manual'] = int(r['source']=='MANUAL')
        d,c = canonical_amounts(r['debit_amount'],r['credit_amount'])
        if D(r['debit_amount']) < 0 or D(r['credit_amount']) < 0: flag(r,'NEGATIVE_SIDE','Move to opposite side, preserve signed amount')
        assert not (d and c), 'Both sides non-zero'
        r['debit'],r['credit'],r['signed'] = d,c,d-c
        master = coa.get(account)
        if master:
            r['fs_line'],r['is_intercompany'] = master['fs_line'],master['is_intercompany']
        else:
            r['fs_line'],r['is_intercompany'] = 'unmapped','UNKNOWN'
            flag(r,'UNMAPPED_ACCOUNT','Keep in trial balance and close counts; disclose outside classified margin')
        cc = centers.get(r['cost_center'])
        if not r['cost_center'] and account[0] in '45678': flag(r,'MISSING_PL_COST_CENTER','Keep amount; segment comes from company master')
        if r['cost_center']:
            assert cc is not None and cc['company_code']==r['company_code'], 'Invalid cost center/company'
            if not (date.fromisoformat(cc['valid_from']) <= posted <= date.fromisoformat(cc['valid_to'])):
                flag(r,'COST_CENTER_OUTSIDE_VALIDITY','Flag; retain amount; evaluate historical dates, not current active_flag')
        fxkey = (r['currency'],r['fiscal_period'])
        r['fx_status'] = fx_status[fxkey]
        if r['fx_status']!='SOURCE_OK': flag(r,'FX_'+r['fx_status'],'Retain local amount; block full strict USD totals; show separate scenario')
        r['strict_rate'] = rates[fxkey][0] if r['fx_status']=='SOURCE_OK' else None
        r['scenario_rate'] = scenario_rates.get(fxkey,rates[fxkey][0] if rates[fxkey] else None)
        assert r['scenario_rate'] is not None
        clean.append(r)
    assert len(clean)+len(duplicates)==len(tables['gl_journal_lines'])

    journal_groups, monthly_groups = defaultdict(list),defaultdict(list)
    for r in clean:
        journal_groups[r['journal_id']].append(r)
        monthly_groups[(r['company_code'],r['fiscal_period'],r['currency'])].append(r)
    journals=[]
    for jid, lines in sorted(journal_groups.items()):
        for col in ['company_code','fiscal_period','currency','source','entry_timestamp']:
            assert len({r[col] for r in lines})==1, f'Conflicting journal header: {jid}/{col}'
        assert len(lines)>=2 and len({r['line_no'] for r in lines})==len(lines)
        r=lines[0]; debit=sum((x['debit'] for x in lines),ZERO); credit=sum((x['credit'] for x in lines),ZERO); diff=debit-credit
        journals.append({'journal_id':jid,'company_code':r['company_code'],'fiscal_period':r['fiscal_period'],'currency':r['currency'],
                         'lines':len(lines),'debit_local':money(debit),'credit_local':money(credit),'difference_local':money(diff),
                         'status':'BALANCED' if diff==0 else 'ROUNDING' if abs(diff)<=D('.01') else 'INVESTIGATE',
                         'manual':r['manual'],'late':r['late'],'source':r['source'],'entry_timestamp':r['entry_timestamp'],
                         'difference_usd_scenario':money(diff*r['scenario_rate'])})
    monthly=[]
    for key,lines in sorted(monthly_groups.items()):
        js=[j for j in journals if (j['company_code'],j['fiscal_period'],j['currency'])==key]
        debit=sum((r['debit'] for r in lines),ZERO);credit=sum((r['credit'] for r in lines),ZERO)
        monthly.append({'company_code':key[0],'fiscal_period':key[1],'currency':key[2],'debit_local':money(debit),'credit_local':money(credit),
                        'difference_local':money(debit-credit),'large_journal_exceptions':sum(j['status']=='INVESTIGATE' for j in js),
                        'rounding_journals':sum(j['status']=='ROUNDING' for j in js),
                        'status':'INVESTIGATE' if any(j['status']=='INVESTIGATE' for j in js) else 'EXACT' if debit==credit else 'ROUNDING_RESIDUAL'})
    close=[]
    for period in sorted({r['fiscal_period'] for r in clean}):
        js=[j for j in journals if j['fiscal_period']==period]; n=len(js); man=sum(j['manual'] for j in js); late=sum(j['late'] for j in js)
        close.append({'fiscal_period':period,'total_journals':n,'manual_journals':man,'manual_pct':100*man/n,
                      'late_journals':late,'late_pct':100*late/n,'manual_and_late':sum(j['manual'] and j['late'] for j in js),
                      'late_day':args.late_day})

    groups=defaultdict(list)
    for r in clean: groups[(r['segment'],r['fiscal_period'])].append(r)
    gm=[]
    for (segment,period),lines in sorted(groups.items()):
        revenue=[r for r in lines if r['fs_line']=='revenue' and r['is_intercompany']=='N']
        cost=[r for r in lines if r['fs_line']=='cost of sales' and r['is_intercompany']=='N']
        rev=-sum((r['signed']*r['scenario_rate'] for r in revenue),ZERO)
        cogs=sum((r['signed']*r['scenario_rate'] for r in cost),ZERO)
        pending=any(r['strict_rate'] is None for r in revenue+cost)
        single_currency=len({r['currency'] for r in revenue+cost})==1
        unknown=[r for r in lines if r['fs_line']=='unmapped']
        gm.append({'segment':segment,'fiscal_period':period,
                   'revenue_usd_strict':None if pending else money(rev),'cogs_usd_strict':None if pending else money(cogs),
                   'gross_margin_pct_strict':number(margin(rev,cogs)*100) if rev and (not pending or single_currency) else None,
                   'fx_status':'RATIO_ONLY_FX_PENDING' if pending and single_currency else 'FX_PENDING' if pending else 'SOURCE_OK',
                   'unmapped_lines':len(unknown),'revenue_usd_scenario':money(rev),'cogs_usd_scenario':money(cogs),
                   'gross_profit_usd_scenario':money(rev-cogs),'gross_margin_pct_scenario':number(margin(rev,cogs)*100) if rev else None,
                   'unmapped_debit_usd':money(sum((r['signed']*r['scenario_rate'] for r in unknown),ZERO))})
    issues_count=Counter(r['issue'] for r in issues)
    issues_summary=[{'issue':k,'affected_rows':v,'treatment':next(r['treatment'] for r in issues if r['issue']==k)} for k,v in sorted(issues_count.items())]
    issues_summary += [
        {'issue':'COA_DUPLICATE_KEY','affected_rows':2,'treatment':'31 source rows to 30 accounts; classifications agree after case normalization; preserve source'},
        {'issue':'COA_FS_LINE_CASE','affected_rows':sum(r['fs_line'] not in ['Balance Sheet','Revenue','Cost of Sales','SG&A','R&D','Other'] for r in tables['chart_of_accounts']),'treatment':'Normalize classification text before joining'},
        {'issue':'FX_CONFLICTING_KEY','affected_rows':2,'treatment':'EUR March has two rates; neither is certified; strict USD withheld'},
        {'issue':'FX_MISSING_KEY','affected_rows':1,'treatment':'BRL May absent; strict USD withheld; scenario uses April only'},
        {'issue':'JOURNAL_LARGE_IMBALANCE','affected_rows':sum(j['status']=='INVESTIGATE' for j in journals),'treatment':'Unit is journals; retain entire journal and escalate; no balancing plug'},
        {'issue':'JOURNAL_ROUNDING','affected_rows':sum(j['status']=='ROUNDING' for j in journals),'treatment':'Unit is journals; disclose exact nonzero residual <=0.01 local; do not silently force balance'}]
    # A controlled counterfactual isolates ONLY the April INR FX anomaly.
    april=[r for r in clean if r['segment']=='Electrical Global' and r['fiscal_period']=='2026-04' and r['fs_line']=='revenue' and r['is_intercompany']=='N']
    raw_fx_rev=-sum((r['signed']*rates[(r['currency'],r['fiscal_period'])][0] for r in april),ZERO)
    corrected_rev=-sum((r['signed']*r['scenario_rate'] for r in april),ZERO)
    em=[r for r in gm if r['segment']=='eMobility']
    summary={'source_commit':COMMIT,'raw_lines':len(tables['gl_journal_lines']),'canonical_lines':len(clean),
             'duplicate_copies':len(duplicates),'journals':len(journals),'company_periods':len(monthly),
             'large_imbalances':sum(j['status']=='INVESTIGATE' for j in journals),
             'rounding_journals':sum(j['status']=='ROUNDING' for j in journals),
             'late_journals':sum(j['late'] for j in journals),'manual_journals':sum(j['manual'] for j in journals),
             'eg_april_revenue_using_bad_fx':money(raw_fx_rev),'eg_april_revenue_reciprocal_scenario':money(corrected_rev),
             'emobility_gm_pct':[r['gross_margin_pct_scenario'] for r in em],
             'strict_fx_pending_segment_months':sum(r['fx_status']!='SOURCE_OK' for r in gm),
             'limitations':'Scenario rates require Treasury approval. Unmapped accounts remain outside classified margin. GL alone cannot identify price/volume/mix causes.'}

    # Save the grain of every target explicitly. Unknowns remain in facts.
    fact=[]
    for r in clean:
        fact.append({k:(str(v) if isinstance(v,D) else v) for k,v in r.items() if k not in ['debit','credit','signed']} |
                    {'debit_cents':int(r['debit']*100),'credit_cents':int(r['credit']*100),'signed_cents':int(r['signed']*100)})
    exported={'fact_gl_lines':fact,'fact_journals':journals,'monthly_trial_balance':monthly,'gross_margin':gm,'close_quality':close,
              'dq_issues':issues,'dq_summary':issues_summary,'duplicate_lines':duplicates,'fx_review':fx_audit,
              'dim_accounts':list(coa.values()),'dim_companies':list(companies.values()),'dim_cost_centers':list(centers.values())}
    for name,rows in exported.items(): write_csv(out/(name+'.csv'),rows)
    # Rebuild in one transaction; a rerun never appends a second copy.
    db=sqlite3.connect(out/'case_c.sqlite')
    with db:
        db.execute('BEGIN')  # Include DROP/CREATE in the transaction, not only inserts.
        for name,rows in exported.items():
            db.execute(f'DROP TABLE IF EXISTS "{name}"')
            if not rows: continue
            cols=list(rows[0]); definitions=[]
            for col in cols:
                sample=next((r[col] for r in rows if r[col] is not None),None)
                kind='INTEGER' if isinstance(sample,int) else 'REAL' if isinstance(sample,float) else 'TEXT'
                definitions.append(f'"{col}" {kind}')
            db.execute(f'CREATE TABLE "{name}" ({",".join(definitions)})')
            db.executemany(f'INSERT INTO "{name}" VALUES ({",".join("?" for _ in cols)})',[[r[c] for c in cols] for r in rows])
        db.execute('CREATE UNIQUE INDEX IF NOT EXISTS gl_line_key ON fact_gl_lines(journal_id,line_no)')
        db.execute('CREATE UNIQUE INDEX IF NOT EXISTS journal_key ON fact_journals(journal_id)')
    db.close()
    manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.input.glob('*.csv'))}
    (out/'manifest.json').write_text(json.dumps({'commit':COMMIT,'sha256':manifest,'row_counts':{k:len(v) for k,v in exported.items()}},indent=2))
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    (out/'workbook_data.json').write_text(json.dumps({k:v for k,v in exported.items() if k not in ['fact_gl_lines','dq_issues','duplicate_lines']} | {'summary':summary},indent=2))
    recommendation=(
        'To: Corporate Controller\n\n'
        'NO-GO on announcing record Electrical Global revenue.\n'
        'MODIFY the eMobility pricing review into a margin and commercial diagnostic.\n'
        'Release affected USD results only after FX and account exceptions are resolved.\n\n'
        f'Under an explicit reciprocal-FX scenario, April Electrical Global external revenue is ${corrected_rev/1000000:.2f}m. '
        'This is an estimate pending Treasury confirmation, not an approved restatement. '
        f'eMobility margin moves from {em[0]["gross_margin_pct_scenario"]:.2f}% in January to {em[2]["gross_margin_pct_scenario"]:.2f}% in March, '
        f'then recovers to {em[5]["gross_margin_pct_scenario"]:.2f}% in June. The supplied GL does not establish a pricing cause. '
        f'{summary["large_imbalances"]} journals exceed the disclosed rounding tolerance and require source-led investigation.\n\n'
        'Treasury: validate the suspect, conflicting and missing FX rates before republishing. '
        'Entity controllers: investigate the journal exceptions and unmapped bank debits. '
        'FP&A and commercial finance: review invoice prices, quantities, product mix and unit costs before changing prices. '
        'Data Engineering: enforce unique joins, source-row reconciliation and close exception reporting.\n')
    (out/'controller_recommendation.txt').write_text(recommendation,encoding='utf-8')
    print(json.dumps(summary,indent=2))

if __name__=='__main__': main()
