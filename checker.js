function tokens(text, language='en') {
  const norm = word => word.normalize('NFKC').toLocaleLowerCase(language);
  const result = [];
  if (typeof Intl.Segmenter === 'function') {
    const segmenter = new Intl.Segmenter(language, {granularity:'word'});
    for (const {segment,index,isWordLike} of segmenter.segment(text)) {
      if (isWordLike) result.push({word:norm(segment), start:index, end:index+segment.length});
    }
    return result;
  }
  return Array.from(text.matchAll(/[\p{L}\p{N}][\p{L}\p{M}\p{N}]*/gu), m => ({
    word: norm(m[0]),
    start: m.index, end: m.index + m[0].length
  }));
}

function phrases(list, n) {
  const set = new Set();
  for (let i = 0; i+n <= list.length; i++) {
    const chunk = list.slice(i, i+n);
    if (!chunk.some(t => t.skip)) set.add(chunk.map(t => t.word).join(' '));
  }
  return set;
}

function overlap(a,b) {
  let common = 0;
  for (const key of a) if (b.has(key)) common++;
  return 100 * common / (a.size + b.size - common || 1);
}

function compare(text, refs, n=5, excludeQuotes=false, language='en', bibliography=false, filters={}) {
  if (!Number.isInteger(n) || n < 1) throw RangeError('Invalid phrase length');
  const list = tokens(text,language), covered = new Set(), spans = [], attribution = [];
  if (excludeQuotes) {
    let i = 0;
    for (const m of text.matchAll(/"[^"]*"|“[^”]*”|«[^»]*»|「[^」]*」|『[^』]*』/gu)) {
      while (i < list.length && list[i].start < m.index+m[0].length) {
        list[i].skip = list[i].start >= m.index;
        i++;
      }
    }
  }
  if (bibliography) {
    const start = text.search(/^[ \t]*(?:#{1,6}\s*)?(references|bibliography|works cited|sources cited|referencias|bibliographie|参考文献|संदर्भ|المراجع)\s*[:：]?[ \t]*\r?$/imu);
    if (start>=0) for (const t of list) if(t.start>=start) t.skip=true;
  }
  if(filters.abstract){
    const m=/^[ \t]*(?:#{1,6}\s*)?abstract\b.*?(?=\r?\n[ \t]*\r?\n|^[ \t]*(?:#{1,6}\s*)?introduction\b|(?![\s\S]))/ims.exec(text);
    if(m)for(const t of list)if(t.start>=m.index&&t.start<m.index+m[0].length)t.skip=true;
  }
  const prompt=filters.template?.trim();
  if(prompt){
    let pos=0;
    for(let at=text.indexOf(prompt);at>=0;at=text.indexOf(prompt,at+prompt.length)){
      while(pos<list.length&&list[pos].start<at+prompt.length){
        if(list[pos].start>=at&&list[pos].end<=at+prompt.length)list[pos].skip=true;
        pos++;
      }
    }
  }
  const origin=list.map(()=>[]);
  const total = list.filter(t => !t.skip).length;
  const vocab = phrases(list,1), pairs = phrases(list,2);
  const sources = refs.map((ref,id) => {
    const words = tokens(ref,language), keys = phrases(words,n), hits = new Set();
    for (let i=0; i+n<=list.length; i++) {
      const part = list.slice(i,i+n);
      if (part.some(t=>t.skip) || !keys.has(part.map(t=>t.word).join(' '))) continue;
      for (let j=i; j<i+n; j++) { hits.add(j); covered.add(j); }
    }
    for (const index of hits) origin[index].push(id);
    return {exact:100*hits.size/(total||1), vocabulary:overlap(vocab,phrases(words,1)),
      bigram:overlap(pairs,phrases(words,2))};
  });
  for (let i=0; i<list.length; i++) {
    if (!covered.has(i)) continue;
    const start = list[i].start;
    while (covered.has(i+1) && origin[i].join()===origin[i+1].join()) i++;
    attribution.push(origin[i]);
    spans.push([start,list[i].end]);
  }
  return {score:100*covered.size/(total||1), total, matched:covered.size,
    excluded:list.length-total, spans, attribution, bibliography, sources, language, n, excludeQuotes};
}
if (typeof module !== 'undefined') module.exports = { compare, tokens };
