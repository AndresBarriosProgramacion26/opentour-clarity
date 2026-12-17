(()=>{
  const panel=$('classroom');
  window.addEventListener('pageshow',event=>{if(event.persisted)location.reload();});
  let selected=null;
  function el(tag,text='',parent=panel){
    const node=document.createElement(tag);
    node.textContent=text;parent.append(node);return node;
  }
  const button=(label,fn,parent=panel)=>{
    const b=el('button',label,parent);
    b.onclick=async()=>{
      b.disabled=true;
      try{await fn();}catch(e){alert(e.message);}finally{b.disabled=false;}
    };
    return b;
  };
  function field(label){
    const input=el('textarea','',el('label',label));
    input.dir='auto';return input;
  }
  async function send(op,params={}){
    const r=await fetch('/room/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op,...params})});
    if(r.redirected||op==='logout'&&r.ok){
      document.querySelectorAll('input,textarea').forEach(el=>el.value='');
      location.replace('/');return;
    }
    if(r.status===401){join();return;}
    if(!r.ok)throw Error((await r.json()).detail||'Cannot complete action');
    render(await r.json());
  }
  function join(){
    panel.replaceChildren();
    el('h2','Open a classroom');
    el('p','Launch the assignment through your LMS. Local pilots can enter a private key below.');
    if(location.hostname==='127.0.0.1'){
      const key=el('input','',el('label','Classroom key '));key.type='password';
      button('Join',()=>send('join',{key:key.value.trim()}));
    }
  }
  function openReview(review){
    ClarityReview.load(review);$('studio').scrollIntoView();
  }
  function render(room){
    panel.replaceChildren();
    el('small',room.teacher?'INSTRUCTOR':'STUDENT');
    el('h2','Assignment workspace');
    el('p',room.instructions||'No instructions yet.');
    if(room.warning)el('strong',room.warning);
    button('Refresh',()=>send('view'));
    button('Sign out',()=>send('logout'));
    if(room.teacher){
      const text=field('Assignment instructions');
      text.value=room.instructions;
      button('Publish instructions',()=>send('instructions',{text:text.value}));
      if(!room.locked)button('Close submissions and assign peer reviews',()=>{
        if(confirm('Close all checkpoints and share each final text with one peer? This cannot be undone here.'))
          return send('distribute');
      });
      el('p','Ask students to remove identifying details. Peer distribution shares final text only. Activity summaries are self-reported.');
      el('p',room.gradebook?'Returning a grade sends it to the LMS.':'No gradebook linked. Grades stay on this server.');
    }else if(!room.locked){
      el('p','Each checkpoint is submitted once. Your instructor sees the draft and activity summary. Final text may be shown to a peer. Remove identifying details.');
      for(const stage of ['outline','draft','final']){
        if(room.papers.some(p=>p.stage===stage))continue;
        button('Submit '+stage,()=>{
          const body=$('s').value;
          if(!body.trim())throw Error('Write a draft first.');
          const summary=$('stats').textContent+' · '+(report?$('score').textContent+' similarity, '+report.sources.length+' sources, '+report.n+' word phrases, '+report.excluded+' excluded, '+report.language:'No report');
          if(confirm('Send '+stage+' and summary? '+summary))
            return send('submit',{stage,body,report:summary});
        });
      }
    }
    for(const p of room.papers){
      const box=el('article');
      el('strong',(room.teacher?p.uid+' · ':'')+p.stage+' · '+new Date(p.stamp*1000).toLocaleString(),box);
      el('p',p.report,box);
      const details=el('details','',box);
      el('summary','Read checkpoint',details);el('pre',p.body,details);
      button('Open in editor',()=>{
        if($('s').value&&!confirm('Replace the text in the editor?'))return;
        $('s').value=p.body;$('s').dispatchEvent(new Event('input'));$('s').focus();
      },box);
      if(room.teacher&&p.stage==='final'){
        button('Grade final',()=>{
          if(ClarityReview.freeze(p.body)){
            selected=p.uid;$('feedback').value='';$('studio').scrollIntoView();
          }
        },box);
        button('Return grade to '+p.uid,()=>{
          const review=ClarityReview.value();
          if(selected!==p.uid||review.text!==p.body||!review.grade)throw Error('Choose Grade final for this student and score all four criteria.');
          if(confirm('Return '+review.grade+'/100, notes and any audio to '+p.uid+(room.gradebook?' and sync score to the LMS?':'?')))
            return send('grade',{uid:p.uid,review});
        },box);
      }
    }
    for(const g of room.grades){
      const r=JSON.parse(g.payload);
      button('Read feedback · '+(room.teacher?g.uid+' · ':'')+r.grade+'/100',()=>{selected=null;openReview(r);});
      if(room.teacher&&room.gradebook&&!g.synced)button('Retry grade sync for '+g.uid,()=>send('sync',{uid:g.uid}));
    }
    if(room.assigned){
      el('h3','Anonymous peer review');
      el('pre',room.assigned);
      const strength=field('One strength'),question=field('A question for the author'),revision=field('One specific revision');
      button('Send review once',()=>send('respond',{strength:strength.value,question:question.value,revision:revision.value}));
    }
    for(const response of room.received||[]){
      el('h3','Feedback from a peer');
      for(const [label,value] of Object.entries(response))el('p',label+' — '+value);
    }
  }
  send('view').catch(e=>el('p',e.message));
})();
