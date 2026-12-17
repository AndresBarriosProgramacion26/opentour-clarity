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
  $('passages').replaceChildren();
  $('save').disabled = true;
}
for (const key of ['s','r','quotes','length','lang','mode','title']) $(key).oninput = () => reset();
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
  if (!s.trim() || !refs.some(x=>tokens(x,lang).length>=n)) {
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
  const result=compare(s,refs,n,$('quotes').checked,lang);
  if (result.total<n) { $('status').textContent='Use at least '+n+' eligible words in your draft.'; return; }
  $('reportTitle').textContent=[$('title').value,english?'English translation':''].filter(Boolean).join(' · ');
  $('score').textContent = percent(result.score);
  $('bar').value = result.score;
  $('detail').textContent = result.matched+' of '+result.total+' eligible words matched. '+result.excluded+' excluded.';
  result.sources.forEach((item,i)=>{
    item.name=entries[i].name;
    const row=document.createElement('source-metric');
    row.show(item.name,item);
    $('sources').append(row);
  });
  let pos = 0;
  for (const [start,end] of result.spans) {
    const mark = document.createElement('mark');
    mark.textContent = s.slice(start,end);
    $('passages').append(s.slice(pos,start),mark);
    pos = end;
  }
  $('passages').append(s.slice(pos));
  report = {...result,originalLang,translatedToEnglish:english,submission:s};
  $('save').disabled = false;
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
  $('lang').value='en';
  $('length').value='5';
  $('title').value='Urban shade';
  $('mode').value='same';
  $('mode').onchange();
  $('rf').value=$('sf').value=$('fileList').textContent='';
  references=[];
  $('s').dispatchEvent(new Event('input'));
  $('check').click();
};
$('search').onclick=async()=>{
  const box=$('library');
  box.textContent='Searching…';
  try {
    const lang=$('mode').value==='english'?'en':$('lang').value;
    const data=await local('search',{query:$('query').value,lang});
    box.textContent=data.rows.length?'':'No matching sources.';
    for (const row of data.rows) {
      const button=document.createElement('button');
      button.textContent='Add '+row.kind+' · '+row.title;
      button.onclick=()=>{
        references.push({name:row.title,text:row.body});
        $('fileList').textContent=references.map(r=>r.name).join(' · ');
        button.disabled=true;
        reset();
      };
      box.append(button);
    }
  } catch(e){box.textContent=e.message;}
};
$('aiLang').onchange=$('para').onchange=()=>{
  $('signal').textContent='';
  $('para').disabled=$('aiLang').value!=='en';
  if ($('para').disabled) $('para').checked=false;
  version++;
};
$('ai').onclick=async()=>{
  const lang=$('aiLang').value, request=version;
  $('signal').textContent='Checking local model…';
  try {
    const data=await local('classify',{lang,text:$('s').value,paraphrase:$('para').checked});
    if (request===version) $('signal').textContent='Experimental '+data.label+' score '+data.score.toFixed(2)+' / 1. Uncalibrated. Held-out balanced accuracy '+percent(data.validation*100)+'.';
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
