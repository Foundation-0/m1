{
const $=(q,r=document)=>r.querySelector(q),$$=(q,r=document)=>[...r.querySelectorAll(q)],D=DATA,UI='"Inside 12",Geneva,sans-serif';
const fmt=(v,n=0)=>v.toLocaleString('en-US',{minimumFractionDigits:n,maximumFractionDigits:n});
const seed=a=>()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};

/* motion: everything that moves by itself goes through loop(), runs only while on screen, and stops with one button */
let still=matchMedia('(prefers-reduced-motion:reduce)').matches;const loops=[];
const loop=(el,fn,rest)=>{const o={fn,rest,on:false,t:0,last:0};loops.push(o);new IntersectionObserver(e=>{o.on=e[0].isIntersecting}).observe(el);if(still)rest?.()};
const frame=now=>{for(const o of loops){const dt=Math.min(.1,(now-o.last)/1e3||0);o.last=now;if(o.on&&!still){o.t+=dt;o.fn(o.t,dt)}}requestAnimationFrame(frame)};requestAnimationFrame(frame);
const mb=$('#motion'),setM=()=>{mb.textContent=still?'Start motion':'Stop motion';mb.setAttribute('aria-pressed',still)};mb.onclick=()=>{still=!still;setM();if(still)loops.forEach(o=>o.rest?.())};setM();

/* tiny svg chart kit: draws at the real width, again on resize */
const chart=(id,fn)=>{const s=$(id),draw=()=>{const w=s.clientWidth,h=s.clientHeight;if(w){s.setAttribute('viewBox',`0 0 ${w} ${h}`);s.innerHTML=fn(w,h)}};const ro=new ResizeObserver(draw);ro.observe(s)};
const T=(x,y,t,a='start',c='')=>`<text x="${x}" y="${y}" text-anchor="${a}" class="${c}">${t}</text>`,LN=(a,b,c,d,w=1,o=1,e='')=>`<line x1="${a}" y1="${b}" x2="${c}" y2="${d}" stroke="currentColor" stroke-width="${w}" opacity="${o}" ${e}/>`;
const path=(p,w=3,e='')=>`<path d="M${p.map(q=>q.map(v=>v.toFixed(1)).join(' ')).join('L')}" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linejoin="round" ${e}/>`;

/* 1. the Macintosh screen, one bit deep */
const HELLO=new Path2D('M23 -17Q26 -23 30 -31Q34 -39 39 -47Q44 -55 49 -63Q54 -71 60 -78Q65 -85 71 -88Q77 -91 82 -91Q87 -91 91 -89Q95 -87 97 -83Q100 -80 101 -75Q102 -70 102 -65Q102 -60 101 -53Q100 -45 100 -37Q100 -32 101 -28Q101 -23 103 -20Q104 -16 106 -14Q109 -12 113 -12Q118 -12 122 -14Q127 -17 132 -21Q136 -26 140 -31Q144 -36 148 -42Q151 -47 154 -52Q156 -57 158 -60Q160 -65 164 -65Q168 -65 170 -62Q172 -60 172 -57Q172 -56 171 -54Q170 -53 168 -48Q166 -43 162 -37Q158 -30 153 -23Q148 -16 142 -10Q136 -4 129 0Q121 3 114 3Q105 3 99 0Q94 -4 91 -10Q88 -16 87 -23Q86 -30 86 -37Q86 -41 86 -45Q86 -49 87 -53Q87 -57 87 -60Q88 -63 88 -66Q88 -72 86 -74Q84 -76 82 -76Q79 -76 75 -73Q71 -69 67 -63Q62 -57 58 -50Q53 -43 49 -35Q45 -28 42 -22Q38 -15 36 -11Q32 -3 28 0Q24 3 21 3Q14 3 11 -2Q8 -6 8 -13V-26Q8 -62 8 -96Q8 -129 9 -158Q10 -187 12 -210Q14 -234 18 -250Q22 -267 29 -276Q35 -285 45 -285Q53 -285 58 -280Q64 -276 68 -268Q71 -260 73 -250Q74 -240 74 -229Q74 -205 70 -183Q66 -161 59 -140Q52 -119 42 -99Q33 -79 23 -60Q23 -56 23 -52Q23 -47 23 -42Q23 -37 23 -33Q23 -28 23 -26ZM23 -89Q31 -107 38 -124Q45 -141 49 -158Q54 -175 57 -192Q60 -210 60 -229Q60 -232 59 -239Q59 -246 58 -253Q56 -260 53 -265Q50 -270 45 -270Q40 -270 37 -264Q34 -259 32 -249Q29 -239 28 -226Q26 -213 25 -198Q24 -183 24 -168Q23 -153 23 -138Q23 -123 23 -111Q23 -98 23 -89ZM181 -21Q185 -16 192 -12Q198 -9 207 -9Q217 -9 225 -14Q233 -18 239 -26Q246 -33 251 -42Q256 -51 260 -61Q261 -63 262 -64Q264 -65 266 -65Q270 -65 272 -62Q274 -60 274 -57Q274 -56 274 -56Q273 -55 273 -54Q260 -25 244 -10Q228 5 208 6Q195 6 185 1Q176 -4 170 -12Q164 -20 161 -30Q158 -40 158 -50Q158 -60 160 -68Q163 -77 167 -83Q172 -89 178 -93Q185 -96 192 -96Q197 -96 201 -94Q206 -92 209 -89Q213 -86 215 -81Q217 -76 217 -70Q217 -62 214 -54Q212 -47 207 -41Q202 -35 195 -30Q189 -25 181 -21ZM175 -34Q181 -37 186 -41Q191 -45 195 -49Q198 -54 200 -59Q202 -64 202 -70Q202 -75 199 -78Q196 -81 192 -81Q187 -81 183 -79Q180 -76 177 -71Q175 -66 174 -60Q173 -55 173 -49Q173 -46 174 -42Q174 -38 175 -34ZM371 -54Q369 -50 366 -43Q362 -37 358 -31Q354 -24 349 -17Q344 -11 338 -6Q332 -1 325 3Q319 6 311 6Q299 6 291 -1Q282 -9 277 -20Q271 -32 267 -47Q263 -62 262 -77Q260 -93 259 -108Q258 -122 258 -134Q258 -150 259 -168Q260 -185 263 -202Q265 -219 269 -234Q272 -249 277 -260Q282 -271 289 -278Q295 -285 303 -285Q310 -285 315 -282Q320 -279 324 -272Q327 -265 329 -254Q331 -243 331 -227Q331 -208 327 -187Q323 -166 316 -145Q309 -124 299 -103Q290 -82 279 -62Q284 -37 292 -23Q300 -9 312 -9Q319 -9 327 -15Q334 -21 340 -30Q346 -38 350 -47Q355 -55 358 -61Q359 -63 360 -64Q362 -65 364 -65Q368 -65 370 -62Q372 -60 372 -57Q372 -56 371 -54ZM273 -133Q273 -120 274 -109Q274 -97 275 -87Q283 -102 291 -120Q298 -138 304 -156Q310 -175 313 -193Q316 -211 316 -227Q316 -250 313 -260Q309 -270 303 -270Q299 -270 295 -264Q291 -259 288 -249Q284 -239 282 -226Q279 -213 277 -197Q275 -182 274 -166Q273 -149 273 -133ZM469 -54Q467 -50 463 -43Q460 -37 456 -31Q452 -24 447 -17Q442 -11 436 -6Q430 -1 423 3Q416 6 409 6Q397 6 389 -1Q380 -9 374 -20Q369 -32 365 -47Q361 -62 359 -77Q357 -93 357 -108Q356 -122 356 -134Q356 -150 357 -168Q358 -185 361 -202Q363 -219 367 -234Q370 -249 375 -260Q380 -271 387 -278Q393 -285 401 -285Q408 -285 413 -282Q418 -279 421 -272Q425 -265 427 -254Q429 -243 429 -227Q429 -208 425 -187Q421 -166 414 -145Q407 -124 397 -103Q388 -82 377 -62Q381 -37 390 -23Q398 -9 409 -9Q417 -9 424 -15Q432 -21 438 -30Q444 -38 448 -47Q453 -55 455 -61Q456 -63 458 -64Q460 -65 462 -65Q465 -65 467 -62Q470 -60 470 -57Q470 -56 469 -54ZM371 -133Q371 -120 371 -109Q372 -97 373 -87Q381 -102 389 -120Q396 -138 402 -156Q407 -175 411 -193Q414 -211 414 -227Q414 -250 411 -260Q407 -270 401 -270Q396 -270 393 -264Q389 -259 386 -249Q382 -239 379 -226Q377 -213 375 -197Q373 -182 372 -166Q371 -149 371 -133ZM546 -21Q541 -21 537 -22Q534 -16 530 -11Q526 -6 520 -3Q515 1 508 3Q502 5 494 5Q485 5 477 2Q470 -1 464 -7Q458 -13 455 -21Q452 -29 452 -39Q452 -51 456 -60Q461 -70 467 -76Q473 -82 479 -85Q484 -88 487 -88Q491 -88 492 -86Q494 -85 494 -82Q494 -78 492 -77Q490 -75 487 -73Q484 -72 480 -69Q477 -66 474 -62Q471 -58 469 -52Q467 -46 467 -39Q467 -32 469 -27Q471 -21 474 -17Q478 -13 483 -11Q488 -9 494 -9Q505 -9 513 -14Q520 -19 524 -27Q512 -33 505 -44Q498 -55 498 -69Q498 -80 503 -87Q508 -94 517 -94Q522 -94 527 -92Q532 -89 535 -84Q539 -78 541 -70Q543 -61 543 -49Q543 -43 542 -36Q543 -36 544 -36Q545 -36 547 -36Q553 -36 559 -38Q564 -39 568 -42Q572 -45 576 -50Q579 -55 582 -62Q583 -63 585 -64Q587 -65 589 -65Q591 -65 594 -63Q596 -61 596 -57Q596 -56 595 -54Q594 -52 594 -51Q590 -45 586 -39Q581 -34 575 -30Q570 -26 562 -24Q555 -21 546 -21ZM512 -71Q512 -67 513 -63Q514 -59 516 -55Q518 -51 521 -47Q524 -44 528 -41Q529 -45 529 -49Q529 -54 528 -60Q527 -65 526 -70Q524 -74 522 -77Q520 -80 517 -80Q516 -80 514 -78Q512 -77 512 -71Z');
const PA=D.period.A,PB=D.period.B;
{const c=$('#screen'),x=c.getContext('2d',{willReadFrequently:true}),W=512,H=342;
const R=(a,b,w,h,f='#000')=>{x.fillStyle=f;x.fillRect(a,b,w,h)},box=(a,b,w,h)=>{R(a,b,w,h);R(a+1,b+1,w-2,h-2,'#fff')};
const txt=(s,a,b,f='#000')=>{x.font='12.5px '+UI;x.fillStyle=f;x.fillText(s,Math.round(a),b)};
const dith=(a,b,w,h,k)=>{x.fillStyle='#000';for(let j=0;j<h;j++)for(let i=0;i<w;i++)if(k==1?(i+j)%2==0:k==2?i%2==0&&j%2==0:k==3?!(i%2==0&&j%2==0):i%4==0&&j%4==0||i%4==2&&j%4==2)x.fillRect(a+i,b+j,1,1)};
const bw=()=>{const m=x.getImageData(0,0,W,H),d=m.data;for(let i=0;i<d.length;i+=4){const v=d[i]>140?255:0;d[i]=d[i+1]=d[i+2]=v}x.putImageData(m,0,0)};
let desk=null;
const makeDesk=()=>{R(0,0,W,H,'#fff');dith(0,20,W,H-20,1);R(0,0,W,20,'#fff');R(0,19,W,1);let mx=14;for(const m of['⌘','File','Edit','Chip','Special']){txt(m,mx,14);mx+=x.measureText(m).width+16}
 box(26,34,460,284);R(486,36,1,283);R(28,318,459,1);for(let i=0;i<6;i++)R(28,38+i*2,456,1);const t='M1 Max';x.font='12.5px '+UI;const tw=x.measureText(t).width;R(256-tw/2-8,35,tw+16,16,'#fff');txt(t,256-tw/2,49);R(26,53,460,1);box(36,38,11,11);
 const B=(a,b,w,h,k,l)=>{box(a,b,w,h);if(k)dith(a+2,b+2,w-4,h-4,k);if(l){x.font='12.5px '+UI;const lw=x.measureText(l).width;R(a+w/2-lw/2-4,b+h/2-8,lw+8,16,'#fff');txt(l,a+w/2-lw/2,b+h/2+5)}};
 for(let i=0;i<8;i++)B(40+i%4*46+(i>3?0:0),62+(i>3?44:0),42,40,2);{x.font='12.5px '+UI;R(88,94,88,16,'#fff');txt('Fast cores',96,107)}
 B(228,62,58,84,4,'Slow');B(292,62,80,84,1,'Neural');B(378,62,94,84,3,'Cache');
 for(let i=0;i<16;i++)B(40+i%8*54,154+(i>7?38:0),50,34,i%2?4:2);R(186,182,148,16,'#fff');txt('32 graphics cores',196,195);
 box(40,240,432,66);bw();desk=x.getImageData(0,0,W,H)};
const hello=p=>{R(0,0,W,H,'#fff');x.save();x.beginPath();x.rect(0,0,30+p*470,H);x.clip();x.translate(62,246);x.scale(.68,.68);x.fillStyle=x.strokeStyle='#000';x.lineWidth=7;x.lineJoin='round';x.fill(HELLO);x.stroke(HELLO);x.restore();bw()};
const strip=t=>{x.putImageData(desk,0,0);txt('A',47,264);txt('B',47,295);x.fillStyle='#000';for(let i=62;i<468;i+=6)R(i,272,2,1);
 const span=1500,now=t*1e3*.35;for(const[P,y,o]of[[PA,247,0],[PB,278,.55]]){const n0=Math.ceil((now-o)/P);for(let n=n0;n>n0-9;n--){const px=466-(now-(n*P+o))/span*404;if(px>62&&px<466){R(Math.round(px),y,3,20);R(Math.round(px)+4,y+8,2,12)}}}};
const show=t=>{if(!desk)return;const u=t%24;if(u<7)hello(Math.min(1,u/2.4));else strip(u)};
document.fonts.load('12.5px "Inside 12"').then(()=>{makeDesk();show(still?12:.8)});loop(c,show,()=>show(12))}

/* 2. 838,235 dots, one per Motorola 68000 */
{const c=$('#die'),W=c.width,H=c.height,N=838235,x=c.getContext('2d'),im=x.createImageData(W,H),p=im.data,rnd=seed(1984);
const col={fast:[245,130,31],slow:[253,184,39],matrix:[217,48,56],gpu:[22,160,220],neural:[97,187,70],cache:[150,70,165],media:[120,190,175],mem:[206,208,214],dark:[52,53,58]};
const B=[];const add=(k,a,b,w,h)=>B.push([k,a*W|0,b*H|0,(a+w)*W|0,(b+h)*H|0]);
for(let q=0;q<2;q++){for(let i=0;i<4;i++)add('fast',.045+q*.21+i%2*.1,.05+(i>1)*.17,.095,.158);add('matrix',.045+q*.21,.39,.195,.055)}
add('slow',.465,.05,.075,.18);add('slow',.465,.24,.075,.205);add('neural',.55,.05,.13,.395);add('cache',.69,.05,.12,.395);add('media',.82,.05,.135,.395);
for(let i=0;i<32;i++)add('gpu',.045+i%8*.1142,.475+(i>>3)*.1205,.1105,.112);
for(let i=0;i<8;i++){add('mem',.006,.03+i*.119,.03,.109);add('mem',.964,.03+i*.119,.03,.109)}
const own=new Uint8Array(W*H);B.forEach((b,i)=>{for(let y=b[2];y<b[4];y++)own.fill(i+1,y*W+b[1],y*W+b[3])});
for(let i=0;i<N;i++){const y=i/W|0,X=i%W,o=own[i];let k=col.dark,v=.5+rnd()*.5;if(o){const b=B[o-1];k=col[b[0]];const u=X-b[1],w=y-b[2],r=(w/9|0),s=7+(r*31+o*17)%23,m=(u+r*o*5)%s;const cell=(((u+r*o*5)/s|0)*7+r*13+o*3)%6;v=(m==0||w%9==0?.42:.62+cell*.07)*(.45+rnd()*.68)}
 p[i*4]=k[0]*v;p[i*4+1]=k[1]*v;p[i*4+2]=k[2]*v;p[i*4+3]=255}
const DX=872,DY=318,j=(DY*W+DX)*4;p[j]=255;p[j+1]=0;p[j+2]=0;x.putImageData(im,0,0);
const l=$('#loupe'),z=l.getContext('2d'),glass=(a,b)=>{const n=21,s=168/n;z.imageSmoothingEnabled=false;z.fillStyle='#000';z.fillRect(0,0,168,168);z.drawImage(c,Math.round(a)-10,Math.round(b)-10,n,n,0,0,168,168);
 const rx=(DX-Math.round(a)+10)*s,ry=(DY-Math.round(b)+10)*s;if(rx>=0&&ry>=0&&rx<168&&ry<168){z.fillStyle='#ff2a2a';z.fillRect(rx,ry,s,s);z.strokeStyle='#fff';z.lineWidth=2;z.strokeRect(rx-2,ry-2,s+4,s+4)}
 l.style.left=a/W*100+'%';l.style.top=b/H*100+'%'};glass(DX,DY);
const d=$('.die');d.onpointermove=e=>{const r=c.getBoundingClientRect(),a=(e.clientX-r.left)/r.width*W,b=(e.clientY-r.top)/r.height*H;if(a>=0&&b>=0&&a<W&&b<H)glass(a,b)};d.onpointerleave=()=>glass(DX,DY);
$('#dielabels').innerHTML=[['8 fast cores',6,3.5],['2 efficiency cores',42,3.5],['Neural Engine',58,3.5],['Shared cache',70,3.5],['Media engines',83,3.5],['32 graphics cores',6,97],['Memory controllers',84,97]].map(([t,a,b])=>`<span style="left:${a}%;top:${b}%">${t}</span>`).join('')}

/* 2b. the Neural Engine */
{const A=D.ane,pc=v=>Math.round(v*100)+'%',ms=v=>v<10?v.toFixed(1):v.toFixed(0);
for(const[k,v]of Object.entries(A.text))$$(`[data-n=${k}]`).forEach(e=>{e.textContent=v});
/* pace: pick a spacing, see a tenth of a second of the engine */
let pick=20;const P=A.pace,name=v=>v?`One every ${v} ms`:'Back to back';
$('#paces').insertAdjacentHTML('beforeend',P.map(([v])=>`<label><input type="radio" name="pace" value="${v}" ${v==pick?'checked':''}>${name(v)}</label>`).join(''));
const lane=()=>{const s=$('#lane'),w=s.clientWidth,h=s.clientHeight;if(!w)return;s.setAttribute('viewBox',`0 0 ${w} ${h}`);const d=P.find(p=>p[0]==pick)[1]/1e3,e=pick||d,X=t=>t/100*w;let o=`<rect x="1" y="1" width="${w-2}" height="${h-30}" fill="#fff" stroke="#000" stroke-width="2"/>`;
 for(let t=0;t<100;t+=e)o+=`<rect x="${X(t)+(pick?1:0)}" y="1" width="${Math.max(1,X(Math.min(100,t+d))-X(t)-(pick?0:1.2))}" height="${h-30}"/>`;s.innerHTML=o+T(1,h-4,'0')+T(w/2,h-4,'50 ms','middle')+T(w-1,h-4,'100 ms','end');
 const f=P[0][1]/1e3;$('#answer').textContent=ms(d);$('#answersay').textContent=pick?`for each request, ${(d/f).toFixed(1)} times as long as back to back.`:'for each request. The clock is at the top.'};
$('#paces').onchange=e=>{pick=+e.target.value;lane()};new ResizeObserver(lane).observe($('#lane'));
/* the six speeds */
chart('#gears',(w,h)=>{const b=h-34,G=A.gears,X=f=>8+(f-260)/1360*(w-16),m=Math.max(...G.map(g=>g[1]));let o='';A.table.forEach((f,i)=>{o+=LN(X(f),16,X(f),b,1.5,.8,'stroke-dasharray="3 4"')+T(X(f),h-8,w<440&&i%2?'':fmt(f),'middle')});
 for(const[f,n]of G)o+=`<rect x="${X(f)}" y="${b-n/m*(b-30)}" width="${X(f+A.bin)-X(f)-1}" height="${n/m*(b-30)}"><title>${f} to ${f+A.bin} MHz: seen ${n} times</title></rect>`;return o+LN(0,b,w,b,2)+T(w,12,'MHz','end')});
/* asleep */
chart('#wake',(w,h)=>{const R=A.wake,m=Math.max(...R.map(r=>r[1])),X=t=>1+t/8*(w-2),off=+A.text.off;let o=T(0,20,'After the last request')+`<rect x="1" y="30" width="${w-2}" height="30" fill="#fff" stroke="#000" stroke-width="2"/><rect x="1" y="30" width="${X(off)-1}" height="30"/>`+`<text x="12" y="52" fill="#fff" style="fill:#fff">On</text>`+T(X(off)+10,52,'Off');for(const t of[0,2,4,6,8])o+=T(X(t)+(t?t==8?-1:0:-1),82,t+(t==8?' s':''),t?t==8?'end':'middle':'start');
 return o+R.map(([t,v],i)=>{const y=112+i*70;return T(0,y+20,t)+`<rect x="0" y="${y+30}" width="${v/m*(w-80)}" height="30"><title>${t}: ${v} ms</title></rect>`+T(v/m*(w-80)+10,y+52,ms(v)+' ms')}).join('')});
/* coins: 1,024 copies of a tiny number */
chart('#coins',(w,h)=>{const C=A.tiny,L=52,b=h-40,mx=5/65536,X=v=>L+v/mx*(w-L-8),Y=v=>b-v/(mx*1024)*(b-24);let o='';for(const v of[0,.02,.04,.06,.08])o+=LN(L,Y(v),w,Y(v),1,v?.3:1)+T(L-8,Y(v)+6,v||'0','end');
 for(let i=0;i<=5;i++)o+=T(X(i/65536),h-10,i?i+(i==5&&w>560?' coins each':''):'0',i==5?'end':'middle');o+=path(C.value.map((v,i)=>[X(v),Y(C.gpu[i])]),1.5,'opacity=".9"');
 const st=[];C.value.forEach((v,i)=>{if(i&&C.ne[i]!=C.ne[i-1])st.push([X(v),Y(C.ne[i-1])]);st.push([X(v),Y(C.ne[i])])});return o+path(st,5,'style="stroke:#fdb827"')+T(X(.55/65536),Y(0)-14,'Under half a coin counts as nothing')+T(X(3.05/65536),Y(3/64)+24,w<560?'Engine':'Neural Engine')+T(X(3.3/65536),Y(3.42/64)-10,'Right answer','end')});
{const u=v=>typeof v=='string'?(v.includes('inf')?'infinity':v):fmt(v,v%1?2:0),c=(v,t)=>`<td${+v===t?'':' class="off"'}>${u(v)}</td>`;$('#hand').insertAdjacentHTML('beforeend','<thead><tr><th scope="col">Sum</th><th scope="col">Right answer</th><th scope="col">Neural Engine</th><th scope="col">Processor</th><th scope="col">Graphics</th></tr></thead><tbody>'+A.hand.map(r=>`<tr><th scope="row">${r.sum.replaceAll(' - ',' − ').replaceAll(' x ',' × ')}</th><td>${fmt(r.true)}</td>${c(r.ne,r.true)}${c(r.cpu,r.true)}${c(r.gpu,r.true)}</tr>`).join('')+'</tbody>')}
/* blocks of 32 */
chart('#blocks',(w,h)=>{const L=44,b=h-34,m=Math.max(...A.blocks.map(q=>q[1])),n=A.blocks.length,s=(w-L)/n,Y=v=>b-v/m*(b-26);let o=T(0,12,'µs');for(const v of[250,500,750])if(v<m)o+=LN(L,Y(v),w,Y(v),1,.25)+T(L-8,Y(v)+6,v,'end');
 A.blocks.forEach(([c,t],i)=>{const f=c%32==0;o+=`<rect x="${L+i*s+3}" y="${Y(t)}" width="${s-6}" height="${b-Y(t)}" fill="${f?'#000':'#fff'}" stroke="#000" stroke-width="2"><title>${c} channels: ${t} µs a layer</title></rect>`+T(L+(i+.5)*s,h-8,c,'middle')});return o+LN(L,b,w,b,2)});
/* squeezed weights */
chart('#squeeze',(w,h)=>{const R=A.squeeze,L=w<460?118:150,s=(h-26)/R.length,X=v=>L+v/1.1*(w-L-4);let o='';for(const v of[0,.5,1])o+=LN(X(v),0,X(v),h-26,1,.3)+T(X(v),h-4,pc(v),v==1?'end':'middle');
 return o+R.map(([t,r,u],i)=>{const y=i*s+2,k=(s-8)/2;return T(L-10,y+k+6,t,'end')+`<rect x="${X(0)}" y="${y}" width="${X(r)-X(0)}" height="${k}"><title>${t}: reads ${pc(r)}</title></rect><rect x="${X(0)}" y="${y+k}" width="${X(u)-X(0)}" height="${k}" fill="#fff" stroke="#000" stroke-width="1.5"><title>${t}: takes ${pc(u)} of the time</title></rect>`}).join('')});
/* whole networks */
{const m=Math.max(...A.nets.flatMap(n=>n[1].flatMap(r=>r.slice(1))));$('#nets').innerHTML=A.nets.map(([n,r])=>`<div><h4>${n}</h4>${r.map(([u,a,b])=>`<p>${u}<span><i style="--p:${a/m*100}"></i><em>${a.toFixed(1)}</em></span><span class="guess"><i style="--p:${b/m*100}"></i><em>${b.toFixed(1)}</em></span></p>`).join('')}</div>`).join('')}}

/* 3. the five trips. One second stands for 0.93 ns, the nearest cache */
{const trip=D.trip,K=trip[0][2];
const human=s=>s<90?`${Math.round(s)} second${s<1.5?'':'s'}`:s<3600?`${Math.floor(s/60)} min ${Math.round(s%60)} s`:`${(s/3600).toFixed(0)} hours`,real=n=>n<1e3?`${n<10?+n.toFixed(n<1?2:1):Math.round(n)} ns`:`${(n/1e3).toFixed(0)} µs`;
$('#trips').innerHTML=trip.map(t=>`<div class="trip"><div><b>${t[0]}</b><span>${t[1]}</span></div><i></i><em>${human(t[2]/K)}<br>${real(t[2])}</em></div>`).join('');
const row=$$('.trip'),go=$('#go');let t0=0,id=0;const lab=row.map(r=>$('em',r).innerHTML);
const step=()=>{const s=(Date.now()-t0)/1e3;let left=0;trip.forEach((t,i)=>{const d=t[2]/K,q=Math.min(1,s/d);$('i',row[i]).style.setProperty('--p',q);if(q<1){left++;if(i==4){const e=new Date(t0+d*1e3);$('em',row[i]).innerHTML='Back tomorrow<br>at '+e.toLocaleTimeString([],{hour:'numeric',minute:'2-digit'})}}else $('em',row[i]).innerHTML='Here. '+lab[i]});if(!left)clearInterval(id)};
new IntersectionObserver((e,o)=>{if(e[0].isIntersecting){o.disconnect();if(!still&&!t0)go.onclick()}},{threshold:.4}).observe($('#trips'));go.onclick=()=>{clearInterval(id);row.forEach((r,i)=>{$('em',r).innerHTML=lab[i]});t0=Date.now();go.textContent='Start again';step();id=setInterval(step,50)}}

chart('#stairs',(w,h)=>{const L=44,b=h-34,X=v=>L+Math.log2(v/32)/14*(w-L-8),Y=v=>b-Math.log10(v/.6)/2.5*(b-14);let s='';for(const v of[1,10,100])s+=LN(L,Y(v),w,Y(v),1,.25)+T(L-8,Y(v)+6,v,'end');s+=T(0,h-268>0?12:12,'ns');
 for(const[v,t]of[[128,'128K'],[8192,'8 MB'],[65536,'64 MB']])s+=LN(X(v),b,X(v),b+6)+T(X(v),h-8,t,'middle');let p=[];D.lat.forEach(([k,n],i)=>{if(i)p.push([X(k),p.at(-1)[1]]);p.push([X(k),Y(n)])});s+=path(p,4);
 return s+T(X(34),Y(.93)-12,'0.93')+T(X(900),Y(5.6)-14,'5.6','middle')+T(w-8,Y(125)-12,'125','end')});
chart('#ramp',(w,h)=>{const L=44,b=h-34,q=D.ramp[0].map((t,i)=>[t,D.ramp[1][i]]).filter(v=>v[0]>=100),X=t=>L+Math.log10(t/100)/Math.log10(450)*(w-L-14),Y=v=>b-v/3300*(b-14);let s=T(0,12,'GHz');for(const v of[1,2,3])s+=LN(L,Y(v*1e3),w,Y(v*1e3),1,.25)+T(L-8,Y(v*1e3)+6,v,'end');
 for(const[t,l]of[[100,'0.1 ms'],[1e3,'1'],[5e3,'5'],[45e3,'45 ms']])s+=LN(X(t),b,X(t),b+6)+T(X(t),h-8,l,t==100?'start':t==45e3?'end':'middle');
 const pts=q.map(v=>[X(v[0]),Y(v[1])]);return s+`<path d="M${pts[0][0]} ${b}L${pts.map(p=>p.join(' ')).join('L')}V${b}Z" fill="currentColor" opacity=".12"/>`+path(pts,4)+T(X(700),Y(2208)-14,'2.2','middle')+T(X(45e3),Y(3009)-14,'3.0','end')});

/* 4. the dial of 64 beats */
{const leap=n=>Math.floor((n+1)*27/64)-Math.floor(n*27/64)==1,P=(r,n)=>{const a=n/64*2*Math.PI-Math.PI/2;return`${(260+r*Math.cos(a)).toFixed(1)} ${(260+r*Math.sin(a)).toFixed(1)}`};let s='<circle cx="260" cy="260" r="256" fill="#fff" stroke="#000" stroke-width="4"/>';
for(let n=0;n<64;n++){const o=leap(n);s+=`<path d="M${P(238,n)}L${P(o?142:216,n)}" stroke="#000" stroke-width="${o?13:5}"/>`;if(o)s+=`<path d="M${P(232,n)}L${P(232-84*D.skip[n],n)}" stroke="#fff" stroke-width="5"/>`}
s+=`<g id="hand"><path d="M260 292L260 44" stroke="#c92a32" stroke-width="7"/><path d="M260 24l13 26h-26z" fill="#c92a32"/></g><circle cx="260" cy="260" r="11" fill="#c92a32"/>`;$('#dial').innerHTML=s;
let n=0,auto=true;const set=v=>{n=v;$('#hand').setAttribute('transform',`rotate(${((v%64)+64)%64*5.625} 260 260)`);$('#beat').innerHTML=`Beat ${v}. The counter must read ${fmt(Math.floor(v*46875/64))}.<br>This beat gets ${leap(v)?'733 ticks, one extra':'732 ticks'}.`};set(0);let acc=0;
loop($('#dial'),(t,dt)=>{if(!auto)return;acc+=dt;if(acc>.62){acc=0;set((n+1)%64)}});$('#next').onclick=()=>{auto=false;set(n+1)};$('#back').onclick=()=>{auto=false;set(Math.max(0,n-1))}}
chart('#gap',(w,h)=>{const L=44,b=h-34,X=t=>L+t/70*(w-L-14),Y=v=>b-(v-85)/25*(b-14),[a,z]=D.gapLoad;let s=`<rect x="${X(a)}" y="14" width="${X(z)-X(a)}" height="${b-14}" fill="#fff" opacity=".45"/>`+T(X(a)+10,b-12,w<560?'Graphics busy':'Graphics chip working')+T(0,10,'Hz');for(const v of[90,95,100,105])s+=LN(L,Y(v),w,Y(v),1,.25)+T(L-8,Y(v)+6,v,'end');for(const t of[0,20,40,60])s+=LN(X(t),b,X(t),b+6)+T(X(t),h-8,t?t+' s':'0','middle');
 return s+path(D.gap.map(p=>[X(p[0]),Y(p[1])]),4)+D.gap.map(p=>`<circle cx="${X(p[0])}" cy="${Y(p[1])}" r="4.500"><title>${p[0]} s: ${p[1]} Hz</title></circle>`).join('')+T(X(6.700),Y(106.34)-14,'106','middle')+T(X(36.800),Y(90.44)+24,'90','middle')+T(X(68),Y(102.56)-14,'103','end')});

/* 5. the player */
{const c=$('#lcd'),x=c.getContext('2d'),wh=$('#wheel'),INK='#20261f';
const tracks=[{n:'The Pause',d:8,s:'7,995 Hz, true pitch'},{n:'The Gap',d:23,s:'105 to 90 to 103 Hz'},{n:'The Stutter',d:24,s:'4,096 times slower'},{n:'Two Trains',d:42,s:'gaps 15 times wider'}];
let sel=0,view='menu',cur=-1,vol=.35,ac=null,bus=null,out=null,t0=0,playing=false,wasVol=0;
const el=()=>ac&&cur>=0?Math.max(0,ac.currentTime-t0):0;
const tx=(s,a,b,f=INK)=>{x.font='12.5px '+UI;x.fillStyle=f;x.fillText(s,Math.round(a),b)},mid=(s,b)=>{x.font='12.5px '+UI;tx(s,80-x.measureText(s).width/2,b)};
const mm=s=>`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}`;
const draw=()=>{x.fillStyle='#c5cfbe';x.fillRect(0,0,160,128);mid(view=='menu'?'M1 Max':'Now Playing',12);x.fillStyle=INK;x.fillRect(0,17,160,1);if(cur>=0){if(playing){x.beginPath();x.moveTo(4,3);x.lineTo(12,8);x.lineTo(4,13);x.fill()}else{x.fillRect(4,3,3,10);x.fillRect(9,3,3,10)}}
 if(view=='menu')tracks.forEach((t,i)=>{const y=22+i*20;if(i==sel){x.fillStyle=INK;x.fillRect(0,y,160,19)}tx(t.n,6,y+14,i==sel?'#c5cfbe':INK);tx('>',148,y+14,i==sel?'#c5cfbe':INK)});
 else{const t=tracks[cur],e=Math.min(t.d,el());mid(`${cur+1} of 4`,34);mid(t.n,56);x.font='12.5px '+UI;mid(t.s,75);const v=Date.now()-wasVol<1200,q=v?vol:e/t.d;x.fillStyle=INK;x.fillRect(12,92,136,10);x.fillStyle='#c5cfbe';x.fillRect(13,93,134,8);x.fillStyle=INK;x.fillRect(14,94,132*q,6);if(v)mid('Volume',118);else{tx(mm(e),12,118);const r='-'+mm(t.d-e);x.font='12.5px '+UI;tx(r,148-x.measureText(r).width,118)}}};
const click=(t,f,g,pan=0)=>{const o=ac.createOscillator(),a=ac.createGain(),p=ac.createStereoPanner();o.type='triangle';o.frequency.value=f;p.pan.value=pan;a.gain.setValueAtTime(0,t);a.gain.linearRampToValueAtTime(g,t+.002);a.gain.exponentialRampToValueAtTime(.0008,t+.07);o.connect(a).connect(p).connect(bus);o.start(t);o.stop(t+.09)};
const make=[t=>{const o=ac.createOscillator(),a=ac.createGain();o.frequency.value=1e6/125.084;a.gain.setValueAtTime(0,t);a.gain.linearRampToValueAtTime(.16,t+.4);a.gain.setValueAtTime(.16,t+7.4);a.gain.linearRampToValueAtTime(0,t+8);o.connect(a).connect(bus);o.start(t);o.stop(t+8)},
 t=>{const o=ac.createOscillator(),f=ac.createBiquadFilter(),a=ac.createGain();o.type='sawtooth';f.type='lowpass';f.frequency.value=900;D.gap.forEach(([s,v],i)=>i?o.frequency.linearRampToValueAtTime(v,t+s/3):o.frequency.setValueAtTime(v,t));a.gain.setValueAtTime(0,t);a.gain.linearRampToValueAtTime(.4,t+.3);a.gain.setValueAtTime(.4,t+22);a.gain.linearRampToValueAtTime(0,t+23);o.connect(f).connect(a).connect(bus);o.start(t);o.stop(t+23)},
 t=>{for(let n=0;n<192;n++){const lp=Math.floor((n+1)*27/64)-Math.floor(n*27/64);click(t+n/8,lp?1046.500:392,lp?.5:.22,lp?.25:-.25)}},
 t=>{const q=D.offset.filter((_,i)=>i%4==0).slice(0,210);q.forEach((o,i)=>{click(t+i*.2,587.300,.45,-.6);click(t+i*.2+o*.015,880,.45,.6)})}];
const kill=()=>{if(bus){bus.disconnect();bus=null}};
const start=i=>{ac??=new(window.AudioContext||window.webkitAudioContext)();if(!out){out=ac.createGain();out.connect(ac.destination)}out.gain.value=vol*vol;ac.resume();kill();bus=ac.createGain();bus.connect(out);cur=sel=i;t0=ac.currentTime+.06;make[i](t0);playing=true;view='now';$('#say').textContent=`Playing ${tracks[i].n}`;draw()};
const toggle=()=>{if(cur<0)return start(sel);playing=!playing;playing?ac.resume():ac.suspend();$('#say').textContent=playing?'Playing':'Paused';draw()};
const turn=n=>{if(view=='menu')sel=Math.max(0,Math.min(3,sel+n));else{vol=Math.max(0,Math.min(1,vol+n*.05));wasVol=Date.now();if(out)out.gain.value=vol*vol}draw()};
const K={menu:()=>{view=view=='menu'&&cur>=0?'now':'menu';draw()},prev:()=>start(((cur<0?sel:cur)+3)%4),next:()=>start(((cur<0?-1:cur)+1)%4),play:toggle,ok:()=>view=='menu'?start(sel):toggle()};
let ang=null,moved=0,sum=0;const at=e=>{const r=wh.getBoundingClientRect();return Math.atan2(e.clientY-r.top-r.height/2,e.clientX-r.left-r.width/2)};
wh.addEventListener('pointerdown',e=>{ang=at(e);moved=0;sum=0});addEventListener('pointermove',e=>{if(ang==null)return;let a=at(e),d=a-ang;if(d>Math.PI)d-=2*Math.PI;if(d<-Math.PI)d+=2*Math.PI;ang=a;sum+=d;moved+=Math.abs(d);const s=view=='menu'?.55:.18;while(Math.abs(sum)>s){turn(Math.sign(sum));sum-=Math.sign(sum)*s}});addEventListener('pointerup',()=>{ang=null});addEventListener('pointercancel',()=>{ang=null});
$$('button',wh).forEach(b=>{b.onclick=()=>{if(moved<.25)K[b.dataset.k]()}});
wh.addEventListener('keydown',e=>{const n={ArrowDown:1,ArrowRight:1,ArrowUp:-1,ArrowLeft:-1}[e.key];if(n){e.preventDefault();moved=0;turn(view=='menu'?n:(e.key=='ArrowDown'||e.key=='ArrowLeft'?-1:1))}else moved=0});
setInterval(()=>{if(playing){if(el()>=tracks[cur].d+.1){kill();playing=false;cur=-1;view='menu'}draw()}else if(view=='now'&&Date.now()-wasVol<1500)draw()},100);
document.fonts.load('12.5px "Inside 12"').then(draw)}

chart('#pulse',(w,h)=>{const L=48,b=h-34,m=D.pause.dram,k=D.pause.l2,n=m.length,s=(w-L)/n,Y=v=>b-v/1000*(b-14);let o='';for(const v of[0,500])o+=LN(L,Y(v),w,Y(v),1,v?.25:1)+T(L-8,Y(v)+6,v,'end');
 m.forEach((v,i)=>{o+=`<rect x="${L+i*s+2}" y="${Y(v)}" width="${s*.68}" height="${b-Y(v)}"><title>${v} long stalls, main memory</title></rect><rect x="${L+i*s+2+s*.7}" y="${Y(Math.max(k[i],3))}" width="${s*.2}" height="${b-Y(Math.max(k[i],3))}" fill="#fff"><title>${k[i]} long stalls, core cache</title></rect>`});
 for(const i of[0,7,14])o+=T(L+(i+.4)*s,h-8,(i-7?(i>7?'+':'−')+Math.abs(i-7)+' µs':'pause'),'middle');return o+T(L+7.35*s,Y(Math.max(...m))-12,Math.max(...m),'middle')+T(L+9.600*s,Y(620),w<560?'Main memory':'Black: main memory')+T(L+9.600*s,Y(620)+26,w<560?'White: cache':'White: the core’s own cache')});

/* 6. the trains */
{const c=$('#tracks'),x=c.getContext('2d'),rd=$('#trackread'),h=D.held;let W,H,L=46,top=30,bot=34;const X=u=>L+(u-1)/12.500*(W-L-6),Y=s=>top+s/180*(H-top-bot);
const draw=q=>{const r=devicePixelRatio||1;W=c.clientWidth;H=c.clientHeight;if(!W)return;c.width=W*r;c.height=H*r;x.setTransform(r,0,0,r,0,0);x.fillStyle='#000';const dot=Math.max(1.600,W/620);for(let i=0;i<h.length;i+=2){const u=h[i]/100;if(u>=1&&u<=13.500)x.fillRect(X(u),Y(h[i+1]/10),dot,Math.max(1.300,(H-64)/420))}
 x.font='17px "Inside Text",serif';x.textAlign='end';for(const s of[0,60,120,180])x.fillText(s?s/60+' min':'0',L-10,Y(s)+6);x.textAlign='center';for(const m of[0,5,10])x.fillText(m+' ms',X(m+2),H-8);
 x.font='34px "Inside Display",serif';x.fillText('A',X(2.200),22);x.fillText('B',X(3.150),22);if(q){x.globalAlpha=.6;x.fillRect(L,q[1],W-L,1.500);x.globalAlpha=1}};
c.onpointermove=e=>{const r=c.getBoundingClientRect(),y=e.clientY-r.top,s=(y-top)/(H-top-bot)*180;if(s<0||s>180)return;const o=D.offset[Math.min(D.offset.length-1,Math.round(s/180*(D.offset.length-1)))];draw([0,y]);rd.textContent=`At ${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}, B is ${o.toFixed(1)} ms behind A`};c.onpointerleave=()=>{draw();rd.textContent='Point at the chart'};
const ro=new ResizeObserver(()=>draw());ro.observe(c);document.fonts.ready.then(()=>draw());
$('#burst').innerHTML=Object.entries(D.burst).map(([n,v])=>`<div class="${n=='B'?'b':''}"><b>${n}</b>${v.map(t=>`<i style="height:${t*26}px">${t}</i>`).join('')}</div>`).join('')+'<p class="lcd">Microseconds</p>';
$('#forecast').innerHTML=D.forecast.map(([n,f,g])=>`<li><b>${n}</b><span><i style="--p:${f}"></i><em>${f}%</em></span><span class="guess"><i style="--p:${g}"></i><em>${Math.round(g)}%</em></span></li>`).join('')}

/* 7. FatBits */
{const c=$('#fatbits'),x=c.getContext('2d'),C=32,R=16,s=20,g=new Uint8Array(C*R),rnd=seed(7),avg=a=>a.reduce((p,q)=>p+q)/a.length;let mode='flip',k=0,mine=0;
const M=[['zero','All zeros'],['ones','All ones'],['rand','Random'],['flip','Every bit flipping']];
const draw=()=>{x.fillStyle='#fff';x.fillRect(0,0,640,320);for(let i=0;i<C*R;i++){x.fillStyle=g[i]?'#000':'#e4e4e4';const a=i%C*s,b=(i/C|0)*s;x.fillRect(a+1,b+1,s-2,s-2)}};
const fill=()=>{for(let i=0;i<C*R;i++)g[i]=mode=='zero'?0:mode=='ones'?1:mode=='rand'?rnd()>.5:(i+(i/C|0)+k)%2;draw()};
const set=m=>{mode=m;k=0;fill();$('#watts').textContent=avg(D.watts[m]).toFixed(2);$$('#runs g').forEach(e=>e.setAttribute('opacity',e.dataset.m==m?1:.55))};
$('#modes').insertAdjacentHTML('beforeend',M.map(([v,t])=>`<label><input type="radio" name="mode" value="${v}" ${v=='flip'?'checked':''}>${t}</label>`).join(''));$('#modes').onchange=e=>set(e.target.value);
let acc=0;loop(c,(t,dt)=>{if(mode=='zero'||mode=='ones')return;acc+=dt;if(acc>.6){acc=0;k++;fill()}});
const flip=i=>{g[i]^=1;mine++;draw();$('#flips').textContent=`You have flipped ${mine} bit${mine>1?'s':''}. In the chip that would cost about ${(mine*D.perBit).toFixed(1)} trillionths of a joule.`};
c.onclick=e=>{const r=c.getBoundingClientRect();flip(Math.min(R-1,(e.clientY-r.top)/r.height*R|0)*C+Math.min(C-1,(e.clientX-r.left)/r.width*C|0))};c.onkeydown=e=>{if(e.key=='Enter'||e.key==' '){e.preventDefault();flip(rnd()*C*R|0)}};
chart('#runs',(w,h)=>{const L=92,X=v=>L+(v-10.800)/3.100*(w-L-10);let o='';for(const v of[11,12,13])o+=LN(X(v),0,X(v),h-26,1,.35)+T(X(v),h-6,v+' W','middle');M.forEach(([m,t],i)=>{const y=18+i*34;o+=T(0,y+6,['Zeros','Ones','Random','Flipping'][i])+`<g data-m="${m}" opacity="${m==mode?1:.5}">`+D.watts[m].map(v=>`<circle cx="${X(v)}" cy="${y}" r="7" fill="currentColor" stroke="#c92a32" stroke-width="2"><title>${v} W</title></circle>`).join('')+'</g>'});return o});set('flip')}

/* 8. heat map */
{const S=D.sensors,L=[['fp8','Vector maths, all eight fast cores'],['amx1','Matrix maths, one thread'],['amx2','Matrix maths, two threads'],['gpu','Graphics'],['ane','Neural Engine']];
const cell=[...['Tp00','Tp04','Tp0K','Tp0O','Tp0C','Tp0G','Tp0W','Tp0a'].map(k=>[k,'core',{Tp00:'Core 2',Tp04:'Core 3',Tp0C:'Core 4',Tp0G:'Core 5',Tp0K:'Core 6',Tp0O:'Core 7 ?',Tp0W:'Core 8 ?',Tp0a:'Core 9 ?'}[k]])];
const box=(k,c,n,s='')=>`<div class="${c}" data-k="${k}" ${s}><span>${n}</span><b></b></div>`,co=i=>box(...cell[i]);
$('#chip').innerHTML=innerWidth>820?[co(0),co(1),box('Tp08','mx','Matrix unit 0','style="grid-column:5/7;grid-row:1/3"'),co(2),co(3),box('Tp0S','mx','Matrix unit 1','style="grid-column:11/13;grid-row:1/3"'),co(4),co(5),co(6),co(7),box('Ta00','ne','Neural Engine'),...['Tg04','Tg0C','Tg0K','Tg0S'].map(k=>box(k,'gpu" style="grid-column:span 2','Graphics'))].join('')
 :[co(0),co(1),co(4),co(5),box('Tp08','mx','Matrix unit 0'),box('Tp0S','mx','Matrix unit 1'),co(2),co(3),co(6),co(7),box('Ta00','ne','Neural Engine'),...['Tg04','Tg0C','Tg0K','Tg0S'].map(k=>box(k,'gpu','Graphics'))].join('');
const stop=[[58,20,66],[163,55,126],[240,128,106],[255,233,168]],ramp=v=>{const q=Math.max(0,Math.min(1,v/30))*3,i=Math.min(2,q|0),f=q-i;return stop[i].map((a,j)=>Math.round(a+(stop[i+1][j]-a)*f))};
const set=m=>$$('#chip div').forEach(e=>{const k=e.dataset.k,v=D.heat[m][S.indexOf(k)],b=$('b',e);let q=v;if(k=='Ta00'){b.textContent=m=='ane'?`${v.toFixed(0)} °C`:'asleep';q=m=='ane'?24:0;e.title=m=='ane'?'Actual reading, not a rise':'Reads 0'}else b.textContent=v==null?'no data':(r=>`${r?r<0?'−':'+':''}${Math.abs(r)}°`)(Math.round(v));const c=ramp(q||0);e.style.setProperty('--c',`rgb(${c})`);e.style.setProperty('--t',c[0]*.3+c[1]*.59+c[2]*.11>125?'#000':'#fff')});
$('#loads').insertAdjacentHTML('beforeend',L.map(([v,t],i)=>`<label><input type="radio" name="load" value="${v}" ${i==2?'checked':''}>${t}</label>`).join(''));$('#loads').onchange=e=>set(e.target.value);set('amx2')}

/* 9. the same 32 bits, read two ways */
{const v=new DataView(new ArrayBuffer(4)),row=$('#bitrow');row.innerHTML=Array.from({length:32},(_,i)=>`<button type="button" aria-label="Bit ${31-i}"></button>`).join('');const b=$$('button',row);
const show=()=>{const u=v.getUint32(0),f=v.getFloat32(0),w=v.getInt32(0)/65536;b.forEach((e,i)=>{const o=u>>>(31-i)&1;e.setAttribute('aria-pressed',!!o);e.textContent=o});$('#wrong').textContent=fmt(w)+' V';$('#right').textContent=(Number.isFinite(f)?Math.abs(f)>=1e5||f&&Math.abs(f)<.001?f.toExponential(1):f.toFixed(3):'not a number')+(Number.isFinite(f)?' V':'')};
b.forEach((e,i)=>{e.onclick=()=>{v.setUint32(0,(v.getUint32(0)^(1<<(31-i)))>>>0);show()}});$$('[data-v]').forEach(e=>{e.onclick=()=>{v.setFloat32(0,+e.dataset.v);show()}});$('[data-f]').onclick=()=>{v.setInt32(0,Math.floor(16151*65536));show()};v.setFloat32(0,1.805);show()}

/* 10. this chip's own table, and its energy */
chart('#sig',(w,h)=>{const{mhz:F,mv:[A,B]}=D.volts,L=52,b=h-34,X=f=>L+(f-600)/2628*(w-L-14),Y=v=>b-(v-560)/430*(b-14);let s=T(0,12,'mV');for(const v of[600,700,800,900])s+=LN(L,Y(v),w,Y(v),1,.2)+T(L-8,Y(v)+6,v,'end');for(const f of[600,1500,2400,3228])s+=T(X(f),h-8,(f/1e3).toFixed(1)+(f==3228?' GHz':''),f==600?'start':f==3228?'end':'middle');
 return s+path(F.map((f,i)=>[X(f),Y(A[i])]),4)+path(F.map((f,i)=>[X(f),Y(B[i])]),4,'stroke-dasharray="2 7" stroke-linecap="round"')+T(X(2860),Y(962)-10,'Cluster 1: 962','end')+T(w-14,w<480?Y(720):Y(950)+66,'Cluster 0: 950','end')});
$('#energy').innerHTML=D.energy.map(([n,v])=>`<dt>${n}</dt><i style="--p:${v/D.energy[0][1]*100}%"></i><dd>${v} MJ</dd>`).join('');

/* 11. bombs */
{const px=['..........#...#.','........#...#...','.......##.#...#.','......#..#......','......#...#.#...','....#####...#...','....#####.......','...#######......','..#########.....','.###..######....','.##..#######....','.##.########....','.###########....','..#########.....','...#######......','....#####.......'];
const icon='<svg viewBox="0 0 16 16" aria-hidden="true">'+px.map((r,y)=>[...r].map((c,x)=>c=='#'?`<path d="M${x} ${y}h1v1h-1z"/>`:'').join('')).join('')+'</svg>';
$('#bombs').innerHTML=[['The gap between the clocks works as a thermometer.','It passed one mild run. On four fresh ones it missed by 21.5 Hz, where guessing the same number every time missed by 7.6.'],
['There are two crystals.','The data show two rates with no fixed ratio. Firmware retuning a single crystal has not been ruled out.'],
['Only train A moves the pause.','The test kept just the loads near where we expected them, 2 to 3% of those in the gap. The answer was built in.'],
['The trains restart after 2.5 seconds of quiet.','That was one afternoon’s figure. The fourth agent saw restarts after a quarter of a second.'],
['The pause only ever jumps later.','Nearly always. Then the third agent recorded one clean jump 15 µs earlier, under a burst of load.'],
['A sensor formula predicts how the pause slides.','It was fitted to one heating run and failed on the next: correlation 0.80, where we had promised 0.90.'],
['Graphics work is what makes the pause slide.','A fresh run passed our mark. Then we moved the same pattern of work around the recording, and 8 of 20 placements did as well.'],
['We know how the Neural Engine adds.','Our first rule missed 3 of 2,028,096 fresh answers. In all three, infinity had met infinity of the other sign. The rule now covers that case.','what-failed'],
['The Neural Engine is happy with 16 channels.','We had timed it while its clock was still climbing. Held at one speed, 16 channels cost as much as 32 with a 7 by 7 filter, and about two thirds as much with a 5 by 5.','what-failed']].map(([a,b,to='9-mistakes-made-and-fixed'])=>`<article class="bomb"><header>${icon}<h3 style="font:inherit">“${a}”</h3></header><p>${b}</p><a class="btn" href="https://github.com/Foundation-0/m1/blob/main/LOG.md#${to}">Restart</a></article>`).join('')}

/* 12. one more thing */
chart('#early',(w,h)=>{const sm=w<620,t0=sm?-420:-600,t1=sm?420:640,b=h-40,X=t=>(t-t0)/(t1-t0)*w,Y=v=>b-v/40*(b-70);let s=LN(0,b,w,b,2);
 for(const[t,o,n]of D.early){if(t<t0)continue;s+=`<rect x="${X(t)+1}" y="${Y(o)}" width="${X(t+30)-X(t)-3}" height="${b-Y(o)}" fill="#8b8b90"><title>${o} on the old timing</title></rect>`;if(n>5)s+=`<rect x="${X(-133)-5}" y="${Y(n)}" width="10" height="${b-Y(n)}" fill="#f5821f"><title>${n} on the new timing</title></rect>`+T(X(-133)+(sm?5:0),Y(n)-34,'New timing,',sm?'end':'middle')+T(X(-133)+(sm?5:0),Y(n)-13,'133 µs early',sm?'end':'middle')}
 D.burst.B.forEach((v,i)=>{const y=b-v/D.burst.B[0]*(b-70);s+=`<rect x="${X(i*120)-6}" y="${y}" width="12" height="${b-y}" fill="#fff"><title>${v} µs long stall</title></rect>`+T(X(i*120),y-13,v+(i?'':' µs'),'middle')});
 for(const t of(sm?[-300,0,300]:[-600,-300,0,300,600]))s+=T(X(t)+(t==-600?2:0),h-12,t?(t<0?'−':'+')+Math.abs(t)+' µs':'0',t==-600?'start':'middle');
 return s+T(X(sm?-410:-590),Y(12)-6,'Old timing')+T(X(sm?130:180),24,sm?'Four long stalls':'The four long stalls of train B','middle')});
}
