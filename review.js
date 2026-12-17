const ClarityReview=(()=>{
  const node=(tag,text)=>{const e=document.createElement(tag);e.textContent=text;return e;};
  const input=$('s');
  let selected=0, frozen='', notes=[], audio='', recording=null, meta=[{},{}], timer;
  const criteria=['Argument','Evidence','Organization','Attribution'], marks=[];
  const fields=criteria.map(name=>{
    const label=node('label',name), select=node('select','');
    ['Unscored','Needs work','Developing','Proficient','Excellent'].forEach((v,i)=>select.add(new Option(i?i+' · '+v:v,i)));
    select.value='0';
    label.append(select);$('rubric').append(label);
    select.onchange=score;
    return select;
  });
  function score(){
    const values=fields.map(f=>Number(f.value));
    const grade=values.every(v=>v>0)?values.reduce((a,b)=>a+b,0)*100/16:null;
    $('grade').textContent=grade===null?'Score all four criteria':grade+' / 100';
    return grade;
  }
  function add(index,message){
    if(!frozen){$('reviewStatus').textContent='Freeze the draft first.';return;}
    notes.push({index,message});draw();
  }
  function mark(message){
    marks.push(message);
    const btn=node('button',message);
    btn.draggable=true;
    btn.ondragstart=e=>e.dataTransfer.setData('text/plain',message);
    btn.onclick=()=>add(selected,message);
    $('bank').append(btn);
  }
  ['Add a citation','Clarify the claim','Give an example','Strong analysis'].forEach(mark);
  $('addMark').onclick=()=>{if($('custom').value.trim())mark($('custom').value.trim());$('custom').value='';};
  function apply(labels){
    if(!Array.isArray(labels)||labels.length!==4||labels.some(x=>typeof x!=='string'||!x.trim()||x.length>80))
      throw Error('Use four nonempty criteria, up to 80 characters each.');
    criteria.splice(0,4,...labels);
    $('criteria').value=criteria.join('\n');
    fields.forEach((f,i)=>{if(f.parentNode)f.parentNode.replaceChildren(criteria[i],f);});
  }
  function draw(){
    $('paper').replaceChildren();
    frozen.split(/\n+/).forEach((text,i)=>{
      const el=node('article',text);el.tabIndex=0;el.dir='auto';
      el.className=i===selected?'selected':'';
      el.onclick=()=>{selected=i;draw();};
      el.onkeydown=e=>{if(e.key==='Enter') el.onclick();};
      el.ondragover=e=>e.preventDefault();
      el.ondrop=e=>{e.preventDefault();selected=i;add(i,e.dataTransfer.getData('text/plain'));};
      notes.forEach((n,j)=>{
        if(n.index!==i)return;
        const line=node('span',n.message+' '), remove=node('button','Remove');
        remove.onclick=e=>{e.stopPropagation();notes.splice(j,1);draw();};
        line.append(remove);el.append(line);
      });
      $('paper').append(el);
    });
    score();
  }
  function setVoice(data){
    audio=data;
    $('voice').hidden=!audio;
    if(audio)$('voice').src=audio;else $('voice').removeAttribute('src');
  }
  function load(r){
    if(recording)throw Error('Finish recording first.');
    if(typeof r.text!=='string'||!r.text.trim()||!Array.isArray(r.notes)||!Array.isArray(r.rubric)||
      !r.notes.every(n=>Number.isInteger(n.index)&&typeof n.message==='string')||
      (r.audio&&!/^data:(?:audio|video)\/(webm|ogg|mp4)(;codecs=[\w.-]+)?;base64,[\w+/=]+$/i.test(r.audio)))throw Error('Invalid review');
    if(r.criteria)apply(r.criteria);
    frozen=r.text;selected=0;notes=r.notes.slice();
    fields.forEach((s,i)=>s.value=String(r.rubric[i]||0));
    $('feedback').value=r.feedback||'';
    setVoice(r.audio||'');draw();
    $('reviewStatus').textContent='Review loaded. Select a paragraph and tap a comment.';
  }
  function freeze(text){
    if(frozen&&!confirm('Replace the current review, comments and audio?'))return false;
    load({text,notes:[],rubric:[],feedback:frozen?'':$('feedback').value});
    return true;
  }
  function value(){
    if(!frozen||recording)throw Error('Freeze a draft and finish recording first.');
    return {text:frozen,criteria:criteria.slice(),notes,rubric:fields.map(f=>Number(f.value)),grade:score(),audio,feedback:$('feedback').value};
  }
  const safe=fn=>async()=>{try{await fn();}catch(e){$('reviewStatus').textContent=e.message;}};
  $('applyLabels').onclick=safe(()=>apply($('criteria').value.split('\n').map(x=>x.trim())));
  $('saveSet').onclick=safe(()=>{
    apply($('criteria').value.split('\n').map(x=>x.trim()));
    downloadFile('feedback-set.json',JSON.stringify({criteria,marks}));
  });
  $('readSet').onchange=safe(async()=>{
    const file=$('readSet').files[0];
    if(!file||file.size>100000)throw Error('Choose a small JSON set.');
    const data=JSON.parse(await file.text());
    if(!Array.isArray(data.marks)||data.marks.length>100||data.marks.some(x=>typeof x!=='string'||x.length>500))throw Error('Invalid set');
    apply(data.criteria);marks.length=0;$('bank').replaceChildren();data.marks.forEach(mark);
  });
  $('speak').onclick=safe(()=>{
    if(!window.speechSynthesis)throw Error('Speech is unavailable.');
    speechSynthesis.cancel();
    const message=[...notes.map(n=>n.message),$('feedback').value].join('. ');
    if(!message.trim())throw Error('Add feedback first.');
    const voice=speechSynthesis.getVoices().find(v=>v.localService);
    if(!voice)throw Error('No local voice ready. Install one or retry.');
    const utterance=new SpeechSynthesisUtterance(message);
    utterance.voice=voice;speechSynthesis.speak(utterance);
  });
  $('freeze').onclick=safe(()=>freeze(input.value));
  $('returnFile').onclick=safe(()=>{
    const link=node('a','');
    link.href=URL.createObjectURL(new Blob([JSON.stringify(value())],{type:'application/json'}));
    link.download='review.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  });
  $('loadReview').onchange=safe(async()=>load(JSON.parse(await $('loadReview').files[0].text())));
  $('record').onclick=safe(async()=>{
    if(!frozen||recording)throw Error('Freeze a draft first.');
    $('record').disabled=true;
    let stream;
    try{
      stream=await navigator.mediaDevices.getUserMedia({audio:true,video:$('camera').checked?{width:320,height:240}:false});
      const rec=new MediaRecorder(stream,{videoBitsPerSecond:400000,audioBitsPerSecond:64000}),parts=[];
      rec.ondataavailable=e=>parts.push(e.data);
      rec.onstop=()=>{
        clearTimeout(timer);stream.getTracks().forEach(t=>t.stop());
        const reader=new FileReader();
        reader.onload=()=>{setVoice(reader.result);$('reviewStatus').textContent='Recording attached.';};
        reader.onloadend=()=>{recording=null;$('record').disabled=false;};
        reader.readAsDataURL(new Blob(parts,{type:rec.mimeType.split(';')[0]}));
        $('stop').disabled=true;
      };
      rec.start();recording=rec;$('stop').disabled=false;
      timer=setTimeout(()=>{if(rec.state==='recording')rec.stop();},30000);
      $('reviewStatus').textContent='Recording up to 30 seconds…';
    }catch(e){stream?.getTracks().forEach(t=>t.stop());$('record').disabled=false;throw e;}
  });
  $('stop').onclick=()=>{if(recording?.state==='recording')recording.stop();};
  $('erase').onclick=()=>setVoice('');
  function coach(){
    const list=advice(input.value);
    $('advice').replaceChildren(...list.map(t=>node('li',t)));
    $('questions').textContent='';$('patterns').textContent='';
  }
  input.addEventListener('input',coach);
  $('guide').onclick=async()=>{
    const before=input.value;
    try {
      $('questions').textContent='Asking the local model…';
      const data=await local('coach',{text:before,mode:$('skill').value,level:$('level').value});
      if(input.value===before)$('questions').textContent=data.questions;
    }catch(e){$('questions').textContent=e.message;}
  };
  $('analyze').onclick=()=>$('patterns').textContent=contrast($('baseline').value,input.value,$('lang').value,...meta);
  ['oldDoc','newDoc'].forEach((id,i)=>{
    const target=i?input:$('baseline');
    target.addEventListener('input',()=>{meta[i]={};$('patterns').textContent='';});
    $(id).onchange=async()=>{
      const f=$(id).files[0];if(!f)return;
      try{
        if(f.size>4000000)throw Error('Use a file under 4 MB.');
        let data;
        if(/\.txt$/i.test(f.name))data={text:await f.text(),meta:{}};
        else {
          const blob=await new Promise((resolve,reject)=>{
            const r=new FileReader();r.onload=()=>resolve(r.result.split(',')[1]);r.onerror=reject;r.readAsDataURL(f);
          });
          data=await local('extract',{blob,type:f.name.split('.').pop().toLowerCase()});
        }
        if(target.value&&!confirm('Replace this text with the file contents?'))return;
        target.value=data.text;target.dispatchEvent(new Event('input'));meta[i]=data.meta;
        if(i)Workspace.imported(data.flags||[],data.meta);
        else $('oldInfo').textContent=(data.flags||[]).join(' · ');
        $('patterns').textContent='Imported '+f.name+'. '+Object.keys(data.meta).length+' metadata fields available.';
      }catch(e){$('patterns').textContent=e.message;}
    };
  });
  $('attach').onclick=()=>{
    try{
      const url=new URL($('sourceUrl').value),text=$('excerpt').value.trim();
      if(!['http:','https:'].includes(url.protocol)||url.username||url.password||!text)throw Error();
      references.push({url:url.href,name:url.hostname,text});
      $('fileList').textContent=references.map(r=>r.name).join(' · ');
      $('excerpt').value=$('sourceUrl').value='';reset();
    }catch{$('fileList').textContent='Add a valid HTTP(S) link and an excerpt.';}
  };
  $('removeRefs').onclick=()=>{references=[];$('rf').value=$('fileList').textContent='';reset();};
  return {freeze,load,value};
})();
