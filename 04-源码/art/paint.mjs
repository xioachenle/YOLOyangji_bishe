// Primitives shared by the illustration sources. Geometry is compiled once, never fetched at run time.
export const rep=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('')
export const rnd=v=>Math.round(v*100)/100
let state=5071
export const random=()=>((state=state*16807%2147483647)/2147483647)
export const fill=c=>c[0]==='#'?c:'url(#qh-'+c+')'
export const p=(c,d,extra='')=>`<path fill="${fill(c)}" d="${d}" ${extra}/>`
export const o=(c,x,y,rx,ry=rx,a=0)=>`<ellipse cx="${rnd(x)}" cy="${rnd(y)}" rx="${rnd(rx)}" ry="${rnd(ry)}" fill="${fill(c)}"${a?' transform="rotate('+rnd(a)+' '+rnd(x)+' '+rnd(y)+')"':''}/>`
export const g=(content,attrs='')=>`<g ${attrs}>${content}</g>`
export const at=(x,y,s,content,a=0)=>g(content,`transform="translate(${rnd(x)} ${rnd(y)}) scale(${rnd(s)}) rotate(${rnd(a)})"`)
export const define=(id,content)=>g(content,'id="qh-'+id+'"')
export const use=(id,x,y,s=1,a=0)=>`<use href="#qh-${id}" transform="translate(${rnd(x)} ${rnd(y)}) scale(${rnd(s)}) rotate(${rnd(a)})"/>`
export function grad(id,colors,axis='x2="0" y2="1"'){
 const tag=axis.startsWith('cx')?'radialGradient':'linearGradient'
 const arr=colors.split(' ')
 return `<${tag} id="qh-${id}" ${axis}>${arr.map((c,i)=>`<stop offset="${rnd(i/(arr.length-1))}" stop-color="#${c}"/>`).join('')}</${tag}>`
}
export const gradients=(palette,axis)=>Object.entries(palette).map(([id,c])=>grad(id,c,axis)).join('')
export const diag='x1="0" x2=".75" y1="0" y2="1"'
export const glow='cx=".36" cy=".23" r=".87"'

