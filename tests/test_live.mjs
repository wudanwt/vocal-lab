import assert from 'node:assert/strict';
import {livePitch,compare} from '../web/live.mjs';
const rate=48000;
for(const f of [110,220,440,880]){
 const x=Float32Array.from({length:4096},(_,i)=>.3*Math.sin(2*Math.PI*f*i/rate));
 assert.ok(Math.abs(livePitch(x,rate).hz-f)<3);
}
assert.equal(livePitch(new Float32Array(4096),rate).hz,null);
const a={id:"sustain",hz:220,source:"mic",error:-30,iqr:20,bad:false};
assert.deepEqual(compare(a,{...a,error:50,iqr:40}),{errorDelta:-20,iqrDelta:-20});
assert.equal(compare(a,{...a,source:"upload"}),null);
assert.equal(compare(a,{...a,bad:true}),null);
console.log("live pitch and comparison passed");
