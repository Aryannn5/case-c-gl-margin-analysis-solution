"""Run: python -m unittest discover -s code -p 'test_*.py' -v"""
import csv
import json
import sqlite3
import unittest
from datetime import datetime
from decimal import Decimal as D
from pathlib import Path
from pipeline import canonical_amounts, cutoff, margin

ROOT=Path(__file__).resolve().parents[1]

class Rules(unittest.TestCase):
    def test_late_boundary_is_inclusive(self):
        boundary=cutoff('2026-04')
        self.assertFalse(datetime(2026,5,4,23,59,59)>=boundary)
        self.assertTrue(datetime(2026,5,5,0,0,0)>=boundary)
    def test_year_end(self):
        self.assertEqual(cutoff('2026-12'),datetime(2027,1,5))
    def test_negative_debit_preserves_sign(self):
        d,c=canonical_amounts('-120.50','0')
        self.assertEqual((d,c),(D('0'),D('120.50')))
        self.assertEqual(d-c,D('-120.50'))
    def test_negative_credit_preserves_sign(self):
        self.assertEqual(canonical_amounts('0','-42.10'),(D('42.10'),D('0')))
    def test_zero_revenue_is_unavailable(self):
        self.assertIsNone(margin(D(0),D(50)))
    def test_ratio_of_sums_not_average_of_ratios(self):
        self.assertEqual(margin(D(1000),D(300)),D('.7'))
        self.assertNotEqual(margin(D(1000),D(300)),(margin(D(900),D(200))+margin(D(100),D(100)))/2)

class DataContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=sqlite3.connect(ROOT/'outputs/case_c.sqlite')
        cls.summary=json.loads((ROOT/'outputs/summary.json').read_text())
    @classmethod
    def tearDownClass(cls): cls.db.close()
    def test_no_silent_row_loss(self):
        self.assertEqual(self.summary['raw_lines'],self.summary['canonical_lines']+self.summary['duplicate_copies'])
        self.assertEqual(self.db.execute('select count(*) from fact_gl_lines').fetchone()[0],11229)
    def test_journal_not_line_denominator(self):
        self.assertEqual(self.db.execute('select sum(total_journals),sum(manual_journals),sum(late_journals) from close_quality').fetchone(),(3929,401,56))
    def test_missing_fx_does_not_silently_understate_total(self):
        rows=self.db.execute("select revenue_usd_strict,cogs_usd_strict from gross_margin where fx_status!='SOURCE_OK'").fetchall()
        self.assertEqual(len(rows),4)
        self.assertTrue(all(a is None and b is None for a,b in rows))
    def test_single_currency_ratio_is_fx_invariant(self):
        row=self.db.execute("select gross_margin_pct_strict from gross_margin where segment='eMobility' and fiscal_period='2026-03'").fetchone()
        self.assertAlmostEqual(row[0],21.36467449091205,10)
    def test_sql_reconciles_company_month_in_integer_cents(self):
        rows=self.db.execute('''select f.company_code,f.fiscal_period,sum(f.signed_cents),m.difference_local
          from fact_gl_lines f join monthly_trial_balance m using(company_code,fiscal_period,currency)
          group by f.company_code,f.fiscal_period''').fetchall()
        self.assertEqual(len(rows),60)
        self.assertTrue(all(D(str(amount))/100==D(str(balance)) for _,_,amount,balance in rows))
    def test_unmapped_accounts_remain_in_fact_and_close(self):
        self.assertEqual(self.db.execute("select count(*),count(distinct journal_id) from fact_gl_lines where fs_line='unmapped'").fetchone(),(4,4))
    def test_material_imbalances_are_not_plugged(self):
        self.assertEqual(self.db.execute("select count(*) from fact_journals where status='INVESTIGATE'").fetchone()[0],4)

if __name__=='__main__': unittest.main()
