ObjC.import('Vision'); ObjC.import('Foundation');
const K=/aadhaar|passport|\bpan card|prescription|diagnos|patient (name|id)|lab report|haemoglobin|hemoglobin|\bmri\b|ct scan|x-ray|insurance|policy no|invoice|receipt|transaction id|\butr\b|account (no|number)|ifsc|upi id|offer letter|admission|salary|payslip|boarding pass|\bpnr\b|e-ticket|\bvisa\b|vaccination certificate|password|licen[cs]e no/ig;
function run(av){const out=[];for(const p of av){try{const t=$.VNRecognizeTextRequest.alloc.init;t.recognitionLevel=0;
const h=$.VNImageRequestHandler.alloc.initWithURLOptions($.NSURL.fileURLWithPath(p),$({}));h.performRequestsError($([t]),null);
let s='';const n=t.results.count||0;for(let i=0;i<n;i++){const k=t.results.objectAtIndex(i).topCandidates(1);if(k.count)s+=ObjC.unwrap(k.objectAtIndex(0).string)+' '}
const m=[...new Set((s.match(K)||[]).map(x=>x.toLowerCase()))];out.push(p.split('/').pop()+'\t'+m.join(','))}catch(e){out.push(p.split('/').pop()+'\tERR')}}return out.join('\n')}
