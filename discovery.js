// Browser search is lexical. Related passages never modify the exact-match report.
function similarPassages(text,refs,language='en'){
  const segments=body=>{
    const list=[];
    for(const match of body.matchAll(/[^.!?。！？।\n]+[.!?。！？।]*/gu)){
      for(let pos=0;pos<match[0].length;pos+=420){
        const part=match[0].slice(pos,pos+420).trim();
        if(part.length<8)continue;
        const words=tokens(part,language).map(x=>x.word);
        if(words.length>=2)list.push({part,words:new Set(words)});
      }
    }
    return list;
  };
  if(text.length>30000||refs.reduce((sum,r)=>sum+r.text.length,0)>400000)
    throw Error('Use up to 30,000 draft characters and 400,000 reference characters.');
  const query=segments(text),docs=[],freq=new Map();
  for(const ref of refs)for(const item of segments(ref.text)){
    docs.push({...item,name:ref.name,url:ref.url});
    for(const w of item.words)freq.set(w,(freq.get(w)||0)+1);
  }
  if(!docs.length||!query.length)throw Error('Add a draft and source. Each needs a passage of at least 8 characters and two words.');
  if(docs.length>1200||query.length>80)throw Error('Compare up to 80 draft passages and 1,200 source passages at a time.');
  const weight=w=>(1+Math.log((docs.length+1)/((freq.get(w)||0)+1)))**2;
  for(const item of [...query,...docs])item.norm=Math.sqrt([...item.words].reduce((total,w)=>total+weight(w),0));
  const rows=[];
  for(const d of docs){
    let best=0,match;
    for(const q of query){
      let sum=0,hits=0;
      for(const w of q.words)if(d.words.has(w)){sum+=weight(w);hits++;}
      const score=sum/(q.norm*d.norm);
      if(hits>=2&&score>best){best=score;match=q;}
    }
    if(match)rows.push({cosine:best,draft:match.part,source:d.part,name:d.name,url:d.url});
  }
  return {model:'Browser · shared words',queries:query.length,passages:docs.length,rows:rows.sort((a,b)=>b.cosine-a.cosine).slice(0,10)};
}

if(typeof module!=='undefined')module.exports={similarPassages};
else (()=>{
  let serial=0;
  const result=$('relatedRows'),message=$('relatedStatus');
  function clear(){
    serial++;message.textContent='';result.replaceChildren();
  }
  for(const id of ['s','r','lang','rf','sf','engine','rank','catalog'])$(id).addEventListener('input',clear);
  for(const id of ['attach','removeRefs','prior'])$(id).addEventListener('click',clear);
  $('engine').onchange=()=>{
    const offline=$('engine').value==='browser';
    for(const id of ['rank','catalog']){
      $(id).disabled=offline;
      if(offline)$(id).checked=false;
    }
  };
  $('findRelated').onclick=async()=>{
    clear();
    const id=serial;
    try{
      const model=$('engine').value||'browser';
      const refs=[...$('r').value.split(/^---[ \t]*\r?$/m).filter(v=>v.trim()).map((text,i)=>({name:'Source '+(i+1),text})),...references];
      const text=$('s').value;
      message.textContent='Searching passages…';
      const data=model==='browser'?similarPassages(text,refs,$('lang').value):
        await local('related',{model,text,refs,library:$('catalog').checked,rerank:$('rank').checked});
      if(id!==serial)return;
      const count=(n,unit)=>n+' '+unit+(n===1?'':'s');
      message.textContent=data.model+' · '+count(data.queries,'draft passage')+' and '+count(data.passages,'reference passage')+' · '+count(data.rows.length,'result');
      for(const row of data.rows){
        const card=document.createElement('article');
        const heading=document.createElement('strong');
        heading.textContent=row.name+' · cosine '+row.cosine.toFixed(3)+(row.relevance!=null?' · reranker '+row.relevance.toFixed(3):'');
        card.append(heading);
        for(const [kind,body] of [['Draft',row.draft],['Source',row.source]]){
          const p=document.createElement('p');p.dir='auto';p.textContent=kind+' — '+body;card.append(p);
        }
        if(/^https?:\/\//i.test(row.url||'')){
          const link=document.createElement('a');link.href=row.url;link.rel='noopener noreferrer';link.target='_blank';link.textContent='Open source ↗';card.append(link);
        }
        result.append(card);
      }
    }catch(e){if(id===serial)message.textContent=e.message;}
  };
  const tab=source=>{
    $('sources').hidden=!source;$('categories').hidden=source;
    $('showSources').setAttribute?.('aria-pressed',String(source));
    $('showMatches').setAttribute?.('aria-pressed',String(!source));
  };
  $('showSources').onclick=()=>tab(true);
  $('showMatches').onclick=()=>tab(false);
  $('passages').addEventListener('click',e=>{if(e.target?.tagName==='A')tab(true);});
  $('viewMode').onclick=()=>{
    const quick=document.body.classList.toggle('quick');
    $('viewMode').textContent=quick?'Full studio':'Quick check';
    $('viewMode').setAttribute('aria-pressed',String(quick));
  };
  $('shareApp').onclick=async()=>{
    const url='https://opentour-clarity.vercel.app/';
    try{
      if(navigator.share)await navigator.share({title:'OpenTour Clarity',url});
      else {await navigator.clipboard.writeText(url);$('shareApp').textContent='Link copied';}
    }catch(e){if(e.name!=='AbortError')$('shareLink').textContent=url;}
  };
  $('useCustom').onchange=()=>{
    if($('useCustom').checked)$('pretrained').checked=false;
    $('aiLang').onchange();
  };
})();
