"""Create and optionally share one successful and one controlled failed LangSmith trace.

Only fictional data is sent. No key is stored, printed, or bundled.
Usage: LANGSMITH_API_KEY=... python scripts/share_traces.py --publish
"""
import argparse,os,sys,uuid,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from langsmith import Client,tracing_context
from repair_agent.runner import run_batch,scenarios

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--publish",action="store_true",help="Create public share links for these mock traces")
    args=p.parse_args()
    if not os.getenv("LANGSMITH_API_KEY"):
        raise SystemExit("Set LANGSMITH_API_KEY in your shell first. No hosted links were generated.")
    project=os.getenv("LANGSMITH_PROJECT","shramii-voice-ai")
    client=Client()
    run_root=Path("runs")/("langsmith-"+uuid.uuid4().hex[:8])
    ok=scenarios()[-1].model_copy(update={"id":"trace-success","title":"Hindi confirmation succeeds"})
    bad=scenarios()[-1].model_copy(update={"id":"trace-failed","title":"Controlled provider timeout","inject_fault":True})
    ids={sc.id:uuid.uuid4() for sc in (ok,bad)}
    with tracing_context(enabled=True,project_name=project,client=client):
        run_batch(run_root/"success",[ok],mode="mock",database_url="",mongo_uri="",run_ids=ids)
        run_batch(run_root/"failed",[bad],mode="mock",database_url="",mongo_uri="",run_ids=ids)
    client.flush()
    records={}
    for label,sc in [("successful",ok),("failed",bad)]:
        rid=ids[sc.id]
        for attempt in range(12):
            try:
                run=client.read_run(rid)
                if run.end_time:break
            except Exception:
                if attempt==11:raise
            time.sleep(1)
        if not run.end_time: raise RuntimeError(f"Trace {rid} did not finish")
        if bool(run.error)!=(label=="failed"):raise RuntimeError(f"Unexpected trace outcome: {label}")
        link=client.share_run(rid) if args.publish else None
        records[label]={"run_id":str(rid),"error":bool(run.error),"share_url":link}
    out=run_root/"langsmith_links.json"
    out.write_text(json.dumps(records,indent=2),encoding="utf-8")
    print(json.dumps(records,indent=2));print("Saved",out)
if __name__=="__main__":main()
