import {rep,rnd,random as r,p,o,g,at,define,use,grad,gradients,diag,glow} from './paint.mjs'

const mountain=gradients({
 sky:'65c6e5 99dbef e8f4de fff0bc',cloudLight:'fffef2 fff9dd f8f2cc',ridge:'86c3c6 b2d6be',
 hills:'60a9a0 9ace99',field:'b6d77a f2dc85',green:'a4c85c 69ae62 3b915a',distance:'559d81 85b774',
 lake:'7bc7be b9e4b9',bank:'b7d768 82b752',wind:'fffcdb d2bc87',wood:'ead092 ba8451',shrub:'99c751 2f8651',
 pine:'4e9f73 246a56',path:'fbddb0 ebc282 f4d491',grass:'b3d153 bcd858 8cc148 489449 166e4b',
 paddock:'cce879 aacb57',dusk:'e9c576 dd9851',far:'aedcce bce3c6',forest:'7fb771 449668',
 blade:'d6de58 65a342',leaf:'7ec446 24814a',deep:'3fa65b 175d43',cream:'ffffff fff7cf',
 pollen:'ffda39 f49b17',barnRoof:'ed6443 a33224',board:'ec9459 c75d37',redwall:'b54129 832d27',
 trunk:'a87736 775539',pool:'8ac252 84b64a',gold:'ffe081 d98533'
})+gradients({crown:'c8df58 78b838 36964c',apple:'ffbb3d f55c21 b52c1e',
 foliage:'81c04a 339458 1a7356',sun:'fffff5 fffac6 ffe49c',lawn:'dced81 c0db63 95c658'},glow)
const cloud=define('cloud',p('cloudLight','M-148 0 Q-131 -20 -91 -17 C-90 -40 -65 -56 -39 -50 C-15 -123 93 -98 90 -33 Q128 -38 135 -13 Q165 -13 180 0 Q13 6 -148 0Z')+p('#fffdee','M-78 -29 Q-58 -55 -26 -42 C-16 -84 48 -98 70 -52 Q19 -69 -12 -24 Q-45 -40 -78 -29'))
const fir=define('fir',p('pine','M0 0 Q-12 -8 -21 -10 L-13 -12 Q-26 -17 -26 -23 Q-14 -35 -13 -41 L-19 -39 Q-4 -69 -2 -103 Q8 -74 14 -58 L9 -60 Q13 -48 21 -37 L14 -40 Q15 -34 28 -20 L20 -20 L24 -13Z')+p('forest','M-2 -103 L1 -53 L-4 -58 L-1 -30 L-9 -36 L-4 -22 L-23 -18 L-26 -23 Q-14 -35 -13 -41 L-19 -39 Q-4 -69 -2 -103'))
const poplar=define('poplar',p('pine','M-7 -6 C-42 -28 -9 -154 -2 -164 C18 -125 39 -32 12 -9 Q5 -4 -7 -6')+p('forest','M-7 -6 C-42 -28 -9 -154 -2 -164 C7 -99 -2 -105 5 -83 L-2 -91 L4 -55 L-6 -63 L0 -35 L-9 -41Z')+p('trunk','M-2 3 L-3 -53 L2 -9 L9 -26 L4 -2 L5 3Z'))
const tuft=define('tuft',p('leaf','M0 0 Q-4 -16 -20 -23 Q-6 -22 1 -11 Q0 -26 11 -37 Q6 -19 7 -9 Q12 -23 25 -24 Q13 -17 10 -1Z'))
const daisy=define('daisy',rep(8,i=>g(o('cream',0,-6,2.7,6),'transform="rotate('+45*i+')"'))+o('pollen',0,0,4.8))
const bush=define('bush',p('foliage','M-78 0 Q-95 -35 -58 -34 Q-51 -68 -20 -56 Q0 -88 32 -54 Q65 -62 66 -21 Q95 -21 83 0Z')+rep(18,()=>o('shrub',r()*114-57,-r()*30-11,4,9,r()*128-64)))
const tree=define('tree',p('trunk','M-21 0 C-4 -66 -3 -103 -39 -148 L-14 -129 L-14 -230 L-5 -187 L7 -134 L49 -181 L17 -125 Q4 -84 22 0Z')+
 o('foliage',6,-186,106,89)+
 [[-73,-161,53],[79,-177,59],[43,-239,68],[-36,-246,63],[-77,-208,54],[-7,-187,67],[4,-284,41]].map(([x,y,s],i)=>o(i===0||i===1?'foliage':'crown',x,y,s,s*.93)).join('')+
 rep(104,i=>{const x=r()*202-101,y=-167-r()*96;return o(i%4===0?'#b9d853':i%3===0?'#4aa03d':'#8cc449',x,y,2+r()*4,2+r()*9,r()*164-82)})+
 rep(16,i=>o('apple',r()*186-93,-148-r()*106,5+r()*4,7)))
const flower=define('flower',p('deep','M0 0 Q-1 -25 -14 -49 Q2 -30 4 0Z')+
 p('leaf','M0 -9 Q-17 -10 -24 -27 Q-4 -24 0 -9 M0 -20 Q3 -35 19 -41 Q17 -24 0 -20')+use('daisy',-13,-50,1.1))
const rail=define('rail',p('wood','M0 0 L7 -99 L22 -108 L34 -100 L25 0Z')+p('#ffdf9e','M7 -99 L22 -108 L34 -100 L17 -93 L9 0 L0 0Z')+p('#aa7047','M8 -59 L12 -90 L11 -53 M18 -12 L23 -46 L20 -12')+o('#875439',15,-69,2.9)+o('#875439',12,-30,2.8))
const fence=define('fence',rep(6,i=>p('wood',`M${132*i} -79l136 4v17l-137 -3Z M${132*i} -39l136 3v15l-137 -2Z`)+p('#ffe4ac',`M${132*i} -79l136 4v4l-136 -4Z M${132*i} -39l136 3v3l-137 -2Z`))+rep(7,i=>use('rail',132*i,0)))

function mill(){
 const a=p('wind','M-39 8 L-24 -122 L23 -122 L41 8Z')+p('#bc8552','M9 -111 L23 -122 L41 8 L24 8Z')+
   p('barnRoof','M-34 -119 Q-11 -144 1 -163 L37 -119Z')+p('#946239','M-34 -119H37L35 -113H-33Z M-11 6V-15A10 10 0 0 1 9 -15V6Z M-5 -48V-58A5 5 0 0 1 5 -58V-48Z')
 const blade=p('wood','M-3 1 L-3 -101 L2 -103 L4 0Z')+p('cream','M2 -101 L25 -100 L21 -35 L3 -20Z')+
 rep(5,j=>p('#daa668',`M2 ${j*14-98}l22 1v2l-22 -1Z`))
 return at(123,389,.91,a+g(rep(4,i=>g(blade,`transform="rotate(${90*i})"`))+o('barnRoof',0,0,10)+o('gold',-1,-1,5),'id="qh-wheel" transform="translate(0 -111) rotate(28)"'))
}
function barn(){
 const door=p('redwall','M-41 0V-84H42V0Z')+rep(11,i=>p('#773c2a',`M${i*7-38} 0v-84h1.8V0Z`))+
 p('wind','M-45 1V-88H46V1H39V-81H-38V1Z M-3 0V-83H3V0Z M-40 -80L39 -4V0H33L-40 -72Z M-39 -5L35 -82H41V-78L-32 0H-39Z')
 const b=p('board','M-87 0V-114L0 -190 L87 -114V0Z')+
 rep(18,i=>p('#ce653c',`M${i*9-81} 0v-115h3V0Z`))+
 p('redwall','M87 0V-114L248 -108V-8Z')+rep(14,i=>p('#ab4b2d',`M${i*11+91} -6v-104h4V-6Z`))+
 p('barnRoof','M-5 -193L148 -187L207 -164L265 -96L92 -101L46 -155Z')+
 rep(11,i=>p('#f78148',`M${i*14} -193l48 35 43 57h4l-43 -58 -48 -34Z`))+
 p('wind','M-109 -97L-53 -164L-3 -199L51 -164L107 -97L96 -94L45 -155L-3 -186L-46 -155L-98 -95Z M-88 0V-111H-81V0Z M82 0V-112H89V0Z M-87 -105H89V-97H-87Z')+
 p('#fdb858','M98 -101 L265 -96V-90L98 -94Z')+
 at(0,1,1,door)+at(0,-117,.4,door)+rep(3,i=>at(120+48*i,-43,1,p('wind','M-16 0V-32H16V0Z')+p('#504337','M-12 -4V-28H-2V-4Z M2 -4V-28H12V-4Z')))+
 p('wind','M91 -190V-234H125V-190Z')+p('barnRoof','M84 -232L108 -255L133 -232Z')+p('#623d2e','M100 -203V-220H115V-203Z')
 return at(610,440,.86,b)
}
export const defs=mountain+cloud+fir+poplar+tree+tuft+daisy+bush+flower+rail+fence
export function valley(){
 const sky=p('#65c6e5','M-8000 -3500H8000V-119H-8000Z')+p('sky','M-8000 -120H8000V430H-8000Z')+o('sun',520,198,58)+
   g([[-880,151,1],[-156,237,.75],[128,161,.59],[368,222,.47],[822,182,.89],[1050,224,.57],[1500,126,.77]].map(([x,y,s])=>use('cloud',x,y,s)).join(''),'id="qh-clouds"')+
   rep(5,i=>at(325+i*37,174+Math.sin(i*2)*20,1-i*.095,p('#588e89','M0 0Q12 -2 19 6Q27 -4 41 -5Q28 -1 19 11Q9 3 0 0Z'),-8+i*4))
 const hills=p('ridge','M-5000 226H-1310Q-820 100 -380 301Q-170 171 70 308Q186 254 353 343Q493 240 585 288C755 215 764 189 947 262Q1049 139 1270 239Q1530 140 1900 325H5000V539H-5000Z')+
 p('hills','M-5000 330H-700Q-402 218 -128 332C116 240 267 376 371 350C540 302 642 394 772 319Q1011 210 1298 337Q1491 208 2029 318H5000V596H-5000Z')+
 p('distance','M-5000 377H-1190Q-650 198 -230 352Q0 323 236 387Q545 337 770 395Q945 264 1135 354Q1408 276 1680 359H5000V503H-5000Z')+
 rep(142,i=>{const x=i*18-780;return use('fir',x,391+Math.sin(x/134)*17,.18+r()*.47)})+
 p('field','M-5000 392H-890Q-280 335 53 390Q344 454 608 391Q787 365 965 396Q1247 345 1492 388H5000V620H-5000Z')+
 p('green','M-5000 434H-812Q-321 304 9 414Q212 456 418 440Q746 367 944 451Q1359 503 1556 414H5000V680H-5000Z')+
 p('lake','M-800 487 Q-280 407 326 468Q388 478 27 490L-228 551Z')+
 rep(14,i=>o('#e3f3bf',r()*500-300,460+r()*23,r()*51+20,1.65))+
 rep(12,i=>p('bank',`M${790+i*70} 558 Q${945+i*35} 442 1110 423 Q${965+i*35} 440 ${825+i*70} 558Z`))
 const farm=mill()+[[-100,451,1.4],[-51,430,.9],[226,425,.93],[265,429,.67],[506,447,1.1],[536,444,.94],[824,442,1.14],[864,431,.91],[1274,455,1.2],[1328,451,1.7]].map(e=>use('poplar',...e)).join('')+barn()+
 p('grass','M-5000 563H-1564Q-508 259 113 516 Q393 399 640 444 Q1087 485 1552 411H5000V1370H-5000Z')+
 p('path','M593 440Q407 454 480 498 Q661 555 415 614 L607 633 Q726 539 536 494 Q431 462 613 440Z')+
 p('pool','M-3000 579 Q-843 197 -189 469 Q267 625 483 596 Q1042 551 1418 435 L2457 502 V762H-3000Z')+
 p('paddock','M-1970 638Q-838 452 -292 615Q128 523 470 593Q1155 508 2050 593L2799 973H-1950Z')+
 p('grass','M-4100 638Q-570 262 213 623Q446 641 632 610Q983 532 1556 493H5000V3500H-4100Z')+
 o('lawn',435,747,569,126)
 const orchard=[[-663,498,1.36],[-461,475,1.1],[-115,461,.73],[-53,522,1.15],[927,480,.84],[1049,517,1.49],[1198,495,.95],[1495,469,.74]].map(e=>use('tree',...e)).join('')+
 rep(23,i=>use('bush',i*112-858,524+Math.sin(i)*29,.6+r()*.71))+
 use('fence',-600,578,.97,3)+use('fence',451,542,.89,-2)+use('fence',1165,518,.88,5)+
 rep(36,i=>use('tuft',i*59-630,576+Math.sin(i*2)*26,.39+r()*.44))
 const meadow=rep(225,()=>{
   const x=r()*2000-480,y=r()*298+580
   return o(y>770?'#90b845':'#c8de6c',x,y,1+r()*12,.65+r()*1.2,-6+r()*12)
 })+rep(90,()=>{let x=r()*1810-368,y=r()*278+562
   return x>81&&x<950&&y>625&&y<807?'':use(r()<.24?'flower':'tuft',x,y,.3+r()*.65)})
 const florets=[[63,745,1.38],[86,753,.85],[16,734,1.1],[208,819,.99],[795,811,.96],[913,745,1.4],[948,718,.84],[982,753,1.13],[860,839,.87],[165,832,1.62]].map(args=>use('flower',...args)).join('')
 const edges=florets+rep(54,i=>{let x=i<25?-265+r()*346:928+r()*497;return use(i%4?'tuft':'flower',x,713+r()*151,.5+r()*1.8)})+
 rep(62,i=>use(i%6?'tuft':'flower',i*30-408,881+r()*55,.85+r()*1.7))
 return sky+hills+farm+orchard+meadow+edges
}
