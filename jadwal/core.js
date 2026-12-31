// Shared content and maths for the phone version (index.html) and the printed version (print.html).
const FACTS={ // new facts by day; each pair a×b also stands for b×a
 1:[[2,2],[2,3],[2,4],[2,5],[2,6],[2,7],[2,8],[2,9]],
 2:[[9,3],[9,4],[9,5],[9,6],[9,7],[9,8],[9,9]],
 3:[[5,3],[5,4],[5,5],[5,6],[5,7],[5,8]],
 5:[[4,3],[4,4],[4,6],[4,7],[4,8]],
 6:[[6,6],[6,8]], 8:[[6,3],[6,7]], 9:[[3,3],[3,7],[3,8]], 11:[[7,8]], 12:[[7,7]], 13:[[8,8]]};
const DAYS=[null,
 ['ضربة وحدة كتعطيك جوج','جدول 2 وقلب الضربة'],['جدول 9 فصباع يديك','بلا ما نحفظو'],['جدول 5: النص وصفر','زوجي ولا فردي'],
 ['مراجعة ولعبة الكارطات','كنثبتو 21 ضربة'],['جدول 4: الدوبل ديال الدوبل','ضاعف جوج مرات'],['جدول 6 بحيلة النص','مع الأعداد الزوجية'],
 ['وقفة اللولة','شنو تثبت وشنو باقي'],['جدول 6 مع الفردي','خد اللي قبل وزيد 6'],['جدول 3 فالصباع','كل صبع فيه 3'],['مراجعة','بلا حيلة جديدة'],
 ['سر 7 × 8','خمسة، ستة، سبعة، تمنية'],['7 × 7 بلا خوف','35 و14'],['8 × 8','الدوبل ديال 4 × 8'],['الوقفة الثانية','شنو تثبت وشنو باقي'],
 ['الرقم الغابر','7 × ؟ = 42'],['الضرب فالحانوت','مسائل بالدرهم'],['الضرب بالمقلوب','بداية القسمة'],['مخلط','كلشي مخلط، الجزء 1'],['مخلط','كلشي مخلط، الجزء 2'],['آخر مراجعة','غير اللي باقي صعيب'],
 ['الاختبار اللخر والشهادة','نفس أسئلة النهار الأول']];
const TEST=[[2,6],[9,4],[5,6],[2,9],[4,7],[6,8],[9,7],[3,8],[5,7],[6,3],[4,8],[7,8]];
const LAST=21, OFFSETS=[1,3,7,14];
const key=([a,b])=>a<b?a+'x'+b:b+'x'+a;
const SCHED={}; // day -> facts to review
for(let d=1;d<=LAST;d++)SCHED[d]=[];
for(const d in FACTS)for(const f of FACTS[d]){
  let s=new Set(OFFSETS.map(o=>+d+o).filter(x=>x<LAST));
  for(let x=LAST-1;s.size<4;x--)if(x>+d)s.add(x);      // late facts still get 4 reviews
  for(const x of s)SCHED[x].push(f)}
const L=s=>`<bdi dir="ltr">${s}</bdi>`; // keeps an operation in order inside Arabic text
// One-line reminder of the right trick for a fact. Every number in it is computed.
function hint(a,b){
  const other=n=>a===n?b:a;
  if(a===2||b===2){const n=other(2);return `الدوبل ديال ${n}: ${L(`${n} + ${n} = ${2*n}`)}`}
  if(a===9||b===9){const n=other(9);return `نطويو الصبع رقم ${n}: قبل منو ${n-1}، ومن بعدو ${10-n}. يعني ${L(9*n)}`}
  if(a===5||b===5){const n=other(5),h=Math.floor(n/2);
    return n%2?`${n} فردي: ناخدو ${n-1}، النص ديالو ${h}، ونزيدو حداه 5. يعني ${L(5*n)}`:`النص ديال ${n} هو ${h}، ونزيدو حداه 0. يعني ${L(5*n)}`}
  return `${L(`${a} × ${b} = ${a*b}`)}`}
// Two hands, fingers 1 to 10 from the left. n = folded finger; show = 0 none, 1 folded, 2 counted
function hands(n,show=2,o={}){
  const X=[60,138,216,294,378,562,646,724,802,880],H=[118,158,178,160,108,108,160,178,158,118],bw=o.bw;
  const SK=bw?'#fff':'#D99B68',LN=bw?'#222':'#3B1F14',Y=bw?'#fff':'#FFD454',G=bw?'#fff':'#9FE0C4',O=bw?'#222':'#E4572E';
  const palm=(a,b)=>`<path d="M${a} 432 Q${a} 400 ${a+40} 402 L${b-40} 402 Q${b} 400 ${b} 432 L${b-14} 500 Q${(a+b)/2} 540 ${a+14} 500Z" fill="${SK}" stroke="${LN}" stroke-width="7" stroke-linejoin="round"/>`;
  let g=palm(26,414)+palm(526,914);
  for(let i=0;i<10;i++){const k=i+1,th=i===4||i===5,down=k===n&&show>0,lit=show>1&&n&&k!==n,w=th?66:62,base=th?452:420,h=H[i]*(down?.28:1),rot=th?(i===4?16:-16):0;
    const fill=down?(bw?'#ccc':'#B9774A'):lit?(k<n?Y:G):SK;
    g+=`<g class="fg" data-k="${k}" ${o.tap?`role="button" tabindex="0" aria-label="الصبع ${k}"`:''}><rect x="${X[i]-39}" y="215" width="78" height="240" fill="transparent"/><g transform="translate(${X[i]},${base}) rotate(${rot})"><rect x="${-w/2}" y="${-h}" width="${w}" height="${h+22}" rx="${w/2}" fill="${fill}" stroke="${down?O:LN}" stroke-width="7"/>${down?'':`<rect x="-16" y="${-h+12}" width="32" height="34" rx="16" fill="${bw?'#fff':'#F6D3C0'}" stroke="${LN}" stroke-width="3"/>`}</g>`;
    g+=`<text x="${X[i]+(th?(i===4?34:-34):0)}" y="${base-h-18}" text-anchor="middle" font-size="${down?64:44}" font-weight="700" fill="${down?O:LN}">${k}</text></g>`}
  if(show>1&&n){const chip=(cx,v,c)=>`<circle cx="${cx}" cy="500" r="50" fill="${bw?'#fff':c}" stroke="${bw?'#222':'#fff'}" stroke-width="7"/><text x="${cx}" y="522" text-anchor="middle" font-size="66" font-weight="700" fill="${bw?'#222':'#fff'}">${v}</text>`;
    g+=chip(220,n-1,'#C87400')+chip(720,10-n,'#1F8C8A')}
  return `<svg class="hands" direction="ltr" viewBox="0 185 940 375" role="${o.tap?'group':'img'}" aria-label="يدين فيهم 10 ديال الصباع">${g}</svg>`}
// r rows of c dots, drawn left to right
function dots(r,c,o={}){const s=44;let g='';for(let i=0;i<r;i++)for(let j=0;j<c;j++)g+=`<circle cx="${s/2+j*s}" cy="${s/2+i*s}" r="15" fill="${o.bw?'#fff':i%2?'#1F8C8A':'#E4572E'}" stroke="${o.bw?'#222':'none'}" stroke-width="3"/>`;
  return `<svg class="dots" viewBox="0 0 ${c*s} ${r*s}" style="width:${c*30}px" role="img" aria-label="${r} ديال السطور، فكل سطر ${c}">${g}</svg>`}
if(typeof module!=='undefined')module.exports={FACTS,DAYS,TEST,SCHED,key,hint,LAST};
