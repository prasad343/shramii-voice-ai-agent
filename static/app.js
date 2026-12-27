const $=id=>document.getElementById(id);
const esc=x=>String(x??"").replace(/[&<>"']/g,s=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[s]));
let scenarios=[],data=null,selected="case-01",tab="transcript",busy=false;
const slots=["09:00-11:00","11:00-13:00","14:00-16:00","16:00-18:00"];
const techs=[["T1","Aarav"],["T2","Meera"],["T3","Kabir"]];
const statusLabel=s=>({BOOKED:"Booked",CONFIRMED:"Confirmed",HOLD:"Human hold",WAITLIST_ASSIGNED:"Waitlist assigned"}[s]||s);
function nav(panel){document.querySelectorAll(".panel").forEach(x=>x.classList.toggle("hidden",x.id!==panel));document.querySelectorAll("nav button").forEach(x=>x.classList.toggle("active",x.dataset.panel===panel))}
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>nav(b.dataset.panel));
function schedule(){
 const rows=data?.schedule||[];
 $("schedule").innerHTML='<table><thead><tr><th>Technician</th>'+slots.map(x=>'<th>'+x.replace(":00","").replace(":00","")+'</th>').join("")+'</tr></thead><tbody>'+techs.map(([id,name])=>'<tr><td class="tech">'+name+'<small>'+id+'</small></td>'+slots.map(slot=>{let row=rows.find(r=>r.technician_id===id&&r.slot===slot);if(!row)return '<td class="slot open">'+(data?'Available':'—')+'</td>';let k=row.status==="HOLD"?"hold":row.status==="BOOKED"?"":"ready";return '<td class="slot '+k+'"><b>'+esc(row.customer)+'</b><small>'+esc(statusLabel(row.status))+' · '+esc(row.visit_id)+'</small></td>'}).join("")+'</tr>').join("")+'</tbody></table>';
}
function pathHTML(path){return '<div class="path">'+(path||[]).map((n,i)=>(i?'→ ':'')+'<span>'+esc(n.replaceAll("_"," "))+'</span>').join("")+'</div>'}
function selectCase(id){selected=id;tab="transcript";renderCases();renderDetail();renderEvidence()}
function renderCases(){
 let list=[...scenarios];if(data?.results.some(x=>x.id==="custom"))list.push({id:"custom",case:0,title:"Custom simulation"});
 $("caselist").innerHTML=list.map(s=>{let r=data?.results.find(x=>x.id===s.id);return '<button class="case '+(selected===s.id?'active':'')+'" data-case="'+esc(s.id)+'"><span class="case-num">'+(s.case?String(s.case).padStart(2,"0"):"•")+'</span><span class="case-title">'+esc(s.title)+'</span><span class="case-tag '+(r?(r.passed?"pass":"fail"):"")+'">'+(r?(r.passed?"PASS":"REVIEW"):"READY")+'</span></button>'}).join("");
 $("caselist").querySelectorAll("button").forEach(b=>b.onclick=()=>selectCase(b.dataset.case));
}
function renderDetail(){
 const scenario=scenarios.find(x=>x.id===selected),r=data?.results.find(x=>x.id===selected);
 if(!r){$("detail").innerHTML='<div class="detail-top"><h3>'+esc(scenario?.title||"Selected case")+'</h3><span class="pill">Ready</span></div><p class="meta">'+esc(scenario?.visit_id||"")+'</p><div class="decision good"><b>Simulated customer input</b>Key: '+esc(scenario?.key??"No answer")+'<br>'+esc((scenario?.turns||[]).join(" "))+'</div><p>Run this case to see its decision and conversation.</p>';return;}
 let content=tab==="transcript"?'<div class="transcript">'+r.transcript.map(x=>'<div class="bubble '+esc(x.role)+'"><small>'+esc(x.role)+'</small>'+esc(x.text)+'</div>').join("")+'</div>':tab==="json"?'<pre>'+esc(JSON.stringify(r.details,null,2))+'</pre>':pathHTML(r.graph_path)+'<pre>Run ID: '+esc(r.run_id)+'\nFAQ citations: '+esc((r.retrieved_faq||[]).join(", ")||"none")+'</pre>';
 $("detail").innerHTML='<div class="detail-top"><h3>'+esc(r.title)+'</h3><span class="pill">'+(r.passed?"Expected behavior":"Review required")+'</span></div><p class="meta">'+esc(r.visit_id)+' · '+esc(r.call_response||"ERROR")+'</p><div class="decision '+(!r.human_required?"good":"")+'"><b>'+esc(r.action.replaceAll("_"," "))+'</b>'+esc(r.reason)+'</div><div class="tab-buttons">'+[["transcript","Transcript"],["json","Extracted JSON"],["trace","Graph trace"]].map(([k,t])=>'<button data-tab="'+k+'" class="'+(tab===k?'active':'')+'">'+t+'</button>').join("")+'</div>'+content;
 $("detail").querySelectorAll("[data-tab]").forEach(b=>b.onclick=()=>{tab=b.dataset.tab;renderDetail()});
}
function renderEvidence(){
 if(!data)return;
 $("sqlMode").textContent=data.sql_mode;$("mongoMode").textContent=data.document_mode;
 $("sqlQuery").textContent=data.schedule_query;
 $("sqlRows").innerHTML='<table class="mini-table"><thead><tr><th>Tech</th><th>Slot</th><th>Visit</th><th>Status</th></tr></thead><tbody>'+data.schedule.map(r=>'<tr><td>'+esc(r.technician_id)+'</td><td>'+esc(r.slot)+'</td><td>'+esc(r.visit_id)+'</td><td>'+esc(r.status)+'</td></tr>').join("")+'</tbody></table>';
 const d=data.documents.find(d=>d.scenario===selected)||data.human_cases[0]||data.documents[0];
 $("mongoDocument").textContent=JSON.stringify(d,null,2);
 $("mongoQuery").textContent='db.agent_decisions.find({ human_required: true })\n// '+data.human_cases.length+' matching cases';
 let r=data.results.find(x=>x.id===selected)||data.results[0];$("tracePath").innerHTML=pathHTML(r?.graph_path);$("traceId").textContent=r?'Run ID: '+r.run_id+'\nLocal evidence only until LangSmith publishing is configured.':'No trace';
}
function render(){
 if(data){$("ready").textContent=data.schedule.filter(x=>["CONFIRMED","WAITLIST_ASSIGNED"].includes(x.status)).length;$("human").textContent=data.human_cases.length;$("filled").textContent=data.waitlist_assignments.length;$("serviceDate").textContent=data.service_date+" · 4 two-hour slots per technician";let required=data.results.filter(x=>x.case>=1&&x.case<=8);$("testBadge").textContent=required.filter(x=>x.passed).length+"/"+required.length+" required cases passed";}
 schedule();renderCases();renderDetail();renderEvidence();$("runSelected").disabled=busy||selected==="custom";$("customRun").disabled=busy||selected==="custom";
}
async function run(body){
 if(busy)return;busy=true;$("notice").className="notice";$("notice").textContent="Running LangGraph agents and persisting results…";$("runAll").disabled=true;render();
 try{const res=await fetch("/api/run",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});if(!res.ok){const j=await res.json();throw Error(j.detail||"Simulation failed")}data=await res.json();if(body.custom_text!==undefined)selected="custom";else if(!data.results.some(x=>x.id===selected))selected=data.results[0].id;tab="transcript";$("notice").textContent="Completed "+data.results.length+" visit(s) · "+data.sql_mode+" · "+data.document_mode+" · "+data.model_mode+" extraction";
 }catch(e){$("notice").className="notice error";$("notice").textContent=e.message}
 finally{busy=false;$("runAll").disabled=false;render();}
}
$("runAll").onclick=()=>run({});$("runSelected").onclick=()=>run({case_id:selected});$("customRun").onclick=()=>run({case_id:selected,custom_key:$("keypad").value||null,custom_text:$("customerText").value});
$("mic").onclick=()=>{const Speech=window.SpeechRecognition||window.webkitSpeechRecognition;if(!Speech){$("notice").textContent="Speech recognition is unavailable here. Use the text field.";return;}let r=new Speech();r.lang=$("voiceLang").value;r.interimResults=false;r.onresult=e=>{$("customerText").value=e.results[0][0].transcript;$("notice").textContent="Speech transcribed. Review the text before running."};r.onerror=()=>{$("notice").textContent="Microphone or recognition unavailable. Please type the reply."};r.start()};
fetch("/api/scenarios").then(r=>r.json()).then(s=>{scenarios=s;render()}).catch(()=>{$("notice").textContent="Could not load scenarios. Restart the local server."});
