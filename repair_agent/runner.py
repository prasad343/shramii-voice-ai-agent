"""Run, trace, export and replay mock scenarios. No real calls are made."""
import argparse,json,os,uuid
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from .models import Scenario
from .storage import RelationalStore,DocumentStore,DATA,SCHEDULE_SQL,HUMAN_QUERY
from .graph import build_graph
from .tracing import LocalTrace

def scenarios():
    return [Scenario.model_validate(s) for s in json.loads((DATA/"scenarios.json").read_text(encoding="utf-8"))]
def tomorrow():
    return (datetime.now(ZoneInfo("Asia/Kolkata")).date()+timedelta(days=1)).isoformat()
def write_json(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,default=str),encoding="utf-8")
def run_batch(folder:Path, selected=None, *, date=None, mode=None, database_url=None, mongo_uri=None, mongo_client=None, trace=False, run_ids=None):
    date=date or tomorrow();folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    if (folder/'run_result.json').exists(): raise FileExistsError('Choose a fresh --out directory for each run')
    mode=mode or os.getenv("MODEL_MODE","mock")
    if mode not in ("mock","openai"):raise ValueError("MODEL_MODE must be mock or openai")
    sql=RelationalStore(folder,date,database_url if database_url is not None else os.getenv("DATABASE_URL"))
    docs=DocumentStore(folder,mongo_uri if mongo_uri is not None else os.getenv("MONGODB_URI"),mongo_client)
    graph=build_graph(sql,docs,mode)
    results=[];before=sql.schedule()
    selected=selected or scenarios()
    try:
        for sc in selected:
            sc=Scenario.model_validate(sc)
            run_id=(run_ids or {}).get(sc.id,uuid.uuid4())
            initial={"scenario":sc.model_dump(),"visit":sql.visit(sc.visit_id),"run_id":str(run_id),"transcript":[],"path":[]}
            started=datetime.now(timezone.utc).isoformat(); callback=LocalTrace()
            try:
                # LangGraph emits nested LangSmith runs when tracing is enabled.
                state=graph.invoke(initial,config={"run_name":sc.id+"-"+sc.title,"run_id":run_id,"tags":["mock-data",mode],"metadata":{"scenario":sc.id},"callbacks":[callback]})
                result={"case":sc.case,"id":sc.id,"title":sc.title,"visit_id":sc.visit_id,"run_id":str(run_id),"call_response":state["call_response"],"action":state["action"],"reason":state["reason"],"human_required":state["human_required"],"details":state["details"],"transcript":state["transcript"],"graph_path":state["path"],"retrieved_faq":state.get("retrieved",[]),"passed":(sc.expected is None or sc.expected==state["call_response"]) and (sc.expected_action is None or sc.expected_action==state["action"])}
                trace_data={"status":"completed","run_id":str(run_id),"started_at":started,"finished_at":datetime.now(timezone.utc).isoformat(),"local_only":True,"nodes":state["path"],"result":result}
            except Exception as exc:
                reason=f"Agent execution failed ({type(exc).__name__}); original slot held for human review."
                action,reason,human=sql.decide(sc.visit_id,"HUMAN_HOLD",reason,{},True)
                result={"case":sc.case,"id":sc.id,"title":sc.title,"visit_id":sc.visit_id,"run_id":str(run_id),"action":action,"reason":reason,"human_required":True,"details":{},"transcript":[{"role":"system","text":reason}],"graph_path":[],"passed":False,"error":type(exc).__name__}
                docs.save({"_id":sc.visit_id,"run_id":str(run_id),"scenario":sc.id,"customer_id":initial["visit"]["customer_id"],"call_response":"ERROR","transcript":result["transcript"],"extracted_json":{},"retrieved_faq":[],"decision":action,"human_required":True,"reason":reason,"graph_path":["exception_handler","human_handoff"]})
                trace_data={"status":"failed","run_id":str(run_id),"started_at":started,"finished_at":datetime.now(timezone.utc).isoformat(),"local_only":True,"error":str(exc),"result":result}
            trace_data["callback_events"]=callback.events
            results.append(result)
            write_json(folder/(sc.id+"_trace.json"),trace_data)
        assigned=sql.fill_waitlist()
        for entry in assigned:
            docs.save({"_id":entry["visit_id"],"run_id":"batch","scenario":"waitlist-fill","customer_id":None,"call_response":"PREAUTHORIZED_MOCK_WAITLIST","transcript":[],"extracted_json":{"preferred_slot":entry["slot"]},"retrieved_faq":[],"decision":"WAITLIST_ASSIGNED","human_required":False,"reason":entry["reason"],"graph_path":["decision_agent","waitlist_fill"]})
        result={"service_date":date,"simulation":True,"model_mode":mode,"sql_mode":sql.mode,"sql_schema":sql.schema,"document_mode":docs.mode,"mongo_database":docs.collection.database.name if docs.collection is not None else None,"before":before,"schedule":sql.schedule(),"results":results,"waitlist_assignments":assigned,"waitlist":sql.waiting(),"call_responses":sql.responses(),"human_cases":docs.human_cases(),"documents":list(docs.records.values()),"schedule_query":SCHEDULE_SQL.replace("?","%s"),"human_query":HUMAN_QUERY}
        write_json(folder/"run_result.json",result)
        return result
    finally:sql.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",default="runs/simulation")
    p.add_argument("--case",type=int,choices=range(1,11))
    p.add_argument("--date",help="ISO service date, defaults to tomorrow in India")
    p.add_argument("--fault",action="store_true",help="Controlled failed detail-node run")
    args=p.parse_args()
    selected=[scenarios()[args.case-1]] if args.case else None
    if args.fault:selected=[scenarios()[-1].model_copy(update={"id":"controlled-failure","title":"Controlled provider failure","inject_fault":True})]
    r=run_batch(Path(args.out),selected,date=args.date)
    for x in r["results"]:print(f"{x['id']}: {x['action']} | {x['reason']} | {'PASS' if x['passed'] else 'REVIEW'}")
    print(f"{r['sql_mode']} | {r['document_mode']} | {len(r['schedule'])} reserved slots, {len(r['waitlist_assignments'])} waitlist assignments; {args.out}/run_result.json")

if __name__=="__main__":main()
