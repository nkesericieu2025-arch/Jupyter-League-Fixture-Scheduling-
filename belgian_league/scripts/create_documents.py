"""Build the submission PDFs and exact data figures from current result CSVs.
Run from project folder: python create_documents.py
Requires requirements-docs.txt. No results are invented by this script.
"""
import csv
import io
import json
import math
import runpy
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.mathtext import math_to_image
from matplotlib.font_manager import FontProperties
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'documents';FIG=ROOT/'figures';DOC.mkdir(exist_ok=True);FIG.mkdir(exist_ok=True)
NAVY='#143149';TEAL='#087F8C';GOLD='#D69C36';GRAY='#53616B';LIGHT='#EDF3F6'
def csvread(name):
    with (ROOT/'results'/name).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def number(v):return float(v)
def fmt(v,places=0):return f'{float(v):,.{places}f}'
summary=json.loads((ROOT/'results/usecase_summary.json').read_text())
base=summary['integrated'];pen=base['penalty'];br=base['breaks'];viol=csvread('usecase_violations_integrated.csv');nviol=len(viol)
meta=json.loads((ROOT/'results/baseline_metadata.json').read_text());baseline=csvread('baseline_summary.csv');what=csvread('whatif_summary.csv');wm={r['scenario']:r for r in what};hard=csvread('influence_hard_rules.csv');hm={r['hard_rule_relaxed']:r for r in hard};seeds=csvread('two_phase_seeds.csv');worse=sum(float(r['two_phase_penalty'])>pen for r in seeds)
conflict=csvread('conflict_test.csv') if (ROOT/'results/conflict_test.csv').exists() else []
scale=csvread('scaling.csv') if (ROOT/'results/scaling.csv').exists() else []
teams=list(csv.DictReader((ROOT/'data/teams.csv').open()));codes=[r['code'] for r in teams];name_to_code={r['name']:r['code'] for r in teams};schedule=csvread('usecase_schedule.csv');patterns=summary['patterns_integrated'];care=meta['careful_mean'];improvement=100*(care-pen)/care
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'savefig.facecolor':'white'})
# Exact figures for poster/report.
fig,ax=plt.subplots(figsize=(8.5,3.5),layout='constrained')
values=[care,float(baseline[2]['penalty']),pen];labels=['Filtered assignments\n(mean, one template)','Best template\nassignment','Integrated\noptimum']
bars=ax.bar(labels,values,color=[GOLD,TEAL,NAVY],width=.52)
ax.set_ylabel('Weighted penalty (lower is better)');ax.set_ylim(0,max(values)*1.25)
for b,v in zip(bars,values):ax.text(b.get_x()+b.get_width()/2,v+1.5,fmt(v,1 if v%1 else 0),ha='center',fontweight='bold',fontsize=13)
fig.savefig(FIG/'baseline_comparison.png',dpi=230);fig.savefig(FIG/'baseline_comparison.pdf');plt.close(fig)
a=np.array([[1 if x=='H' else 0 for x in patterns[r['name']]] for r in teams])
from matplotlib.colors import ListedColormap
fig,ax=plt.subplots(figsize=(9,3.4),layout='constrained');ax.imshow(a,cmap=ListedColormap(['#E4EBF0',TEAL]),vmin=0,vmax=1,aspect='auto')
ax.set_xticks(range(14),range(1,15));ax.set_yticks(range(8),codes);ax.tick_params(length=0);ax.set_xlabel('Round')
for i in range(8):
 for j in range(14):ax.text(j,i,'H' if a[i,j] else 'A',ha='center',va='center',color='white' if a[i,j] else NAVY,fontsize=10)
ax.axvline(6.5,color=NAVY,lw=2)
for spine in ax.spines.values():spine.set_visible(False)
fig.savefig(FIG/'home_away_schedule.png',dpi=230);fig.savefig(FIG/'home_away_schedule.pdf');plt.close(fig)
# Full formulation, synchronized with the code.
runpy.run_path(str(ROOT/'document_sources/formulation.py'),run_name='__main__')
# Compact supporting report.
st=getSampleStyleSheet();st.add(ParagraphStyle(name='TitleX',fontName='Helvetica-Bold',fontSize=22,leading=26,spaceAfter=12,textColor=colors.HexColor(NAVY)));st.add(ParagraphStyle(name='BodyX',fontName='Helvetica',fontSize=9.5,leading=13,spaceAfter=6));st.add(ParagraphStyle(name='HeadX',fontName='Helvetica-Bold',fontSize=12,leading=16,spaceBefore=12,spaceAfter=7,textColor=colors.HexColor(NAVY)));st.add(ParagraphStyle(name='SmallX',fontName='Helvetica',fontSize=8.5,leading=11,spaceAfter=5))
flow=[]
def p(t,style='BodyX'):flow.append(Paragraph(t,st[style]))
def h(t):p(t,'HeadX')
def table(rows,widths):
 t=Table([[Paragraph(str(v),st['SmallX']) for v in row] for row in rows],colWidths=widths,hAlign='LEFT',repeatRows=1)
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor(LIGHT)),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),('LINEBELOW',(0,0),(-1,0),.5,colors.HexColor('#B9C9D5'))]));flow.append(t)
def page():flow.append(PageBreak())
p('Scheduling the Belgian Soccer League','TitleX')
p('Results and managerial insights | Optimization I | November 15, 2026','SmallX')
p('Pablo Garma, Adam Bajer and Noa Keseric','SmallX')
p(f'Our eight-club model achieves an optimal weighted penalty of <b>{pen}</b> with <b>{br} breaks</b>. It satisfies every physical and police wish and violates {nviol} lower-priority requests. The independent solver proved both objective stages optimal with zero primary MIP gap.')
h('Problem and decision maker')
p('The league calendar committee must assign opponents and home venues to rounds while reconciling club, police, stadium and broadcaster requests. A valid competition calendar can still disappoint stakeholders; the model makes these conflicts and their costs explicit.')
h('Data and assumptions')
p('The eight real clubs are drawn from the 2006-07 Belgian First Division. All 21 wish rules are invented for this use case; expanding the three rules applying to every round gives 60 constraints. Club Brugge and Cercle share a stadium. The Brussels police restriction, Gent concert booking, anniversaries and festival dates are scenario assumptions, not verified historical events.')
table([['Component','Use-case specification'],['Clubs','CLU, CER, AND, FCB, STA, GNK, GNT, STV'],['Competition','14 rounds; every pair meets once per half; second half mirrors the first'],['Top teams','Club Brugge, Anderlecht, Standard Liege and Genk'],['Priority penalties','Level 1: 15,000; level 2: 500; level 3: 20; level 4: 4; level 5: 1'],['Wish types','A: home; B: away; C: not both home; D: do not meet; E: at most one top fixture'],['Structural rules','At most two consecutive home/away matches; no opening or closing break']],[105,370])
h('Optimization approach')
p('The integrated MILP jointly chooses fixtures and home/away status. Stage 1 minimizes weighted wish violations. Stage 2 preserves that optimum and minimizes breaks. There are 1,000 binary scheduling variables plus 60 integer wish variables (types A-D have bounds 0 and 1). Stadium and police wishes are penalized, not absolute hard constraints.')
p('The simplified two-phase comparison first chooses a feasible schedule using only home/away wishes A-C and minimizes its breaks. It then fixes those home/away values and optimizes all wishes. Unlike the paper, its first phase retains the full fixture-feasibility model.')
h('Verification scope')
p('The Pyomo formulation was reviewed against the equations and CSVs. Pyomo/highspy could not be installed in the verification environment, so the mathematical model and analyses were independently solved with SciPy 1.17.0 / HiGHS. Both implementations are included. Saved fixtures were checked independently of solver violation variables. Full equations appear in Mathematical_Formulation.pdf.')
page()
p('Recommended Calendar','TitleX')
p('Each fixture is listed as home team - away team. The second half reverses the first-half fixtures seven rounds later.','SmallX')
rows=[['Round','Match 1','Match 2','Match 3','Match 4']]
for r in range(1,15):rows.append([str(r)]+[name_to_code[x['home']]+' - '+name_to_code[x['away']] for x in schedule if int(x['round'])==r])
table(rows,[43,108,108,108,108])
p('CLU: Club Brugge; CER: Cercle Brugge; AND: Anderlecht; FCB: FC Brussels; STA: Standard Liege; GNK: Genk; GNT: Gent; STV: Sint-Truiden.','SmallX')
flow.append(Image(str(FIG/'home_away_schedule.png'),width=475,height=145))
h('Requests that cannot all be granted')
rows=[['Wish','Unmet request','Level','Penalty']]
for v in viol:rows.append([v['id'],v['i'] + ': home in round ' + v['r'],v['level'],fmt(v['penalty'])])
table(rows,[43,320,42,70])
p(f'The penalties sum to {pen}: one level-3 wish, two level-4 wishes and one level-5 wish. The solver may choose the other side of equal-cost Bruges and Standard ties. The 18-break lower bound was established separately by minimizing breaks with no wishes. The committee can choose among equally optimal calendars without worsening the objective.')
page()
p('Value and Trade-offs','TitleX')
flow.append(Image(str(FIG/'baseline_comparison.png'),width=475,height=196))
p(f'The template benchmark evaluates all 40,320 club assignments to one valid, minimum-break template. {meta["physical_police"]} assignments satisfy all physical and police wishes ({100*meta["physical_police"]/meta["total"]:.2f}%). Their mean penalty is {care:.2f}; optimization reduces it by {improvement:.1f}%. This is a synthetic assignment benchmark, not measured human performance. The best assignment already reaches 29 in this small example.','SmallX')
h('What-if analysis')
rows=[['Change','Scenario objective','Penalty at base weights','Interpretation']]
for key,title,meaning in [('hard_W14','Grant FC Brussels round 6','Adds 3 points; other wishes absorb the cost.'),('equal_weights','Give every wish weight 1','Violates the invented stadium booking; high-priority protection disappears.'),('clubs_level2','Raise all club wishes to level 2','Changes bargaining power and which club loses.'),('tv_level1','Raise broadcaster rule to level 1','No extra base penalty is needed in the integrated model.'),('hard_W09_W10','Grant both Bruges round-2 home wishes','Forces two shared-stadium conflicts elsewhere in the calendar.')]:
 r=wm[key];rows.append([title,fmt(r['penalty_scenario_weights']),fmt(r['penalty_base_weights']),meaning])
table(rows,[118,72,85,200])
p('Scenario objectives use their modified priorities. Base-weight penalties rescore the resulting fixtures with the original weights; they permit a consistent comparison but are not the changed scenario objective.','SmallX')
h('Three operational insights')
p(f'<b>Valid home/away patterns are scarce.</b> Only 16 first-half patterns satisfy the mirrored season and sequence rules. Eight clubs need distinct patterns because clubs with identical patterns can never meet. Stadium-sharing and police restrictions link pairs of clubs, so a request can affect teams elsewhere in the calendar.')
p('<b>Every request has a price.</b> Granting FC Brussels a round-6 home match raises the best penalty from 29 to 32. The committee can show the opportunity cost before accepting the request. Granting a tied request can instead cost zero and simply change who is disappointed.')
p(f'<b>Mirroring has a measurable cost in this instance.</b> Relaxing it, while retaining one meeting per half and one hosting per pair, reduces the penalty to {fmt(hm["mirrored second half"]["penalty"])} and breaks to {fmt(hm["mirrored second half"]["breaks"])}. This prices a competition-format choice; it does not establish a universal benefit from abandoning mirrored seasons.')
page()
p('Comparison and Conclusions','TitleX')
h('Comparison with Goossens and Spieksma')
table([['Aspect','Original article','Our simplified model'],['Setting','18 clubs, 34 rounds, real stakeholder wishes','8 clubs, 14 rounds, invented wishes'],['Objective','Weighted violations with five priority levels','Same penalty weights; breaks minimized in a separate second stage'],['Methods','Fixed-template assignment, then a two-phase method with pattern assignment and tabu-search improvement','Integrated MILP and simplified two-phase model; exhaustive template assignments for a benchmark'],['Reported outcome','Manual penalty above 75,000; template 11,698; two-phase 1,528 for 2006-07 (Table 3)','Integrated penalty 29; best assignment to the tested template also 29'],['Additional realism','Carry-over effects, fairness and cross-division dependencies','These features are omitted']],[73,201,201])
p('Different seasons and wish sets prevent direct comparison with our 29 points. The paper\'s 2007-08 two-phase penalty was 2,144. Both studies show stakeholder trade-offs; our small template benchmark does not reproduce the paper\'s advantage from moving beyond a fixed template.')
h('Two-phase sensitivity and scaling')
p(f'In the independent 50-seed sweep, the simplified two-phase model was worse than the integrated optimum in <b>{worse}/50 runs ({100*worse/50:.0f}%)</b>. This is sensitivity to equally good phase-1 choices in this instance, not a population failure rate. Phase 1 ignores opponent-dependent wishes, so its chosen patterns can restrict broadcaster objectives later.')
if conflict:
 cnt=sum(float(r['two_phase_penalty'])>float(r['integrated_penalty']) for r in conflict)
 p(f'Across 25 additional generated eight-team instances, the two-phase penalty exceeded the integrated penalty in {cnt}/25. These are designed synthetic tests and do not establish that the shortcut is generally safe or unsafe.')
if scale:
 rs=[r for r in scale if r['teams']=='18'];opt=sum(r['integrated_status']=='optimal' for r in rs);tpopt=sum(r['two_phase_status']=='optimal' for r in rs)
 if rs:p(f'At 18 teams, the independent scaling run solved {opt}/{len(rs)} integrated instances to optimality within a 60-second primary time limit. Mean integrated runtime was {sum(float(r["integrated_seconds"]) for r in rs)/len(rs):.1f}s; mean two-phase runtime was {sum(float(r["two_phase_seconds"]) for r in rs)/len(rs):.1f}s. The two-phase method established final optimality in {tpopt}/{len(rs)} runs; time limits are not successful fast solves. See statuses and gaps in scaling.csv. With two instances per size, these timings do not establish a general speed ranking.')
h('What full-league use would require')
p('Real and validated stadium, police, broadcasting and European-calendar data; 18 clubs and 34 rounds; carry-over and sporting-fairness constraints; stakeholder approval of penalty weights; and testing across many instances. Any physically impossible event should be imposed as a hard prohibition in operational deployment.')
h('Conclusion')
p(f'We constructed an eight-club scheduling MILP and independently proved an optimum of {pen} penalty points and {br} breaks. It satisfies every physical and police wish in the base case. The main managerial value is the ability to price requests and identify conflicts created by home/away patterns. Because the wish data are invented and the two-phase method is simplified, the numerical findings describe this example rather than the real Belgian league.')
p('Reference: Goossens, D., and Spieksma, F. (2009). Scheduling the Belgian Soccer League. Interfaces 39(2), 109-118. https://doi.org/10.1287/inte.1080.0402. Source for original figures: Table 3, p. 114.','SmallX')
def footer(c,d):
 c.setFont('Helvetica',8);c.setFillColor(colors.HexColor(GRAY));c.drawString(60,30,'Belgian Soccer League | Results and managerial insights');c.drawRightString(535,30,str(d.page))
SimpleDocTemplate(str(DOC/'Results_and_Insights.pdf'),pagesize=(595.28,841.89),leftMargin=60,rightMargin=60,topMargin=45,bottomMargin=55).build(flow,onFirstPage=footer,onLaterPages=footer)
# A1 landscape poster, with a compact narrative and exact result visuals.
W,H=2383.94,1683.78;c=canvas.Canvas(str(DOC/'Belgian_League_Poster.pdf'),pagesize=(W,H));c.setTitle('Scheduling the Belgian Soccer League');c.setAuthor('Pablo Garma, Adam Bajer, Noa Keseric')
def rect(x,y,w,h,color):c.setFillColor(colors.HexColor(color));c.rect(x,y,w,h,fill=1,stroke=0)
def txt(text,x,y,size=24,font='Helvetica',color=NAVY):c.setFont(font,size);c.setFillColor(colors.HexColor(color));c.drawString(x,y,text)
def para(text,x,top,width,size=23,leading=30,color=NAVY,bold=False):
 style=ParagraphStyle(name='poster',fontName='Helvetica-Bold' if bold else 'Helvetica',fontSize=size,leading=leading,textColor=colors.HexColor(color))
 pp=Paragraph(text,style);_,ht=pp.wrap(width,2000);pp.drawOn(c,x,top-ht);return top-ht-18
rect(0,0,W,H,'#FFFFFF');rect(0,H-240,W,240,NAVY)
txt('OPTIMIZATION I  /  AN APPLIED SCHEDULING STUDY',65,H-54,22,color='#B6DAE2')
txt('Scheduling the Belgian Soccer League',65,H-143,67,'Helvetica-Bold','#FFFFFF')
txt('Pablo Garma  |  Adam Bajer  |  Noa Keseric',68,H-198,24,color='#DDEAF0')
card_y=H-415;gap=28;cw=(W-130-2*gap)/3
for k,(value,caption) in enumerate([(str(pen),'optimal weighted penalty'),(str(br),'breaks - minimum possible'),(f'{nviol} / 60','wishes violated; none physical or police')]):
 x=65+k*(cw+gap);rect(x,card_y,cw,140,LIGHT);txt(value,x+26,card_y+66,58,'Helvetica-Bold',TEAL);txt(caption,x+27,card_y+25,23)
colgap=42;colw=(W-130-2*colgap)/3;xs=[65,65+colw+colgap,65+2*(colw+colgap)];top=card_y-48
for x in xs[1:]:rect(x-colgap/2,150,1,top-130,'#DCE6EB')
def ph(text,x,y):txt(text.upper(),x,y,28,'Helvetica-Bold',TEAL);return y-25
# Column one
y=ph('The scheduling problem',xs[0],top)
y=para('The calendar committee balances stadium, police, club and broadcaster requests when assigning opponents and venues.',xs[0],y,colw)
y=ph('Eight clubs and realistic wishes',xs[0],y-14)
clubs='Club Brugge (CLU), Cercle Brugge (CER), Anderlecht (AND), FC Brussels (FCB), Standard (STA), Genk (GNK), Gent (GNT), Sint-Truiden (STV).'
y=para(clubs,xs[0],y,colw,22,29)
y=para('<b>Data:</b> 21 invented rules expand to 60 wishes. Top teams: CLU, AND, STA and GNK.',xs[0],y,colw,22,29)
y=ph('Integrated mixed-integer model',xs[0],y-12)
y=para('<b>Variables:</b> x<sub>ijr</sub> = 1 if i hosts j; h<sub>ir</sub> = 1 if i is home; v<sub>w</sub> counts a wish violation.<br/><b>Hard rules:</b> mirrored round-robin; at most two home/away games in a row; no opening or closing break.',xs[0],y,colw,22,29)
y=para('<b>Stage 1:</b> minimize weighted wish penalties.<br/><b>Stage 2:</b> preserve that optimum and minimize breaks.',xs[0],y,colw,22,29)
buf=io.BytesIO();math_to_image(r'$\min\ \sum_{w\in W}p_{\ell(w)}v_w$',buf,prop=FontProperties(size=23),dpi=180,format='png');buf.seek(0);im=ImageReader(buf);iw,ih=im.getSize();width=min(colw*.7,iw*72/180);height=ih/iw*width;c.drawImage(im,xs[0],y-height,width,height,mask='auto');y-=height+25
y=para('<b>Priority weights:</b> 15,000 / 500 / 20 / 4 / 1.<br/>Wish types: home, away, not both home, do not meet, and at most one top-team fixture.',xs[0],y,colw,21,28)
# Compact core equations supplement the full formulation PDF.
for formula in [r'\sum_{j\ne i}(x_{ijr}+x_{jir})=1', r'x_{ij,r+7}=x_{jir},\quad x_{ijr},h_{ir}\in\{0,1\}',r'h_{i_wr_w}+h_{j_wr_w}\leq1+v_w']:
 b=io.BytesIO();math_to_image('$'+formula+'$',b,prop=FontProperties(size=21),dpi=180,format='png');b.seek(0);im=ImageReader(b);iw,ih=im.getSize();ww=min(colw*.92,iw*72/180);hh=ih/iw*ww;c.drawImage(im,xs[0],y-hh,ww,hh,mask='auto');y-=hh+19
if y<125:raise RuntimeError('Poster left column overflow')
# Column two
y=ph('Recommended home and away calendar',xs[1],top)
c.drawImage(str(FIG/'home_away_schedule.png'),xs[1],y-285,colw,285,mask='auto');y-=300
y=para('H = home; A = away. The full fixture list and four unmet requests appear in the supporting report.',xs[1],y,colw,20,26)
y=ph('Optimization prices the compromises',xs[1],y-8)
c.drawImage(str(FIG/'baseline_comparison.png'),xs[1],y-294,colw,294,mask='auto');y-=310
y=para(f'{meta["physical_police"]} of 40,320 assignments to one valid template satisfy all physical and police wishes. Their mean penalty is {care:.2f}; integrated optimization reduces it by <b>{improvement:.1f}%</b>.',xs[1],y,colw,22,29)
y=para('This is a synthetic assignment benchmark, not measured human performance. The best assignment to this template also achieves 29.',xs[1],y,colw,20,27)
# Column three
y=ph('What changes when requests change?',xs[2],top)
postrows=[['Scenario','Base-weight penalty'],['Base','29'],['Grant FC Brussels round 6',fmt(wm['hard_W14']['penalty_base_weights'])],['Equal weights',fmt(wm['equal_weights']['penalty_base_weights'])],['Raise broadcaster priority',fmt(wm['tv_level1']['penalty_base_weights'])],['Relax mirrored second half',fmt(hm['mirrored second half']['penalty'])]]
style=ParagraphStyle(name='posttable',fontName='Helvetica',fontSize=22,leading=28,textColor=colors.HexColor(NAVY))
t=Table([[Paragraph(str(v),style) for v in row] for row in postrows],colWidths=[colw*.66,colw*.34]);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor(LIGHT)),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),10),('TOPPADDING',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),9)]));_,ht=t.wrap(colw,1000);t.drawOn(c,xs[2],y-ht);y-=ht+23
y=ph('What the committee should learn',xs[2],y-5)
y=para('<b>Patterns are scarce.</b> Only 16 first-half patterns satisfy the hard rules; the eight clubs need distinct ones. Nearby clubs\' requests compete through the full calendar.',xs[2],y,colw,22,29)
y=para('<b>A wish has an opportunity cost.</b> Granting FC Brussels its requested home match costs 3 points. Equal weights instead sacrifice Gent\'s booked stadium.',xs[2],y,colw,22,29)
y=para(f'<b>Early choices can lock in losses.</b> The simplified two-phase method scored above 29 in {worse}/50 seed runs; phase 1 ignores broadcaster match wishes.',xs[2],y,colw,22,29)
y=ph('Comparison and limitation',xs[2],y-8)
y=para('The paper improved real 18-club calendars using phased optimization. Our smaller template already reaches the optimum. Synthetic wishes and limited scaling tests prevent claims about real-league performance.',xs[2],y,colw,21,28)
if y<125:raise RuntimeError(f'Poster column overflow: {y}')
rect(65,100,W-130,2,'#D7E2E8')
para('Reference: Goossens and Spieksma (2009), Interfaces 39(2), 109-118. DOI: 10.1287/inte.1080.0402.  |  Independent verification: SciPy/HiGHS; Pyomo course implementation included.',65,79,W-130,17,22,color=GRAY)
c.showPage();c.save()
print('Created poster, formulation, report and figures in',DOC)
