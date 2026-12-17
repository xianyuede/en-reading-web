'use strict'
const $ = id => document.getElementById(id)
const root = document.documentElement
const get = (name, fallback = null) => {
  try { return JSON.parse(localStorage.getItem('enr:' + name)) ?? fallback }
  catch { return fallback }
}
function save(name, value) {
  try { localStorage.setItem('enr:' + name, JSON.stringify(value)) }
  catch { error('Storage unavailable. Allow site data to save progress.') }
}
const esc = text => String(text).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const settings = Object.assign({theme:'paper', tone:0, size:21, leading:1.75, spacing:0.8, edge:22, width:680, face:'Serif'},get('settings'))
const tones = ['Original','Soft','Muted','Gray','Dim']
const fonts = {Serif:'var(--serif)', Sans:'system-ui, sans-serif', Mono:'var(--mono)'}
const themes = {paper:'#0d1411', night:'#151515', midnight:'#0b0d10'}
const chapterName = (c,i) => /^(Chapter |[IVX]+$|Part )/.test(c.title) ? c.title : 'Ch. '+number(i)+' · '+c.title
const position = id => get('pos:' + id, {ch:0, item:0, offset:0, percent:0})
let books = [], current, sections, anchors, barTimer, pending, version = 0, frame, sorting = []
const ready = book => book.chapters.length > 0
const number = i => String(i + 1).padStart(2,'0')
const byID = id => books.find(book => book.id === id)
const available = () => books.filter(ready)
history.scrollRestoration = 'manual'
function error(msg) {
  $('status').hidden = false
  $('status').textContent = msg
}
function apply() {
  root.dataset.theme = settings.theme
  root.style.setProperty('--reading-ink','var(--tone-'+settings.tone+',var(--text))')
  root.style.setProperty('--label-accent',settings.tone===0?'100%':'12%')
  document.querySelector('meta[name="theme-color"]').content = themes[settings.theme]
  for (const k of ['edge','width','size']) root.style.setProperty('--'+k,settings[k]+'px')
  root.style.setProperty('--face',fonts[settings.face])
  root.style.setProperty('--leading',settings.leading)
  root.style.setProperty('--spacing',settings.spacing+'em')
  root.style.setProperty('--bg',themes[settings.theme])
}
function row(book,i) {
  const p = get('pos:'+book.id)
  const info = '<span class="num">'+number(i)+'</span><span class="info"><b>'+esc(book.title)+'</b><span>'+esc(book.author)+'</span></span>'
  return ready(book) ? '<button class="row flex" data-book="'+book.id+'">'+info+'<span class="pct">'+(p?p.percent+'%':'Start →')+'</span></button>' : '<div class="row flex">'+info+'<small>Pending</small></div>'
}
function shelf() {
  current = null
  $('pages').replaceChildren()
  $('reader').hidden = true
  $('shelf').hidden = false
  document.title = 'Library · EN Reading'
  const list = available(), queue = books.filter(b=>!ready(b))
  const book = list.find(b=>b.id===get('last')) || list[0]
  $('count').textContent = list.length + ' available'
  $('hero').innerHTML = ''
  if (book) {
    const p = position(book.id), started = get('pos:'+book.id)
    $('hero').innerHTML = '<button class="hero" data-book="'+book.id+'"><div class="label">'+(started?'Continue reading':'Up next')+'</div><div class="title">'+esc(book.title)+'</div><div class="meta">'+esc(book.author)+'</div><div class="flex"><span>'+esc(chapterName(book.chapters[p.ch]||book.chapters[0],p.ch))+'</span><span class="pct">'+p.percent+'%</span></div><div class="track"><div style="width:'+p.percent+'%"></div></div><div class="link">'+(started?'Resume':'Start reading')+'<b>→</b></div></button>'
  }
  $('list').innerHTML = list.map(row).join('')
  $('queue').innerHTML = queue.map(row).join('')
  $('upcoming').hidden = !queue.length
  $('missing').textContent = queue.length+' pending'
}
function modal(heading,content) {
  $('heading').textContent = heading
  $('panel').innerHTML = content
  if (!$('sheet').open) $('sheet').showModal()
  $('sheet').scrollTop = 0
}
function appearance() {
  const choices = Object.keys(themes).map(k=>'<button style="--swatch:'+themes[k]+'" data-theme-name="'+k+'" aria-pressed="'+(settings.theme===k)+'">'+k[0].toUpperCase()+k.slice(1)+'</button>').join('')
  let body = '<div class="themes">'+choices+'</div><label class="row flex">Font<select data-pref="face">'+Object.keys(fonts).map(f=>'<option '+(f===settings.face?'selected':'')+'>'+f+'</option>').join('')+'</select></label>'
  body+='<div class="toneRow"><div class="flex"><span>Text color</span><output id="toneLabel">'+tones[settings.tone]+'</output></div><div class="tones" role="group" aria-label="Text color">'+tones.map((name,i)=>'<button data-tone="'+i+'" aria-label="'+name+'" aria-pressed="'+(settings.tone===i)+'" style="color:var(--tone-'+i+')">Aa</button>').join('')+'</div></div>'
  for (const [k,label,min,max,step] of [['size','Size',13,34,1],['leading','Line height',1.3,2.3,.05],['spacing','Paragraphs',0,1.6,.1],['edge','Margins',12,42,2],['width','Max width',460,880,20]]) {
    body+='<label class="row flex"><span>'+label+'</span><output>'+settings[k]+'</output><input data-pref="'+k+'" type="range" min="'+min+'" max="'+max+'" step="'+step+'" value="'+settings[k]+'"></label>'
  }
  body+='<p class="note" lang="zh">Paper 为森林绿。轻触正文可显示或隐藏工具栏，长按文字可查词。</p>'
  if (books.some(b=>b.locked) && get('key')) body+='<button class="textBtn" data-action="lock">Lock private books</button>'
  modal('Reading settings',body)
}
function edit(k,value) {
  const p = current && capture()
  settings[k] = value
  save('settings',settings)
  apply()
  if (p) restore(p)
}
function reorder(focus) {
  const offset=$('sheet').scrollTop
  modal('Reading order',sorting.map((b,i)=>'<div class="row flex"><span>'+esc(b.title)+'</span>'+[-1,1].map(d=>'<button aria-label="Move '+esc(b.title)+(d<0?' up':' down')+'" data-from="'+i+'" data-move="'+d+'" '+(!sorting[i+d]?'disabled':'')+'>'+(d<0?'↑':'↓')+'</button>').join('')+'</div>').join(''))
  if (focus!=null) {
    $('sheet').scrollTop=offset
    $('panel').children[focus].scrollIntoView({block:'nearest'})
  }
}
function showBar() {
  clearTimeout(barTimer)
  $('bar').classList.remove('hide')
  barTimer=setTimeout(()=>{ if (!$('sheet').open) $('bar').classList.add('hide') },3500)
}
function contents() {
  const p = capture()
  modal('Contents',current.chapters.map((c,i)=>'<button class="row '+(i===p.ch?'active':'')+'" data-ch="'+i+'"><span class="num">'+number(i)+'</span>　'+esc(c.title)+'</button>').join(''))
  $('panel').querySelector('.active')?.scrollIntoView({block:'center'})
}
// Use the first visible paragraph and the fraction already scrolled through it.
// Relative anchors survive font changes and orientation changes.
function preceding(items) {
  let a=0,b=items.length
  while (a+1<b) {
    const mid=(a+b)>>1
    if (items[mid].getBoundingClientRect().top<=1) a=mid
    else b=mid
  }
  return a
}
function capture() {
  const ch=preceding(sections), nodes=anchors[ch], item=preceding(nodes)
  const box=nodes[item].getBoundingClientRect()
  const offset=-box.top/(box.height||1)
  const percent=Math.min(100,Math.max(0,Math.round(scrollY/Math.max(1,root.scrollHeight-innerHeight)*1000)/10))
  return {ch,item,offset,percent}
}
function restore(p) {
  if (p.item===0 && !p.offset) { (sections[p.ch]||sections[0]).scrollIntoView(); record(); return }
  const nodes=anchors[p.ch]||anchors[0], node=nodes[p.item]||nodes[0]
  const box=node.getBoundingClientRect()
  scrollTo(0,scrollY+box.top+box.height*p.offset)
  record()
}
function record() {
  if (!current) return
  const p=capture()
  save('pos:'+current.id,p)
  $('meter').style.width=p.percent+'%'
  const label=number(p.ch)+' · '+current.chapters[p.ch].title
  if ($('chapter').textContent!==label) $('chapter').textContent=label
}
async function fetchData(path) {
  const r=await fetch(path,{cache:'no-cache'})
  if (!r.ok) throw new Error('HTTP '+r.status)
  return r
}
async function decodeKey(secret) {
  if (!/^[\w-]{43}$/.test(secret)) throw new Error('Invalid key')
  const bytes=Uint8Array.from(atob(secret.replaceAll('-','+').replaceAll('_','/')+'='),c=>c.charCodeAt(0))
  return crypto.subtle.importKey('raw',bytes,'AES-GCM',false,['decrypt'])
}
async function loadChapter(c,key) {
  const r=await fetchData(c.path+'?v='+c.v)
  if (!key) return r.text()
  const data=new Uint8Array(await r.arrayBuffer())
  const plain=await crypto.subtle.decrypt({name:'AES-GCM',iv:data.slice(0,12),additionalData:new TextEncoder().encode(c.path)},key,data.slice(12))
  return new TextDecoder().decode(plain)
}
function unlock(book,wrong) {
  pending=book
  modal('Private library','<form id="unlock"><p class="note" lang="zh">'+(wrong?'密钥无效，请核对后重试。':'首次使用请扫描电脑上的解锁二维码，或粘贴个人密钥。当前浏览器会记住它。')+'</p><input type="password" aria-label="Library key" autocomplete="off" required><button>Unlock & read</button></form>')
}
async function openBook(book,secret=get('key')) {
  const id=++version
  if (book.locked && !secret) return unlock(book,false)
  $('status').hidden=false
  $('status').textContent='Opening '+book.title+'…'
  $('shelf').hidden=true
  let key, html
  try {
    key=book.locked ? await decodeKey(secret) : null
    html=await Promise.all(book.chapters.map(c=>loadChapter(c,key)))
  } catch (err) {
    if (id!==version) return
    shelf()
    if (book.locked && (err.name==='OperationError'||err.message==='Invalid key')) {
      $('status').hidden=true
      return unlock(book,true)
    }
    return error('Could not open book. Check the connection and retry. '+err.message)
  }
  if(id!==version) return
  if(key) save('key',secret)
  $('status').hidden=true
  $('pages').innerHTML=html.map((body,i)=>{
    const name=book.chapters[i].title
    const label=/^(Chapter |[IVX]+$|Part |Epilogue)/.test(name) ? book.title : name==='The Principles of Newspeak' ? 'Appendix' : 'Chapter '+number(i)
    return '<article><header><div class="label">'+esc(label)+'</div><h2>'+esc(name)+'</h2></header>'+body+'</article>'
  }).join('')
  sections=Array.from($('pages').children)
  anchors=sections.map(s=>Array.from(s.children))
  getSelection().removeAllRanges()
  $('reader').hidden=false
  document.title=book.title+' · EN Reading'
  current=book
  save('last',book.id)
  if(location.hash!=='#book/'+book.id) history.pushState({reading:true},'','#book/'+book.id)
  restore(position(book.id))
  showBar()
}
function route() {
  ++version
  record()
  if ($('sheet').open) $('sheet').close()
  const slug=location.hash.slice(6)
  const target=location.hash.startsWith('#book/') && byID(slug)
  if (target && ready(target)) return openBook(target)
  shelf()
  scrollTo(0,0)
}
function back() {
  if(document.fullscreenElement) document.exitFullscreen().catch(()=>{})
  if(history.state?.reading && history.length>1) return history.back()
  history.replaceState(null,'',location.pathname)
  route()
}
$('sheet').onclose=()=>{ if(current) showBar() }
$('sheet').addEventListener('cancel',()=>{ if(!current && location.hash) history.replaceState(null,'',location.pathname) })
$('sheet').addEventListener('submit',e=>{
  e.preventDefault()
  const value=e.target.querySelector('input').value.trim()
  $('sheet').close()
  $('panel').replaceChildren()
  openBook(pending,value)
})
$('panel').oninput=e=>{
  const el=e.target, k=el.dataset.pref
  if(!k) return
  if(el.type==='range') el.previousElementSibling.value=el.value
  edit(k,k==='face'?el.value:+el.value)
}
document.addEventListener('click',async e=>{
  if(e.target===$('sheet') && e.clientY<$('sheet').getBoundingClientRect().top) $('sheet').close()
  const btn=e.target.closest('button')
  if(!btn) return
  const d=btn.dataset
  if(d.book) return openBook(byID(d.book))
  if(d.themeName) { edit('theme',d.themeName); return appearance() }
  if(d.tone!=null) {
    edit('tone',Number(d.tone))
    $('toneLabel').value=tones[settings.tone]
    for(const item of $('panel').querySelectorAll('[data-tone]')) item.setAttribute('aria-pressed',item===btn)
    return
  }
  if(d.move) {
    const i=+d.from,j=i+Number(d.move)
    ;[sorting[i],sorting[j]]=[sorting[j],sorting[i]]
    books=[...sorting,...books.filter(b=>!ready(b))]
    save('order',books.map(b=>b.id))
    shelf()
    return reorder(j)
  }
  if(d.ch!=null) {
    $('sheet').close()
    sections[+d.ch].scrollIntoView()
    record()
    return showBar()
  }
  switch(d.action) {
    case 'settings': return appearance()
    case 'contents': return contents()
    case 'back': return back()
    case 'close': $('sheet').close(); if(!current) history.replaceState(null,'',location.pathname); return
    case 'sort': sorting=available(); return reorder()
    case 'lock': localStorage.removeItem('enr:key'); $('sheet').close(); if(current) back(); return
    case 'full':
      try { if(document.fullscreenElement) await document.exitFullscreen(); else await root.requestFullscreen() }
      catch { modal('Fullscreen','<p class="note">此浏览器不支持网页全屏，可轻触正文隐藏工具栏。</p>') }
  }
})
$('pages').onclick=()=>{
  if (!getSelection().isCollapsed) return
  if ($('bar').classList.contains('hide')) showBar()
  else $('bar').classList.add('hide')
}
addEventListener('scroll',()=>{
  if(!current) return
  cancelAnimationFrame(frame)
  frame=requestAnimationFrame(record)
},{passive:true})
addEventListener('pagehide',record)
document.addEventListener('visibilitychange',()=>{if(document.hidden) record()})
addEventListener('popstate',route)
let lastWidth=innerWidth
addEventListener('resize',()=>{
  if(current && innerWidth!==lastWidth) restore(position(current.id))
  lastWidth=innerWidth
})
async function start() {
  apply()
  const secure=location.hash.match(/^#unlock=([\w-]+)$/)
  if (secure) history.replaceState(null,'',location.pathname)
  books=await (await fetchData('library.json')).json()
  const order=get('order',[])
  const rank=b=>order.includes(b.id)?order.indexOf(b.id):Infinity
  books.sort((a,b)=>rank(a)-rank(b))
  $('status').hidden=true
  shelf()
  if(secure && books.some(b=>b.locked)) return openBook(books.find(b=>b.locked),secure[1])
  route()
}
start().catch(e=>error('Could not load the library. '+e.message))
