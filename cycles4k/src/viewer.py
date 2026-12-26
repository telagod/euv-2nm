"""Build the local viewer from the same chapter boundaries as the MP4 and VSE."""
from html import escape
import json
from edit import ROOT,RATE,TOTAL,chapters,frames,camera_frame
from shots import CLOSEUPS,INTERIOR_N,INTERIOR_WINDOWS,shot
from cycle import clock,SHOT

entries=[]
for i,(start,end,group,off,title) in enumerate(chapters(),1):
    seconds=start//RATE
    entries.append('<button data-frame="%d"><span>%02d:%02d</span>%s</button>'%
                   (start,seconds//60,seconds%60,escape(title)))
gallery=[]
program={f:i for i,(reel,f) in enumerate(frames()) if reel=='Machine'}
def moment(frame):
    sec=(camera_frame(frame)-1)/RATE
    t=clock(sec)
    if shot(sec)[1] in ('focus','relay','project'):
        return f'发光后 {(t-SHOT)*1e9:.2f} ns'
    return f'演示时钟 {t:.4f} s'

angles=[]
for i,(name,title,f,*_) in enumerate(CLOSEUPS):
    a,b=INTERIOR_WINDOWS[i]
    assert program[b]-program[a]==b-a
    for j in range(INTERIOR_N):
        t=a+(b-a)*j/(INTERIOR_N-1)
        angles.append([[program[round(t)],moment(round(t))],[i*INTERIOR_N+j,moment(t)]])
    jpg='inspection/'+name+'.jpg'
    gallery.append(f'<article><a href="{jpg}" target="_blank" rel="noopener"><img loading="lazy" src="{jpg}" alt="{title}">{title}</a>'
                   f'<div><small>Machine　/　{f:04d}</small><button data-link="{program[f]}">定位主片</button><button data-motion="{i*INTERIOR_N}">双机位逐帧</button></div></article>')
page="""<!doctype html>
<html lang="zh-Hans">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>W17 · 一片晶圆的曝光之旅</title>
<style>
:root{color-scheme:dark;--mint:#88ead4;--line:#304052}
*{box-sizing:border-box}
body{margin:0 auto;padding:clamp(16px,3vw,60px);max-width:2130px;font:16px/1.65 "Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif;background:#08101b;color:#f1f5f9}
h1{font-size:clamp(24px,2.1vw,42px);letter-spacing:.04em;line-height:1.3;margin:0}
b{font:500 1em ui-monospace,monospace;color:var(--mint);margin-right:.5em}
header,footer,section{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header{justify-content:space-between;margin-bottom:22px}
main{display:grid;grid-template-columns:minmax(0,1fr) clamp(285px,22vw,385px);gap:clamp(14px,1.8vw,30px)}
video{background:#03080e;width:100%;aspect-ratio:16/9;display:block}
nav{overflow:auto;height:0;min-height:100%;scrollbar-color:var(--line) transparent}
button,select{cursor:pointer;color:inherit;background:transparent;border:1px solid var(--line);font:inherit;padding:6px 12px;border-radius:4px}
select option{background:#132135}
button:hover,select:hover,a:hover{color:white;background:#1d3041}
nav button{display:flex;align-items:baseline;gap:14px;text-align:left;border-width:0 0 1px;border-radius:0;width:100%;padding:13px 10px;font-size:clamp(14px,1vw,18px)}
nav button.active{color:white;background:#15373c;box-shadow:3px 0 var(--mint) inset}
span,output{font:500 .94em ui-monospace,"SFMono-Regular",Consolas,monospace;color:var(--mint);font-variant-numeric:tabular-nums}
small,section,footer,p{font-size:14px;color:#afc2d5}
section{margin-top:16px}
output{margin-right:auto}
footer{margin-top:21px;padding-top:16px;border-top:1px solid var(--line);gap:20px}
a{color:#a7e4ff;text-underline-offset:4px}
summary{cursor:pointer;font-weight:600;color:var(--mint);padding:.7em 0}
.gallery{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.gallery a{display:block;text-decoration:none;color:#edf7ff}
.gallery img{display:block;width:100%;aspect-ratio:16/9;margin-bottom:6px}
.gallery article div{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;margin:6px 0 12px}
.gallery button{font-size:13px;padding:5px 8px}
dialog{color:inherit;background:#08101b;border:1px solid var(--line);padding:14px;width:min(92vw,132vh);max-width:2048px}
dialog::backdrop{background:#01050ce6}
dialog header{margin-bottom:12px}
dialog strong{color:var(--mint)}
dialog input{width:100%;margin:14px 0 0;accent-color:var(--mint);cursor:ew-resize}
dialog small{display:flex;justify-content:space-between}
#motion{width:min(96vw,228vh)}
#angles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
#motion .jog{display:flex;align-items:center;gap:12px;margin-top:10px}
#motion .jog button{flex-shrink:0}
#motion input{min-width:0;margin:0}
#motion span{display:flex;justify-content:space-between;align-items:center;font-size:14px;padding-bottom:5px}
#motion em{font-style:normal;color:#b2c8d9;font-size:13px}
@media(max-width:710px){#angles{grid-template-columns:1fr;gap:8px}#motion header small{display:none}#motion button{font-size:13px;padding:4px 8px}}
.gallery small{display:block;font:12px/1.65 ui-monospace,monospace;color:var(--mint)}
@media(max-width:710px){.gallery{grid-template-columns:1fr}}
@media(max-width:960px){small{font-size:11px}main{display:block}nav{margin-top:24px;height:auto;max-height:40vh}section{gap:7px}section button{padding:4px 8px}output{width:100%}}
</style>
<header><h1><b>W17</b>一片晶圆的曝光之旅</h1>
<small>NXE:3800E 参考模型　 /　Cycles　 /　4K UHD　 /　24 fps　 /　03:24</small></header>
<main>
<div>
<video id="screen" controls playsinline preload="metadata" poster="preview/cover.jpg" src="NXE-Cycles-4K.mp4"></video>
<section>
<output id="counter" aria-live="off"></output>
<button id="resume" hidden>继续播放</button><button data-step="-1">上一帧</button><button data-step="1">下一帧</button>
<select aria-label="播放速度"><option value=".25">0.25 ×</option><option value=".5">0.5 ×</option><option value="1" selected>1 ×</option><option value="1.5">1.5 ×</option></select>
</section>
</div>
<nav aria-label="23 个章节">__CHAPTERS__</nav>
</main>
<footer>
<a href="NXE-Cycles-4K.mp4">完整影片</a><a href="preview/Watch.mp4">轻量版 · 720p</a><a href="Source-4K.mp4">锡靶与等离子体慢镜</a><a href="Exposure-4K.mp4">晶圆曝光慢镜</a>
<a href="Interior-4K.mp4">机内近看 · 27 秒</a><a href="Overview.jpg">镜头索引</a><a href="preview/W17-01.jpg">首场曝光</a><a href="preview/W17-61.jpg">第 61 场完成</a><a href="models/assembly/source.html">集光镜遮挡对照</a>
</footer>
<p>金色标记跟随主晶圆 W17，蓝色标记跟随并行晶圆 W16。微观观察切换尺度和时间倍率，彩色光线与剂量层为示意。结构和运动来自公开信息与计算假设。</p>
<details><summary>机内近看　/　九组双机位动作与 4K 照片</summary>
<p>用“双机位逐帧”对照主片和机内动画。点击照片查看原图，“定位主片”会暂停在照片对应的时刻。另有<a href="Interior-4K.mp4">九段连续近景</a>和<a href="reels/Interior.blend">独立 Blender 工程</a>。</p><div class="gallery">__GALLERY__</div></details>
<dialog id="motion" aria-labelledby="mechanism">
<header><strong id="mechanism"></strong><small>近景已变速，主片取动作时刻最近的整帧。拖动或用方向键逐帧对照。</small><button>关闭</button></header>
<div id="angles">
<div><span><b></b><em></em></span><video muted playsinline preload="none" src="NXE-Cycles-4K.mp4"></video></div>
<div><span><b></b><em></em></span><video muted playsinline preload="none" src="Interior-4K.mp4"></video></div>
</div>
<div class="jog"><button value="-1">上一帧</button><input type="range" min="0" max="__LAST__" aria-label="双机位近景帧"><button value="1">下一帧</button></div>
</dialog>
<script>
const film=document.querySelector('video'), statusLine=document.querySelector('output')
const list=[...document.querySelectorAll('nav button')], rate=__RATE__, total=__TOTAL__
const frame=()=>Math.min(total-1, Math.floor(film.currentTime*rate+1e-5))
let current=null
function refresh(){
  const n=frame(), entry=list.findLast(b=>Number(b.dataset.frame)<=n)
  statusLine.textContent=String(n+1).padStart(4,'0')+' / '+total+'　'+entry.lastChild.textContent
  if(entry!==current){
    if(current) current.classList.remove('active')
    entry.classList.add('active')
    current=entry
    if(innerWidth>960) entry.scrollIntoView({block:'nearest'})
  }
}
function seek(n){film.currentTime=(Math.max(0,Math.min(total-1,n))+.25)/rate}
for(const entry of list) entry.onclick=()=>{seek(+entry.dataset.frame);film.play()}
const resume=document.getElementById('resume')
function hold(n){
  film.pause()
  film.controls=false
  resume.hidden=false
  seek(n)
}
for(const b of document.querySelectorAll('[data-step]')) b.onclick=()=>hold(frame()+Number(b.dataset.step))
for(const b of document.querySelectorAll('[data-link]')) b.onclick=()=>{
  hold(+b.dataset.link)
  film.scrollIntoView({block:'center'})
}
const anglesByFrame=__ANGLES__
const motion=document.getElementById('motion'), slider=motion.querySelector('input')
const cameras=[...motion.querySelectorAll('video')]
motion.querySelector('header button').onclick=()=>motion.close()
for(const b of document.querySelectorAll('[data-motion]')) b.onclick=()=>{
  film.pause()
  const start=+b.dataset.motion
  document.getElementById('mechanism').textContent=b.closest('article').querySelector('img').alt
  slider.oninput=()=>{
    const poses=anglesByFrame[start+Number(slider.value)]
    cameras.forEach((v,i)=>{
      const [index,time]=poses[i]
      v.currentTime=(index+.25)/rate
      const caption=v.previousElementSibling
      caption.firstElementChild.textContent=(i?'机内近景':'主片')+'　'+String(index+1).padStart(4,'0')
      caption.lastElementChild.textContent=time
    })
  }
  slider.value=Math.floor(slider.max/2)
  motion.showModal()
  for(const v of cameras) v.preload='metadata'
  slider.oninput()
  slider.focus()
}
for(const b of motion.querySelectorAll('.jog button')) b.onclick=()=>{
  slider.stepUp(+b.value)
  slider.oninput()
}

film.addEventListener('play',()=>{film.controls=true;resume.hidden=true})
resume.onclick=()=>film.play()
film.onclick=()=>{if(!film.controls)film.play()}
document.querySelector('select').onchange=e=>film.playbackRate=+e.target.value
function advance(){refresh();if(!film.paused)requestAnimationFrame(advance)}
film.addEventListener('playing',advance)
for(const event of ['seeked','loadedmetadata','pause'])film.addEventListener(event,refresh)
refresh()
</script>
</html>"""
(ROOT/'index.html').write_text(page.replace('__GALLERY__','\n'.join(gallery)).replace('__CHAPTERS__','\n'.join(entries)).replace('__RATE__',str(RATE)).replace('__TOTAL__',str(TOTAL)).replace('__LAST__',str(INTERIOR_N-1)).replace('__ANGLES__',json.dumps(angles,ensure_ascii=False)),encoding='utf8')
