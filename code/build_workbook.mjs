// Presentation export. Computational pipeline requires only standard Python.
// This optional authoring step uses the @oai/artifact-tool runtime.
import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const root=process.argv[2];
const outputDir=process.argv[3];
if(!root||!outputDir) throw new Error('Usage: node build_workbook.mjs SUBMISSION_DIRECTORY OUTPUT_DIRECTORY');
const data=JSON.parse(await fs.readFile(path.join(root,'outputs/workbook_data.json'),'utf8'));
const wb=Workbook.create();
const names=['Submission','Gross Margin %','eMobility Trend','Electrical Global','Monthly Trial Balance','Journal Exceptions','Close Quality','Data Quality','FX Review','ETL Model','Actions','AI Declaration'];
const sheets=Object.fromEntries(names.map(n=>[n,wb.worksheets.add(n)]));
const navy='#17365D',gray='#667085',orange='#FFF2CC';
function init(name,title,purpose,cols=8){
  const s=sheets[name];s.showGridLines=false;s.tabColor=['Submission','Gross Margin %','eMobility Trend'].includes(name)?navy:'#B8C9DD';
  s.getRangeByIndexes(0,1,80,cols).format.font={name:'Arial',size:10,color:'#182230'};
  s.getRangeByIndexes(0,1,80,cols).format.columnWidth=21;
  s.getRangeByIndexes(0,1,80,cols).format.rowHeight=23;
  s.getRange('A1:A80').format.columnWidth=3;
  s.getRange('B1').values=[[title]];s.getRange('B1').format.font={name:'Arial',size:15,bold:true,color:navy};
  s.getRange('B1').format.rowHeight=29;
  s.getRangeByIndexes(1,1,1,cols).merge();s.getRange('B2').values=[[purpose]];
  s.getRangeByIndexes(1,1,1,cols).format={font:{name:'Arial',size:10,color:gray},wrapText:true,rowHeight:34};
  return s;
}
function table(s,headers,rows,widths=[]){
  s.getRangeByIndexes(4,1,1,headers.length).values=[headers];
  s.getRangeByIndexes(4,1,1,headers.length).format={fill:navy,font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},wrapText:true,rowHeight:38,verticalAlignment:'center'};
  if(rows.length) s.getRangeByIndexes(5,1,rows.length,headers.length).values=rows;
  for(let i=0;i<rows.length;i++) if(i%2===0)s.getRangeByIndexes(5+i,1,1,headers.length).format.fill='#F2F5F9';
  widths.forEach((w,i)=>s.getRangeByIndexes(4,i+1,Math.max(rows.length+1,1),1).format.columnWidth=w);
  s.freezePanes.freezeRows(5);
}
function textrow(s,row,label,text,height=45){
  s.getRange(`B${row}`).values=[[label]];s.getRange(`B${row}`).format.font.bold=true;
  s.getRange(`C${row}:H${row}`).merge();s.getRange(`C${row}`).values=[[text]];s.getRange(`B${row}:H${row}`).format.wrapText=true;s.getRange(`B${row}:H${row}`).format.rowHeight=height;
}
const summary=data.summary;
const sub=init('Submission','Case C | GL margin analysis','Decision for the Corporate Controller, based on the supplied January–June ledger.',7);
textrow(sub,4,'Candidate','Aryan Jadhao',24);
textrow(sub,5,'Prepared','1 December 2026 | Case C',24);
textrow(sub,7,'NO-GO','Hold the record-April Electrical Global announcement.',30);
textrow(sub,8,'MODIFIED PLAN','Replace the presumed eMobility pricing problem with a margin and commercial diagnostic.',36);
textrow(sub,9,'RELEASE CONDITION','Resolve affected FX and account exceptions before certifying USD reporting.',30);
textrow(sub,11,'Evidence','The reciprocal-FX scenario puts April Electrical Global external revenue at $27.01m. Treasury must confirm the rate.',44);
textrow(sub,12,'Margin trend','eMobility: 24.33% in January, 21.36% in March and 26.71% in June. The decline reverses.',40);
textrow(sub,13,'Ledger exceptions','4 journals exceed the disclosed rounding tolerance. Investigate at the source; do not insert balancing plugs.',40);
textrow(sub,15,'Actions','Treasury validates FX. Entity controllers resolve ledger and unmapped-account exceptions. FP&A obtains price, quantity and unit-cost evidence.',54);
textrow(sub,17,'Reproduce','python code/pipeline.py   |   Details and source-row evidence are in outputs/.',34);
textrow(sub,19,'Declaration','AI use, review feedback and understanding are recorded in AI Declaration.',34);

const gm=init('Gross Margin %','Segment gross margin','Mapped external revenue and cost; strict USD is unavailable where FX is unresolved. Scenario columns are explicitly provisional.',12);
table(gm,['Segment','Period','Revenue USD strict','Cost USD strict','GM % strict','FX status','Unmapped lines','Revenue USD scenario','Cost USD scenario','Gross profit scenario','GM % scenario','Unmapped debit USD'],
 data.gross_margin.map(r=>[r.segment,r.fiscal_period,r.revenue_usd_strict,r.cogs_usd_strict,r.gross_margin_pct_strict===null?'n.a.':r.gross_margin_pct_strict/100,r.fx_status,r.unmapped_lines,r.revenue_usd_scenario,r.cogs_usd_scenario,null,null,r.unmapped_debit_usd]),[27,13,20,20,15,29,16,23,23,23,18,23]);
data.gross_margin.forEach((r,i)=>{const row=i+6;gm.getRange(`K${row}`).formulas=[[`=I${row}-J${row}`]];gm.getRange(`L${row}`).formulas=[[`=IF(I${row}=0,"n.a.",K${row}/I${row})`]];if(r.fx_status==='SOURCE_OK')gm.getRange(`F${row}`).formulas=[[`=IF(D${row}=0,"n.a.",(D${row}-E${row})/D${row})`]];});
for(const c of ['D','E','I','J','K','M'])gm.getRange(`${c}6:${c}35`).setNumberFormat('#,##0.00;(#,##0.00);"-"');
for(const c of ['F','L'])gm.getRange(`${c}6:${c}35`).setNumberFormat('0.00%');
gm.getRange('G6:G35').conditionalFormats.add('containsText',{text:'PENDING',format:{fill:orange,font:{color:'#7A3E00'}}});

const em=init('eMobility Trend','eMobility margin recovers after March','The single-currency margin ratio is unaffected by the conflicting March EUR translation rate. April excludes an unmapped debit.',7);
table(em,['Month','Mapped GM %'],data.gross_margin.filter(r=>r.segment==='eMobility').map(r=>[r.fiscal_period,null]),[18,20]);
data.gross_margin.forEach((r,i)=>{if(r.segment==='eMobility'){const row=6+Number(r.fiscal_period.slice(-2))-1;em.getRange(`C${row}`).formulas=[[`='Gross Margin %'!F${i+6}`]];}});
em.getRange('C6:C11').setNumberFormat('0.00%');
const chart=em.charts.add('line',em.getRange('B5:C11'));chart.title='eMobility gross margin, Jan–Jun 2026';chart.setPosition('E5','K19');chart.hasLegend=false;
chart.titleTextStyle.typeface='Arial';chart.titleTextStyle.fontSize=13;
chart.yAxis={numberFormatCode:'0.0%',numberFormatSourceLinked:false,textStyle:{typeface:'Arial',fontSize:10}};
chart.xAxis={axisType:'textAxis',textStyle:{typeface:'Arial',fontSize:10}};
chart.series.items[0].line={fill:'#176A8A',style:'solid',width:2};
em.getRange('B21:K22').merge();em.getRange('B21').values=[['Next evidence: realized invoice prices, sales quantities, SKU/customer mix, purchase costs and manufacturing variances. This GL does not identify which driver caused the March low.']];em.getRange('B21:K22').format.wrapText=true;

const eg=init('Electrical Global','Electrical Global April: FX investigation','Controlled comparison after canonicalization and intercompany exclusion; it isolates the suspect INR rate, not an unavailable original dashboard.',7);
table(eg,['Measure','Amount / rate','Interpretation'],[
 ['Supplied April INR rate',73.828,'USD per INR according to source label; implausible against surrounding supplied months'],
 ['Reciprocal hypothesis',1/73.828,'Illustrative only. Treasury approval required'],
 ['April revenue with suspect FX',summary.eg_april_revenue_using_bad_fx,'Controlled bad-rate calculation, USD'],
 ['April revenue reciprocal scenario',summary.eg_april_revenue_reciprocal_scenario,'Provisional diagnostic, USD'],
 ['Strict April revenue','n.a.','Withheld until FX is approved'],
 ['Original dashboard logic','Not supplied','Do not claim to have exactly reconstructed the dashboard']],[42,24,85]);
eg.getRange('C6:C7').setNumberFormat('0.000000000');eg.getRange('C8:C9').setNumberFormat('#,##0.00');eg.getRange('D6:D11').format.wrapText=true;eg.getRange('B6:D11').format.rowHeight=40;

const tb=init('Monthly Trial Balance','Company and month trial balance','All canonical accounts retained; amounts are in each company’s own currency. Exact differences and constituent journal exceptions remain visible.',8);
table(tb,['Company','Period','Currency','Debits local','Credits local','Difference local','Large exceptions','Rounding journals'],data.monthly_trial_balance.map(r=>[r.company_code,r.fiscal_period,r.currency,r.debit_local,r.credit_local,null,r.large_journal_exceptions,r.rounding_journals]),[14,15,13,23,23,21,20,20]);
data.monthly_trial_balance.forEach((r,i)=>tb.getRange(`G${i+6}`).formulas=[[`=ROUND(E${i+6}-F${i+6},2)`]]);
tb.getRange('E6:G65').setNumberFormat('#,##0.00;(#,##0.00);0.00');tb.getRange('H6:H65').conditionalFormats.add('cellIs',{operator:'greaterThan',formula:0,format:{fill:'#FEE4E2',font:{color:'#912018',bold:true}}});

const je=init('Journal Exceptions','Journal balance exceptions','Full journal-level results are in fact_journals.csv. This view lists nonzero differences, including disclosed one-cent rounding residuals.',9);
const exceptions=data.fact_journals.filter(r=>r.status!=='BALANCED').sort((a,b)=>Math.abs(b.difference_local)-Math.abs(a.difference_local));
table(je,['Journal ID','Company','Period','Currency','Debits local','Credits local','Difference local','Status','Source'],exceptions.map(r=>[r.journal_id,r.company_code,r.fiscal_period,r.currency,r.debit_local,r.credit_local,r.difference_local,r.status,r.source]),[25,13,14,13,22,22,20,22,18]);
je.getRange(`F6:H${exceptions.length+5}`).setNumberFormat('#,##0.00;(#,##0.00);0.00');
je.getRange(`I6:I${exceptions.length+5}`).conditionalFormats.add('containsText',{text:'INVESTIGATE',format:{fill:'#FEE4E2',font:{color:'#912018'}}});

const close=init('Close Quality','Month-end close quality','Counts use distinct journals. Late means entry timestamp on or after the fifth calendar day of the following month; all late journals are manual here.',7);
table(close,['Period','Journals','Manual journals','Manual %','Late journals','Late %','Manual and late'],data.close_quality.map(r=>[r.fiscal_period,r.total_journals,r.manual_journals,null,r.late_journals,null,r.manual_and_late]),[15,16,20,17,19,16,23]);
data.close_quality.forEach((r,i)=>{const n=i+6;close.getRange(`E${n}`).formulas=[[`=D${n}/C${n}`]];close.getRange(`G${n}`).formulas=[[`=F${n}/C${n}`]];});
close.getRange('E6:E11').setNumberFormat('0.00%');close.getRange('G6:G11').setNumberFormat('0.00%');

const dq=init('Data Quality','Data-quality register','Issue counts overlap. Most counts are journal lines; master-row and journal counts are explicitly identified in treatment. No affected financial values are silently discarded.',6);
table(dq,['Issue','Count','Treatment'],data.dq_summary.map(r=>[r.issue,r.affected_rows,r.treatment]),[37,13,110]);dq.getRange('D6:D23').format.wrapText=true;dq.getRange('B6:D23').format.rowHeight=40;

const fx=init('FX Review','Unresolved FX inputs','Strict USD totals are withheld for affected segments. Every displayed replacement is a scenario and requires Treasury validation.',6);
table(fx,['Currency','Period','Source rates','Status','Scenario rate','Scenario basis'],data.fx_review.filter(r=>r.status!=='SOURCE_OK').map(r=>[r.currency,r.fiscal_period,r.source_rates,r.status,r.scenario_rate,r.scenario_basis]),[14,15,29,25,22,57]);
fx.getRange('F6:F8').setNumberFormat('0.000000000');fx.getRange('G6:G8').format.wrapText=true;fx.getRange('B6:G8').format.rowHeight=45;

const model=init('ETL Model','Repeatable pipeline and target model','Run python code/pipeline.py. Raw files and row IDs are retained; generated target tables are rebuilt transactionally on rerun.',5);
table(model,['Target / step','Grain','Rows / reconciliation'],[
 ['Raw ledger','Source row','11,239 input rows'],['Canonical fact','journal_id + line_no','11,229 loaded + 10 duplicate copies = 11,239'],
 ['fact_journals','journal_id','3,929'],['dim_accounts','gl_account','31 raw to 30 canonical; duplicate key classified consistently'],
 ['dim_companies','company_code','10'],['dim_cost_centers','cost_center','60'],['monthly_trial_balance','company + period + currency','60'],
 ['gross_margin','segment + period','30'],['close_quality','period','6'],['Code and tests','Python standard library','13 checks passed; exact cents SQL reconciliation included']],[31,34,80]);
model.getRange('D6:D15').format.wrapText=true;model.getRange('B6:D15').format.rowHeight=35;
textrow(model,18,'Source','https://github.com/aniketr201/case-c-gl-margin-analysis',32);
textrow(model,19,'Source version','a33aede32cab785a23c4d7eaa3e332e181e23c65; original CSV checksums in outputs/manifest.json',40);
textrow(model,21,'Refresh','Python regenerates evidence files and the recommendation. Excel is the reviewed snapshot; refresh it after changing rules.',40);

const actions=init('Actions','Actions and ownership','Resolve source defects before certified publication; obtain commercial evidence before making a pricing decision.',5);
table(actions,['Priority','Owner','Action','Due','Evidence to close'],[
 ['Immediate','Treasury','Approve INR April, EUR March and BRL May rates','Before dashboard release','Approved rate source and effective period'],
 ['Immediate','Entity controllers + ERP team','Investigate four AUTO-INV journal differences','Before close sign-off','Corrected source journal and reconciled trial balance'],
 ['Immediate','Entity controllers','Classify parked account 599999 debits','Before margin certification','Approved account mapping or reclassification'],
 ['Next review','FP&A + commercial finance','Separate price, volume, mix and unit-cost causes','Before pricing action','Invoice/SKU detail and cost variance bridge'],
 ['Next close','Finance operations + Data Engineering','Review late manual workflow and enforce master-data controls','Before next close','Journal-level exception queue and accountable owners']],[18,35,65,27,60]);
actions.getRange('B6:F10').format.wrapText=true;actions.getRange('B6:F10').format.rowHeight=55;

const ai=init('AI Declaration','AI use declaration','AI tools, prompts, validation checks and review of the submitted solution.',7);
textrow(ai,4,'Tool','ChatGPT (OpenAI)',25);
textrow(ai,5,'Use','Read the supplied repository and dictionary, profile data, calculate KPIs, draft Python/tests, build the workbook and explain assumptions.',54);
textrow(ai,6,'Prompt 1 (verbatim)','i have case c ........understand deeply and make me standout with best solutions and ideas',40);
textrow(ai,7,'Prompt 2 (verbatim)','is connected and you can continue on this connected account and do everything needed',40);
textrow(ai,8,'Checks executed','Source blob checksums; raw/canonical reconciliation; 13 automated tests; independent pandas cross-check; SQLite integer-cent reconciliation; workbook formula checks.',60);
textrow(ai,9,'Benefit','AI helped me organise the raw data, build the Python pipeline and check the calculations. It was particularly useful for investigating the unusual April revenue and bringing the findings together in a clear, reproducible format.',54);
textrow(ai,10,'What worked','Profiling identified duplicate joins, unresolved FX, account exceptions and the non-monotonic eMobility trend.',44);
textrow(ai,11,'What did not work','The initial exploratory float comparison flagged some one-cent residuals inconsistently. Final pipeline uses Decimal and integer cents. No external FX can validate this fictional dataset.',60);
textrow(ai,12,'Your correction','The initial checks used floating-point numbers, which sometimes classified a one-cent difference incorrectly because of tiny precision errors. This was corrected by using Decimal for calculations and integer cents for storage. The final output also reports small rounding differences separately from larger journal imbalances, so genuine accounting issues remain visible.',70);
textrow(ai,14,'Understanding','I have reviewed the code and understand the cleaning steps, currency conversion, gross margin calculations and journal checks. I can explain the logic, the assumptions and how changing a rule affects the results.',45);

wb.recalculate();
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!',options:{useRegex:true,maxResults:20},summary:'Formula error scan'})).ndjson);
console.log((await wb.inspect({kind:'table',range:"'Close Quality'!B5:H11",include:'values,formulas',tableMaxRows:7,tableMaxCols:7})).ndjson);
await fs.mkdir(outputDir,{recursive:true});
const xlsx=await SpreadsheetFile.exportXlsx(wb);await xlsx.save(path.join(outputDir,'Case_C_Results.xlsx'));
for(const name of (process.argv[4]?.split(',') ?? names)){
  const range=name==='eMobility Trend'?'B1:K23':name==='Submission'?'B1:H19':name==='Gross Margin %'?'B1:M12':name==='AI Declaration'?'B1:H15': 'B1:H13';
  try{const img=await wb.render({sheetName:name,range,scale:1,format:'png'});await fs.writeFile(path.join(outputDir,name.replace(/[^a-zA-Z0-9]/g,'_')+'.png'),new Uint8Array(await img.arrayBuffer()));}catch(e){console.log('Render issue',name,String(e));}
}
console.log('Workbook exported:',path.join(outputDir,'Case_C_Results.xlsx'));
