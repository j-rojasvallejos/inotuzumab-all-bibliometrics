"""Recreate four citation maps from aggregate edge lists. See README.md."""
import argparse, csv, math, os
from pathlib import Path
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt, patheffects as pe
from matplotlib.patches import Circle
from matplotlib.collections import LineCollection
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from matplotlib.colors import to_rgb
from analysis_graph import cluster, read_graph, levels
mpl.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'svg.fonttype':'path','svg.hashsalt':'InO-311','axes.linewidth':0})
os.environ.setdefault('SOURCE_DATE_EPOCH', '1797336000')
PALETTE=['#1476AE','#DE622B','#008772','#8062AB','#A7376A']
INK='#142D42'
COLOR={3:PALETTE,4:[PALETTE[0],PALETTE[1]],5:[PALETTE[0],PALETTE[2],PALETTE[1]],6:[PALETTE[0],PALETTE[2]]}
NODES={3:61,4:19,5:57,6:17}
EDGES={3:1011,4:95,5:863,6:133}
WEIGHTS={3:16936,4:287,5:4845,6:2875}

def validate(condition,reason):
    if not condition:raise ValueError(reason)

# Line breaks and abbreviations for print. Raw keys remain in the CSVs.
short={'Univ Texas MD Anderson Canc Ctr':'MD Anderson','Dana Farber Canc Inst':'Dana-Farber',
 'Cleveland Clin':'Cleveland Clinic','Univ Calif Irvine':'UC Irvine',
 'Mem Sloan Kettering Canc Ctr':'Memorial Sloan\nKettering','Massachusetts Gen Hosp':'Massachusetts\nGeneral Hospital',
 'Sarah Cannon Res Inst':'Sarah Cannon\nResearch Institute','Univ Alabama Birmingham':'Univ. of Alabama\nat Birmingham',
 'Univ Penn':'Univ. of Pennsylvania','Stanford Canc Inst':'Stanford Cancer\nInstitute',
 'Fox Chase Canc Ctr':'Fox Chase\nCancer Center','Univ Southern Calif':'Univ. of Southern\nCalifornia',
 'Pfizer Inc':'Pfizer','Genentech Inc':'Genentech','ImmunoGen Inc':'ImmunoGen',
 'Univ Washington':'Univ. of Washington','Univ Chicago':'Univ. of Chicago','Ohio State Univ':'Ohio State Univ.',
 'Univ Colorado':'Univ. of Colorado','ADC Therapeut UK Ltd':'ADC Therapeutics UK',
 'Goethe Univ':'Goethe Univ.',"People's R China":'China','USA':'United States',
 'molecular cancer therapeutics':'Molecular Cancer\nTherapeutics',
 'journal of clinical oncology':'Journal of Clinical\nOncology',
 'clinical cancer research':'Clinical Cancer\nResearch',
 'journal of pharmaceutical and biomedical analysis':'Journal of Pharmaceutical\nand Biomedical Analysis',
 'pediatric blood & cancer':'Pediatric Blood\n& Cancer',
 'british journal of haematology':'British Journal of\nHaematology',
 'american journal of hematology':'American Journal\nof Hematology',
 'international journal of hematology':'International Journal\nof Hematology',
 'investigational new drugs':'Investigational\nNew Drugs',
 'clinical lymphoma myeloma & leukemia':'Clinical Lymphoma,\nMyeloma & Leukemia',
 'gynecologic oncology':'Gynecologic\nOncology',
 "O'Brien SM":"O’Brien SM",'Jacob Jovitta':'Jacob J (Jovitta)'}
def textlabel(n,k):
    return short.get(k,k.title() if n==4 else k)

def layout(n,keys,E,S,groups,radii):
    # Seeded, weight-sensitive spring layout. Pairwise repulsion and attraction
    # are evaluated together at each iteration. Groups initialize positions.
    N=len(keys); idx={s:i for i,s in enumerate(keys)}
    A=np.zeros((N,N),float)
    for (u,v),w in E.items(): A[idx[u],idx[v]]=A[idx[v],idx[u]]=w
    strength=A.sum(axis=0)
    W=(A/((strength[:,None]*strength[None,:])**.38))**.72
    W/=W[W>0].mean()
    rng=np.random.default_rng(1000+n)
    c=np.array([next(i for i,g in enumerate(groups) if k in g) for k in keys])
    angles={3:[2.6,3.96,1.1,-0.45],4:[-.15,2.9],5:[1.45,3.52,5.44],6:[-0.4,2.66]}[n]
    unit=np.array([[math.cos(a),math.sin(a)] for a in angles])[c]
    P=unit*[235,151]+rng.normal(0,100,(N,2))
    r=np.asarray(radii)
    pad=49 if n in (3,5) else 111
    lower=r[:,None]+r[None,:]+pad
    K=177 if N>30 else 255
    mixed=c[:,None]!=c[None,:]
    W*=np.where(mixed,.77,1.)
    for step in range(750):
        t=step/750
        D=P[:,None,:]-P[None,:,:]
        dist=np.sqrt(np.sum(D*D,axis=2)+.001)
        force=K*K/(dist**2)-W*dist/K
        force+=np.maximum(0,lower-dist)*35*N*(.05+t**2)/dist
        vec=np.einsum('ij,ijk->ik',force,D)
        vec-=P*np.array([.09,.24])*N
        vec+=N*(unit*[215,135]-P)*(.17+.35*(1-t)**2)
        bound=np.array([519,297])
        excess=np.maximum(0,np.abs(P)-bound)
        vec-=np.sign(P)*excess*N*35
        P+=vec/np.maximum(400,np.linalg.norm(vec,axis=1))[:,None]*(13*(1-t)**1.15+.005)
        P-=.25*P.mean(axis=0)
    # Map the drawing into the landscape panel, with room for labels.
    P=(P-P.min(axis=0))/np.ptp(P,axis=0)
    return P*np.array([1040,578])+np.array([80,77])

# Small position adjustments in plot units improve the separation of long labels
# and high-weight lines. No adjustment changes an edge, weight, rank or group.
positions={
3:{"Kantarjian HM":(394,461),"O'Brien SM":(228,505),'Liedtke M':(428,558),'Stelljes M':(298,594),
   'Stock W':(519,609),'Advani AS':(540,492),'Gökbuget N':(389,660),'Kebriaei P':(170,456),
   'Wang T':(268,342),'Paccagnella ML':(223,399),'Marks DI':(80,424),'Sartor C':(96,316),
   'Rytting M':(155,382),'DeAngelo DJ':(348,382),'Thomas D':(430,326),
   'Jabbour EJ':(162,275),'Vandendries ER':(547,402),'Sleight B':(663,474),
   'Shah NN':(655,338),'Bhojwani D':(623,567),'Boni J':(553,672),'Zwaan CM':(709,426),
   'Brivio E':(777,391),'Wayne AS':(717,645),'Stetler-Stevenson M':(733,579),
   'Goldenberg DM':(872,327),'Wegener WA':(832,210),'Goy A':(755,275),'Dere RC':(970,301),
   'Bellone S':(834,112),'Birrer MJ':(983,84),'Ravandi F':(533,280),'Cortes J':(476,153),
   'Zheng B':(1102,323),'Samineni D':(1094,166),'Polson AG':(1083,458),'Ratner E':(1025,522),
   'Zammarchi F':(918,481),'Santin AD':(975,407),'Sasaki K':(352,194),'Garris RS':(346,91)},
4:{'journal of pharmaceutical and biomedical analysis':(1041,58),'investigational new drugs':(815,95),
   'gynecologic oncology':(1070,251),'leukemia':(933,395),'pediatric blood & cancer':(952,569),
   'haematologica':(777,248),'journal of clinical oncology':(705,433),'blood':(676,634),
   'molecular cancer therapeutics':(590,75),'clinical cancer research':(552,271),
   'lancet oncology':(235,249),'blood advances':(379,130),'cancers':(78,227),
   'cancer':(322,453),'clinical lymphoma myeloma & leukemia':(159,89),
   'international journal of hematology':(378,640),'american journal of hematology':(110,456),
   'leukemia research':(130,620),'british journal of haematology':(512,514)},
5:{'Univ Penn':(707,176),'Univ Cattolica Sacro Cuore':(826,139),'Mem Sloan Kettering Canc Ctr':(559,199),
   'Massachusetts Gen Hosp':(583,78),'Natl Canc Ctr':(681,96),'Univ Colorado':(895,98),
   'Sarah Cannon Res Inst':(164,164),'Washington Univ':(245,266),'Univ Oklahoma':(271,141),
   'Yale Univ':(100,190),'Fox Chase Canc Ctr':(393,103),'Univ Manchester':(302,338),
   'Univ Alabama Birmingham':(350,480),'Univ Washington':(539,406),'Cleveland Clin':(698,318),
   'Stanford Univ':(558,294),'Univ Hosp Munster':(826,364),'Univ Texas MD Anderson Canc Ctr':(542,535),
   'NCI':(843,276),'St Jude Childrens Res Hosp':(886,194),'Princess Maxima Ctr Pediat Oncol':(1134,310),'Univ Chicago':(730,566),'Univ Bologna':(875,642),
   'Karmanos Canc Inst':(878,565),'Stanford Canc Inst':(758,654),'Goethe Univ':(926,512),
   'Johns Hopkins Univ':(1050,483),'Amgen Inc':(460,621),'Med Coll Wisconsin':(341,570),
   'Ohio State Univ':(241,431),'Harvard Med Sch':(108,466),'Univ Wisconsin':(214,538),
   'Fred Hutchinson Canc Res Ctr':(374,379),'ImmunoGen Inc':(135,326),'Hackensack Univ':(71,255),
   'Univ Calif Davis':(183,257),'Columbia Univ':(57,391),'Daiichi Sankyo Co Ltd':(476,123),
   'Seattle Genet Inc':(312,204),'Univ Calif San Francisco':(923,239),
   'Florida Canc Specialists':(519,254),'ADC Therapeut UK Ltd':(393,305),'Weill Cornell Med Coll':(494,343),
   'Univ Southern Calif':(1012,345),'Univ Calif Irvine':(932,417),'Dana Farber Canc Inst':(667,422)},
6:{'Germany':(699,460),'England':(936,588),'Japan':(449,492),'Spain':(684,59),
   'USA':(598,276),'Belgium':(877,247),'Canada':(1048,432),'South Korea':(1109,226),
   "People's R China":(925,72),'Italy':(628,656),'Netherlands':(373,650),'Czech Republic':(119,337),
   'France':(329,300),'Denmark':(159,130),'Switzerland':(405,93),'Australia':(131,611)}
}
def text_box(s,size,bold):
    fp=FontProperties(family='DejaVu Sans',weight='bold' if bold else 'normal')
    lines=s.splitlines()
    w=max(TextPath((0,0),t,size=size,prop=fp).get_extents().width for t in lines)
    return w+12,size*(len(lines)*1.06)+7

def labels(nodes):
    # Try unobstructed positions first. Minimize conflict with other labels
    # using a fixed ordering and a coordinate-wise refinement.
    order=[k for k,x in nodes.items() if x['show']]
    pos=np.array([(x['x'],x['y'],x['r']) for x in nodes.values()])
    candidates={};base={};chosen={}
    for k in order:
        z=nodes[k];x,y,r=z['x'],z['y'],z['r']
        w,h=text_box(z['label'],z['font'],z['bold']); w/=2;h/=2
        opts=[]
        for gap in [1,11,24,45]:
            for sx,sy in [(0,1),(0,-1),(1,0),(-1,0),(.68,1),(-.68,1),(.68,-1),(-.68,-1),(1,.68),(1,-.68),(-1,.68),(-1,-.68)]:
                dx=(r+gap+w)*sx;dy=(r+gap+h)*sy
                xc=x+dx;yc=y+dy
                if xc<w+5 or xc>1195-w or yc<h+2 or yc>720-h:continue
                dist=np.hypot(np.maximum(0,np.abs(pos[:,0]-xc)-w),np.maximum(0,np.abs(pos[:,1]-yc)-h))-pos[:,2]
                exp=np.maximum(0,-dist)
                penalty=600*np.count_nonzero(exp)+80*exp.sum()
                penalty+=max(0,8-np.sort(dist)[1])*1.5
                penalty+=gap*2+(abs(dx)+abs(dy))*.09+5*(sx!=0)+4*(sy<0)+8*(sx*sy!=0)
                penalty-=((x-600)*dx+(y-360)*dy)*.00015
                opts.append((xc,yc,w,h,penalty))
        ar=np.array(opts)
        candidates[k]=ar[:,:4];base[k]=ar[:,4]
    for run in range(9):
        for k in order[::1 if run%2==0 else -1]:
            ar=candidates[k];cost=base[k].copy()
            for k2,t in chosen.items():
                if k2==k:continue
                overlap=np.maximum(0,ar[:,2:]+t[2:]+[3,3]-np.abs(ar[:,:2]-t[:2]))
                area=overlap[:,0]*overlap[:,1]
                cost+=900*(area>0)+area*5
            chosen[k]=ar[np.argmin(cost)]
    # Anchor selected labels on the less congested side of their node.
    anchors={"Univ Texas MD Anderson Canc Ctr":(536,577),"Mem Sloan Kettering Canc Ctr":(553,159),
             "Univ Alabama Birmingham":(355,522),"Sarah Cannon Res Inst":(163,106),
             "Cleveland Clin":(698,280),"NCI":(842,244),"Univ Southern Calif":(1000,306),"Fox Chase Canc Ctr":(394,57),"Univ Washington":(420,411),"Ohio State Univ":(222,461),"Jabbour EJ":(153,235)}
    for k in anchors:
        if k in chosen:chosen[k][:2]=anchors[k]
    for k in order:
        a,b,w,h=chosen[k];z=nodes[k];z['lx']=a;z['ly']=b
        for k2 in nodes:
            if k2==k:continue
            w2=nodes[k2];d=math.hypot(max(0,abs(w2['x']-a)-w),max(0,abs(w2['y']-b)-h))-w2['r']
            if d<-.5: print('label touches node',k,k2,round(d,2))
        for k2 in chosen:
            if k2<k:
                xx,yy,ww,hh=chosen[k2]
                if abs(xx-a)<ww+w and abs(yy-b)<hh+h:print('label collision',k,k2)

def map_nodes(n,E,S,counts):
    keys=sorted(S,key=lambda s:(-S[s],s))
    groups,q=cluster(E,S)
    keep=set(keys)
    if n in (3,5):
        keep={s for s in keys if counts[s]>=10}
        for g in groups:
            keep.update(sorted(g,key=lambda k:(-S[k],k))[:3])
    big=n in (4,6)
    r=[(7 if big else 5.8)+(28 if big else 17.5)*math.sqrt(S[k]/max(S.values())) for k in keys]
    P=layout(n,keys,E,S,groups,r)
    for j,key in enumerate(keys):
        if key in positions[n]: P[j]=positions[n][key]
    nodes={}
    for i,k in enumerate(keys):
        g=next(j for j,lst in enumerate(groups) if k in lst)
        font=(21.25 if big else 19.5)+(3 if i<3 else 0)+(2 if n==6 else 0)
        if n==4 and k in ('international journal of hematology','journal of pharmaceutical and biomedical analysis','clinical lymphoma myeloma & leukemia'):font=19.7
        nodes[k]=dict(name=k,label=textlabel(n,k),x=P[i,0],y=P[i,1],r=r[i],color=COLOR[n][g],show=int(k in keep),TLS=S[k],lx=P[i,0],ly=P[i,1],font=font,cluster=g+1,bold=int(i<3))
    labels(nodes)
    rows=[{k:round(float(x),4) if isinstance(x,(float,np.floating)) else x for k,x in z.items()} for z in nodes.values()]
    print(f'Figure {n}: {len(S)} nodes ({len(keep)} labeled), {len(E)} links, weight {sum(E.values())}, {len(groups)} groups, Q={q:.6f}')
    return rows

def write_map(rows,out):
    with out.open('w',encoding='utf-8',newline='') as f:
        dst=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        dst.writeheader();dst.writerows(rows)
def read_map(inp):
    with inp.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    for z in rows:
        for k in ('x','y','r','font','lx','ly'): z[k]=float(z[k])
        for k in ('show','TLS','cluster','bold'):z[k]=int(z[k])
    return rows

def export_vos(rows,E,target,n):
    target.mkdir(exist_ok=True,parents=True)
    ids={z['name']:i for i,z in enumerate(rows,1)}
    with (target/f'Figure_{n}_map.txt').open('w',encoding='utf-8',newline='') as f:
        f.write('id\tlabel\tx\ty\tcluster\tweight<Total link strength>\n')
        for i,z in enumerate(rows,1):
            label=z['label'].replace('\n',' ').replace('"','""')
            if ',' in label or ';' in label:label='"'+label+'"'
            f.write(f"{i}\t{label}\t{(z['x']-600)/380:.9f}\t{(360-z['y'])/380:.9f}\t{z['cluster']}\t{z['TLS']}\n")
    with (target/f'Figure_{n}_network.txt').open('w',encoding='utf-8',newline='') as f:
        for a,b,w in sorted((min(ids[a],ids[b]),max(ids[a],ids[b]),w) for (a,b),w in E.items()):
            f.write(f'{a}\t{b}\t{w}\n')

def render(n,rows,E,out,dpi,formats):
    fig=plt.figure(figsize=(12,8),facecolor='white')
    ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,1200),ylim=(800,0));ax.axis('off')
    def dot(x,y,r,col,border=0):
        ax.add_patch(Circle((x,y),r,linewidth=border*.72,facecolor=col,edgecolor='white',zorder=4))
    def put(x,y,s,size=21,ha='center',bold=False,halo=False):
        t=ax.text(x,y,s,ha=ha,va='center',linespacing=1.02,fontsize=size*.72,
                color=INK,weight='bold' if bold else 'normal',zorder=6)
        if halo:t.set_path_effects([pe.withStroke(linewidth=4,foreground='white',alpha=.97)])
    tbl={z['name']:z for z in rows}
    dense=n in (3,5)
    segments=[];colors=[];widths=[]
    high=max(E.values())
    for (a,b),v in sorted(E.items(),key=lambda x:(x[1],x[0])):
        u,t=tbl[a],tbl[b];x,y=u['x'],u['y'];x2,y2=t['x'],t['y']
        same=u['color']==t['color']
        normalized=v/high
        width=(.53+5.6*normalized**.8) if dense else (1.1+7.9*normalized**.75)
        alpha=(.127+.50*normalized**.71) if dense else (.18+.55*normalized**.76)
        col=to_rgb(u['color'] if same else '#66859B')
        if not same:alpha*=.68
        d=np.linspace(0,1,21)
        bend=.082 if (a>b)==(x>x2) else -.082
        # Route lines away from unrelated nodes. Dense maps still include all links.
        if not dense or normalized>.12:
            obstacles=np.array([[j['x'],j['y'],j['r']] for j in rows if j['name'] not in (a,b)])
            options=np.array([bend,-bend,0.,.21,-.21,.34,-.34,.48,-.48])
            arc=options[:,None]*d*(1-d)
            xs=x+d*(x2-x)+arc*(y2-y)
            ys=y+d*(y2-y)-arc*(x2-x)
            gap=np.hypot(xs[:,:,None]-obstacles[:,0],ys[:,:,None]-obstacles[:,1])-obstacles[:,2]-width*.5
            hit=np.maximum(0.,4.-np.min(gap,axis=1))
            scores=np.minimum(30,hit).sum(axis=1)+np.arange(len(options))*.55
            bend=options[np.argmin(scores)]
        curve=d*(1-d)*bend
        segments.append(np.column_stack((x+d*(x2-x)+curve*(y2-y),y+d*(y2-y)-curve*(x2-x))))
        colors.append((*col,alpha));widths.append(width*.72)
    ax.add_collection(LineCollection(segments,colors=colors,linewidths=widths,zorder=1))
    for z in rows[::-1]:
        dot(z['x'],z['y'],z['r'],z['color'],2.4)
    for z in rows:
        if z['show']:
            put(z['lx'],z['ly'],z['label'],z['font'],bold=z['bold'],halo=True)
    ax.plot([20,1180],[735,735],lw=.8,color='#B5C6CF')
    dot(36,768,6,INK);dot(65,768,12.6,INK)
    put(91,768,'Total link strength',21,'left')
    for i,w in enumerate((1,4.2)):ax.plot([424,477],[764+10*i]*2,color=INK,lw=w,solid_capstyle='round')
    put(493,768,'Citation link weight',21,'left')
    for i,c in enumerate(sorted(set(t['cluster'] for t in rows))):dot(831+i*21,768,9,COLOR[n][c-1])
    put(831+len(set(t['cluster'] for t in rows))*21+9,768,'Network group',21,'left')
    for ext in formats:
        fig.savefig(out/f'Figure_{n}.{ext}',dpi=dpi,facecolor='white')
    plt.close(fig)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,default=Path('networks'))
    p.add_argument('--public',type=Path,help='If supplied, read Figures 4 and 6 directly from the repository networks directory.')
    p.add_argument('--figures',nargs='+',type=int,choices=list(levels),default=list(levels))
    p.add_argument('--out',type=Path,default=Path('plots'))
    p.add_argument('--maps',type=Path,default=Path('networks'))
    p.add_argument('--recalculate',action='store_true',help='Recompute coordinates from the edge lists instead of reusing the fixed map CSVs.')
    p.add_argument('--dpi',type=int,default=300)
    p.add_argument('--formats',nargs='+',choices=['png','pdf','svg'],default=['png','pdf','svg'])
    args=p.parse_args()
    if args.recalculate and args.maps.resolve()==Path('networks').resolve():
        args.maps=args.out/'coordinates'
    args.maps.mkdir(parents=True,exist_ok=True)
    args.out.mkdir(parents=True,exist_ok=True)
    for n in args.figures:
        level=levels[n]; dense=n in (3,5)
        src=args.public if not dense and args.public else args.data
        edge=src/f'links_{level}.csv'
        attr=args.data/f'nodes_{level}.csv' if dense else None
        E,S=read_graph(edge,attr);counts={}
        validate((len(S),len(E),sum(E.values()))==(NODES[n],EDGES[n],WEIGHTS[n]),'Unexpected network totals.')
        if dense:
            with attr.open(encoding='utf-8-sig',newline='') as f:
                counts={a['name']:int(a['records']) for a in csv.DictReader(f)}
        fixed=args.maps/f'fig{n}.csv'
        if args.recalculate or not fixed.exists():write_map(map_nodes(n,E,S,counts),fixed)
        rows=read_map(fixed)
        validate(len(rows)==len(S) and {z['name']:z['TLS'] for z in rows}==dict(S),'Network and positions differ.')
        groups,_=cluster(E,S)
        validate([set(group) for group in groups] == [
            {r['name'] for r in rows if r['cluster']==i}
            for i in range(1, len(groups)+1)], 'Group membership differs from the computed network.')
        export_vos(rows,E,args.out/'VOSviewer',n)
        render(n,rows,E,args.out,args.dpi,args.formats)
if __name__=='__main__':main()
