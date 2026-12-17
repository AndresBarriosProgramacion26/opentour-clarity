function downloadFile(name,content){
  const link=document.createElement('a');
  link.href=URL.createObjectURL(content instanceof Blob?content:new Blob([content]));
  link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1500);
}

function unicodeFlags(text){
  const flags=[];
  const controls=text.match(/[\u00ad\u200b-\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff]/g);
  if(controls)flags.push(controls.length+' invisible or directional characters');
  const mixed=text.match(/[\p{L}\p{M}]+/gu)?.filter(x=>/\p{Script=Latin}/u.test(x)&&/[аеорсухіјѕАВЕКМНОРСТХ]/u.test(x));
  if(mixed?.length)flags.push(mixed.length+' mixed Latin and Cyrillic words');
  return flags;
}

function revisionHints(text,style){
  const messages=[];
  const [body,refs='']=text.split(/^[ \t]*(?:references|bibliography|works cited)[ \t]*:?[ \t]*$/im);
  if(body.trim().split(/\s+/).length>=120){
    if(body.trim().split(/\n+/).length<2)messages.push('Organization · Split this passage at a change of idea.');
    if(!/[\d“"]|\b(?:because|example|data|evidence)\b/i.test(body))messages.push('Evidence · Add a specific example or cite a source for your central claim.');
    if(body.split(/[.!?]/)[0].length>220)messages.push('Focus · State the main claim early in a short sentence.');
  }
  const mla=style==='MLA',comma=style==='APA'||style==='Harvard';
  const entries=refs.toLowerCase().split('\n').filter(x=>x.trim());
  const seen=new Set();
  for(const m of body.matchAll(/\(([\p{L}’'-]+)(?: et al\.)?(,?)\s+(\d{1,4})[^)]*\)/gu)){
    const [,name,punctuation,num]=m;
    if(comma!==!!punctuation)messages.push(style+' · Check punctuation after '+name+'.');
    if(!mla&&num.length!==4)messages.push('Check the year in '+m[0]);
    const found=entries.find(x=>x.includes(name.toLowerCase())&&(mla||x.includes(num)));
    if(found)seen.add(found);
    else messages.push('No matching reference found for '+m[0]);
  }
  for(const line of entries.slice(0,25)){
    if(!seen.has(line)&&/^[\p{L}’-]+,/u.test(line.trim()))messages.push('Check for an in-text citation to '+line.slice(0,55));
  }
  return messages.slice(0,30);
}

const Workspace=(()=>{
  const editor=$('s');
  let changed=0,pasted=0,active=0,last=0,fileFlags=[],metadata={};
  const update=()=>{
    const hints=revisionHints(editor.value,$('citationStyle').value);
    $('hints').replaceChildren(...hints.map(v=>{const item=document.createElement('li');item.textContent=v;return item;}));
    $('docFlags').textContent=[...fileFlags,...unicodeFlags(editor.value),...Object.entries(metadata).map(([k,v])=>k+' · '+v)].join('\n');
  };
  $('citationStyle').onchange=update;
  function resetActivity(){changed=pasted=active=last=0;fileFlags=[];metadata={};}
  editor.addEventListener('input',e=>{
    if(e?.inputType==='format')changed++;
    else if(!e?.isTrusted)resetActivity();
    else{
      const now=Date.now();
      if(last)active+=Math.min(now-last,30000);
      last=now;changed++;
      if(e.inputType==='insertFromPaste')pasted++;
    }
    update();
  });
  $('clearHistory').addEventListener('click',resetActivity);
  for(const [id,prefix,suffix] of [['bold','**','**'],['italic','*','*'],['heading','## ',''],['quote','> ','']]){
    $(id).onclick=()=>{
      const {selectionStart:a,selectionEnd:b}=editor;
      editor.setRangeText(prefix+editor.value.slice(a,b)+suffix,a,b,'end');
      editor.focus();editor.dispatchEvent(new InputEvent('input',{inputType:'format'}));
    };
  }
  $('prior').onclick=()=>{
    if(!$('baseline').value.trim())return $('patterns').textContent='Add an earlier sample first.';
    references.push({name:'Earlier sample',text:$('baseline').value});
    $('fileList').textContent=references.map(x=>x.name).join(' · ');reset();
  };
  function summary(){
    const alerts=[...fileFlags,...unicodeFlags(editor.value)];
    if(editor.value.length>=400){
      if(active<60000)alerts.push('Low observed writing time');
      if(changed<10)alerts.push('Low observed modification');
    }
    if(pasted)alerts.push('Pasted text');
    return ['Observed '+Math.round(active/1000)+'s',changed+' edits',pasted+' pastes',
      'Grammar hints on','Citations '+$('citationStyle').value,'Coach '+$('skill').value,
      report?percent(report.score)+' similarity, '+report.sources.length+' sources, '+report.n+' word phrases, '+report.excluded+' excluded, '+report.language:'No report',
      alerts.length?'Flags: '+alerts.join(', ').slice(0,1300):''].filter(Boolean).join(' · ');
  }
  return {summary,imported(flags,meta){fileFlags=flags;metadata=meta;update();}};
})();

(()=>{
  const key='clarity-practice-v1';
  let current,clock;
  const status=message=>$('examStatus').textContent=message;
  function persist(){
    try{localStorage.setItem(key,JSON.stringify(current));}
    catch{status('Browser storage unavailable. Download answers before closing.');}
  }
  function tick(){
    const time=Math.ceil((current.end-Date.now())/1000);
    if(time<=0||current.finished){
      clearInterval(clock);
      current.finished=true;persist();
      $('answer').readOnly=true;
      $('remaining').textContent='Finished';
    }else $('remaining').textContent=Math.floor(time/60)+' min '+time%60+' s remaining';
  }
  function open(session){
    current=session;
    $('attempt').hidden=false;
    $('answer').value=session.answer;$('answer').readOnly=false;
    clearInterval(clock);clock=setInterval(tick,1000);tick();
    status('Tab changes observed · '+current.hidden);
  }
  $('begin').onclick=()=>{
    const minutes=Number($('duration').value);
    if(!Number.isInteger(minutes)||minutes<1||minutes>240)return status('Use 1–240 minutes.');
    try{if(localStorage.getItem(key))return status('Resume or clear the saved session first.');}
    catch{return status('Allow local storage to start.');}
    open({start:Date.now(),end:Date.now()+minutes*60000,answer:'',hidden:0});persist();
  };
  $('resume').onclick=()=>{
    try{
      const session=JSON.parse(localStorage.getItem(key));
      if(!session||!Number.isFinite(session.end))throw Error();
      open(session);
    }catch{status('No saved session available.');}
  };
  $('answer').oninput=()=>{
    tick();
    if(current.finished)$('answer').value=current.answer;
    else{current.answer=$('answer').value;persist();}
  };
  document.addEventListener?.('visibilitychange',()=>{
    if(!current||current.finished)return;
    tick();
    if(document.hidden&&!current.finished){current.hidden++;persist();status('Tab changes observed · '+current.hidden);}
  });
  $('finish').onclick=()=>{
    if(!current.finished&&!confirm('Close this attempt and download your answers?'))return;
    current.finished=true;tick();downloadFile('practice.json',JSON.stringify(current,null,2));
  };
  $('clearExam').onclick=()=>{
    if(!confirm('Delete this saved practice session from the browser?'))return;
    try{localStorage.removeItem(key);}catch{return status('Cannot clear local storage.');}
    clearInterval(clock);current=null;$('attempt').hidden=true;$('answer').value='';status('Cleared.');
  };
})();
