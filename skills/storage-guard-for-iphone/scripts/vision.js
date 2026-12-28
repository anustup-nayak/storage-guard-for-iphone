ObjC.import('Vision'); ObjC.import('Foundation');
function run(av){const out=[];
 for(const p of av){try{
  const t=$.VNRecognizeTextRequest.alloc.init; t.recognitionLevel=1; const f=$.VNDetectFaceRectanglesRequest.alloc.init;
  const h=$.VNImageRequestHandler.alloc.initWithURLOptions($.NSURL.fileURLWithPath(p),$({}));
  h.performRequestsError($([t,f]),null);
  let n=t.results.count,c=0; for(let i=0;i<n;i++){const k=t.results.objectAtIndex(i).topCandidates(1); if(k.count) c+=ObjC.unwrap(k.objectAtIndex(0).string).length}
  let m=0; const fn=f.results.count; for(let i=0;i<fn;i++){const b=f.results.objectAtIndex(i).boundingBox; m=Math.max(m,b.size.width)}
  out.push([p.split('/').pop(),n,c,fn,+m.toFixed(3)].join('\t'))}catch(e){out.push(p.split('/').pop()+'\tERR\t'+e)}}
 return out.join('\n')}
