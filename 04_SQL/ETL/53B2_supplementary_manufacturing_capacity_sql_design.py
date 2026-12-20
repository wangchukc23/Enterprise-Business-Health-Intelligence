"""53B2: isolated manufacturing capacity SQL design. Standard library only."""
import argparse, datetime as dt, hashlib, json, sqlite3, shutil, re, sys
from pathlib import Path
from decimal import Decimal
from collections import Counter
ROOT=Path(r'D:\Academic\Project\Enterprise_Business_Health_Intelligence\04_SQL\Database')
PIN='4277488CC168C1185ADFB44CF2763CBAD813D225EEAD7EB6E54CCF1F0884A2A8'
DB='B922257794243BC85A5DECF55BCCFCCCC7C92139950935EB945979E1B172E5C8'
T='RoughCutCapacityPlan'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def inventory(root):return {p for p in root.rglob('*') if p.is_file() and re.search(r'\.(db|sqlite|sqlite3)(-wal|-shm|-journal)?$',p.name,re.I)}
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-wal','-shm','-journal'))
def u(x,n=2):
 # Validated nonnegative decimal strings; no REAL arithmetic.
 return f"CAST((CASE WHEN instr({x},'.')=0 THEN {x} ELSE substr({x},1,instr({x},'.')-1) END)||substr((CASE WHEN instr({x},'.')=0 THEN '' ELSE substr({x},instr({x},'.')+1) END)||'{ '0'*n}',1,{n}) AS INTEGER)"
V={}
def add(name,grain,sql):V['vw_mfg_capacity_'+name]=(grain,sql)
def v(name):return 'vw_mfg_capacity_'+name
add('detail',1,f"SELECT RoughCutCapacityPlanID,WorkCenterID,BucketWeekStartDate,BucketWeekEndDate,ItemID,SupplyPlanRecommendationID,{u('PlannedLoadHours')} AS PlannedLoadHours_x100,{u('AvailableHours')} AS AvailableHours_x100,{u('UtilizationPct',4)} AS RecordedUtilization_x10000,CapacityStatus,CASE WHEN BucketWeekStartDate>'2026-12-13' THEN 1 ELSE 0 END AS Future FROM {T}")
d=v('detail');w=v('weekly');r=v('routing_reconciliation');f=v('demand_reference')
add('parent_quality',1,f"SELECT d.RoughCutCapacityPlanID,CASE WHEN p.SupplyPlanRecommendationID IS NOT NULL AND p.ItemID=d.ItemID AND p.BucketWeekStartDate=d.BucketWeekStartDate AND p.BucketWeekEndDate=d.BucketWeekEndDate AND i.ItemID IS NOT NULL AND c.WorkCenterID IS NOT NULL THEN 1 ELSE 0 END AS ParentMatch FROM {d} d LEFT JOIN SupplyPlanRecommendation p USING(SupplyPlanRecommendationID) LEFT JOIN Item i ON i.ItemID=d.ItemID LEFT JOIN WorkCenter c ON c.WorkCenterID=d.WorkCenterID")
add('weekly',3,f"SELECT WorkCenterID,BucketWeekStartDate,BucketWeekEndDate,COUNT(*) AS DetailRows,SUM(PlannedLoadHours_x100) AS Load_x100,CASE WHEN MIN(AvailableHours_x100)=MAX(AvailableHours_x100) THEN MAX(AvailableHours_x100) END AS Availability_x100,MAX(Future) AS Future FROM {d} GROUP BY 1,2,3")
add('calendar_reconciliation',3,f"SELECT w.WorkCenterID,w.BucketWeekStartDate,w.BucketWeekEndDate,w.Availability_x100,COUNT(c.WorkCenterCalendarID) AS CalendarRows,COUNT(DISTINCT c.CalendarDate) AS CalendarDays,SUM({u('c.AvailableHours')}) AS CalendarHours_x100 FROM {w} w LEFT JOIN WorkCenterCalendar c ON c.WorkCenterID=w.WorkCenterID AND c.CalendarDate BETWEEN w.BucketWeekStartDate AND w.BucketWeekEndDate GROUP BY 1,2,3,4")
add('weekly_diagnostic',3,f"SELECT *,Availability_x100-Load_x100 AS NetHeadroom_x100,MAX(Load_x100-Availability_x100,0) AS Shortfall_x100,CASE WHEN Load_x100>Availability_x100 THEN 'Over Capacity' WHEN Load_x100*10>=Availability_x100*9 THEN 'Tight' ELSE 'Within Capacity' END AS CandidateStatus FROM {w}")
a=v('weekly_diagnostic')
add('overloaded_weeks',3,f"SELECT * FROM {a} WHERE Shortfall_x100>0")
add('workcenter_summary',1,f"SELECT WorkCenterID,COUNT(*) AS Weeks,SUM(Load_x100) AS Load_x100,SUM(Availability_x100) AS Availability_x100,SUM(Shortfall_x100) AS Shortfall_x100,SUM(Shortfall_x100>0) AS OverloadedWeeks FROM {a} GROUP BY 1")
add('enterprise_weekly',2,f"SELECT BucketWeekStartDate,BucketWeekEndDate,COUNT(*) AS RepresentedCenters,SUM(Load_x100) AS Load_x100,SUM(Availability_x100) AS Availability_x100,SUM(Shortfall_x100) AS Shortfall_x100 FROM {a} GROUP BY 1,2")
add('period_summary',1,f"SELECT Future,COUNT(*) AS Weeks,SUM(DetailRows) AS DetailRows,SUM(Load_x100) AS Load_x100,SUM(Availability_x100) AS Availability_x100,SUM(Shortfall_x100) AS Shortfall_x100,SUM(Shortfall_x100>0) AS OverloadedWeeks FROM {a} GROUP BY 1")
add('status_detail',1,f"SELECT RoughCutCapacityPlanID,CapacityStatus,RecordedUtilization_x10000,CASE WHEN RecordedUtilization_x10000>10000 THEN 'Over Capacity' WHEN RecordedUtilization_x10000>=9000 THEN 'Tight' ELSE 'Within Capacity' END AS CandidateStatus FROM {d}")
add('status_summary',2,f"SELECT CapacityStatus,CandidateStatus,COUNT(*) AS Records FROM {v('status_detail')} GROUP BY 1,2")
add('utilization_diagnostic',1,f"SELECT d.RoughCutCapacityPlanID,d.RecordedUtilization_x10000,(d.PlannedLoadHours_x100*20000+d.AvailableHours_x100)/(2*d.AvailableHours_x100) AS RowRatio_x10000,(w.Load_x100*20000+w.Availability_x100)/(2*w.Availability_x100) AS WeeklyRatio_x10000 FROM {d} d JOIN {w} w USING(WorkCenterID,BucketWeekStartDate,BucketWeekEndDate)")
add('routing_reconciliation',1,f"WITH eligible AS (SELECT d.RoughCutCapacityPlanID,COUNT(r.RoutingID) AS Routes,MIN(r.RoutingID) AS RoutingID FROM {d} d LEFT JOIN Routing r ON r.ParentItemID=d.ItemID AND r.Status='Active' AND r.EffectiveStartDate<=d.BucketWeekStartDate AND (r.EffectiveEndDate IS NULL OR r.EffectiveEndDate='' OR r.EffectiveEndDate>=d.BucketWeekEndDate) GROUP BY 1), calc AS (SELECT d.RoughCutCapacityPlanID,e.Routes,COUNT(o.RoutingOperationID) AS Operations,d.PlannedLoadHours_x100,SUM({u('o.StandardSetupHours')}*100+{u('o.StandardRunHoursPerUnit')}*{u('p.RecommendedOrderQuantity')}) AS Raw_x10000 FROM {d} d JOIN eligible e USING(RoughCutCapacityPlanID) LEFT JOIN RoutingOperation o ON e.Routes=1 AND o.RoutingID=e.RoutingID AND o.WorkCenterID=d.WorkCenterID LEFT JOIN SupplyPlanRecommendation p USING(SupplyPlanRecommendationID) GROUP BY 1,2,4) SELECT *, (Raw_x10000+50)/100 AS CandidateLoad_x100,CASE WHEN Routes=1 AND Operations>0 THEN (Raw_x10000+50)/100-PlannedLoadHours_x100 END AS Difference_x100 FROM calc")
add('routing_exceptions',1,f"SELECT * FROM {r} WHERE Difference_x100 IS NULL OR Difference_x100<>0")
add('routing_summary',1,f"SELECT CASE WHEN Difference_x100=0 THEN 'MATCH' WHEN Difference_x100 IS NULL THEN 'UNRESOLVED' ELSE 'DIFFERENCE' END AS Result,COUNT(*) AS Records FROM {r} GROUP BY 1")
add('recommendation_summary',1,f"SELECT SupplyPlanRecommendationID,COUNT(*) AS CenterRows,COUNT(DISTINCT WorkCenterID) AS Centers,SUM(PlannedLoadHours_x100) AS Load_x100 FROM {d} GROUP BY 1")
add('item_weekly_load',3,f"SELECT ItemID,BucketWeekStartDate,BucketWeekEndDate,SUM(PlannedLoadHours_x100) AS Load_x100,COUNT(*) AS DetailRows FROM {d} GROUP BY 1,2,3")
add('demand_reference',1,f"SELECT d.RoughCutCapacityPlanID,COUNT(f.DemandForecastID) AS ForecastMatches FROM {d} d LEFT JOIN SupplyPlanRecommendation p USING(SupplyPlanRecommendationID) LEFT JOIN DemandForecast f ON f.ItemID=d.ItemID AND f.WarehouseID=p.WarehouseID AND f.ForecastWeekStartDate=d.BucketWeekStartDate AND f.ForecastWeekEndDate=d.BucketWeekEndDate AND f.IsCurrent=1 GROUP BY 1")
add('demand_exceptions',1,f"SELECT * FROM {f} WHERE ForecastMatches<>1")
add('demand_summary',1,f"SELECT ForecastMatches,COUNT(*) AS Records FROM {f} GROUP BY 1")
add('center_period_summary',2,f"SELECT WorkCenterID,Future,SUM(Load_x100) AS Load_x100,SUM(Availability_x100) AS Availability_x100,SUM(Shortfall_x100) AS Shortfall_x100,COUNT(*) AS Weeks FROM {a} GROUP BY 1,2")
add('availability_repetition',3,f"SELECT WorkCenterID,BucketWeekStartDate,BucketWeekEndDate,COUNT(*) AS DetailRows,SUM(AvailableHours_x100) AS NaiveAvailability_x100,MIN(AvailableHours_x100) AS Minimum_x100,MAX(AvailableHours_x100) AS Maximum_x100 FROM {d} GROUP BY 1,2,3")
add('quality_summary',1,f"SELECT 'Routing differences' AS Diagnostic,COUNT(*) AS Exceptions FROM {v('routing_exceptions')} UNION ALL SELECT 'Demand reference exceptions',COUNT(*) FROM {v('demand_exceptions')} UNION ALL SELECT 'Calendar exceptions',COUNT(*) FROM {v('calendar_reconciliation')} WHERE CalendarRows<>7 OR CalendarDays<>7 OR CalendarHours_x100 IS NOT Availability_x100")
FLAGS=['Load_Additivity_Approved','Availability_Policy_Approved','Utilization_Formula_Approved','Status_Threshold_Approved','Routing_Selection_Approved','Demand_Attribution_Approved']
add('governance',1,' UNION ALL '.join(f"SELECT '{x}' AS Requirement,0 AS Approved" for x in FLAGS))
FIELDS=[(T,'PlannedLoadHours',2),(T,'AvailableHours',2),(T,'UtilizationPct',4),('WorkCenterCalendar','AvailableHours',2),('RoutingOperation','StandardSetupHours',2),('RoutingOperation','StandardRunHoursPerUnit',2),('SupplyPlanRecommendation','RecommendedOrderQuantity',2)]
def design(c,check,prior):
 precision=[]; maxima={}; total=0
 for t,k,n in FIELDS:
  count=0;mx=0
  for raw,scaled in c.execute(f'SELECT {k},{u(k,n)} FROM {t}'):
   if raw is None or not re.fullmatch(r'\d+(?:\.\d{1,'+str(n)+r'})?',str(raw)):raise ValueError(f'Invalid decimal {t}.{k}')
   x=Decimal(str(raw))*10**n
   if x!=scaled or x!=int(x):raise ValueError(f'Precision mismatch {t}.{k}')
   count+=1;mx=max(mx,int(x));total+=int(x)
  maxima[t,k]=mx;precision.append(dict(Table=t,Column=k,Scale=10**n,Values=count,MaximumScaled=mx));check('Exact precision '+t+'.'+k,count>0)
 check('Integer overflow bounds',total*20000<2**63 and (maxima['RoutingOperation','StandardSetupHours']*100+maxima['RoutingOperation','StandardRunHoursPerUnit']*maxima['SupplyPlanRecommendation','RecommendedOrderQuantity'])*c.execute('SELECT COUNT(*) FROM RoutingOperation').fetchone()[0]<2**63)
 specs=[];definitions=[]
 for name,(grain,sql) in V.items():
  ddl=f'CREATE VIEW {name} AS {sql}';c.execute(ddl);cur=c.execute('SELECT * FROM '+name);cols=[x[0] for x in cur.description];rows=cur.fetchall();keys=[x[:grain] for x in rows];check('Unique grain '+name,len(set(keys))==len(rows) and all(None not in k for k in keys));specs.append(dict(View=name,Rows=len(rows),Columns=cols,Grain=cols[:grain]));definitions.append(dict(View=name,SQL=ddl,Grain=cols[:grain]))
 def one(sql):return c.execute(sql).fetchone()[0]
 check('Detail coverage',one(f'SELECT COUNT(*) FROM {d}')==55051)
 check('Parent consistency',one(f'SELECT SUM(ParentMatch) FROM {v("parent_quality")}')==55051)
 check('Weekly group coverage',one(f'SELECT COUNT(*) FROM {w}')==804)
 expected={(x['WorkCenterID'],x['WeekStart'],x['WeekEnd']):(x['Rows'],int(Decimal(x['PlannedLoad'])*100),int(Decimal(x['AvailabilityOnce'])*100),int(x['Future'])) for x in prior}
 actual={x[:3]:x[3:] for x in c.execute(f'SELECT * FROM {w}')};check('All weekly groups reconcile to 53B1',actual==expected)
 check('Calendar exact',one(f'SELECT COUNT(*) FROM {v("calendar_reconciliation")} WHERE CalendarRows=7 AND CalendarDays=7 AND CalendarHours_x100=Availability_x100')==804)
 check('Routing matches',one(f'SELECT COUNT(*) FROM {r} WHERE Difference_x100=0')==54811)
 check('Routing exceptions',one(f'SELECT COUNT(*) FROM {v("routing_exceptions")}')==240)
 check('Demand matches',one(f'SELECT COUNT(*) FROM {f} WHERE ForecastMatches=1')==55047)
 check('Status matches',one(f'SELECT COUNT(*) FROM {v("status_detail")} WHERE CapacityStatus=CandidateStatus')==55051)
 check('Row utilization matches',one(f'SELECT COUNT(*) FROM {v("utilization_diagnostic")} WHERE RecordedUtilization_x10000=RowRatio_x10000')==1623)
 check('Weekly utilization matches',one(f'SELECT COUNT(*) FROM {v("utilization_diagnostic")} WHERE RecordedUtilization_x10000=WeeklyRatio_x10000')==184)
 check('Overload count',one(f'SELECT COUNT(*) FROM {v("overloaded_weeks")}')==67)
 check('Governance retained',one(f'SELECT SUM(Approved) FROM {v("governance")}')==0)
 return {'precision.json':precision,'view_specifications.json':specs,'design_definitions.json':definitions,'governance.json':dict.fromkeys(FLAGS,False)}
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);root=ap.parse_args().root.resolve();prod=root/'enterprise_business_health.db';out=root/'Backups'/'Manufacturing_Capacity_SQL_Design_Runs'/dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False);copy=out/'isolated_design.sqlite';controls=[];reports={};before={};initial=None;error=None
 def check(n,ok):
  controls.append(dict(ID=f'C{len(controls)+1:04}',Control=n,Status='PASS' if ok else 'FAIL'));print(controls[-1]['Status'],n,flush=True)
  if not ok:raise RuntimeError(n)
 try:
  initial=inventory(root);before={p:sha(p) for p in sorted(initial)};folder=root/'Backups'/'Manufacturing_Capacity_Relationship_Resolution_Runs'/'20261215_050418_278404';p=folder/'summary.json';before[p]=sha(p);check('Pinned 53B1 summary',before[p]==PIN);s=load(p);check('Prior approval',s['Script']=='53B1' and s['Relationship_Assessment_Passed'] and s['Ready_For_SQL_Design_Review'] and s['Controls_Passed']==s['Controls_Assessed']==851 and s['Controls_Failed']==0 and s['Production_SHA256']==DB and s['Execution_Error'] is None and s['Database_Write_Operations_Performed']==0 and s['Business_KPIs_Certified']==0 and not s['Public_Release_Approved']);check('Manifest count',len(s['Report_SHA256'])==13)
  for n,h in s['Report_SHA256'].items():
   check('Safe report '+n,Path(n).name==n and n.endswith('.json'));p=folder/n;before[p]=sha(p);check('Report hash '+n,before[p]==h)
  ctl=load(folder/'controls.json');check('Prior controls',len(ctl)==len({x['ID'] for x in ctl})==851 and all(x['Status']=='PASS' for x in ctl));check('Prior governance',load(folder/'governance.json')==dict.fromkeys(FLAGS,False));check('Production baseline',before.get(prod)==DB and clean(prod));shutil.copy2(prod,copy);check('Isolated copy fingerprint',sha(copy)==DB)
  c=sqlite3.connect(copy)
  try:
   check('Integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]);check('Foreign keys',c.execute('PRAGMA foreign_key_check').fetchone() is None);check('Schema baseline',dict(c.execute('SELECT type,COUNT(*) FROM sqlite_master GROUP BY type'))=={'table':85,'index':82,'view':218});tables=[x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'audit_%'")];check('Business baseline',len(tables)==82 and sum(c.execute('SELECT COUNT(*) FROM "'+t+'"').fetchone()[0] for t in tables)==2270230 and sum(len(c.execute('PRAGMA table_info("'+t+'")').fetchall()) for t in tables)==922);c.execute('BEGIN');reports.update(design(c,check,load(folder/'weekly_capacity.json')));check('Design view count',c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='view'").fetchone()[0]==242)
  finally:c.rollback();c.close()
  check('Isolated rollback',sha(copy)==DB and clean(copy));reports['methodology.json']=dict(Cutoff='2026-12-13',Limitations=['Only represented work-centre weeks; not actual production','Load additivity provisional; availability nonadditive at detail grain','Exact integer ratios rounded half-up; routing candidate not certified','Demand match counts only; no duplicated quantities','All six business policies unapproved']);reports['evidence_authentication.json']=dict(Summary_SHA256=PIN,Report_SHA256=s['Report_SHA256'])
 except Exception as e:error=f'{type(e).__name__}: {e}'
 finally:
  try:
   reports['preservation.json']=[dict(File=str(p),Before_SHA256=h,After_SHA256=sha(p) if p.is_file() else None) for p,h in sorted(before.items())];check('Original files preserved',bool(before) and all(x['Before_SHA256']==x['After_SHA256'] for x in reports['preservation.json']));check('Database inventory unchanged except isolated copy',initial is not None and inventory(root)-{copy}==initial);check('Production journals absent',clean(prod))
  except Exception as e:error=(error+'; ' if error else '')+str(e)
 reports['controls.json']=controls
 for n,data in reports.items():(out/n).write_text(json.dumps(data,indent=2),encoding='utf-8')
 if 'design_definitions.json' in reports:(out/'supplementary_manufacturing_capacity_views.sql').write_text(';\n\n'.join(x['SQL'] for x in reports['design_definitions.json'])+';\n',encoding='utf-8')
 passed=error is None and len(reports.get('view_specifications.json',[]))==24 and all(x['Status']=='PASS' for x in controls);summary=dict(Script='53B2',Version='1.0',Controls_Assessed=len(controls),Controls_Passed=sum(x['Status']=='PASS' for x in controls),Controls_Failed=sum(x['Status']=='FAIL' for x in controls),Design_Passed=passed,Ready_For_Implementation=passed,Views_Designed=len(reports.get('view_specifications.json',[])),Production_SHA256=before.get(prod),Production_Promoted=False,Production_Write_Operations=0,Business_KPIs_Certified=0,Public_Release_Approved=False,Execution_Error=error,Archive=str(out),Report_SHA256={p.name:sha(p) for p in out.iterdir() if p.suffix in ('.json','.sql')});(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
