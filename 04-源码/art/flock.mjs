import {rep,rnd,random as r,p,o,g,at,define,use,grad,gradients,diag,glow} from './paint.mjs'
export const colors=gradients({
  charcoal:'263138 102531 121c29',tail:'35ac9e 126e73 113d50 162439',tail2:'207f7c 134354 0d2337',
  sea:'45c4ad 1b7b78 143c49',under:'d9641d 9d3218 591f1f 262130',quill:'428d82 174753 182637',
  plumage:'ffb52c e47811 bf3810 952216',collar:'ffde64 ff9824 e43f12 992014',mane:'fff7a3 ffb327 e84e0d',
  fire:'ff8950 f3351b b51017',comb:'ff7142 f62a1e cf1920 9e1917',face:'ff993c ef3519 ac151a',
  leg:'bb541e f6ac27 dd7f1c',beak:'fff599 ffc338 e47e16',bone:'fff8cf e9aa47 b76c29',
  white:'fffdf1 fff6d8 eed0a3 b88a67',snow:'fffffc fffee0 f9dfb7 d8ad7a',down:'fffdf1 fffbf0 fbe7c3',
  taupe:'f5ddb5 d6ae83 b77948',honey:'fff383 ffbd33 d56316',peach:'fff796 ffbf31 f76f12',
  butter:'fffee2 ffee72 faba28',farleg:'a64d22 d47814 b44b19',banana:'fffeca fff88b ffc642'
})+gradients({shine:'fff89d ffb634 f05212 a3230c',russet:'ff9a1a dc4513 912315 572027',
    pearl:'ffffff fffdce ffdba2',orb:'ffcd3d f78212 77341a',chick:'fffba4 ffda39 f69316',cheek:'ffe077 f0982f'},glow)+
    gradients({covert:'f6a329 c1350d 891c16',ochre:'ffd143 f78613 c7370b',ivory:'fffcdf ffe7a4 c79051',tangerine:'fff59c ffc325 e8820e'},diag)+
    grad('shade','779c3d 85ae3f abce55','cx=".5" cy=".5" r=".5"')
function eye(x,y,s){
 return at(x,y,s,o('#983319',0,0,13,12)+o('orb',.3,.2,11,10.5)+
   g(o('#291b1c',1,0,7.9,8.6)+o('#fffef2',-1.1,-3.5,2.8,2.55)+o('#f4bb65',4.4,3.4,1.1),'data-blink'))
}
function head(hen=false){
 const comb=hen?'M-38 -14 C-68 -26 -55 -42 -50 -39 Q-39 -30 -32 -49 Q-26 -61 -14 -43 Q-6 -68 3 -51 Q10 -64 17 -44 Q31 -54 31 -29 L32 -10Z':
 'M-42 -12 C-71 -16 -105 -48 -87 -61 Q-81 -62 -72 -56 Q-66 -50 -62 -53 C-60 -55 -74 -96 -64 -96 C-55 -96 -41 -63 -36 -71 C-33 -76 -39 -113 -26 -111 C-18 -111 -16 -70 -6 -75 C2 -85 0 -105 9 -101 C19 -98 12 -64 21 -62 C25 -62 28 -82 35 -78 C47 -72 31 -49 39 -44 Q55 -59 55 -39 Q55 -24 36 -10 L9 -2Z'
 return p('comb',comb)+(!hen?p('fire','M-81 -53C-72 -42 -64 -45 -54 -37Q-69 -37 -81 -53 M-29 -87Q-21 -64 -17 -54Q-28 -63 -29 -87 M7 -84L2 -50Q-3 -61 7 -84 M32 -63Q28 -40 23 -41Z'):'')+
 p('comb','M6 19 C11 43 4 52 12 70 C23 95 43 77 40 60 C37 36 25 38 24 16Z')+
 p('fire','M22 21 Q29 29 44 43 C73 70 34 102 24 69 Q21 60 22 46 Q22 31 11 28Z')+
 p('#fc5927','M45 49Q58 69 38 77Q51 70 45 49')+
 p('face','M-48 14Q-28 2 -26 -15Q-23 -35 3 -34Q25 -35 36 -20L47 6L30 22Q16 39 5 37L-19 27L-8 16Q-21 21 -33 14Z')+
 p('fire','M-4 8Q-7 33 -22 44Q-27 25 -17 17Z')+
 p('bone','M-19 14Q-16 27 -30 31Q-36 16 -19 14')+
 p('comb','M-4 12Q15 13 23 36L21 51Q13 43 12 32Q8 44 -5 47Q7 32 -4 12')+
 p('leg','M23 13L65 13Q49 30 24 24Z')+
 p('beak','M22 12L36 -7Q59 -9 72 16Q51 9 22 15Z')+
 p('#a04a15','M31 5 Q37 -2 45 2 Q39 3 31 5')+p('#fef6b4','M39 -5Q55 -5 65 8Q48 -2 39 -5')+
 eye(6,-4,1)+p('dusk','M-15 -12 Q-2 -30 22 -17 Q0 -22 -15 -12')
}
// The leg is one closed shank, heel and three spreading toes, articulated at the hock.
function leg(x,y,s,near,a=0){
 return at(x,y,s,p(near?'leg':'farleg','M-13 -107 Q-7 -83 -3 -73 Q1 -63 0 -43 L-3 -10 Q-5 -1 -19 3 L-31 7 Q-32 11 -16 10 L-5 7 Q1 5 7 13 L19 18 L33 20 Q36 16 29 14 L15 6 Q24 8 37 13 L56 14 Q60 10 54 9 L35 5 L19 0 L46 1 Q50 -2 43 -4 L18 -7 Q9 -7 9 -16 L13 -74 L20 -104Z')+
 p('bone','M53 9 Q64 8 69 16 Q60 13 53 14Z M31 15 Q44 15 48 24 Q39 20 30 20Z M44 -4Q58 -5 59 4L42 1Z M-28 6Q-38 6 -39 14L-28 11Z')+
 rep(8,i=>p(near?'#ffcc55':'#e49a31',`M${3-i*.47} ${-14-i*6.5}q4 -3 8 0q-5 0 -8 2Z`))+
 p('#f3b241','M8 -6Q24 1 42 6L27 4Z'),a)
}

const roosterD='M86 544 C70 432 151 359 239 437 C291 485 335 450 354 379 C368 333 378 293 410 289 C442 276 469 301 463 325 C450 386 462 428 478 485 C518 617 448 653 408 681 Q383 697 384 713 Q356 718 345 698 C278 714 280 683 241 642 Q205 605 193 543 Q171 450 86 544Z'
function rooster(){
 const sickles=p('tail2','M267 499 C203 338 31 395 55 544 C71 503 97 463 131 463 Q66 500 52 581 C91 545 110 529 161 515 Q124 554 126 595 C165 544 227 586 267 499')+
 p('tail','M275 482 C201 262 29 343 32 501 C47 400 177 336 223 494Z')+
 p('sea','M240 458 C177 315 71 351 34 474 Q70 400 120 388 C169 378 197 452 240 458Z')+
 p('charcoal','M277 463 C155 273 25 377 26 559 C44 379 172 353 211 503Z')+
 p('tail','M278 492 Q240 390 150 398 C68 398 38 471 45 620 C66 502 79 442 175 455 Q218 483 230 552Z')+
 p('sea','M211 446 C107 360 31 484 48 596 Q75 397 211 446Z')+
 p('tail2','M240 461 C182 352 101 320 40 412 Q150 318 240 486Z')+
 p('quill','M257 491 C124 365 64 490 87 657 C95 456 216 442 257 515Z')+
 p('tail','M236 481 C119 416 76 504 93 671 Q115 474 236 507Z')+
 p('sea','M237 485 Q104 422 95 632 Q130 471 237 499Z')+
 p('quill','M242 514 C156 416 115 510 122 622 Q151 515 242 542Z')+
 p('sea','M258 513 Q148 410 123 588 Q168 476 243 533Z')
 const torso=p('under',roosterD,'data-body="rooster"')+
 p('charcoal','M196 532 Q242 616 365 606 Q432 609 450 552 Q444 629 405 649 L389 691 Q372 672 364 669 L351 692 Q316 680 306 655 L298 685 Q255 659 253 632 L244 640 Q209 603 196 532')+
 p('tail2','M220 581 Q281 632 371 619 Q342 639 298 638 L316 654 Q256 643 220 581')
 const back=rep(11,i=>{
   const x=218+i*9,y=423+Math.sin(i*.28)*25
   return p(i%2?'ochre':'covert',`M${x} ${y} q-46 2 -74 ${60+i*8} q18 -31 39 -35 q26 -12 35 -25 Z`)
 })
 const wing=p('tail2','M381 491 C377 542 357 604 186 620 C228 595 214 572 243 526Z')+
 p('quill','M357 532 Q351 604 181 614 Q267 580 291 529Z')+
 rep(6,i=>p(i%2?'tail':'tail2',`M${220+i*18} ${542-i*4} Q${293+i*16} ${503-i*4} ${350+i*3} 542 Q${282+i*17} ${595+i*2} ${168+i*18} ${589+i*7} Q${201+i*14} 580 ${220+i*18} ${542-i*4}Z`))+
 p('russet','M381 470 C318 407 230 445 212 511 Q196 554 163 565 Q188 573 203 567 L199 573 Q226 580 249 573 Q260 582 293 580 C374 577 405 520 381 470')+
 rep(7,i=>p(i%2?'covert':'russet',`M${250+i*19} ${465+i*4} q-27 53 -73 91 q57 15 94 -56 Z`))+
 p('ochre','M362 470 Q291 417 226 493 Q253 473 264 481 Q246 508 197 533 Q244 532 267 507 Q270 516 264 523 Q304 516 328 482Z')+
 rep(6,i=>p('shine',`M${259+i*12} ${478-i*3} q-5 17 -27 28 q15 -4 31 -19Z`))
 const chest=rep(5,i=>rep(4-i%2,j=>{
   const x=395+j*19+(i%2)*9-i*2, y=533+i*21
   return p(i<2?'#98351d':'#532527','M'+x+' '+y+' q2 15 -7 18 q13 -2 7 -18')
 }))
 const cape=p('collar','M414 295 Q368 286 341 373 Q325 413 274 426 Q265 437 247 438 Q289 447 312 433 L294 467 L327 449 L316 478 L342 465 Q346 500 357 514 L365 494 Q372 513 402 536 L394 511 L431 535 L424 511 L467 532 L457 504 L482 520 Q472 480 455 435 Q445 370 452 327Z')+
 rep(14,i=>{
   const u=i/13,x=380+56*u,y=315+18*u,xt=250+215*u,yt=447+85*u
   return p(i%2?'plumage':'mane',`M${x} ${y} Q${x-30+39*u} ${416+70*u} ${xt} ${yt} Q${x+2+38*u} ${411+42*u} ${x+12} ${y}Z`)
 })+
 rep(9,i=>{
   const u=i/8
   return p(i%2?'mane':'shine',`M${390+i*5} 305 Q${378+i*6} 381 ${317+u*134} ${412+37*u} Q${396+i*7} 366 ${397+i*5} 310Z`)
 })+
 p('mane','M431 289 Q381 273 350 368 Q370 341 389 336 L381 361 Q405 337 406 307Z')
 const feet=leg(282,747,.94,false,10)+leg(378,774,1,true,-6)
 return o('shade',317,772,208,26)+feet+g(torso+g(sickles,'data-tail')+back+wing+chest+cape,'data-rooster')+
 g(at(430,315,1,head()),'data-rooster-head')
}
// Two endpoint geometries attached to the same breast, back and skull.
// The five moving neck landmarks are continuously evaluated by the player.
function hen(){
 const outline='M8 52 Q34 92 75 105 Q144 140 190 118 C216 105 213 43 253 36 C280 27 299 49 295 78 Q286 107 295 142 C312 205 275 237 215 255 Q210 271 199 277 L191 267 Q174 272 164 256 Q130 255 106 239 C64 213 73 168 32 142 Q11 129 6 103 L25 114 Q3 89 8 52Z'
 const neck=p('down','M232 48 Q221 102 183 118 L159 121 Q171 131 192 130 L175 141 Q187 143 201 139 L195 155 Q216 150 221 144 L219 161 L239 151 L245 170 Q260 164 266 146 L278 166 L283 145 L296 153 C287 119 286 102 295 72 Q277 17 232 48Z','data-cape')
 const body=p('white',outline,'data-body="hen"')+
 p('snow','M101 141 Q79 136 32 127 Q13 102 15 88 Q44 121 73 112 M88 117 Q34 90 22 43 Q80 76 103 113Z')+
 p('down','M10 53 Q35 90 77 103 Q41 99 10 53 M23 116 Q39 131 90 143 Q61 151 23 116 M39 57 Q58 83 101 117 L71 80Z')+
 p('taupe','M54 162 Q106 226 193 225 Q170 254 126 237 L141 247 Q94 245 76 198Z')
 const wing=p('taupe','M207 136Q152 134 59 129 Q69 189 134 215 Q173 227 200 203 Q228 167 207 136Z')+
 rep(6,i=>p('snow',`M${128+i*15} ${127+i*5} Q${109+i*13} ${151+i*9} ${46+i*10} ${146+i*11} Q${60+i*13} ${179+i*9} ${129+i*14} ${164+i*5}Z`))+
 p('snow','M72 115Q106 133 147 117C187 105 232 122 223 166Q217 212 161 206L164 202Q145 205 129 195L135 192Q90 184 72 115')+
 rep(5,i=>p(i%2?'down':'pearl',`M${124+i*20} ${130+i*2} q-12 10 -32 9 q9 21 31 22 q13 -3 1 -31Z`))+
 rep(4,i=>p('down',`M${150+i*19} ${154+i*2} q-5 12 -30 10 q17 26 27 21 q15 -2 3 -31Z`))
 const plum=g(wing,'data-wing')+neck+g(at(259,71,.84,head(true)),'data-hen-head')
 return g(o('shade',169,318,168,16)+leg(148,303,.65,false,10)+leg(209,317,.69,true,-11)+body+plum,'transform="translate(948 397) scale(-1 1)"')
}
function chick(x,y,s,flip,phase){
 const body=p('chick','M-57 -64 Q-47 -60 -32 -60 C-11 -61 -21 -111 20 -111 C58 -109 55 -76 48 -62 Q58 -25 24 -19 L20 -13 L9 -19 Q-33 -11 -42 -44 L-55 -49 L-48 -50Z','data-body="chick"')+
 p('butter','M-42 -53 Q-39 -63 -19 -58 Q10 -70 14 -48 Q12 -22 -25 -34 L-20 -38 Q-40 -37 -42 -53Z')+
 p('banana','M-36 -53Q-24 -51 -12 -56Q-15 -44 -36 -53 M-23 -45Q-10 -44 0 -48Q-4 -38 -23 -45')+
 g(p('butter','M-7 -87 Q1 -111 22 -110 Q45 -109 49 -86 Q29 -107 7 -80 L8 -86 L1 -80Z')+
 p('leg','M43 -80 L64 -74 L45 -68Z')+p('beak','M44 -82 Q53 -84 64 -74L43 -76Z')+
 o('cheek',22,-69,10,6)+o('#3e2318',31,-87,5.8,6.9)+o('#fffbea',29,-89,2.1),'data-chick-head')
 return g(o('shade',0,0,65,7)+at(0,0,1,leg(-12,-6,.215,false,10)+leg(13,-2,.21,true,-7))+g(body,'data-small'),
 `transform="translate(${x} ${y}) scale(${flip?-s:s} ${s})" data-chicken="${phase}"`)
}
export function flock(){
 const grain=rep(24,()=>o('gold',486+r()*65,752+r()*39,2+r()*2,1+r(),r()*90))
 return grain+rooster()+hen()+chick(528,736,.87,false,2.5)+chick(633,813,1.06,true,0)
}
