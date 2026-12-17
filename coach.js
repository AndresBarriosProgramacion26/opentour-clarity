function advice(text) {
  const notes=[];
  const add=(pattern,note)=>{const m=pattern.exec(text);if(m)notes.push(note+' → '+m[0].slice(0,70));};
  add(/\b([a-z]+)\s+\1\b/i,'Check this repeated word');
  add(/\b(?:they|we|you) (?:is|was|has)\b|\b(?:she|he|it) (?:are|have)\b/i,'Check subject and verb agreement');
  add(/\b(?:teh|recieve|seperate|definately|occured)\b/i,'Check spelling');
  add(/\s+[,;!?]/,'Remove space before punctuation');
  add(/(?:\S+ +){35}[^.!?\n]+/,'Consider a shorter sentence');
  for (const m of text.matchAll(/“[^”]{12,}”|"[^"]{12,}"/g)) {
    const near=text.slice(Math.max(0,m.index-60),m.index+m[0].length+75);
    if(!/\[\d+\]|\b(?:19|20)\d\d\b|\bp+p?\.\s*\d/.test(near)) {
      notes.push('Check attribution for '+m[0].slice(0,60));break;
    }
  }
  if(/\b(?:19|20)\d\d\)|\[\d+\]/.test(text)&&!/^\s*(references|bibliography|works cited)\s*:?\s*$/im.test(text))
    notes.push('Check for a missing reference list.');
  return notes;
}
function profile(text,lang) {
  const list=tokens(text,lang);
  const sentences=text.split(/[.!?。！？]+/u).filter(x=>x.trim()).length||1;
  return [list.length/sentences,list.reduce((sum,x)=>sum+Array.from(x.word).length,0)/(list.length||1),list.length];
}
function contrast(a,b,lang,old={},current={}) {
  const x=profile(a,lang),y=profile(b,lang),notes=[];
  if(Math.min(x[2],y[2])<50) notes.push('Use at least 50 words per sample for style comparison.');
  else ['Words per sentence','Characters per word'].forEach((label,i)=>{
    notes.push(label+' '+x[i].toFixed(1)+' → '+y[i].toFixed(1)+(Math.abs(y[i]-x[i])/x[i]>=0.35?' (change ≥35%)':''));
  });
  for(const field of ['author','editor','creator','created','modified']) {
    if(old[field]&&current[field]&&old[field]!==current[field])
      notes.push(field+' changed from '+old[field]+' to '+current[field]);
  }
  notes.push('Templates, topics, translation and shared devices can explain differences. These observations cannot establish cheating.');
  return notes.join('\n');
}
if(typeof module!=='undefined') module.exports={advice,contrast};
