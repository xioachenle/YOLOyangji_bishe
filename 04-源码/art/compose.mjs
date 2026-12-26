import {readFileSync,writeFileSync} from 'node:fs'
import {colors,flock} from './flock.mjs'
import {defs,valley} from './valley.mjs'
import {grad} from './paint.mjs'
import {fileURLToPath} from 'node:url'
process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const motion=readFileSync('motion.js','utf8')
const icon=d=>`<svg xmlns="http://www.w3.org/2000/svg" width="19" height="19" viewBox="0 0 22 22" aria-hidden="true"><path fill="currentColor" d="${d}"/></svg>`
const svg=`<div class="landscape" id="qh-pasture">
<svg xmlns="http://www.w3.org/2000/svg" viewBox="-12 0 1010 900" width="100%" height="100%" role="img" aria-label="清晨，公鸡和母鸡带着两只雏鸡在山麓牧场觅食">
<defs>${defs}${colors}
<linearGradient id="qh-paper"><stop stop-color="#e6f5e3"/><stop offset=".45" stop-color="#e6f5e3"/><stop offset="1" stop-color="#e6f5e3" stop-opacity="0"/></linearGradient>
</defs>
${valley()}
<rect id="qh-margin" y="-260" height="1720" fill="var(--paper,none)"/>
${flock()}
</svg></div>
<div class="controls">
<button type="button" id="pause" aria-label="暂停动画">${icon('M4 3H9V19H4ZM13 3H18V19H13Z')}</button>
<button type="button" id="reset" aria-label="视角复位">${icon('M5 4L2 1V9H10L6.7 5.8A7 7 0 1 1 4.1 13H1.5A9.5 9.5 0 1 0 5 4Z')}</button>
<button type="button" id="wide" aria-label="切换全屏">${icon('M2 2H9V4H4V9H2ZM13 2H20V9H18V4H13ZM2 13H4V18H9V20H2ZM18 13H20V20H13V18H18Z')}</button>
</div>
<script>${motion}</script>`
if(/\{[\{%#]|stroke=|<image|<canvas|<foreignObject|\bhref="[^#]/.test(svg))throw Error('Unexpected template marker or external asset')
writeFileSync('../templates/scene.html',svg)
writeFileSync('../../牧场动画.html',`<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>青禾牧场 · 林间觅食</title>
<style>body{margin:0;background:#daf1dd}.artboard{height:100dvh;position:relative}.landscape{position:absolute;inset:0;touch-action:pan-y;cursor:grab}.landscape:active{cursor:grabbing}svg{display:block}.controls{display:flex;gap:8px;position:absolute;right:20px;bottom:18px}button{display:grid;place-items:center;color:#174a3c;background:#fffdf1;border:0;border-radius:12px;width:42px;height:42px;cursor:pointer}button:hover{background:#ffeeae}</style><main class="artboard">${svg}</main></html>`)

