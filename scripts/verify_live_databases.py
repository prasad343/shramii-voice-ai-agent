"""Run PostgreSQL and MongoDB adapter integration checks against supplied local services."""
import json,os,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from pymongo import MongoClient
from repair_agent.runner import run_batch,write_json
from repair_agent.storage import SCHEDULE_SQL,HUMAN_QUERY

root=Path(os.environ.get("EVIDENCE_DIR","runs/live-"+uuid.uuid4().hex[:8]))
r=run_batch(root,date=os.getenv("DEMO_DATE","2026-12-28"),mode="mock",database_url=os.environ["DATABASE_URL"],mongo_uri=os.environ["MONGODB_URI"])
assert all(x["passed"] for x in r["results"])
with psycopg.connect(os.environ["DATABASE_URL"],autocommit=True,row_factory=dict_row) as c:
    c.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(r["sql_schema"])))
    pg_version=c.execute("SELECT version() AS version").fetchone()["version"]
    rows=c.execute(SCHEDULE_SQL.replace("?","%s"),(r["service_date"],)).fetchall()
    assert rows==r["schedule"]
    dnc=c.execute("SELECT do_not_call FROM customers WHERE id='C08'").fetchone()["do_not_call"]
    assert dnc==1
    rejected=False
    try:
        with c.transaction():
            c.execute("INSERT INTO visits VALUES (%s,%s,%s,%s,%s)",("V99","C14",r["service_date"],"BOOKED","Test"))
            c.execute("INSERT INTO schedule VALUES (%s,%s,%s,%s,%s)",("T1",r["service_date"],"09:00-11:00","V99","BOOKED"))
    except psycopg.errors.UniqueViolation:rejected=True
    assert rejected and c.execute("SELECT count(*) AS n FROM visits WHERE id='V99'").fetchone()["n"]==0
m=MongoClient(os.environ["MONGODB_URI"],serverSelectionTimeoutMS=5000)
coll=m[r["mongo_database"]]["agent_decisions"]
human=list(coll.find(HUMAN_QUERY))
assert len(human)==8 and coll.count_documents({})==12
sample=coll.find_one({"_id":"V06"})
assert sample["extracted_json"]["urgency"] and sample["human_required"]
report={"postgres_version":pg_version,"mongo_version":m.server_info()["version"],"sql_query":SCHEDULE_SQL.replace("?","%s"),"schedule_rows":rows,"duplicate_slot_rejected":rejected,"opt_out_persisted":bool(dnc),"mongo_query":HUMAN_QUERY,"mongo_document_count":coll.count_documents({}),"mongo_human_case_count":len(human),"mongo_saved_document":sample,"required_cases_passed":sum(x["passed"] for x in r["results"][:8]),"additional_cases_passed":sum(x["passed"] for x in r["results"][8:])}
write_json(root/"database_verification.json",report)
print(json.dumps({k:v for k,v in report.items() if k not in ["schedule_rows","mongo_saved_document"]},indent=2))
