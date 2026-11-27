import fs from 'node:fs/promises';

// Only the explicitly supplied Slides tab is inspected; browser credentials stay in Chrome.
const [targetId, operation, ...args] = process.argv.slice(2);
const targets = await (await fetch('http://127.0.0.1:9222/json/list')).json();
const target = targets.find(t => t.id === targetId && /^https:\/\/docs.google.com\/presentation\//.test(t.url));
if (!target) throw new Error('Requested Google Slides target is unavailable');
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {ws.onopen = resolve; ws.onerror = reject;});
let seq = 0;
const pending = new Map();
let fileChooser;
ws.onmessage = event => {
  const message = JSON.parse(event.data);
  if (message.method === 'Page.fileChooserOpened') fileChooser = message.params;
  if (!message.id) return;
  const p = pending.get(message.id);
  if (!p) return;
  pending.delete(message.id);
  clearTimeout(p.timer);
  message.error ? p.reject(new Error(JSON.stringify(message.error))) : p.resolve(message.result);
};
async function call(method, params = {}) {
  const id = ++seq;
  return await new Promise((resolve, reject) => {
    const timer = setTimeout(() => {pending.delete(id); reject(new Error(`Timeout: ${method}`));}, 15000);
    pending.set(id, {resolve, reject, timer});
    ws.send(JSON.stringify({id, method, params}));
  });
}
async function evaluate(expression) {
  const result = await call('Runtime.evaluate', {expression, returnByValue: true, awaitPromise: true});
  if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
}
try {
  await call('Emulation.setFocusEmulationEnabled',{enabled:true});
  let result;
  if (operation === 'inventory') {
    const info=await evaluate(`(()=>{const e=document.querySelector('.punch-filmstrip-scroll');if(!e)throw Error('Slides filmstrip unavailable');return {top:e.scrollTop,height:e.scrollHeight,viewport:e.clientHeight,step:Math.max(200,e.clientHeight/2)}})()`);
    if(info.height>200000)throw Error('Filmstrip exceeds this capture limit');
    const seen=new Map();
    try {
      for(let top=0;top<info.height;top+=info.step){
        await evaluate(`(()=>{const e=document.querySelector('.punch-filmstrip-scroll');e.scrollTop=${top};e.dispatchEvent(new Event('scroll'));return true})()`);
        await new Promise(r=>setTimeout(r,220));
        const pages=await evaluate(`[...document.querySelectorAll('.punch-filmstrip-thumbnail')].map(e=>({slideId:e.dataset.slidePageId,y:Number(e.getAttribute('transform').match(/translate\\(0 ([\\d.]+)\\)/)[1]),text:[...e.querySelectorAll('text')].map(t=>t.textContent).join(' ')}))`);
        for(const page of pages)seen.set(page.slideId,page);
      }
      const slides=[...seen.values()].sort((a,b)=>a.y-b.y);
      const header=await evaluate(`({presentationId:location.pathname.split('/')[3],title:document.querySelector('input[aria-label=Rename]').value,height:parseFloat(document.querySelector('.punch-filmstrip-thumbnails').getAttribute('height'))})`);
      const step=slides.length>1?slides[1].y-slides[0].y:header.height-slides[0].y;
      const expected=info.height<=info.viewport?slides.length:(header.height-slides[0].y)/step;
      if(!Number.isInteger(expected)||expected!==slides.length||slides.some((s,i)=>s.y!==slides[0].y+i*step))throw Error('Partial or noncontiguous filmstrip capture');
      result={presentationId:header.presentationId,title:header.title,slideCount:slides.length,slides};
    } finally {
      await evaluate(`(()=>{const e=document.querySelector('.punch-filmstrip-scroll');e.scrollTop=${info.top};e.dispatchEvent(new Event('scroll'));return true})()`);
    }
  }
  else if (operation === 'snapshot') result = await evaluate(`(()=>{
    const slideId=location.hash.split('id.')[1];
    const root=document.getElementById('editor-'+slideId);
    if(!root)throw Error('Selected slide not rendered');
    const candidates=[...root.querySelectorAll('g[id^="editor-"]')].filter(e=>!e.id.includes('-paragraph-'));
    const objects=candidates.filter(e=>!candidates.some(child=>child!==e&&e.contains(child))).map(e=>({id:e.id.slice(7),text:[...e.querySelectorAll('text')].map(t=>t.textContent).join(' '),paths:[...e.querySelectorAll('path')].filter(p=>!p.closest('[id*="-paragraph-"]')).map(p=>({d:p.getAttribute('d'),fill:p.getAttribute('fill'),stroke:p.getAttribute('stroke'),strokeWidth:p.getAttribute('stroke-width')})),styles:[...new Set([...e.querySelectorAll('text')].map(t=>t.getAttribute('style')))],images:[...e.querySelectorAll('image')].map(i=>({width:i.getAttribute('width'),height:i.getAttribute('height'),transform:i.getAttribute('transform'),preserveAspectRatio:i.getAttribute('preserveAspectRatio')}))}));
    if(!objects.length)throw Error('Selected slide objects unavailable');
    return {slideId,objects,text:Object.fromEntries(objects.filter(o=>o.text).map(o=>[o.id,o.text])),objectIds:objects.map(o=>o.id)};
  })()`);
  else if (operation === 'eval') result = await evaluate(args[0]);
  else if (operation === 'state') result = await evaluate(`({url: location.href,title:document.title,text:document.body.innerText.slice(-18000),inputs:[...document.querySelectorAll('input')].map(e=>({label:e.getAttribute('aria-label'),placeholder:e.placeholder,value:e.type==='password'?'[REDACTED]':e.value})),dialogs:[...document.querySelectorAll('[role=dialog]')].map(e=>e.innerText)})`);
  else if (operation === 'click') result = await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(args[0])});if(!e)throw Error('Element absent'); e.click(); return true})()`);
  else if (operation === 'point') {
    const [x,y,modifiers=0,clickCount=1] = args.map(Number);
    await call('Input.dispatchMouseEvent',{type:'mousePressed',x,y,modifiers,button:'left',clickCount});
    await call('Input.dispatchMouseEvent',{type:'mouseReleased',x,y,modifiers,button:'left',clickCount});
    result = true;
  } else if (operation === 'wheel') {
    const [x,y,deltaY] = args.map(Number);
    result = await call('Input.dispatchMouseEvent',{type:'mouseWheel',x,y,deltaX:0,deltaY});
  } else if (operation === 'key') {
    const key = JSON.parse(args[0]);
    await call('Input.dispatchKeyEvent',{type:'keyDown',...key});
    await call('Input.dispatchKeyEvent',{type:'keyUp',...key});
    result = true;
  } else if (operation === 'text') result = await call('Input.insertText',{text:args[0]});
  else if (operation === 'navigate') {
    const url = new URL(args[0]);
    if(url.origin !== 'https://docs.google.com' || !url.pathname.startsWith('/presentation/')) throw Error('Slides URL required');
    result = await call('Page.navigate',{url:url.href});
  } else if (operation === 'reload') {
    result = await call('Page.reload',{ignoreCache:true});
  } else if (operation === 'filechooser') {
    result = await call('Page.setInterceptFileChooserDialog',{enabled:args[0]!=='false'});
  } else if (operation === 'choosefile') {
    await call('Page.enable');
    await call('Page.setInterceptFileChooserDialog',{enabled:true});
    const [x,y] = args.map(Number);
    await call('Input.dispatchMouseEvent',{type:'mousePressed',x,y,button:'left',clickCount:1});
    await call('Input.dispatchMouseEvent',{type:'mouseReleased',x,y,button:'left',clickCount:1});
    const deadline = Date.now()+10000;
    while(!fileChooser && Date.now()<deadline) await new Promise(r=>setTimeout(r,100));
    if(!fileChooser?.backendNodeId) throw Error('File chooser did not expose a native file input');
    result = await call('DOM.setFileInputFiles',{backendNodeId:fileChooser.backendNodeId,files:[args[2]]});
    await call('Page.setInterceptFileChooserDialog',{enabled:false});
  } else if (operation === 'upload') {
    const {root} = await call('DOM.getDocument',{depth:-1,pierce:true});
    const {nodeId} = await call('DOM.querySelector',{nodeId:root.nodeId,selector:args[0]});
    if(!nodeId) throw Error('File input absent');
    result = await call('DOM.setFileInputFiles',{nodeId,files:[args[1]]});
  } else if (operation === 'screenshot') {
    const data = await call('Page.captureScreenshot',{format:'png'});
    await fs.writeFile(args[0],Buffer.from(data.data,'base64'));
    result = {path:args[0]};
  } else throw new Error('Use state/eval/click/point/key/text/navigate/screenshot');
  process.stdout.write(JSON.stringify(result)+'\n');
} finally {ws.close();}
