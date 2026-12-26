# Builds qissati/samples/dec27-29.json (d026..d031). Run: python qissati/samples/gen_dec27.py
import json, pathlib
W=956; BL='var(--bl)'; OR='var(--or)'; GR='#1E8E5A'; RD='#D7263D'; YB='#FFE9A8'; WH='#FFFFFF'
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
    beats[-1]['gap']=1.0
    return {'id':vid,'require_audio':True,'no_teaser':True,'headline':{'t':head,'size':size,'top':170},
            'caption':cap+'\nبغيتي ولدك يتعلم وهو كيلعب؟ كتب «لعب» فالخاص 📩','beats':beats}
V=[]
# 1) a / à
V.append(video('d026-a','a ولا <em>à</em> ؟ 🤔',104,[
 beat('lina','جدّتي، a ولا à ؟',[o('p','Il',175,280,110),o('b','___',345,280,110,c=OR),o('r','un ballon',640,280,110),o('c1','a',340,500,130,bg=YB),o('c2','à',620,500,130,bg=YB)],'شنو نكتبو؟ 🤔'),
 beat('jedda','حطّي فبلاصتها avait.',[o('c1',out=True),o('c2',out=True),o('p',x=90),o('b','avait',305,None or 280,110,at=.55,c=OR,pulse=True),o('r',x=665)],'1️⃣ حطّ avait'),
 beat('jedda','إلا تقادات الجملة: a بلا أكسون.',[o('ok','✅',478,420,120,at=.2),o('b','a',305,280,130,at=1.2,c=GR,pulse=True)],'2️⃣ تقادات ← <span dir="ltr">a</span>'),
 beat('lina','وهادي: Il va ___ l\'école ؟',[{'clear':True,'at':0},o('p','Il va',180,280,110),o('b','___',400,280,110,c=OR),o('r',"l'école",660,280,110)],'وهادي؟ 🤔'),
 beat('lina','Il va avait l\'école ؟ ما كتقادش! إذن à !',[o('p',x=110),o('b','avait',375,280,110,c=OR),o('r',x=690),o('b',cross=True,at=1.0),o('n','❌',375,420,100,at=1.15),o('b',out=True,at=2.0),o('n',out=True,at=2.0),o('a','à',400,280,150,at=2.1,c=GR,pulse=True),o('p',x=180,at=2.1),o('r',x=660,at=2.1)],'ما تقاداتش ← <span dir="ltr">à</span>',cheer=False),
 beat('jedda','ودابا نتا: Léa ___ faim.',[{'clear':True,'at':0},o('p','Léa',270,290,120),o('b','___',470,290,120,c=OR),o('r','faim',680,290,120),o('q','a ولا à ؟',478,490,90,at=.5,bg=YB,rtl=True,pulse=True)],'جرّب نتا ✍️')],
 'a ولا à؟ 🤔 حطّ «avait»: إلا تقادات الجملة كتب a، وإلا لا كتب à.\nLéa ___ faim: شنو كتكتب؟ 👇\n#ياسمين_والجدة #الفرنسية #orthographe #دارجة #المغرب'))
# 2) 100 - 37
def sub(a,b): return [o('h','100',250,200,150),o('m','−',420,200,150,c=OR),o('a',a,560,200,150),o('b',b,660,200,150),]
V.append(video('d027-mya','100 − 37 بلا سلف 😮',88,[
 beat('lina','جدّتي، مية ناقص سبعة وتلاتين؟',sub('3','7')+[o('q','= ؟',820,200,130,c=OR)],'صعيبة؟ 😵'),
 beat('jedda','الأول من تسعود، واللخر من عشرة.',[o('n9','9',560,345,100,at=.45,bg=YB,pulse=True),o('n10','10',700,345,100,at=1.45,bg=YB,pulse=True),o('a',x=560),o('b',x=700),o('q',x=850)],'الحيلة: 9️⃣ ثم 🔟'),
 beat('lina','تسعود ناقص تلاتة: ستة!',[o('a',pulse=True),o('r1','9 − 3 = <span style="color:#1E8E5A">6</span>',320,500,90,at=.2)],'1️⃣ الرقم الأول'),
 beat('lina','وعشرة ناقص سبعة: تلاتة!',[o('b',pulse=True),o('r2','10 − 7 = <span style="color:#1E8E5A">3</span>',680,500,90,at=.2)],'2️⃣ الرقم اللخر'),
 beat('lina','تلاتة وستين!',[{'clear':True,'at':0},o('e','100 − 37 =',370,330,120),o('z','63',760,330,200,c=GR,pulse=True)],'⚡ فثانية',cheer=True),
 beat('jedda','ودابا نتا: مية ناقص ربعة وخمسين؟',[{'clear':True,'at':0},o('e','100 − 54 = ؟',478,330,140,pulse=True)],'جرّب نتا ✍️')],
 '100 − 37 بلا سلف 😮 الرقم الأول من 9، واللخر من 10.\n100 − 54 شحال؟ 👇\n#ياسمين_والجدة #الحساب #الرياضيات #دارجة #المغرب'))
# 3) x11
def split(a,b,at=0): return [o('d1',a,410,360,190,at=at),o('d2',b,540,360,190,at=at)]
V.append(video('d028-x11','× 11 فثانية ⚡',104,[
 beat('lina','جدّتي، حداش فتلاتة وعشرين؟',[o('e','11 × 23 = ؟',478,300,140)],'صعيبة؟ 😵'),
 beat('jedda','فرّقي الجوج على التلاتة.',[o('e','11 × 23',478,160,80)]+split('2','3')+[o('d1',x=250,at=.4),o('d2',x=710,at=.4)],'1️⃣ فرّقهم ↔️'),
 beat('jedda','وجمعيهم، وحطّي المجموع فالوسط.',[o('s','2 + 3',478,540,80,at=.2,bg=YB),o('mid','5',478,540,190,at=1.3,c=OR),o('mid',x=478,y=360,at=1.6),o('s',out=True,at=1.6),o('d1',x=330,at=1.8),o('d2',x=626,at=1.8)],'2️⃣ المجموع فالوسط'),
 beat('lina','ميتين وتلاتة وخمسين!',[o('d1',c=GR,pulse=True),o('mid',c=GR,pulse=True),o('d2',c=GR,pulse=True)],'⚡ <span dir="ltr">11 × 23 = 253</span>',cheer=True),
 beat('jedda','دابا حداش فربعة وخمسين.',[{'clear':True,'at':0},o('e','11 × 54',478,160,80)]+split('5','4')+[o('d1',x=250,at=.5),o('d2',x=710,at=.5)],'عاود نفس الحيلة'),
 beat('lina','خمسمية وربعة وتسعين!',[o('mid','9',478,360,190,c=OR),o('s','5 + 4 = 9',478,540,80,bg=YB),o('d1',x=330,at=.6),o('d2',x=626,at=.6),o('d1',c=GR,at=.8),o('mid',c=GR,at=.8),o('d2',c=GR,at=.8)],'⚡ <span dir="ltr">594</span>',cheer=True),
 beat('jedda','ودابا نتا: حداش فتنين وسبعين؟',[{'clear':True,'at':0},o('e','11 × 72 = ؟',478,300,140,pulse=True),o('w','(خدامة ملّي المجموع أقل من 10)',478,480,46,rtl=True,c='var(--soft)')],'جرّب نتا ✍️')],
 '× 11 فثانية ⚡ فرّق الرقمين وحطّ المجموع فالوسط (ملّي يكون أقل من 10).\n11 × 72 شحال؟ 👇\n#ياسمين_والجدة #الحساب #جدول_الضرب #دارجة #المغرب'))
# 4) et / est
def sent(a,b,xa,xb,xc): return [o('p',a,xa,280,100),o('b','___',xb,280,100,c=OR),o('r',b,xc,280,100)]
V.append(video('d029-est','et ولا <em>est</em> ؟ 🤔',104,[
 beat('lina','جدّتي، et ولا est ؟',sent('Le ciel','bleu',220,470,720)+[o('c1','et',340,500,120,bg=YB),o('c2','est',620,500,120,bg=YB)],'شنو نكتبو؟ 🤔'),
 beat('jedda','جرّبي فبلاصتها était.',[o('c1',out=True),o('c2',out=True),o('p',x=190),o('b','était',470,280,100,at=.6,c=OR,pulse=True),o('r',x=750)],'1️⃣ حطّ était'),
 beat('lina','Le ciel était bleu. تقادات!',[o('ok','✅',478,440,130,at=1.0,pulse=True)],'تقادات 👍'),
 beat('jedda','إذن كنكتبو est.',[o('ok',out=True),o('b','est',470,280,130,at=.4,c=GR,pulse=True)],'2️⃣ تقادات ← <span dir="ltr">est</span>',cheer=True),
 beat('lina','Papa était maman ؟ لا! إذن et !',[{'clear':True,'at':0},o('p','Papa',210,280,100),o('b','était',470,280,100,c=OR),o('r','maman',750,280,100),o('b',cross=True,at=1.0),o('b',out=True,at=1.9),o('a','et',470,280,140,at=2.0,c=GR,pulse=True)],'ما تقاداتش ← <span dir="ltr">et</span>',cheer=False),
 beat('jedda','ودابا نتا: Mon sac ___ rouge.',[{'clear':True,'at':0}]+sent('Mon sac','rouge',210,470,730)+[o('q','et ولا est ؟',478,490,86,at=.5,bg=YB,rtl=True,pulse=True)],'جرّب نتا ✍️')],
 'et ولا est؟ 🤔 حطّ «était»: إلا تقادات الجملة كتب est، وإلا لا كتب et.\nMon sac ___ rouge: شنو كتكتب؟ 👇\n#ياسمين_والجدة #الفرنسية #orthographe #دارجة #المغرب'))
# 5) x5
V.append(video('d030-x5','× 5 فثانية ✋',104,[
 beat('lina','جدّتي، تمنطاش فخمسة؟',[o('e','18 × 5 = ؟',478,300,140)],'صعيبة؟ 😵'),
 beat('jedda','خدي النص ديالها.',[o('e','18 × 5',478,160,80),o('n','18',478,370,190),o('h','÷ 2',700,370,100,c=OR,at=.4,pulse=True)],'1️⃣ خد النص ✂️'),
 beat('lina','النص ديال تمنطاش: تسعود!',[o('n',out=True,at=.9),o('h',out=True,at=.9),o('half','9',430,370,220,c=OR,at=1.0,pulse=True)],'النص = <span dir="ltr">9</span>'),
 beat('jedda','وزيدي صفر من بعدو.',[o('zero','0',590,370,220,c=GR,at=.5,pulse=True)],'2️⃣ زيد صفر'),
 beat('lina','تسعين!',[o('half',c=GR),o('e','18 × 5 = 90',478,160,90,pulse=True)],'⚡ فثانية',cheer=True),
 beat('lina','ربعة وعشرين فخمسة؟ طناش وصفر: مية وعشرين!',[{'clear':True,'at':0},o('e','24 × 5',478,170,110),o('half','12',420,370,220,c=OR,at=1.7,pulse=True),o('zero','0',630,370,220,c=GR,at=2.5,pulse=True),o('half',c=GR,at=3.2)],'عاود نفس الحيلة',cheer=False),
 beat('jedda','ودابا نتا: سطاش فخمسة؟',[{'clear':True,'at':0},o('e','16 × 5 = ؟',478,300,140,pulse=True),o('w','(للأعداد الزوجية)',478,480,52,rtl=True,c='var(--soft)')],'جرّب نتا ✍️')],
 '× 5 فثانية ✋ خد النص وزيد صفر (للأعداد الزوجية).\n16 × 5 شحال؟ 👇\n#ياسمين_والجدة #الحساب #جدول_الضرب #دارجة #المغرب'))
# 6) ta marbuta / mabsuta
def word(stem): return [o('stem',stem,540,290,190,rtl=True)]
V.append(video('d031-taa','<em>ة</em> ولا ت ؟ ✍️',112,[
 beat('lina','جدّتي، مدرسة بالتاء المربوطة ولا المبسوطة؟',word('مدرسـ')+[o('b','__',270,310,150,c=OR),o('c1','ة',600,510,130,bg=YB),o('c2','ت',360,510,130,bg=YB)],'شنو نكتبو؟ 🤔'),
 beat('jedda','وقفي عليها، وسكّتي اللخر.',[o('c1',out=True),o('c2',out=True),o('stop','✋ وقف',478,510,90,at=.3,bg=YB,rtl=True,pulse=True)],'1️⃣ وقف على الكلمة'),
 beat('jedda','إلا سمعتي الهاء، كتبي التاء المربوطة.',[o('stop','سمعتي «ـهْ» ← ة',478,510,90,at=.3,bg=YB,rtl=True,pulse=True)],'2️⃣ هاء = ة'),
 beat('lina','مَدْرَسَهْ! سمعت الهاء.',[o('b','ة',270,290,190,at=.9,c=GR,pulse=True),o('stem',c=BL)],'👂 مدرسَهْ ← <span style="color:#1E8E5A">مدرسة</span>',cheer=True),
 beat('jedda','وبنت؟',[{'clear':True,'at':0}]+word('بنـ')+[o('b','__',330,310,150,c=OR)],'وهادي؟ 🤔'),
 beat('lina','بِنْتْ! بقات التاء، إذن تاء مبسوطة.',[o('b','ت',330,290,190,at=1.0,c=GR,pulse=True),o('stop','بقات «ت» ← ت',478,510,90,at=1.2,bg=YB,rtl=True)],'👂 بقات ت ← <span style="color:#1E8E5A">بنت</span>',cheer=True),
 beat('jedda','ودابا نتا: شجرة، كيفاش نكتبوها؟',[{'clear':True,'at':0}]+word('شجرـ')+[o('b','__',270,310,150,c=OR),o('q','ة ولا ت ؟',478,510,90,at=.6,bg=YB,rtl=True,pulse=True)],'جرّب نتا ✍️')],
 'ة ولا ت؟ ✍️ وقف على الكلمة: إلا سمعتي الهاء كتب ة، وإلا بقات التاء كتب ت.\nشجرة كيفاش كتكتبها؟ 👇\n#ياسمين_والجدة #العربية #إملاء #دارجة #المغرب'))
p=pathlib.Path(__file__).with_name('dec27-29.json'); p.write_text(json.dumps(V,ensure_ascii=False,indent=1))
for v in V: print(v['id'],len(v['beats']))
