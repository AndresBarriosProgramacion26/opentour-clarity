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
  function selector(label,values,value,parent){
    const select=el('select','',el('label',label,parent));
    for(const v of values)select.add(new Option(v,v));
    select.value=value;
    return select;
  }
  function dateField(label,stamp,parent){
    const field=el('input','',el('label',label,parent));field.type='datetime-local';
    if(stamp){
      const d=new Date(stamp*1000);
      field.value=new Date(d-d.getTimezoneOffset()*60000).toISOString().slice(0,16);
    }
    return field;
  }
  function seconds(field){return Math.floor(new Date(field.value).getTime()/1000)||0;}
  function settings(room){
    const p=room.policy, box=el('details');
    el('summary','Assignment settings and extensions',box);
    el('p','Set options before the first submission. All submissions stay in this classroom database. Class matching is optional and never creates a global index.',box);
    if(!room.papers.length){
      const controls={};
      for(const [key,text] of Object.entries({blind:'Blind marking until release',replace:'Allow outline and draft replacements',delay:'Hold submitted reports until deadline',index:'Compare final papers in this room',practice:'Allow unsubmitted checks against class finals (requires class matching and immediate reports)',quotes:'Exclude quotes',bibliography:'Exclude references',abstract:'Exclude abstract'})){
        const input=el('input','',el('label',text+' ',box));
        input.type='checkbox';input.checked=p[key];controls[key]=input;
      }
      const prompts={};
      for(const key of ['strength','question','revision']){
        prompts[key]=el('input','',el('label','Peer review · '+key+' ',box));
        prompts[key].value=p[key];prompts[key].maxLength=250;
      }
      const dept=el('input','',el('label','Department ',box));dept.value=p.department;
      const end=dateField('Due date in local time',p.due,box);
      const graders=selector('Required graders',[1,2,3],p.graders,box);
      const coach=selector('Suggested coaching mode',['Off','Questions','Brainstorm','Examples','Revision','Proofread'],p.coach,box);
      const level=selector('Reading level',['Foundational','Standard','Advanced'],p.level,box);
      const size=selector('Minimum match in words',[3,5,8,12,20],p.minimum,box);
      const prompt=el('textarea','',el('label','Exclude this exact prompt',box));prompt.value=p.template;
      button('Save settings',()=>{
        const policy={due:seconds(end),department:dept.value,minimum:+size.value,template:prompt.value,
          graders:+graders.value,coach:coach.value,level:level.value};
        for(const [k,v] of Object.entries(prompts))policy[k]=v.value;
        for(const [k,v] of Object.entries(controls))policy[k]=v.checked;
        return send('configure',{policy});
      },box);
    }
    if(room.roster.length&&!room.locked){
      const who=selector('Student ID or anonymous code',room.roster,room.roster[0],box);
      if(p.due){
        const ext=dateField('Extend until',p.due,box);
        button('Grant extension',()=>send('extend',{uid:who.value,end:seconds(ext)}),box);
      }
      const stage=selector('Submit editor text on behalf',['outline','draft','final'],'draft',box);
      button('Submit for selected student',()=>{
        if(confirm('Send editor text as '+stage.value+' for '+who.value+'?'))
          return send('on_behalf',{uid:who.value,stage:stage.value,body:$('s').value,report:'Submitted by instructor'});
      },box);
    }
  }
  function dashboard(room,hold){
    const finals=room.papers.filter(p=>p.stage==='final');
    const scores=finals.map(p=>p.classMatch).filter(v=>typeof v==='number');
    const mean=scores.length?percent(scores.reduce((a,b)=>a+b)/scores.length):'—';
    el('h3','Submission hub');
    const audit=el('details');
    el('summary','Activity log and CSV',audit);
    const query=el('input','',el('label','Search action, actor, paper or code ',audit));
    query.maxLength=200;
    const events=el('pre','',audit);
    query.oninput=()=>{
      events.textContent=room.audit.filter(item=>Object.values(item).join(' ').toLowerCase().includes(query.value.toLowerCase()))
        .map(item=>[new Date(item.time*1000).toLocaleString(),item.action,item.actor,item.target,item.paper,item.blind?'blind':''].filter(Boolean).join(' · ')).join('\n');
    };
    query.oninput();
    el('p','Preview of the latest 200 events. Export includes all matching events.',audit);
    button('Export filtered log',async()=>{
      const res=await fetch('/room/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op:'audit_csv',query:query.value})});
      if(!res.ok)throw Error('Could not export the log.');
      downloadFile('audit.csv',await res.blob());
    },audit);
    el('p',room.papers.length+' checkpoints · '+finals.length+' finals · '+room.grades.length+' released grades · '+room.papers.filter(p=>p.report.includes('Flags: ')).length+' flagged · '+mean+' average class overlap');
    for(const [action,label,name] of [['csv','Activity CSV','activity.csv'],['archive','Download class ZIP','class.zip']]){
      button(label,async()=>{
        const res=await fetch('/room/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op:action})});
        if(!res.ok)throw Error('Sign in again to export.');
        downloadFile(name,await res.blob());
      });
    }
    if(hold)button('Close and release grades',()=>{
      if(confirm('Close submissions and reveal identities and averaged grades? Send scores to the LMS separately after release.'))
        return send('release');
    });
    const tools=el('details');el('summary','Find papers and compare answers',tools);
    const search=el('input','',el('label','Student, paper ID or text ',tools));
    search.type='search';
    const status=selector('Status',['All','Flagged','Needs my review','Graded'],'All',tools);
    const group=selector('LMS group',['All',...new Set(room.papers.map(p=>p.cohort).filter(Boolean))],'All',tools);
    const priority=selector('Review priority',['All','Critical','High','None'],'All',tools);
    el('p','Critical indicates hidden or white text. High indicates other observations. These cues do not prove misconduct.',tools);
    const cards=[];
    const filter=()=>{
      for(const [p,box] of cards){
        const flagged=p.report.includes('Flags: ');
        const rank=/white (?:text|runs)|hidden runs|invisible mode/i.test(p.report)?'Critical':flagged?'High':'None';
        box.hidden=!([p.uid,p.paper,p.body].join(' ').toLowerCase().includes(search.value.toLowerCase())&&
          (status.value==='All'||status.value==='Flagged'&&flagged||status.value==='Needs my review'&&p.stage==='final'&&!p.mine||
            status.value==='Graded'&&p.stage==='final'&&room.grades.some(g=>g.uid===p.uid))&&
          (group.value==='All'||group.value===p.cohort)&&(priority.value==='All'||priority.value===rank));
      }
    };
    search.oninput=status.onchange=group.onchange=priority.onchange=filter;
    const results=el('div','',tools);
    button('Group similar final answers',()=>{
      results.replaceChildren();
      const groups=[];
      for(const p of finals){
        const normalized=p.body.trim().replace(/\s+/g,' ');
        const grams=phrases(tokens(p.body),3);
        const match=groups.find(g=>g.normalized===normalized||(grams.size>=5&&overlap(g.grams,grams)>=80));
        if(match)match.list.push(p);
        else groups.push({list:[p],normalized,grams});
      }
      for(const {list} of groups){
        const view=el('details','',results);
        el('summary',list.length+' answers · '+list.map(p=>p.uid).join(', '),view);
        for(const p of list)el('pre',p.body,view);
        if(list.length>1)button('Apply current rubric scores and general feedback to group',async()=>{
          const base=ClarityReview.value();
          if(!base.grade||!list.some(p=>p.body===base.text))throw Error('Grade a member of this group first.');
          if(!confirm('Review all answers before applying '+base.grade+'/100 to '+list.length+' finals. Existing scores from you may be replaced. No recordings or paragraph notes will be sent.'))return;
          const items=list.map(p=>({uid:p.uid,review:{...base,text:p.body,audio:'',notes:[]}}));
          await send('batch',{items});
        },view);
      }
    },tools);
    el('p','Exact whitespace-normalized text or at least 80% shared word triples with the first answer. Check code manually. Batch grades require separate LMS sync.',tools);
    return cards;
  }
  function render(room){
    panel.replaceChildren();
    el('small',room.teacher?'INSTRUCTOR':'STUDENT');
    el('h2','Assignment workspace');
    const p=room.policy,hold=(p.blind||p.graders>1)&&!p.released;
    let cards=[];
    {
      $('skill').value=p.coach;$('level').value=p.level;
      $('guide').disabled=p.coach==='Off';
      $('skill').disabled=$('level').disabled=true;
    }
    for(const [id,key] of [['quotes','quotes'],['bib','bibliography'],['abstract','abstract']])$(id).checked=p[key];
    $('length').value=String(p.minimum);$('template').value=p.template;reset();
    el('p',(p.blind&&!p.released?'Blind marking · ':'')+p.graders+' grader(s) · '+(p.index?'Class overlap enabled':'No comparison repository')+' · '+(p.delay?'Submitted reports held until deadline':'Reports visible immediately'));
    const due=room.deadline||p.due;
    if(due)el('strong','Deadline · '+new Date(due*1000).toLocaleString());
    el('p',room.instructions||'No instructions yet.');
    if(room.warning)el('strong',room.warning);
    button('Refresh',()=>send('view'));
    if(p.practice){
      el('p','Private pre-checks are enabled. Other learners can check for overlap with class finals. Only a combined word count is returned.');
      if(!room.teacher)button('Check draft without submitting',async()=>{
        if(!confirm('Send this draft to the classroom server for a temporary check against other finals?'))return;
        const res=await fetch('/room/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op:'practice_check',body:$('s').value})});
        const result=await res.json();
        if(!res.ok)throw Error(result.detail);
        alert(result.matched+' of '+result.total+' eligible words match other finals. This check created no submission.');
      });
    }
    button('Sign out',()=>send('logout'));
    if(room.teacher){
      settings(room);
      const text=field('Assignment instructions');
      text.value=room.instructions;
      button('Publish instructions',()=>send('instructions',{text:text.value}));
      if(!room.locked)button('Close submissions and assign peer reviews',()=>{
        if(confirm('Close all checkpoints and share each final text with one peer? This cannot be undone here.'))
          return send('distribute');
      });
      el('p','Ask students to remove identifying details. Peer distribution shares final text only. Activity summaries are self-reported.');
      cards=dashboard(room,hold);
      el('p',hold?'Grades are held until release.':room.gradebook?'Returning a grade sends it to the LMS.':'No gradebook linked. Grades stay on this server.');
    }else if(!room.locked){
      el('p',(p.replace?'You may replace drafts and outlines. ':'Each checkpoint is submitted once. ')+'Your instructor sees the draft and activity summary stored in the classroom. Final text may be shown to a peer. Remove identifying details.');
      for(const stage of ['outline','draft','final']){
        if((!p.replace||stage==='final')&&room.papers.some(p=>p.stage===stage))continue;
        button('Submit '+stage,()=>{
          const body=$('s').value;
          if(!body.trim())throw Error('Write a draft first.');
          const summary=Workspace.summary();
          if(confirm('Send '+stage+' and summary? '+summary))
            return send('submit',{stage,body,report:summary});
        });
      }
    }
    for(const p of room.papers){
      const box=el('article');
      el('strong',(room.teacher?p.uid+' · ':'')+p.stage+' · '+new Date(p.stamp*1000).toLocaleString(),box);
      cards.push([p,box]);
      if(p.paper){
        el('p','Paper ID · '+p.paper+' · Revision '+p.revision+' · Submitted by '+p.actor,box);
        if(p.request)el('p','Deletion request · '+p.request,box);
        if(!room.teacher&&!p.request&&!room.locked)button('Request deletion',()=>{
          if(confirm('Ask an instructor to remove this checkpoint?'))return send('request_delete',{paper:p.paper});
        },box);
        if(room.teacher&&p.request==='pending'){
          button('Approve deletion',()=>{
            if(confirm('Permanently remove this submission and receipt? The audit record will remain.'))return send('approve_delete',{paper:p.paper});
          },box);
          button('Reject deletion',()=>send('reject_delete',{paper:p.paper}),box);
        }
        button('Download receipt',()=>downloadFile('receipt-'+p.paper+'.json',JSON.stringify({
          paper:p.paper,stage:p.stage,revision:p.revision,submitted:new Date(p.stamp*1000).toISOString(),actor:p.actor
        },null,2)),box);
      }
      el('p',p.report,box);
      if(p.classMatch!=null)el('strong',p.classMatch+'% match to other class finals',box);
      const earlier=room.papers.filter(x=>x.uid===p.uid&&x.stamp<=p.stamp&&x!==p&&x.stage!=='final');
      if(p.stage==='final'&&earlier.length){
        const history=el('details','',box);el('summary','Writing profile across checkpoints',history);
        for(const old of earlier){
          el('pre',old.stage+' → final · '+percent(compare(p.body,[old.body]).score)+' self-overlap\n'+contrast(old.body,p.body,$('lang').value),history);
        }
      }
      const details=el('details','',box);
      el('summary','Read checkpoint',details);el('pre',p.body,details);
      button('Open in editor',()=>{
        if($('s').value&&!confirm('Replace the text in the editor?'))return;
        $('s').value=p.body;$('s').dispatchEvent(new Event('input'));$('s').focus();
      },box);
      if(room.teacher&&p.stage==='final'&&!room.policy.released){
        el('p',p.marks+' reviews saved'+(p.mine?' · you graded this paper':''),box);
        button('Grade final',()=>{
          if(ClarityReview.freeze(p.body)){
            selected=p.uid;$('feedback').value='';$('studio').scrollIntoView();
          }
        },box);
        button((hold?'Save independent review for ':'Return grade to ')+p.uid,()=>{
          const review=ClarityReview.value();
          if(selected!==p.uid||review.text!==p.body||!review.grade)throw Error('Choose Grade final for this student and score all four criteria.');
          if(confirm((hold?'Hold for release · ':'Return ')+review.grade+'/100, notes and any recording for '+p.uid+(room.gradebook&&!hold?' and sync score to the LMS?':'?')))
            return send('grade',{uid:p.uid,review});
        },box);
      }
    }
    for(const g of room.grades){
      const r=JSON.parse(g.payload);
      button('Read feedback · '+(room.teacher?g.uid+' · ':'')+r.grade+'/100',()=>{selected=null;openReview(r);});
      if(r.reviews)r.reviews.forEach((v,i)=>button(g.uid+' · Review '+(i+1)+' · '+v.grade+'/100',()=>{selected=null;openReview(v);}));
      if(room.teacher&&room.gradebook&&!g.synced)button('Retry grade sync for '+g.uid,()=>send('sync',{uid:g.uid}));
    }
    if(room.assigned){
      el('h3','Anonymous peer review');
      el('pre',room.assigned);
      const strength=field(p.strength),question=field(p.question),revision=field(p.revision);
      button('Send review once',()=>send('respond',{strength:strength.value,question:question.value,revision:revision.value}));
    }
    for(const response of room.received||[]){
      el('h3','Feedback from a peer');
      for(const [label,value] of Object.entries(response))el('p',p[label]+' — '+value);
    }
  }
  send('view').catch(e=>el('p',e.message));
})();
