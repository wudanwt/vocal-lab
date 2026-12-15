// Local low-cost live pitch preview; final analysis uses server DSP.
export function livePitch(samples,rate){
 const step=Math.max(1,Math.round(rate/16000)), n=Math.floor(samples.length/step), sr=rate/step;
 const x=new Float32Array(n);let mean=0;
 for(let i=0;i<n;i++){let s=0;for(let j=0;j<step;j++)s+=samples[i*step+j];x[i]=s/step;mean+=x[i];}
 mean/=n;let e=0;for(let i=0;i<n;i++){x[i]-=mean;e+=x[i]*x[i];}
 const rms=Math.sqrt(e/n);if(rms<.003)return {hz:null,dbfs:20*Math.log10(Math.max(rms,1e-8))};
 const low=Math.max(2,Math.floor(sr/1100)),high=Math.min(n>>1,Math.ceil(sr/65)),ac=new Float32Array(high+1);
 for(let k=low-1;k<=high;k++){let ab=0,a=0,b=0;for(let i=0;i<n-k;i++){const u=x[i],v=x[i+k];ab+=u*v;a+=u*u;b+=v*v;}ac[k]=ab/Math.sqrt(Math.max(a*b,1e-12));}
 let best=0;const peaks=[];for(let k=low;k<high;k++)if(ac[k]>ac[k-1]&&ac[k]>=ac[k+1]){peaks.push(k);best=Math.max(best,ac[k]);}
 const k=peaks.find(k=>ac[k]>=Math.max(.7,.92*best));let hz=null;
 if(k){const a=ac[k-1],b=ac[k],c=ac[k+1],d=a-2*b+c;const off=Math.abs(d)>1e-8?Math.max(-.5,Math.min(.5,.5*(a-c)/d)):0;hz=sr/(k+off);}
 return {hz,dbfs:20*Math.log10(Math.max(rms,1e-8))};
}
export function compare(current,previous){
 if(!previous||!current||current.bad||previous.bad||current.source!==previous.source||current.id!==previous.id||current.hz!==previous.hz)return null;
 if(![current.error,previous.error,current.iqr,previous.iqr].every(Number.isFinite))return null;
 return {errorDelta:Math.abs(current.error)-Math.abs(previous.error),iqrDelta:current.iqr-previous.iqr};
}
