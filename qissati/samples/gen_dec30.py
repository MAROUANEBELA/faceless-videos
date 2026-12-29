# Builds qissati/samples/dec30.json (d032 Euclidean division for Israa, d033 7x8). Run: python qissati/samples/gen_dec30.py
import json, pathlib
OR='var(--or)'; GR='#1E8E5A'; YB='#FFE9A8'; PK='#FFD9E0'; SO='var(--soft)'; BL='var(--bl)'; PU='#7A3EB1'
FQ=[.47,.56,.64,.71,.76,.87,.92]  # when each term of 17 = 5 x 3 + 2 is spoken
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
# ---- 1) Euclidean division: 17 = 5 x 3 + 2, 0 <= remainder < divisor (named terms)
def eqn(f=None,**kw):  # dividend = divisor x quotient + remainder, one colour per term
    return [o('a','17',125,250,150,c=BL),o('=','=',242,250,120,c=SO),o('b','5',335,250,150,c=PU),o('x','×',440,250,110,c=SO),o('q','3',545,250,150,c=GR),o('+','+',665,250,120,c=SO),o('r','2',785,250,150,c=OR)]
def tag(k,t,x,y,c,f=0,s=52,**kw): return o(k,t,x,y,s,f=f,rtl=True,c=c,bg=YB,**kw)
MUL=[('5 × 1 = 5',''),('5 × 2 = 10',''),('5 × 3 = 15',''),('5 × 4 = 20','')]
V.append(video('d032-israa','القسمة الإقليدية ✏️',100,[
 beat('lina','جدّتي، القسمة الإقليدية صعيبة عليّا!',[o('e','17 ÷ 5 = ؟',478,320,170),o('ded','💛 مهدى للصغيرة إسراء',478,560,64,bg=PK,rtl=True)],'صعيبة؟ 😵'),
 beat('jedda','ساهلة! وهاد الفيديو مهدى للصغيرة إسراء، على القسمة الإقليدية.',[o('ded',f=.4,pulse=True)],'مع الجدّة ساهلة 😉'),
 beat('jedda','نقسمو سبعطاش على خمسة: سبعطاش هو المقسوم، وخمسة هي المقسوم عليه.',[o('ded',out=True),{'clear':True,'at':0},o('a','17',300,260,190,c=BL),o('d','÷',478,260,140,c=SO),o('b','5',650,260,190,c=PU),
   tag('ta','المقسوم',220,470,BL,.52,58,pulse=True),tag('tb','المقسوم عليه',650,470,PU,.82,58,pulse=True)],'1️⃣ السميات'),
 beat('jedda','فجدول الخمسة، قلبي على أكبر عدد ما كيفوتش سبعطاش.',[{'clear':True,'at':0}]+[o(f'm{i}',m[0],478,170+i*115,88,f=.05+.1*i) for i,m in enumerate(MUL)]+[o('lim','≤ 17',820,385,84,f=.85,bg=YB,c=BL,pulse=True)],'2️⃣ جدول 5'),
 beat('lina','خمسة، عشرة، خمسطاش! عشرين فايتة!',[o('m0',f=.02,pulse=True),o('m1',f=.3,pulse=True),o('m2',f=.55,c=GR,pulse=True),o('m3',f=.86,c='#D7263D',cross=True)],'أكبر عدد = <span dir="ltr">15</span>'),
 beat('jedda','خمسطاش هي خمسة فتلاتة، إذن الخارِج هو تلاتة.',[o('lim',out=True),o('m0',out=True),o('m1',out=True),o('m3',out=True),o('m2',x=478,y=270,s=150,f=.05),tag('tq','الخارج = 3',478,480,GR,.69,90,pulse=True)],'3️⃣ الخارج'),
 beat('jedda','من خمسطاش لسبعطاش كاين جوج: هادا هو الباقي.',[o('tq',out=True),o('m2',out=True),o('z','17 − 15 = 2',478,270,150,f=.08,c=OR,pulse=True),tag('tr','الباقي = 2',478,480,OR,.82,90,pulse=True)],'4️⃣ الباقي'),
 beat('jedda','ودابا نكتبو القسمة الإقليدية: سبعطاش تساوي خمسة فتلاتة، زائد جوج.',[{'clear':True,'at':0}]+[dict(x,f=v,pulse=True) for x,v in zip(eqn(),FQ)]+[
   tag('ta','المقسوم',140,420,BL,FQ[0]+.02,46),tag('tb','المقسوم عليه',355,520,PU,FQ[2]+.02,46),tag('tq','الخارج',545,420,GR,FQ[4]+.02,46),tag('tr','الباقي',790,420,OR,FQ[6]+.02,46)],'✏️ القسمة الإقليدية',cheer=True),
 beat('jedda','وعقلي: الباقي ديما صغر من المقسوم عليه.',[o(k,out=True) for k in ('ta','tb','tq','tr')]+[o('w','<span style="color:#E4572E">الباقي</span> &nbsp;أصغر من&nbsp; <span style="color:#7A3EB1">المقسوم عليه</span>',478,470,58,f=.25,rtl=True,bg=YB,pulse=True)],'⚠️ الشرط'),
 beat('lina','جوج صغر من خمسة، صحيحة!',[o('w',out=True),o('c','<span style="color:#E4572E">2</span> &lt; <span style="color:#7A3EB1">5</span> ✅',478,470,120,f=.05,pulse=True)],'صحيحة 😄'),
 beat('jedda','ودابا نتي يا إسراء: تلاتة وعشرين على ربعة؟',[{'clear':True,'at':0},o('e','23 = 4 × ؟ + ؟',478,300,135,f=.51,pulse=True)],'جرّبي نتي ✍️'),
 beat('jedda','صيفطها لشي ولد كيقرا القسمة الإقليدية.',[o('e',y=260,s=110),o('sh','صيفطها لشي ولد 📤',478,480,84,f=.05,rtl=True,bg=PK,pulse=True)],'كتب الجواب فالتعليق 👇')],
 'القسمة الإقليدية ديال 17 على 5 ✏️\n17 = 5 × 3 + 2\nالمقسوم = المقسوم عليه × الخارج + الباقي، والباقي ديما صغر من المقسوم عليه.\nهاد الفيديو مهدى للصغيرة إسراء 💛\nودابا 23 على 4: شحال الخارج وشحال الباقي؟ 👇\nصيفطها لشي ولد كيقرا القسمة الإقليدية.\n#ياسمين_والجدة #القسمة_الإقليدية #الحساب #دارجة #المغرب'))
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
WT={'d032-israa': '0 .45 .58 .71 .84|0 .26 .32 .39 .48 .59 .73 .76 .86|0 .12 .21 .24 .39 .49 .52 .7 .79 .82 .92|0 .14 .34 .41 .47 .57 .67 .72 .84|0 .3 .55 .82 .89|0 .2 .26 .35 .59 .69 .83 .87|0 .08 .23 .43 .53 .61 .8 .84|0 .11 .18 .26 .47 .56 .64 .72 .87 .92|0 .23 .47 .58 .67 .71 .86|0 .2 .39 .44 .81|0 .2 .25 .32 .51 .67 .79 .83|0 .23 .34 .4 .53 .7', 'd033-7x8': '0 .29 .41 .54 .66 .86|0 .12 .34 .54 .72 .9|0 .37|0 .1 .17 .24 .46 .58 .73 .8 .88|0 .31 .53 .73 .88|0 .13 .21 .29 .34 .61 .72 .79 .89|0 .27 .34 .37 .42 .68 .79 .85|0 .24 .34 .5 .69 .82'}
for v in V:
    for b,w in zip(v['beats'],WT[v['id']].split('|')):
        b['wt']=[float(x) for x in w.split()]; assert len(b['wt'])==len(b['say'].split()),(v['id'],b['say'])
p=pathlib.Path(__file__).with_name('dec30.json'); p.write_text(json.dumps(V,ensure_ascii=False,indent=1))
for v in V: print(v['id'],len(v['beats']))
