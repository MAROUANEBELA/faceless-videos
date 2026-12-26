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
 beat('jedda','حطّي فبلاصتها avait. Il avait un ballon، تقادات، إذن a بلا أكسون.',[o('c1',out=True),o('c2',out=True),o('p',x=75,s=100),o('r',s=100),o('b','avait',285,280,96,f=.08,c=OR,pulse=True),o('r',x=680),o('ok','✅',478,440,120,f=.55),o('b','a',285,280,120,f=.75,c=GR,pulse=True)],'1️⃣ حطّ <span dir="ltr">avait</span>'),
 beat('jedda','وهنا: Il va avait l\'école، تقادات؟',[{'clear':True,'at':0},o('p','Il va',110,280,110),o('b','avait',375,280,110,f=.25,c=OR,pulse=True),o('r',"l'école",690,280,110)],'وهادي؟ 🤔'),
 beat('lina','لا، ما كتقادش!',[o('b',cross=True),o('n','❌',375,440,110,f=.3)],'ما تقاداتش ❌'),
 beat('jedda','إذن كتبي à بالأكسون.',[o('b',out=True),o('n',out=True),o('a','à',400,280,150,f=.2,c=GR,pulse=True),o('p',x=180,f=.2),o('r',x=660,f=.2)],'2️⃣ ما تقاداتش ← <span dir="ltr">à</span>',cheer=True),
 beat('jedda','ودابا نتا: Léa ___ faim.',[{'clear':True,'at':0},o('p','Léa',270,290,120),o('b','___',470,290,120,c=OR),o('r','faim',680,290,120),o('q','a ولا à ؟',478,490,90,at=.5,bg=YB,rtl=True,pulse=True)],'جرّب نتا ✍️')],
 'a ولا à؟ 🤔 حطّ «avait»: إلا تقادات الجملة كتب a، وإلا لا كتب à.\nLéa ___ faim: شنو كتكتب؟ 👇\n#ياسمين_والجدة #الفرنسية #orthographe #دارجة #المغرب'))
# 2) 100 - 37
def sub(a,b): return [o('h','100',250,200,150),o('m','−',420,200,150,c=OR),o('a',a,560,200,150),o('b',b,660,200,150),]
V.append(video('d027-mya','100 − 37 بلا سلف 😮',88,[
 beat('lina','جدّتي، مية ناقص سبعة وتلاتين؟',sub('3','7')+[o('q','= ؟',820,200,130,c=OR)],'صعيبة؟ 😵'),
 beat('jedda','الأول من تسعود، واللخر من عشرة. تسعود ناقص تلاتة؟',[o('n9','9',560,345,100,f=.15,bg=YB,pulse=True),o('n10','10',700,345,100,f=.45,bg=YB,pulse=True),o('a',x=560),o('b',x=700),o('q',x=850),o('r1','9 − 3 = ؟',255,500,74,f=.7)],'الحيلة: 9️⃣ ثم 🔟'),
 beat('lina','ستة!',[o('r1','9 − 3 = <span style="color:#1E8E5A">6</span>',pulse=True)],'1️⃣ الرقم الأول'),
 beat('jedda','وعشرة ناقص سبعة؟',[o('r2','10 − 7 = ؟',695,500,74,f=.1)],'2️⃣ الرقم اللخر'),
 beat('lina','تلاتة!',[o('r2','10 − 7 = <span style="color:#1E8E5A">3</span>',pulse=True)],'2️⃣ الرقم اللخر'),
 beat('jedda','إذن تلاتة وستين.',[{'clear':True,'at':0},o('e','100 − 37 =',335,330,100),o('z','63',760,330,180,c=GR,pulse=True)],'⚡ فثانية',cheer=True),
 beat('jedda','ودابا نتا: مية ناقص ربعة وخمسين؟',[{'clear':True,'at':0},o('e','100 − 54 = ؟',478,330,112,pulse=True)],'جرّب نتا ✍️')],
 '100 − 37 بلا سلف 😮 الرقم الأول من 9، واللخر من 10.\n100 − 54 شحال؟ 👇\n#ياسمين_والجدة #الحساب #الرياضيات #دارجة #المغرب'))
# 3) x11
def split(a,b): return [o('d1',a,410,360,190),o('d2',b,540,360,190)]
V.append(video('d028-x11','× 11 فثانية ⚡',104,[
 beat('lina','جدّتي، حداش فتلاتة وعشرين؟',[o('e','11 × 23 = ؟',478,300,140)],'صعيبة؟ 😵'),
 beat('jedda','فرّقي الجوج على التلاتة، وحطّي المجموع ديالهم فالوسط. جوج وتلاتة؟',[o('e','11 × 23',478,160,80)]+split('2','3')+[o('d1',x=250,f=.1),o('d2',x=710,f=.1),o('s','2 + 3 = ؟',478,540,80,f=.7,bg=YB)],'1️⃣ فرّقهم ↔️'),
 beat('lina','خمسة!',[o('s',out=True),o('mid','5',478,360,190,c=OR,pulse=True)],'2️⃣ المجموع فالوسط'),
 beat('jedda','إذن ميتين وتلاتة وخمسين.',[o('d1',x=330),o('d2',x=626),o('d1',c=GR,f=.3,pulse=True),o('mid',c=GR,f=.3,pulse=True),o('d2',c=GR,f=.3,pulse=True)],'⚡ <span dir="ltr">11 × 23 = 253</span>',cheer=True),
 beat('jedda','ودابا نتا: حداش فتنين وسبعين؟',[{'clear':True,'at':0},o('e','11 × 72 = ؟',478,300,140,pulse=True),o('w','(ملّي المجموع قل من 10)',478,480,46,rtl=True,c='var(--soft)')],'جرّب نتا ✍️')],
 '× 11 فثانية ⚡ فرّق الرقمين وحطّ المجموع ديالهم فالوسط (ملّي يكون قل من 10).\n11 × 72 شحال؟ 👇\n#ياسمين_والجدة #الحساب #جدول_الضرب #دارجة #المغرب'))
# 4) et / est
def sent(a,b,xa,xb,xc): return [o('p',a,xa,280,88),o('b','___',xb,280,88,c=OR),o('r',b,xc,280,88)]
V.append(video('d029-est','et ولا <em>est</em> ؟ 🤔',104,[
 beat('lina','جدّتي، et ولا est ؟',sent('Le ciel','bleu',220,470,720)+[o('c1','et',340,500,120,bg=YB),o('c2','est',620,500,120,bg=YB)],'شنو نكتبو؟ 🤔'),
 beat('jedda','جرّبي فبلاصتها était. Le ciel était bleu، تقادات، إذن est.',[o('c1',out=True),o('c2',out=True),o('p',x=180),o('b','était',470,280,88,f=.12,c=OR,pulse=True),o('r',x=750),o('ok','✅',478,440,130,f=.6),o('b','est',470,280,130,f=.82,c=GR,pulse=True)],'1️⃣ حطّ <span dir="ltr">était</span>'),
 beat('jedda','وهنا: Papa était maman، تقادات؟',[{'clear':True,'at':0},o('p','Papa',175,280,88),o('b','était',470,280,88,f=.3,c=OR,pulse=True),o('r','maman',775,280,88)],'وهادي؟ 🤔'),
 beat('lina','لا!',[o('b',cross=True),o('n','❌',470,440,110,f=.3)],'ما تقاداتش ❌'),
 beat('jedda','إذن كتبي et.',[o('b',out=True),o('n',out=True),o('a','et',470,280,140,f=.2,c=GR,pulse=True)],'2️⃣ ما تقاداتش ← <span dir="ltr">et</span>',cheer=True),
 beat('jedda','ودابا نتا: Mon sac ___ rouge.',[{'clear':True,'at':0}]+sent('Mon sac','rouge',210,470,730)+[o('q','et ولا est ؟',478,490,86,at=.5,bg=YB,rtl=True,pulse=True)],'جرّب نتا ✍️')],
 'et ولا est؟ 🤔 حطّ «était»: إلا تقادات الجملة كتب est، وإلا لا كتب et.\nMon sac ___ rouge: شنو كتكتب؟ 👇\n#ياسمين_والجدة #الفرنسية #orthographe #دارجة #المغرب'))
# 5) x5
V.append(video('d030-x5','× 5 فثانية ✋',104,[
 beat('lina','جدّتي، تمنطاش فخمسة؟',[o('e','18 × 5 = ؟',478,300,140)],'صعيبة؟ 😵'),
 beat('jedda','خدي النص ديال تمنطاش. شحال؟',[o('e','18 × 5',478,160,80),o('n','18',478,370,190),o('h','÷ 2',700,370,100,c=OR,f=.35,pulse=True)],'1️⃣ خد النص ✂️'),
 beat('lina','تسعود!',[o('n',out=True),o('h',out=True),o('half','9',420,370,220,c=OR,f=.2,pulse=True)],'النص = <span dir="ltr">9</span>'),
 beat('jedda','زيدي من بعدو صفر: تسعين.',[o('zero','0',545,370,220,c=GR,f=.25,pulse=True),o('half',c=GR,f=.7),o('e','18 × 5 = 90',478,160,90,f=.7,pulse=True)],'2️⃣ زيد صفر',cheer=True),
 beat('jedda','ودابا نتا: سطاش فخمسة؟',[{'clear':True,'at':0},o('e','16 × 5 = ؟',478,300,140,pulse=True),o('w','(للأعداد الزوجية)',478,480,52,rtl=True,c='var(--soft)')],'جرّب نتا ✍️')],
 '× 5 فثانية ✋ خد النص وزيد صفر (للأعداد الزوجية).\n16 × 5 شحال؟ 👇\n#ياسمين_والجدة #الحساب #جدول_الضرب #دارجة #المغرب'))
# 6) ta marbuta / mabsuta
def word(stem): return [o('stem',stem,540,290,190,rtl=True)]
V.append(video('d031-taa','<em>ة</em> ولا ت ؟ ✍️',112,[
 beat('lina','جدّتي، مدرسة بالتاء المربوطة ولا المبسوطة؟',word('مدرسـ')+[o('b','__',270,310,150,c=OR),o('c1','ة',600,510,130,bg=YB),o('c2','ت',360,510,130,bg=YB)],'شنو نكتبو؟ 🤔'),
 beat('jedda','وقفي عليها وسكّتي اللخر: مَدْرَسَهْ. سمعتي الهاء؟',[o('c1',out=True),o('c2',out=True),o('stop','✋ وقف',478,510,90,f=.05,bg=YB,rtl=True,pulse=True),o('stop','مدرسَهْ 👂',478,510,100,f=.55,pulse=True)],'1️⃣ وقف على الكلمة'),
 beat('lina','آه!',[o('stop',pulse=True)],'👂 سمعنا الهاء'),
 beat('jedda','إذن مربوطة.',[o('stop',out=True),o('b','ة',270,290,190,f=.2,c=GR,pulse=True)],'2️⃣ هاء ← <span style="color:#1E8E5A">ة</span>',cheer=True),
 beat('jedda','وبِنْتْ بقات فيها التاء، إذن مبسوطة.',[{'clear':True,'at':0}]+word('بنـ')+[o('b','__',385,310,150,c=OR),o('stop','بِنْتْ 👂',478,510,100,f=.15,bg=YB,rtl=True,pulse=True),o('b','ت',395,290,190,f=.65,c=GR,pulse=True)],'بقات التاء ← <span style="color:#1E8E5A">ت</span>',cheer=True),
 beat('jedda','ودابا نتا: شجرة، كيفاش نكتبوها؟',[{'clear':True,'at':0}]+word('شجرـ')+[o('b','__',270,310,150,c=OR),o('q','ة ولا ت ؟',478,510,90,at=.6,bg=YB,rtl=True,pulse=True)],'جرّب نتا ✍️')],
 'ة ولا ت؟ ✍️ وقف على الكلمة: إلا سمعتي الهاء كتب ة، وإلا بقات التاء كتب ت.\nشجرة كيفاش كتكتبها؟ 👇\n#ياسمين_والجدة #العربية #إملاء #دارجة #المغرب'))
p=pathlib.Path(__file__).with_name('dec27-29.json'); p.write_text(json.dumps(V,ensure_ascii=False,indent=1))
for v in V: print(v['id'],len(v['beats']))
