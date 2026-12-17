const $ = id => document.getElementById(id);
let report, references = [];
function reset(message='Run a new comparison to update your report.') {
  report = null;
  $('detail').textContent = message;
  $('score').textContent = '—';
  $('bar').value = 0;
  $('sources').replaceChildren();
  $('passages').replaceChildren();
  $('save').disabled = true;
}
for (const key of ['s','r','quotes','length']) $(key).oninput = () => reset();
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
      if (id==='rf') references = await Promise.all(files.map(f=>f.text()));
    } catch {
      if (id==='rf') references = [];
      $(id).value = '';
      reset('Cannot read file. Please select a text file.');
    } finally {
      $('check').disabled = $('sf').disabled = $('rf').disabled = false;
    }
  };
}
const percent = x => x.toFixed(1)+'%';
$('check').onclick = () => {
  const s = $('s').value, n = Number($('length').value);
  const refs = [...$('r').value.split(/^---[ \t]*\r?$/m),...references].filter(x=>x.trim());
  reset();
  if (!refs.some(x=>tokens(x).length>=n)) return reset('Add a reference with at least '+n+' words.');
  const result = compare(s,refs,n,$('quotes').checked);
  if (result.total<n) return reset('Use at least '+n+' eligible words in your draft.');
  $('score').textContent = percent(result.score);
  $('bar').value = result.score;
  $('detail').textContent = result.matched+' of '+result.total+' eligible words matched. '+result.excluded+' excluded.';
  result.sources.forEach((item,i)=>{
    const row = document.createElement('p');
    row.textContent = 'Source '+(i+1)+' · Exact '+percent(item.exact)+' · Vocabulary '+percent(item.vocabulary)+' · Word pairs '+percent(item.bigram);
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
  report = {...result,submission:s};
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
