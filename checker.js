function tokens(text) {
  return Array.from(text.matchAll(/[\p{L}\p{N}][\p{L}\p{M}\p{N}]*/gu), m => ({
    word: m[0].normalize('NFKC').toLowerCase(),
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

function compare(text, refs, n=5, excludeQuotes=false) {
  if (!Number.isInteger(n) || n < 1) throw RangeError('Invalid phrase length');
  const list = tokens(text), covered = new Set(), spans = [];
  if (excludeQuotes) {
    let i = 0;
    for (const m of text.matchAll(/"[^"]*"|“[^”]*”/gu)) {
      while (i < list.length && list[i].start < m.index+m[0].length) {
        list[i].skip = list[i].start >= m.index;
        i++;
      }
    }
  }
  const total = list.filter(t => !t.skip).length;
  const vocab = phrases(list,1), pairs = phrases(list,2);
  const sources = refs.map(ref => {
    const words = tokens(ref), keys = phrases(words,n), hits = new Set();
    for (let i=0; i+n<=list.length; i++) {
      const part = list.slice(i,i+n);
      if (part.some(t=>t.skip) || !keys.has(part.map(t=>t.word).join(' '))) continue;
      for (let j=i; j<i+n; j++) { hits.add(j); covered.add(j); }
    }
    return {exact:100*hits.size/(total||1), vocabulary:overlap(vocab,phrases(words,1)),
      bigram:overlap(pairs,phrases(words,2))};
  });
  for (let i=0; i<list.length; i++) {
    if (!covered.has(i)) continue;
    const start = list[i].start;
    while (covered.has(i+1)) i++;
    spans.push([start,list[i].end]);
  }
  return {score:100*covered.size/(total||1), total, matched:covered.size,
    excluded:list.length-total, spans, sources, n, excludeQuotes};
}
if (typeof module !== 'undefined') module.exports = { compare, tokens };
