const EMPTY = {
  observed_at: new Date().toISOString(),
  mode: "cloudflare_edge_read_only",
  source_sync: "awaiting_authenticated_backend_sync",
  devices: { total: 0, online: 0, offline: 0 },
  tasks: { recent_count: 0, by_status: {}, active_count: 0 },
  events: { recent_count: 0 },
  capabilities: { count: 0, installed: [] },
  limitations: [
    "Cloudflare awareness storage is connected.",
    "The JARVIS Python control plane has not yet been deployed or linked.",
    "No device or task data is fabricated; counts remain zero until an authenticated source publishes a snapshot."
  ]
};
function json(data,status=200){return Response.json(data,{status,headers:{"cache-control":"no-store","x-content-type-options":"nosniff"}})}
function cleanSnapshot(input){
  const n=(v)=>Number.isInteger(v)&&v>=0&&v<=100000?v:0;
  const statuses={};
  if(input.tasks?.by_status&&typeof input.tasks.by_status==="object"){
    for(const [k,v] of Object.entries(input.tasks.by_status).slice(0,12)){
      if(/^[a-z_]{1,32}$/.test(k)) statuses[k]=n(v);
    }
  }
  const installed=Array.isArray(input.capabilities?.installed)
    ? input.capabilities.installed.filter(x=>typeof x==="string"&&x.length<=100).slice(0,80):[];
  return {
    observed_at: new Date().toISOString(),
    mode:"cloudflare_edge_read_only",
    source_sync:"connected",
    devices:{total:n(input.devices?.total),online:n(input.devices?.online),offline:n(input.devices?.offline)},
    tasks:{recent_count:n(input.tasks?.recent_count),by_status:statuses,active_count:n(input.tasks?.active_count)},
    events:{recent_count:n(input.events?.recent_count)},
    capabilities:{count:installed.length,installed},
  };
}
export default {
 async fetch(request,env){
  const url=new URL(request.url);
  if(request.method==="OPTIONS") return new Response(null,{status:204,headers:{"access-control-allow-origin":url.origin,"access-control-allow-methods":"GET,POST,OPTIONS","access-control-allow-headers":"content-type,authorization","vary":"Origin"}});
  if(url.pathname==="/"||url.pathname==="/index.html") return Response.redirect("https://jarvis-ai-core-hko1.onrender.com/admin",302);
  if(url.pathname==="/health"&&request.method==="GET"){
    const snapshot=await env.JARVIS_AWARENESS.get("snapshot","json");
    return json({status:"online",assistant:"JARVIS",version:"cloudflare-awareness-1.0",backend:"cloudflare_edge",source_sync:snapshot?.source_sync||"pending"});
  }
  if(url.pathname==="/system/awareness"&&request.method==="GET"){
    const snapshot=await env.JARVIS_AWARENESS.get("snapshot","json");
    return json(snapshot||EMPTY);
  }
  if(url.pathname==="/devices"&&request.method==="GET"){
    const s=await env.JARVIS_AWARENESS.get("snapshot","json")||EMPTY;
    return json({count:s.devices.total,devices:[],inventory_visibility:"aggregate_only"});
  }
  if(url.pathname==="/capabilities"&&request.method==="GET"){
    const s=await env.JARVIS_AWARENESS.get("snapshot","json")||EMPTY;
    return json({installed_adapters:s.capabilities.installed||[],available:[],planned_adapters:[],source_sync:s.source_sync});
  }
  if(url.pathname==="/tasks"&&request.method==="GET") return json({tasks:[]});
  if(url.pathname==="/api/awareness/snapshot"&&request.method==="POST"){
    if(!env.JARVIS_AWARENESS_INGEST_TOKEN) return json({error:"Authenticated backend sync is not configured"},503);
    const auth=request.headers.get("authorization")||"";
    if(auth!=="Bearer "+env.JARVIS_AWARENESS_INGEST_TOKEN) return json({error:"Unauthorized"},401);
    const length=Number(request.headers.get("content-length")||0);
    if(length>16384) return json({error:"Snapshot too large"},413);
    let body;try{body=await request.json()}catch{return json({error:"Invalid JSON"},400)}
    if(!body||typeof body!=="object"||Array.isArray(body)) return json({error:"Invalid snapshot"},400);
    const safe=cleanSnapshot(body);
    await env.JARVIS_AWARENESS.put("snapshot",JSON.stringify(safe),{expirationTtl:86400});
    return json({accepted:true,observed_at:safe.observed_at});
  }
  return new Response("Not found",{status:404});
 }
};