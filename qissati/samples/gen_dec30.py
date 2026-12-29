# Builds qissati/samples/dec30.json (d032 Euclidean division for Israa, d033 7x8). Run: python qissati/samples/gen_dec30.py
import json, pathlib
OR='var(--or)'; GR='#1E8E5A'; YB='#FFE9A8'; PK='#FFD9E0'; SO='var(--soft)'
def o(k,t=None,x=None,y=None,s=None,at=0,**kw):
    d={'k':k,'at':at}
    for n,v in (('t',t),('x',x),('y',y),('s',s)):
        if v is not None: d[n]=v
    d.update(kw); return d
def beat(who,say,ops,step=None,cheer=False,gap=.22):
    c={'board':{'ops':ops}}
    if step is not None: c['board']['step']=step
    b={'who':who,'lang':'ar','say':say,'card':c,'gap':gap}
    if cheer: b['cheer']=True
    return b
def video(vid,head,size,beats,cap):
    for i,b in enumerate(beats,1): b['audio']=f'{vid}_{i:02d}.wav'
    beats[-1]['gap']=.7
    return {'id':vid,'require_audio':True,'no_teaser':True,'headline':{'t':head,'size':size,'top':170},
            'caption':cap+'\nبغيتي ولدك يتعلم وهو كيلعب؟ كتب «لعب» فالخاص 📩','beats':beats}
V=[]
# ---- 1) 17 / 5 : 17 sweets shared between 5 children
C='🍬'; KX=[118,298,478,658,838]
def start(i): return (118+(i%9)*90, 250 if i<9 else 350)      # 9 + 8 sweets on top
def slot(i): kid,rnd=i%5,i//5; return (KX[kid]-52+rnd*52, 470)  # 3 rounds of 5
kids=[o(f'k{j}',['👧','👦'][j%2],KX[j],580,96,f=.73) for j in range(5)]
deal=[]
for i in range(15):
    x,y=slot(i); deal.append(o(f's{i}',x=x,y=y,s=44,f=[.36,.64,.83][i//5]+.012*(i%5)))
def summ(**kw): return [o('eq','17 ÷ 5',478,190,110)]
V.append(video('d032-israa','القسمة الإقليدية 🍬',96,[
 beat('lina','جدّتي، سبعطاش على خمسة؟ ما كتقسمش!',[o('e','17 ÷ 5 = ؟',478,330,170),o('ded','💛 مهدى للصغيرة إسراء',478,560,64,bg=PK,rtl=True)],'صعيبة؟ 😵'),
 beat('jedda','كتقسم! وهاد الفيديو مهدى للصغيرة إسراء، على القسمة الإقليدية.',[o('ded',f=.48,pulse=True)],'مع الجدّة ساهلة 😉'),
 beat('jedda','عندنا سبعطاش حلوة، نفرقوهم على خمسة ديال الدراري.',[{'clear':True,'at':0}]+[o(f's{i}',C,*start(i),72,f=.02+.02*i) for i in range(17)]+kids,'17 🍬 على 5 👧👦'),
 beat('jedda','كل واحد ياخد وحدة، جوج، تلاتة.',deal,'1️⃣ نفرّقو بالتساوي'),
 beat('lina','بقاو جوج!',[o('s15',x=418,y=300,s=110,pulse=True),o('s16',x=538,y=300,s=110,pulse=True)],'شحال بقا؟ 🤔'),
 beat('jedda','ما يكفيوش خمسة، إذن جوج هوما الباقي.',[o('r','الباقي = 2',478,300,84,f=.72,bg=YB,rtl=True,c=OR,pulse=True),o('s15',x=190,s=90,f=.66),o('s16',x=766,s=90,f=.66)],'2️⃣ الباقي'),
 beat('jedda','وكل واحد خدا تلاتة: هادا هو الخارج.',[o('r',y=215,s=72),o('s15',y=215),o('s16',y=215),o('q','الخارج = 3',478,350,84,f=.72,bg=YB,rtl=True,c=GR,pulse=True)],'3️⃣ الخارج'),
 beat('jedda','وباش تتأكدي: خمسة فتلاتة، خمسطاش، وزيدي جوج: سبعطاش.',[{'clear':True,'at':0},o('a','17',150,300,130),o('a1','=',270,300,110,c=SO),o('b','5 × 3',470,300,130,f=.27,c=GR,pulse=True),o('c','+ 2',735,300,130,f=.69,c=OR,pulse=True),
   o('l1','الخارج 3',455,470,56,f=.4,rtl=True,c=GR,bg=YB),o('l2','الباقي 2',770,470,56,f=.75,rtl=True,c=OR,bg=YB),o('ok','✅',150,470,110,f=.9)],'✔️ نتأكدو',cheer=True),
 beat('lina','آه، ساهلة!',[o('ok',f=.3,pulse=True)],'ساهلة 😄'),
 beat('jedda','وعقلي: الباقي ديما صغر من العدد اللي كنقسمو عليه.',[o('l1',out=True),o('l2',out=True),o('ok',out=True),o('w','الباقي <span dir="ltr">2 &lt; 5</span>',478,500,96,f=.2,rtl=True,c=OR,bg=YB,pulse=True)],'⚠️ عقلي عليها'),
 beat('jedda','ودابا نتي يا إسراء: تلاتة وعشرين على ربعة؟',[{'clear':True,'at':0},o('e','23 ÷ 4 = ؟',478,300,160,pulse=True),o('l','الخارج ؟   الباقي ؟',478,500,76,f=.86,rtl=True,bg=YB)],'جرّبي نتي ✍️'),
 beat('jedda','صيفطها لشي ولد كتصعاب عليه القسمة.',[o('l',out=True),o('e',y=270,s=120),o('sh','صيفطها لشي ولد 📤',478,480,84,f=.05,rtl=True,bg=PK,pulse=True)],'كتب الجواب فالتعليق 👇')],
 '17 حلوة على 5 ديال الدراري: كل واحد ياخد 3 (الخارج)، وكيبقاو 2 (الباقي).\n17 = 5 × 3 + 2، والباقي ديما صغر من 5.\nهاد الفيديو مهدى للصغيرة إسراء 💛\n23 على 4 شحال الخارج وشحال الباقي؟ 👇\nصيفطها لشي ولد كتصعاب عليه القسمة.\n#ياسمين_والجدة #القسمة_الإقليدية #الحساب #دارجة #المغرب'))
# ---- 2) 5 6 7 8 : 56 = 7 x 8
X=[170,360,590,800]
def row(ts,f,**kw): return [o(f'n{i}',t,X[i],370,200,f=f[i],**kw) for i,t in enumerate(ts)]
def link(f,e,m): return [o('n0',x=190,f=f),o('n1',x=300,f=f),o('n2',x=560,f=f),o('n3',x=790,f=f),
   o('eq','=',430,370,150,f=e,c=OR,pulse=True),o('x','×',675,370,130,f=m,c=OR,pulse=True)]
V.append(video('d033-7x8','<span dir="ltr">7 × 8 = ؟</span> 🤔',120,[
 beat('lina','جدّتي، عمّي سولني: سبعة فتمنية؟ ونسيتها!',[o('e','7 × 8 = ؟',478,350,190)],'سؤال العم والخال 😅'),
 beat('jedda','عدّي معايا: خمسة، ستة، سبعة، تمنية.',[{'clear':True,'at':0}]+row('5678',[.34,.54,.72,.88],pulse=True),'غير عدّي 👇'),
 beat('lina','هادي كنعرفها!',[],'ساهلة 😄'),
 beat('jedda','إذن راكي عرفتي الجواب: ستة وخمسين هي سبعة فتمنية!',link(.44,.73,.82)+[o(f'n{i}',c=GR,f=.92,pulse=True) for i in range(4)],'⚡ حطّي = و ×',cheer=True),
 beat('lina','واو! خمسة، ستة، سبعة، تمنية!',[o('n0',f=.31,pulse=True),o('n1',f=.53,pulse=True),o('n2',f=.73,pulse=True),o('n3',f=.88,pulse=True)],'<span dir="ltr">5 6 7 8</span>'),
 beat('jedda','وحتى واحد، جوج، تلاتة، ربعة: طناش هي تلاتة فربعة!',[{'clear':True,'at':0}]+row('1234',[.13,.21,.29,.35],pulse=True)+link(.57,.72,.81)+[o(f'n{i}',c=GR,f=.92,pulse=True) for i in range(4)],'وحتى هادي 😮',cheer=True),
 beat('jedda','ونتا، شكون اللي كان كيسولك: عمك ولا خالك؟',[{'clear':True,'at':0},o('a','👨 عمك',712,340,84,f=.68,rtl=True,bg=YB,pulse=True),o('b','🧔 خالك',245,340,84,f=.84,rtl=True,bg=YB,pulse=True)],'كتبها فالتعليق 👇'),
 beat('jedda','صيفطها لشي ولد كيحفظ جدول الضرب.',[o('a',out=True),o('b',out=True),o('e','56 = 7 × 8',478,290,150,c=GR),o('sh','صيفطها لشي ولد 📤',478,480,84,f=.05,rtl=True,bg=PK,pulse=True)],'باش ما ينساهاش 😉')],
 '7 × 8 شحال؟ عدّ غير 5، 6، 7، 8: يعني 56 = 7 × 8.\nوحتى 1، 2، 3، 4: يعني 12 = 3 × 4.\nشكون اللي كان كيسولك على جدول الضرب: عمك ولا خالك؟ 👇\nصيفطها لشي ولد كيحفظ جدول الضرب.\n#ياسمين_والجدة #جدول_الضرب #الحساب #دارجة #المغرب'))
# word start times (fraction of the clip), measured on the recorded voices
WT={'d032-israa': '0 .33 .47 .51 .75 .79|0 .28 .32 .41 .48 .58 .74 .76 .85|0 .13 .25 .5 .66 .73 .83 .89|0 .09 .25 .36 .66 .86|0 .55|0 .13 .24 .48 .59 .69 .87|0 .15 .23 .31 .56 .74 .77|0 .09 .27 .33 .5 .69 .75 .88|0 .61|0 .19 .44 .53 .62 .64 .75 .78 .91|0 .18 .22 .27 .5 .7 .81 .85|0 .26 .38 .5 .68 .74', 'd033-7x8': '0 .29 .41 .54 .66 .86|0 .12 .34 .54 .72 .9|0 .37|0 .1 .17 .24 .46 .58 .73 .8 .88|0 .31 .53 .73 .88|0 .13 .21 .29 .34 .61 .72 .79 .89|0 .27 .34 .37 .42 .68 .79 .85|0 .24 .34 .5 .69 .82'}
for v in V:
    for b,w in zip(v['beats'],WT[v['id']].split('|')):
        b['wt']=[float(x) for x in w.split()]; assert len(b['wt'])==len(b['say'].split()),(v['id'],b['say'])
p=pathlib.Path(__file__).with_name('dec30.json'); p.write_text(json.dumps(V,ensure_ascii=False,indent=1))
for v in V: print(v['id'],len(v['beats']))
