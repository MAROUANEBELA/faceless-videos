# Builds qissati/samples/dec31.json (d034 percent trick at the sales, d035 French 70/80/90). Run: python qissati/samples/gen_dec31.py
# Word start times come from dec31_wt.json (measured on the recorded voices); without it they are estimated from word length.
import json, pathlib
HERE=pathlib.Path(__file__).parent
OR='var(--or)'; GR='#1E8E5A'; YB='#FFE9A8'; PK='#FFD9E0'; SO='var(--soft)'; BL='var(--bl)'; PU='#7A3EB1'; RD='#D7263D'
def o(k,t=None,x=None,y=None,s=None,at=0,**kw):
    d={'k':k,'at':at}
    for n,v in (('t',t),('x',x),('y',y),('s',s)):
        if v is not None: d[n]=v
    d.update(kw); return d
CL={'clear':True,'at':0}
def beat(who,say,ops,step=None,cheer=False,gap=.2):
    c={'board':{'ops':ops}}
    if step is not None: c['board']['step']=step
    b={'who':who,'lang':'ar','say':say,'card':c,'gap':gap}
    if cheer: b['cheer']=True
    return b
def video(vid,head,size,beats,cap):
    for i,b in enumerate(beats,1): b['audio']=f'{vid}_{i:02d}.wav'
    end=outro(); beats[-1]['gap']=.45
    for i,b in enumerate(end,1): b['audio']=f'cta-next_{i:02d}.wav'
    beats=beats+end
    beats[-1]['gap']=.7
    return {'id':vid,'require_audio':True,'no_teaser':True,'headline':{'t':head,'size':size,'top':170},
            'caption':cap,'beats':beats}
Z=lambda n,c=RD: f'<span style="color:{c}">{n}</span>'
# final zero drawn separately so it can be struck out
def pay(f=None): return o('sh','صيفطها لشي أم ولدها كيتعلم الحساب 📤',478,605,46,f=f or .3,rtl=True,bg=PK,pulse=True)
def outro():  # standard ending (mrb, 30/12): ask what the next video should be about + follow; voices in toon/audio/cta-next_0*.wav
    return [beat('jedda','خليو لينا فالتعليقات: على شنو بغيتو الفيديو الجاي؟',[CL,o('q','💬',478,250,190,f=.05,pulse=True),o('n','الفيديو الجاي على شنو؟',478,450,80,W=5,rtl=True,bg=YB,pulse=True)],'نتوما اللي غتختارو 👇'),
     beat('lina','وتابعونا باش تشوفوه!',[o('f','+ تابعونا',478,590,76,f=.05,rtl=True,bg=OR,c='#fff',pulse=True)],'نتوما اللي غتختارو 👇',cheer=True)]
V=[]
V.append(video('d034-solde','سر علامة <span dir="ltr">%</span> 🤫',120,[
 beat('jedda','شحال كان فعمرك ملي عرفتي سر هاد العلامة؟',[o('p','%',478,360,380,c=OR,pulse=True)],'شنو السر؟ 🤔'),
 beat('lina','جدّتي، السروال بميتين وخمسين درهم، وناقص تلاتين فالمية! شحال غنخلصو؟',[CL,o('i','👖',190,350,210),o('a','250 درهم',600,270,130,W=2,rtl=True,pulse=True),o('b','−30%',600,450,140,W=5,c='#fff',bg=RD,pulse=True)],'الصولد 🛍️'),
 beat('jedda','شوفي العلامة مزيان: فيها جوج أصفار. حتى حنا نشطبو جوج أصفار!',[CL,o('p','%',478,340,330,c=OR),o('z1','0',250,520,130,W=4,c=RD,pulse=True),o('z2','0',706,520,130,W=5,c=RD,pulse=True)],'جوج أصفار 👀'),
 beat('jedda','صفر من تلاتين، وصفر من ميتين وخمسين. شنو بقا؟',[CL,o('a','3',150,340,190),o('az','0',255,340,190,c=RD),o('x','×',385,340,130,c=SO),o('b','25',575,340,190),o('bz','0',735,340,190,c=RD),o('az',W=2,cross=True),o('bz',W=5,cross=True)],'✂️ شطبي'),
 beat('lina','تلاتة وخمسة وعشرين! تلاتة فخمسة وعشرين هي خمسة وسبعين!',[o('az',out=True),o('bz',out=True),o('a',x=310,y=290,f=.03),o('x',x=440,y=290,f=.03),o('b',x=610,y=290,f=.03),o('r','= 75',478,500,190,W=7,c=GR,pulse=True)],'<span dir="ltr">3 × 25</span>',cheer=True),
 beat('jedda','خمسة وسبعين هي التخفيض. ميتين وخمسين ناقص خمسة وسبعين؟',[CL,o('t','التخفيض = 75',478,220,84,rtl=True,bg=YB,c=RD,pulse=True),o('e','250 − 75 = ؟',478,430,150,W=4,pulse=True)],'شحال بقا؟'),
 beat('lina','مية وخمسة وسبعين درهم!',[o('e','250 − 75 = <span style="color:#1E8E5A">175</span>',f=.05,pulse=True),o('i','👖 175 درهم',478,590,72,W=3,rtl=True,bg=YB,c=GR,pulse=True)],'هادشي اللي غتخلصي 😄',cheer=True),
 beat('lina','وإلا كان غير صفر واحد؟ خمسطاش فالمية من تمانين؟',[CL,o('e','15%',250,340,170,W=5,c=OR,pulse=True),o('m','من',478,340,90,W=7,rtl=True,c=SO),o('b','80',690,340,170,W=8,pulse=True)],'وإلا ما كانوش جوج؟ 😬'),
 beat('jedda','ضربي هي الأولى: خمسطاش فتمانين هي ألف وميتين. دابا شطبي جوج أصفار.',[CL,o('e','15 × 80 =',478,230,130,W=3,c=SO),o('r','12',400,440,210,W=6,pulse=True),o('r1','0',575,440,210,W=6,c=RD),o('r2','0',690,440,210,W=6,c=RD),o('r1',W=9,cross=True),o('r2',W=11,cross=True)],'✖️ ضربي هي الأولى'),
 beat('lina','طناش! ساهلة!',[o('r1',out=True),o('r2',out=True),o('r',x=478,y=440,s=250,c=GR,f=.02,pulse=True)],'<span dir="ltr">15% × 80 = 12</span>',cheer=True),
 beat('jedda','ودابا نتوما: صباط بربعميات درهم، وناقص عشرين فالمية. شحال غتخلصو؟',[CL,o('i','👟',190,330,210),o('a','400 درهم',600,250,130,W=3,rtl=True,pulse=True),o('b','−20%',600,430,140,W=5,c='#fff',bg=RD,pulse=True),pay(.85)],'كتبو الجواب فالتعليق 👇')],
 'شحال كان فعمرك ملي عرفتي سر علامة %؟ 😅\nسروال بـ250 درهم وناقص 30%: شطب صفر من هنا وصفر من هنا، 3 × 25 = 75. غتخلص 175 درهم.\nودابا نتوما: صباط بـ400 درهم وناقص 20%، شحال غتخلصو؟ 👇\nصيفطها لشي أم ولدها كيتعلم الحساب.\nوخليو لينا فالتعليقات: على شنو بغيتو الفيديو الجاي؟ وتابعونا باش تشوفوه.\n#ياسمين_والجدة #الحساب #الصولد #دارجة #المغرب'))
def note(n,c): return f'<div style="width:205px;height:112px;border-radius:14px;background:{c};border:6px solid #fff;box-shadow:0 8px 18px rgba(60,30,10,.28);color:#fff;font-size:70px;line-height:100px;text-align:center">{n}</div>'
V20=note(20,'#8E5BC0'); V10=note(10,'#2F9E8F'); V60=note(60,'#D98324')
V.append(video('d035-70-80-90','سر <span dir="ltr">70 · 80 · 90</span> 🤯',110,[
 beat('lina','quarante, cinquante, soixante... ومن بعد؟ septante؟',[o('a','40',240,270,150,f=.02,pulse=True),o('b','50',478,270,150,W=1,pulse=True),o('c','60',716,270,150,W=2,pulse=True),o('d','70 ؟',478,480,190,W=5,c=RD,pulse=True)],'عدّي بالفرنسية 🇫🇷'),
 beat('jedda','هنا حصلنا كاملين! شوفي الفلوس وغتفهمي.',[o('d',f=.1,pulse=True)],'كلشي حصل هنا 😅'),
 beat('jedda','عندك ستين درهم، وزدتك عشرة.',[CL,o('n1',V60,300,260,W=1),o('+','+',478,260,120,W=3,c=SO),o('n2',V10,656,260,W=4,pulse=True)],'💵 <span dir="ltr">60 + 10</span>'),
 beat('lina','soixante... dix! سبعين!',[o('w','<span style="color:#D98324">soixante</span>-<span style="color:#2F9E8F">dix</span>',478,450,110,f=.02,pulse=True),o('r','70',478,590,120,W=2,c=GR,pulse=True)],'<span dir="ltr">60 + 10 = 70</span>',cheer=True),
 beat('jedda','دابا هاك ربعة ديال الوراق ديال عشرين.',[CL]+[o(f'n{i}',V20,150+i*219,280,f=.22+.14*i,pulse=True) for i in range(4)],'💵 <span dir="ltr">4 × 20</span>'),
 beat('lina','quatre... vingts! تمانين!',[o('w','<span style="color:#E4572E">quatre</span>-<span style="color:#8E5BC0">vingts</span>',478,450,110,f=.02,pulse=True),o('r','80',478,590,120,W=2,c=GR,pulse=True)],'<span dir="ltr">4 × 20 = 80</span>',cheer=True),
 beat('jedda','وزيدي عليها عشرة.',[o('w',out=True),o('r',out=True)]+[o(f'n{i}',x=150+i*219,y=190,f=.05) for i in range(4)]+[o('n5',V10,478,330,W=2,pulse=True)],'💵 <span dir="ltr">80 + 10</span>'),
 beat('lina','quatre-vingt-dix! تسعين!',[o('w2','<span style="color:#E4572E">quatre</span>-<span style="color:#8E5BC0">vingt</span>-<span style="color:#2F9E8F">dix</span>',478,470,96,f=.02,pulse=True),o('r2','90',478,595,120,W=1,c=GR,pulse=True)],'<span dir="ltr">80 + 10 = 90</span>',cheer=True),
 beat('jedda','يعني الفرنسيس كيحسبو، ماشي غير كيقولو الرقم!',[CL,o('a','70 = 60 + 10',478,210,110,f=.05),o('b','80 = 4 × 20',478,365,110,f=.25),o('c','90 = 80 + 10',478,520,110,f=.45)],'كيحسبو! 🧮'),
 beat('lina','وخمسة وتسعين؟',[CL,o('e','95 = ؟',478,350,210,f=.05,pulse=True)],'وهادي؟ 🤔'),
 beat('jedda','تمانين وخمسطاش: quatre-vingt-quinze.',[o('e','95 = 80 + 15',478,270,140,f=.02,pulse=True),o('w','<span style="color:#E4572E">quatre</span>-<span style="color:#8E5BC0">vingt</span>-<span style="color:#1E8E5A">quinze</span>',478,470,84,W=2,pulse=True)],'<span dir="ltr">80 + 15</span>'),
 beat('jedda','ودابا نتوما: كيفاش كنقولو تسعة وتسعين؟',[CL,o('e','99 = ؟',478,320,230,W=4,pulse=True),o('sh','صيفطها لشي واحد حاصل فيها 📤',478,560,48,f=.8,rtl=True,bg=PK,pulse=True)],'كتبوها فالتعليق 👇')],
 'علاش الفرنسية كتولي حساب من بعد 60؟ 😅\n70 = 60 + 10 (soixante-dix)\n80 = 4 × 20 (quatre-vingts)\n90 = 80 + 10 (quatre-vingt-dix)\nودابا نتوما: كيفاش كنقولو 99؟ 👇\nصيفطها لشي واحد كيحصل فالأرقام بالفرنسية.\nوخليو لينا فالتعليقات: على شنو بغيتو الفيديو الجاي؟ وتابعونا باش تشوفوه.\n#ياسمين_والجدة #الفرنسية #تعلم_الفرنسية #دارجة #المغرب'))
wtf=HERE/'dec31_wt.json'; WT=json.loads(wtf.read_text()) if wtf.exists() else {}
for v in V:
    for i,b in enumerate(v['beats']):
        w=b['say'].split(); L=[len(x)+1 for x in w]
        b['wt']=(WT[v['id']]+WT.get('cta-next',[]))[i] if i<len(WT.get(v['id'],[])+WT.get('cta-next',[])) else [round(sum(L[:k])/sum(L),2) for k in range(len(w))]
        for op in b['card']['board']['ops']:  # W = index of the spoken word this event lands on
            if 'W' in op: op['f']=b['wt'][op.pop('W')]
        assert len(b['wt'])==len(w),(v['id'],b['say'])
(HERE/'dec31.json').write_text(json.dumps(V,ensure_ascii=False,indent=1))
for v in V: print(v['id'],len(v['beats']))
