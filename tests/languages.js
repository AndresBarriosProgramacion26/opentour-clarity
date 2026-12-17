const assert = require('node:assert/strict');
const {tokens,compare} = require('../checker');
const {languages,translated,aiLanguages} = require('../languages');
assert.equal(new Set(languages).size,184);
assert.equal(new Set(translated).size,68);
assert.equal(new Set(aiLanguages).size,9);
for (const lang of languages) {
  new Intl.DisplayNames(['en'],{type:'language'}).of(lang);
  const sample = 'A B C D E';
  assert.equal(compare(sample,[sample],5,false,lang).matched,5);
}
const examples = {
  en:'The library is open today', hi:'आज हम किताब पढ़ रहे हैं', te:'మనం కలిసి కొత్త పుస్తకం చదువుదాం',
  ar:'هذا الكتاب مفيد لكل الطلاب', zh:'今天我们一起去图书馆看书', ja:'今日は図書館で本を読みます',
  th:'วันนี้เราไปห้องสมุดเพื่ออ่านหนังสือ', tr:'İSTANBUL kitap okumak için güzel',
  nl:'De bibliotheek is vandaag open', de:'Die Bibliothek ist heute geöffnet',
  el:'Η βιβλιοθήκη είναι ανοιχτή σήμερα', fr:'Nous lisons un livre ici', es:'La biblioteca está abierta hoy'
};
for(const [lang,sample] of Object.entries(examples)) {
  const result=compare(sample,[sample],3,false,lang);
  assert.equal(result.score,100,lang);
  assert.equal(compare(sample,['xyz abc def'],3,false,lang).score,0);
  assert.equal(sample.slice(...result.spans[0]),sample);
}
assert.equal(tokens('İSTANBUL','tr')[0].word,'istanbul');
assert.equal(compare('「今日は図書館で本を読みます」',['今日は図書館で本を読みます'],3,true,'ja').total,0);
console.log('184 locale smoke checks and 13 native-language fixtures passed');
