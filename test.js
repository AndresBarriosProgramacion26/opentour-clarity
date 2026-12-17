const assert=require('node:assert/strict');const {compare}=require('./checker');assert.equal(compare('one two three four five',['one two three four five']).score,100);assert.equal(compare('one two three four five',['a b c d e']).score,0);assert.equal(compare('one two three four five six',['one two three four five']).matched,5);assert.equal(compare('ONE two, three four five',['one two three four five']).score,100);assert.equal(compare('', ['one']).score,0);assert.equal(compare('one two three four five',['one two','three four five']).score,0);

const phrase = 'one two three four five';
assert.equal(compare(phrase,[phrase,phrase]).matched,5);
assert.equal(compare('first “'+phrase+'” last',[phrase],3,true).total,2);
assert.equal(compare('first “'+phrase+'” last',['first last'],2,true).matched,0);
assert.equal(compare(phrase,[phrase],3).sources[0].bigram,100);
assert.equal(compare('మంచి తెలుగు భాష',['మంచి తెలుగు భాష'],3).score,100);
assert.equal(compare('एक दो तीन',['एक दो तीन'],3).total,3);
assert.deepEqual(compare('Ａ b c',['a b c'],3).spans,[[0,5]]);
assert.throws(()=>compare('',[],0),RangeError);
console.log('14 tests passed');
