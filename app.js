const $ = id => document.getElementById(id);
let report, references = [];
const names = new Intl.DisplayNames(['en'],{type:'language'});
function populate(id,codes) {
  for (const code of [...codes].sort((a,b)=>names.of(a).localeCompare(names.of(b)))) {
    $(id).add(new Option(names.of(code)+' ('+code+')',code));
  }
  $(id).value = 'en';
}
populate('lang',languages);
populate('aiLang',aiLanguages);
let version = 0;
function reset(message='Run a new comparison to update your report.') {
  version++;
  report = null;
  $('reportTitle').textContent = $('status').textContent = $('signal').textContent = '';
  $('detail').textContent = message;
  $('score').textContent = '—';
  $('bar').value = 0;
  $('sources').replaceChildren();
  $('passages').replaceChildren();$('categories').replaceChildren();$('segments').replaceChildren();
  $('save').disabled = true;
}
for (const key of ['s','r','quotes','length','lang','mode','title','bib','autoScan','abstract','template','overlaps']) $(key).oninput = () => reset();
for (const id of ['sf','rf']) {
  $(id).onchange = async () => {
    reset();
    $('check').disabled = true;
    $('sf').disabled = $('rf').disabled = true;
    try {
      const files = Array.from($(id).files);
      if (id==='sf' && files.length) {
        $('s').value = await files[0].text();
        $('s').dispatchEvent(new Event('input'));
      }
      if (id==='rf') {
        references = await Promise.all(files.map(async f=>({name:f.name,text:await f.text()})));
        $('fileList').textContent = references.map(r=>r.name).join(' · ');
      }
    } catch {
      if (id==='rf') { references = []; $('fileList').textContent=''; }
      $(id).value = '';
      reset('Cannot read file. Please select a text file.');
    } finally {
      $('check').disabled = $('sf').disabled = $('rf').disabled = false;
    }
  };
}
const percent = x => x.toFixed(1)+'%';

async function local(route,payload) {
  if(route==='extract'&&$('classroom')&&location.hostname==='127.0.0.1'){
    if(!confirm('Send this file to your local classroom server for extraction?'))throw Error('Cancelled');
    const res=await fetch('/room/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op:'extract',...payload})});
    const data=await res.json();
    if(!res.ok)throw Error(data.detail||'Import unavailable');
    return data;
  }
  if(route==='coach'&&$('classroom')){
    if(!confirm('Send this text to the classroom server and its Ollama instance for coaching?'))throw Error('Cancelled');
    const res=await fetch('/room/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op:'coach',text:payload.text,question:payload.question,history:payload.history})});
    const data=await res.json();
    if(!res.ok)throw Error(data.detail||'Coaching unavailable');
    return data;
  }
  if (!['127.0.0.1','localhost'].includes(location.hostname) || location.port!=='8765')
    throw Error('Run python local/server.py and open http://127.0.0.1:8765 for this tool.');
  const response = await fetch('/api/'+route,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
  const data = await response.json();
  if (!response.ok) throw Error(data.error);
  return data;
}
$('mode').onchange = () => {
  $('modeNote').textContent = $('mode').value==='english'
    ? 'Select your draft language and add English sources. Highlights refer to the English translation. Requires browser translation or the local model.'
    : 'Compare against sources in the draft language.';
};
async function translate(text,lang) {
  if (lang==='en') throw Error('Choose the original draft language first.');
  const options={sourceLanguage:lang,targetLanguage:'en'};
  if (globalThis.Translator && await Translator.availability(options)!=='unavailable') {
    const translator=await Translator.create(options);
    try { return await translator.translate(text); }
    finally { translator.destroy(); }
  }
  if (!translated.includes(lang)) throw Error('No translator available for this language on this device.');
  return (await local('translate',{text,lang})).text;
}
$('check').onclick = async () => {
  reset();
  const request=version, n=Number($('length').value);
  const entries = [...$('r').value.split(/^---[ \t]*\r?$/m).filter(x=>x.trim()).map((text,i)=>({name:'Source '+(i+1),text})), ...references];
  const refs=entries.map(x=>x.text);
  const originalLang=$('lang').value, english=$('mode').value==='english';
  const lang=english?'en':originalLang;
  let s=$('s').value;
  if (!s.trim() || (!$("autoScan").checked && !refs.some(x=>tokens(x,lang).length>=n))) {
    $('status').textContent='Add your draft and a source of at least '+n+' words.';
    return;
  }
  if (english) {
    $('status').textContent='Translating to English…';
    $('check').disabled=true;
    try { s=await translate(s,originalLang); }
    catch(e){ if (request===version) $('status').textContent=e.message; return; }
    finally { $('check').disabled=false; }
    if (request!==version) return;
  }
  $('status').textContent='';
  if ($('autoScan').checked) {
    try {
      const {rows}=await local('scan',{lang,text:s,n});
      if(request!==version) return;
      for (const row of rows) {
        entries.push({name:row.title,url:row.url,text:row.body});
        refs.push(row.body);
      }
      $('status').textContent=rows.length+' local candidates checked (maximum 24).';
    } catch(e){$('status').textContent=e.message;return;}
  }
  if(!refs.some(x=>tokens(x,lang).length>=n)) {
    $('status').textContent='No comparable sources found. Add a reference or change the filters.';
    return;
  }
  const result=compare(s,refs,n,$('quotes').checked,lang,$('bib').checked,{abstract:$('abstract').checked,template:$('template').value});
  if (result.total<n) { $('status').textContent='Use at least '+n+' eligible words in your draft.'; return; }
  $('reportTitle').textContent=[$('title').value,english?'English translation':''].filter(Boolean).join(' · ');
  $('score').textContent = percent(result.score);
  $('bar').value = result.score;
  $('detail').textContent = result.matched+' of '+result.total+' eligible words matched. '+result.excluded+' excluded.';
  result.sources.forEach((item,i)=>{
    item.name=entries[i].name;
    const row=document.createElement('source-metric');
    row.id='source-'+i;
    row.show((i+1)+'. '+item.name,item);
    if (/^https?:\/\//i.test(entries[i].url||'')) {
      const link=document.createElement('a');
      link.href=item.url=entries[i].url;
      link.rel='noopener noreferrer';
      link.target='_blank';
      link.textContent='Open source ↗';
      row.append(link);
    }
    const excerpt=document.createElement('details'),summary=document.createElement('summary');
    summary.textContent='View comparison text';
    excerpt.append(summary,entries[i].text);
    row.append(excerpt);
    $('sources').append(row);
  });
  let pos = 0;
  for (const [k,[start,end]] of result.spans.entries()) {
    const mark = document.createElement('mark');
    mark.textContent = s.slice(start,end);
    $('passages').append(s.slice(pos,start),mark);
    const ids=result.attribution[k];
    const item=document.createElement('li');
    item.textContent=(ids.length>1?'Multiple sources':'Single source')+' · '+mark.textContent.slice(0,120);
    $('categories').append(item);
    for(const i of ($('overlaps').checked?ids:ids.slice(0,1))){
      const cite=document.createElement('a');
      cite.href='#source-'+i;
      cite.textContent='['+(i+1)+']';
      $('passages').append(cite);
    }
    pos = end;
  }
  $('passages').append(s.slice(pos));
  report = {...result,excludeAbstract:!!$('abstract').checked,hasTemplate:!!$('template').value.trim(),originalLang,translatedToEnglish:english,submission:s};
  $('save').disabled = false;
  $('report').focus?.({preventScroll:true});
  $('score').scrollIntoView({block:'center'});
};
$('save').onclick = () => {
  if (!report) return;
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify({...report,title:$('title').value,feedback:$('feedback').value},null,2)],{type:'application/json'}));
  a.download = 'similarity-report.json';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
$('download').onclick = () => {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([$('s').value], {type:'text/plain'}));
  a.download = 'draft.txt';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
$('example').onclick = () => {
  if (($('s').value || $('r').value || references.length) && !confirm('Replace the draft and sources with an example?')) return;
  $('r').value='Urban trees cool nearby streets by providing shade and reducing heat.';
  $('s').value='Urban trees cool nearby streets by providing shade. Our study also measures humidity at noon.';
  const demo=$('demoLang').value||'en';
  if(demo==='te'){
    $('r').value='పట్టణాల్లో చెట్లు నీడను అందించి వీధులను చల్లగా ఉంచుతాయి.';
    $('s').value='పట్టణాల్లో చెట్లు నీడను అందించి వీధులను చల్లగా ఉంచుతాయి. మా బృందం మధ్యాహ్నం ఉష్ణోగ్రతలను కొలిచింది.';
  }else if(demo==='hi'){
    $('r').value='शहरों में पेड़ छाया देकर सड़कों को ठंडा रखते हैं।';
    $('s').value='शहरों में पेड़ छाया देकर सड़कों को ठंडा रखते हैं। हमारी टीम ने दोपहर में तापमान मापा।';
  }
  $('lang').value=demo;
  $('length').value='5';
  $('autoScan').checked=false;
  $('title').value='Urban shade';$('template').value='';
  $('mode').value='same';
  $('mode').onchange();
  $('rf').value=$('sf').value=$('fileList').textContent='';
  references=[];
  $('s').dispatchEvent(new Event('input'));
  $('check').click();
};
$('search').onclick=()=>findSources(false);
$('discover').onclick=()=>findSources(true);
async function findSources(external){
  const box=$(external?'found':'library');
  box.textContent='Searching…';
  try {
    const lang=$('mode').value==='english'?'en':$('lang').value;
    const data=external
      ?await local('discover',{query:$('topic').value,provider:$('provider').value})
      :await local('search',{query:$('query').value,lang});
    box.textContent=data.rows.length?'':'No matching sources.';
    for (const row of data.rows) {
      const button=document.createElement('button');
      button.textContent='Add '+(row.category||row.kind)+' · '+row.title;
      button.onclick=()=>{
        references.push({name:row.title,url:row.url,text:row.body});
        $('fileList').textContent=references.map(r=>r.name).join(' · ');
        button.disabled=true;
        reset();
      };
      box.append(button);
    }
  } catch(e){box.textContent=e.message;}
};
$('manuscript').onclick=()=>{
  for(const id of ['quotes','abstract','bib','overlaps'])$(id).checked=true;
  $('length').value='8';reset('Manuscript settings applied. Add references and check similarity.');
};
$('aiLang').onchange=$('para').onchange=$('pretrained').onchange=()=>{
  $('segments').replaceChildren();
  $('pretrained').disabled=$('aiLang').value!=='en'||$('para').checked||$('useCustom').checked;
  if($('pretrained').disabled)$('pretrained').checked=false;
  $('signal').textContent='';
  $('para').disabled=$('aiLang').value!=='en';
  if ($('para').disabled) $('para').checked=false;
  version++;
};
$('ai').onclick=async()=>{
  const lang=$('aiLang').value, request=version;
  $('segments').replaceChildren();$('signal').textContent='Checking local model…';
  try {
    const data=await local('classify',{lang,text:$('s').value,paraphrase:$('para').checked,baseline:$('pretrained').checked,custom:$('useCustom').checked});
    if (request!==version)return;
    for(const part of data.sentences){
      const row=document.createElement('li');
      row.textContent=(part.score==null?'Skipped':part.score.toFixed(3))+' · '+part.text;
      $('segments').append(row);
    }
    $('signal').textContent=data.label+' • '+percent(data.flagged*100)+' of assessed characters with blended scores ≥ 0.5. '+data.assessed+' of '+data.total+' characters assessed. Uncalibrated, not an authorship percentage. '+(data.validation==null?'No local validation.':'Held-out balanced accuracy '+percent(data.validation*100)+'.');
  } catch(e){if (request===version) $('signal').textContent=e.message;}
};
$('detect').onclick=async()=>{
  const text=$('s').value, current=version;
  if (!text.trim()) { $('status').textContent='Add a draft before identifying its language.'; return; }
  try {
    let lang;
    if (globalThis.LanguageDetector && await LanguageDetector.availability()!=='unavailable') {
      const detector=await LanguageDetector.create();
      try { lang=(await detector.detect(text))[0]?.detectedLanguage?.split('-')[0]; }
      finally { detector.destroy(); }
    } else lang=(await local('detect',{text})).lang;
    if (current!==version) return;
    if (!languages.includes(lang)) throw Error('Choose the draft language manually.');
    $('lang').value=lang;
    $('lang').dispatchEvent(new Event('input'));
    $('lang').dispatchEvent(new Event('change'));
    $('status').textContent='Suggested '+names.of(lang)+'. Check the selection before comparing.';
  } catch(e) { $('status').textContent=e.message; }
};
