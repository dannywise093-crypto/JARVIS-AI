const PAGE = "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n<meta name=\"theme-color\" content=\"#07111f\"><title>J.A.R.V.I.S — Command Interface</title>\n<style>\n:root{color-scheme:dark;--bg:#07111f;--panel:#0d1b2b;--line:#1c3850;--cyan:#52d8ee;--muted:#8ba5b8;--text:#e8f4fa;--green:#63e6ad}\n*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 50% -15%,#12344b 0,transparent 55%),var(--bg);color:var(--text);font:15px/1.5 system-ui, sans-serif}\nheader{display:flex;align-items:center;justify-content:space-between;padding:18px clamp(16px,4vw,48px);border-bottom:1px solid var(--line);position:sticky;top:0;background:#07111feF;backdrop-filter:blur(14px);z-index:2}\n.brand{display:flex;align-items:center;gap:12px;letter-spacing:.16em;font-weight:800}.orb{width:36px;height:36px;border:2px solid var(--cyan);border-radius:50%;box-shadow:0 0 18px #52d8ee66,inset 0 0 12px #52d8ee44;position:relative}.orb:after{content:\"\";position:absolute;inset:8px;border-radius:50%;background:var(--cyan);box-shadow:0 0 15px var(--cyan)}\n.status{font-size:12px;color:var(--muted);display:flex;gap:8px;align-items:center}.dot{width:8px;height:8px;border-radius:50%;background:#8797a5}.dot.on{background:var(--green);box-shadow:0 0 10px var(--green)}\nmain{max-width:1120px;margin:auto;padding:30px 18px 60px}.hero{text-align:center;padding:34px 10px 28px}.eyebrow{color:var(--cyan);letter-spacing:.22em;font-size:11px;font-weight:700}.hero h1{font-size:clamp(28px,6vw,48px);letter-spacing:.08em;margin:8px 0}.hero p{color:var(--muted);margin:0}\n.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:20px 0}.card{background:linear-gradient(145deg,#102337,#0a1726);border:1px solid var(--line);border-radius:16px;padding:18px;min-width:0}.card h2{font-size:13px;letter-spacing:.12em;color:var(--cyan);margin:0 0 12px}.metric{font-size:21px;font-weight:700}.sub{font-size:12px;color:var(--muted);margin-top:4px}\n.panel{background:#0a1827;border:1px solid var(--line);border-radius:18px;padding:18px;margin-top:16px}.panel-head{display:flex;align-items:center;justify-content:space-between;gap:12px}.panel h2{font-size:14px;letter-spacing:.12em;color:var(--cyan);margin:0}\nbutton{background:linear-gradient(135deg,#1c8299,#14556e);border:1px solid #48c8df;color:white;border-radius:10px;padding:11px 15px;font-weight:650;cursor:pointer}button:disabled{opacity:.5;cursor:not-allowed}button.secondary{background:#102437;border-color:var(--line);color:var(--text)}\n\n.list{color:var(--muted);font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere;max-height:180px;overflow:auto}.notice{color:#d4c28b;font-size:12px;margin-top:14px}\n@media(max-width:720px){.grid{grid-template-columns:1fr}.hero{padding-top:26px}.card{padding:15px}header{padding:14px 16px}}\n</style></head>\n<body>\n<header><div class=\"brand\"><span class=\"orb\"></span><span>J.A.R.V.I.S</span></div><div class=\"status\"><span class=\"dot\" id=\"dot\"></span><span id=\"connection\">CONNECTING</span></div></header>\n<main>\n<section class=\"hero\"><div class=\"eyebrow\">UNIVERSAL SYSTEM INTERFACE</div><h1>COMMAND CENTER</h1><p>One interface. Connected systems. Controlled operations.</p></section>\n<section class=\"grid\">\n<div class=\"card\"><h2>CORE STATUS</h2><div class=\"metric\" id=\"core\">Checking…</div><div class=\"sub\" id=\"version\">API connection</div></div>\n<div class=\"card\"><h2>CONNECTED DEVICES</h2><div class=\"metric\" id=\"deviceCount\">—</div><div class=\"sub\">Explicitly paired devices</div></div>\n<div class=\"card\"><h2>ACTIVE TASKS</h2><div class=\"metric\" id=\"taskCount\">—</div><div class=\"sub\">Recent system activity</div></div>\n</section>\n<section class=\"panel\"><div class=\"panel-head\"><h2>VOICE CONVERSATION</h2><button class=\"secondary\" type=\"button\" id=\"refresh\">Refresh status</button></div>\n<div class=\"metric\" id=\"voiceState\">VOICE ENGINE NOT CONNECTED</div><div class=\"sub\">JARVIS conversation will use microphone input and spoken audio responses. Text chat is not offered.</div>\n<div class=\"notice\">Voice capture, speech recognition, speech synthesis and playback adapters are still under development. This dashboard does not activate the microphone or simulate a working voice assistant. Device actions remain permission-scoped and require authorization.</div></section>\n<section class=\"grid\">\n<div class=\"card\"><h2>SYSTEM AWARENESS</h2><div class=\"list\" id=\"awareness\">Waiting for backend…</div></div>\n<div class=\"card\"><h2>DEVICE INVENTORY</h2><div class=\"list\" id=\"devices\">Waiting for backend…</div></div>\n<div class=\"card\"><h2>CAPABILITIES</h2><div class=\"list\" id=\"capabilities\">Waiting for backend…</div></div>\n</section>\n</main>\n<script>\nconst $=id=>document.getElementById(id);\nasync function api(path,options={}){const r=await fetch(path,{...options,headers:{'Content-Type':'application/json',...(options.headers||{})}});const data=await r.json().catch(()=>({detail:r.statusText}));if(!r.ok)throw new Error(data.detail||'Request failed');return data}\nfunction addMessage(who,text){const el=document.createElement('div');el.className='msg '+who;el.textContent=text;$('chatlog').appendChild(el);$('chatlog').scrollTop=$('chatlog').scrollHeight}\nasync function refresh(){let h;try{h=await api('/health');$('dot').className='dot on';$('connection').textContent=h.source_sync==='connected'?'JARVIS · LIVE AWARENESS':'JARVIS · AWARENESS SYNC PENDING';$('core').textContent='ONLINE';$('version').textContent='Awareness source: '+(h.source_sync||'pending')}catch(e){$('dot').className='dot';$('connection').textContent='EDGE UNAVAILABLE';$('core').textContent='OFFLINE';$('version').textContent=e.message;$('awareness').textContent='Awareness service unavailable.';return}const jobs=[['/system/awareness','awareness',v=>JSON.stringify(v,null,2)],['/devices','devices',v=>JSON.stringify(v.devices||[],null,2)],['/capabilities','capabilities',v=>'Installed: '+JSON.stringify(v.installed_adapters||[])+'\\nAvailable: '+(v.available||[]).join(', ')],['/tasks?limit=10','taskCount',v=>String(Array.isArray(v.tasks)?v.tasks.length:0)]];await Promise.all(jobs.map(async([path,id,format])=>{try{const v=await api(path);$(id).textContent=format(v);if(id==='devices')$('deviceCount').textContent=v.count??v.devices?.length??0}catch(e){$(id).textContent='Unavailable: '+e.message}}));if(h.source_sync!=='connected')$('awareness').textContent='SOURCE SYNC PENDING\\n'+$('awareness').textContent}$('refresh').addEventListener('click',refresh);\nrefresh();setInterval(refresh,20000);\n</script></body></html>";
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
  if(url.pathname==="/"||url.pathname==="/index.html") return new Response(PAGE,{headers:{"content-type":"text/html; charset=utf-8","cache-control":"no-store","x-content-type-options":"nosniff","referrer-policy":"no-referrer","content-security-policy":"default-src 'self'; connect-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data:"}});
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