import assert from "node:assert/strict";
import {packet,validate,review} from "../web/teacher.mjs";
const session={id:"s1",quality:true,discomfort:"none",condition:{exercise:"sustain",target:220,device:"private"},observed:{medianHz:220,error:0,iqr:20,voiced:.9}};
const p={settings:{enabled:true},sessions:[session]};
const a=packet(p,"s1","student_1");assert.equal(a.metrics.error,0);assert.ok(!JSON.stringify(a).includes("private"));
assert.deepEqual(validate(a),a);assert.equal(review(a,"建议回听").note,"建议回听");
assert.throws(()=>validate({...a,metrics:{...a.metrics,voiced:2}}));
assert.throws(()=>packet(p,"s1","real name"));
