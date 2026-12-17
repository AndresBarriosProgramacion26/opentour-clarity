// Integration smoke test with DOM stand-ins. No browser or model downloads.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('index.html','utf8');
class Element {
  constructor(){ this.value=''; this.children=[]; this.events={}; }
  append(...nodes){this.children.push(...nodes);}
  add(item){this.append(item);}
  addEventListener(event,fn){(this.events[event]??=[]).push(fn);}
  dispatchEvent(e){this['on'+e.type]?.();for(const f of this.events[e.type]||[])f();}
  replaceChildren(...nodes){this.children=nodes;}
  scrollIntoView(){}
  click(){return this.onclick();}
}
const elements=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element()]));
const types={};
const ctx=vm.createContext({
  document:{getElementById:id=>elements[id],createElement:tag=>new (types[tag]||Element)()},
  HTMLElement:Element,Option:class{},customElements:{define:(k,t)=>types[k]=t},
  Event,clearInterval,setInterval,window:{},location:{hostname:'example.org'}
});
for(const [,src] of html.matchAll(/<script src="(.*?)"/g)) vm.runInContext(fs.readFileSync(src,'utf8'),ctx);
(async()=>{
  const e=elements;
  assert.equal(e.lang.children.length,184);
  e.example.click();
  assert.equal(e.score.textContent,'53.3%');
  e.snapshot.click();
  e.replay.click();
  assert.equal(e.playback.textContent,e.s.value);
  e.s.dispatchEvent(new Event('input'));
  assert.equal(e.save.disabled,true);
  e.lang.value='es';
  e.s.value='La biblioteca está abierta hoy';
  e.r.value='The library is open today';
  e.mode.value='english';
  ctx.Translator={availability:async()=>'available',create:async()=>({translate:async()=>e.r.value,destroy(){}})};
  await e.check.click();
  assert.equal(e.score.textContent,'100.0%');
  assert.equal(e.passages.children[1].textContent,e.r.value);
  await e.ai.click();
  assert.match(e.signal.textContent,/local/);
  e.freeze.click();
  e.bank.children[0].click();
  assert.equal(e.paper.children[0].children.length,1);
  for(const label of e.rubric.children)label.children[0].value='3';
  assert.equal(vm.runInContext('ClarityReview.value().grade',ctx),75);
  e.s.value='They is happy today.';
  e.s.dispatchEvent(new Event('input'));
  assert.equal(e.advice.children.length,1);
  e.s.value='pаper\u200b example (Jones, 2010)';
  e.citationStyle.value='APA';
  e.s.dispatchEvent(new Event('input'));
  assert.match(e.docFlags.textContent,/Cyrillic/);
  assert.match(e.docFlags.textContent,/invisible/);
  assert.match(e.hints.children[0].textContent,/Jones/);
  e.manuscript.click();
  assert.equal(e.abstract.checked,true);
  assert.equal(e.length.value,'8');
  console.log('Studio integration checks passed');
})().catch(error=>{ console.error(error); process.exitCode=1; });
