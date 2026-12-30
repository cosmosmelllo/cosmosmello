"""Fills a test copy with invented projects and checks that every part of the Template can come from the Sheet."""
import datetime as D, sys, re, html, os, tempfile
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path[:0]=[HERE,os.path.dirname(HERE)]
TMP=os.path.join(tempfile.gettempdir(),'cosmosmello-test.xlsx')
import make_sheet as M, read_sheet as R, project_page as T
d=D.date
src=[dict(id=f's-000{i}',title=f'Test document {i}',publisher=f'Publisher {i}',date=d(2026,i,3),kind=k,url=f'https://example.com/{i}',language='en') for i,k in enumerate(['Official','Company','News','Research'],1)]
org=[dict(id='north',name='North Rail',legal_name='North Rail Holdings Ltd.',kind='Company',ownership='Private',registered_in='Panama',controlled_by='parent',controlling_country='Canada',control_confirmed='yes',source='s-0002'),
 dict(id='parent',name='Parent Group',kind='Company',ownership='Private',registered_in='Canada'),
 dict(id='state',name='State Rail',legal_name='State Rail S.A.',kind='State-owned company',ownership='State-owned',registered_in='Brazil'),
 dict(id='vehicle',name='Test Bridge Company',kind='Company',ownership='Mixed',registered_in='Brazil'),
 dict(id='buildco',name='Build Works',legal_name='Build Works Inc.',kind='Company',ownership='Private',registered_in='United States'),
 dict(id='agency',name='Transport Agency',kind='Regulator',ownership='State-owned',registered_in='Brazil'),
 dict(id='court',name='Federal Court',kind='Court',ownership='State-owned',registered_in='Brazil'),
 dict(id='bank',name='Development Bank',kind='Development bank',ownership='State-owned',registered_in='International'),
 dict(id='fund',name='Shell Fund',kind='Investor or fund',ownership='Private',registered_in='Panama',controlling_country='China',control_confirmed='no')]
a='yes'
base=dict(summary='A test bridge.',summary_source='s-0001',place='Test City, Pará, Brazil',built_in='Brazil',latitude=-3.4,longitude=-51.9,position='Approximate',place_source='s-0001',status_confirmed_on=d(2026,12,1),status_source='s-0001',total_cost=1000000000,currency='BRL',cost_in_usd=180000000,cost_describes='Estimated total cost',cost_source='s-0003',last_checked=d(2026,12,30),approved=a)
prj=[dict(base,id='test-bridge',name='Test Bridge',sector='Transport',sector_2='Finance',status='Under construction',opening_year=2028,opening_source='s-0004'),
 dict(base,id='test-stopped',name='Test Stopped',sector='Mining',status='Suspended',stage_reached='Licensed',stopped_by='court',stopped_on=d(2026,10,21),stopped_why='Gaps in the study.',stopped_source='s-0001',held_directly='yes')]
rol=[dict(project='test-bridge',organization=o,role=r,source='s-0002',approved=a,**k) for o,r,k in [('buildco','Builder',dict(detail='Main contractor')),('north','Owner',dict(share_percent=62.5,share_date=d(2026,6,30))),('state','Owner',dict(share_percent=37.5,share_date=d(2026,6,30))),('vehicle','Held through',{}),('state','Operator',dict(concession_until=2055)),('agency','Authority',dict(detail='Can stop the works'))]]+[dict(project='test-bridge',organization='parent',role='Builder',detail='DRAFT ROW',source='s-0002')]
mon=[dict(project='test-bridge',funder='bank',amount=600000000,type='Loan',paid_so_far=150000000,paid_date=d(2026,11,1),source='s-0003',approved=a),dict(project='test-bridge',funder='fund',amount=250000000,type='Investment',source='s-0003',approved=a)]
chk=[dict(opened_on=d(2026,12,2),project='test-bridge',section='Money',problem='Sources disagree',source_a='s-0001',says_a='1.0',source_b='s-0003',says_b='1.2',state='Open')]
M.build(TMP,dict(Projects=prj,Organizations=org,Roles=rol,Money=mon,Sources=src,Checks=chk))
db=R.load(TMP);T.NAMES.update({v:k for k,v in db['codes'].items()})
t=[T.render(R.record(db,p)) for p in db['Projects']]
txt=[re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',x.split('<script>')[0]))) for x in t]
want=['Transport, finance, under construction','Test Bridge','A test bridge.','Test City, Pará, Brazil','Expected to open in 2028','Confirmed on 1 Dec 2026','Brazil Host, owner, operator','Canada Owner','United States Builder','Build Works','Main contractor','Build Works Inc.','Private','62.5%','North Rail','Company, Canada','Controlled by Parent Group','37.5%','State Rail','Held through Test Bridge Company','Runs the project day to day','Concession until 2055','Shares on 30 Jun 2026','Transport Agency Public','Can stop the works','R$1 billion','Estimated total cost','About US$180 million','International','R$600 million','Loan','Nov 2026','1 payment','R$250 million','Not confirmed','R$150 million','Panama','Shell Fund','Test document 4','Research','Record test-bridge. Last checked 30 Dec 2026']
print('page 1 missing:',[w for w in want if w not in txt[0]],'| leaks:',[w for w in('DRAFT','China','Sources disagree') if w in txt[0]])
want=['Suspended by Federal Court , 21 Oct 2026','Gaps in the study.','No separate company','Build company Not found']
print('page 2 missing:',[w for w in want if w not in txt[1]])
