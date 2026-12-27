"""Relational schedule invariants and document audit persistence."""
import json, sqlite3, uuid, os
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone
from .models import SLOTS
DATA=Path(__file__).resolve().parents[1]/"data"
SEED=json.loads((DATA/"seed.json").read_text(encoding="utf-8"))
SCHEDULE_SQL="""SELECT s.technician_id, t.name AS technician, s.service_date, s.slot,
 s.visit_id, c.name AS customer, s.status FROM schedule s
 JOIN technicians t ON t.id=s.technician_id JOIN visits v ON v.id=s.visit_id
 JOIN customers c ON c.id=v.customer_id WHERE s.service_date=?
 ORDER BY s.technician_id,s.slot"""
HUMAN_QUERY={"human_required":True}

class RelationalStore:
    def __init__(self, folder:Path, date:str, database_url=None):
        self.date=date
        self.folder=folder
        self.postgres=bool(database_url)
        self.schema=None
        if self.postgres:
            import psycopg
            from psycopg.rows import dict_row
            from psycopg import sql
            self.conn=psycopg.connect(database_url,autocommit=True,row_factory=dict_row,connect_timeout=5,client_encoding="UTF8")
            self.schema="demo_"+uuid.uuid4().hex
            self.conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(self.schema)))
            self.conn.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(self.schema)))
        else:
            self.conn=sqlite3.connect(folder/"schedule.sqlite3",isolation_level=None,check_same_thread=False)
            self.conn.row_factory=sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys=ON")
        for stmt in (DATA/"schema.sql").read_text(encoding="utf-8").split(";"):
            if stmt.strip():self.conn.execute(stmt)
        self.seed()
    @property
    def mode(self):return "PostgreSQL" if self.postgres else "SQLite simulation"
    def execute(self,query,params=()):
        return self.conn.execute(query.replace("?","%s") if self.postgres else query,params)
    def all(self,query,params=()):
        return [dict(r) for r in self.execute(query,params).fetchall()]
    def one(self,query,params=()):
        row=self.execute(query,params).fetchone()
        return dict(row) if row else None
    @contextmanager
    def transaction(self):
        if self.postgres:
            with self.conn.transaction():
                # Serialize one dispatch date. Unique constraints are the final safety net.
                self.conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",(self.schema+":"+self.date,))
                yield
        else:
            self.conn.execute("BEGIN IMMEDIATE")
            try:
                yield
            except BaseException:
                self.conn.rollback();raise
            else:self.conn.commit()
    def seed(self):
        with self.transaction():
            for t in SEED["technicians"]:
                self.execute("INSERT INTO technicians VALUES (?,?)",(t["id"],t["name"]))
            for v in SEED["visits"]:
                self.execute("INSERT INTO customers (id,name,language) VALUES (?,?,?)",(v["customer"],v["name"],v["language"]))
                self.execute("INSERT INTO visits VALUES (?,?,?,?,?)",(v["id"],v["customer"],self.date,"BOOKED",v["appliance"]))
                self.execute("INSERT INTO schedule VALUES (?,?,?,?,?)",(v["tech"],self.date,v["slot"],v["id"],"BOOKED"))
            for w in SEED["waitlist"]:
                self.execute("INSERT INTO customers (id,name,language) VALUES (?,?,?)",(w["customer"],w["name"],w["language"]))
                self.execute("INSERT INTO waiting_list VALUES (?,?,?,?,?)",(w["id"],w["customer"],w["slot"],w["priority"],"WAITING"))
    def visit(self,vid):
        v=self.one("""SELECT v.*,c.name,c.language,c.do_not_call,s.technician_id,s.slot
          FROM visits v JOIN customers c ON c.id=v.customer_id
          LEFT JOIN schedule s ON v.id=s.visit_id WHERE v.id=?""",(vid,))
        if not v:raise ValueError("Unknown visit")
        return v
    def record_call(self,vid,attempt,raw,code):
        with self.transaction():
            self.execute("""INSERT INTO call_responses VALUES (?,?,?,?,?,?)
                ON CONFLICT (visit_id,attempt) DO NOTHING""",
                (f"{vid}:{attempt}",vid,attempt,raw,code,datetime.now(timezone.utc).isoformat()))
    def decide(self,vid,action,reason,details,human):
        """Target slots reserved transactionally; if full, never release original."""
        with self.transaction():
            prior=self.one("SELECT * FROM decisions WHERE visit_id=?",(vid,))
            if prior:return prior["action"],prior["reason"],bool(prior["human_required"])
            v=self.visit(vid)
            if action=="OPT_OUT_HOLD":
                self.execute("UPDATE customers SET do_not_call=1 WHERE id=?",(v["customer_id"],))
            if action in ("RELEASE","RELEASE_HUMAN"):
                self.execute("DELETE FROM schedule WHERE visit_id=?",(vid,))
                self.execute("UPDATE visits SET status=? WHERE id=?",("CANCELLED" if action=="RELEASE" else "UNAVAILABLE",vid))
            elif action=="CONFIRM_OR_MOVE":
                target=details["preferred_slot"]
                if v["slot"]==target:
                    action="CONFIRMED";reason="Complete details; original technician slot confirmed."
                else:
                    tech=self.one("""SELECT t.id FROM technicians t
                      WHERE NOT EXISTS (SELECT 1 FROM schedule s WHERE s.technician_id=t.id AND s.service_date=? AND s.slot=?)
                      ORDER BY t.id LIMIT 1""",(self.date,target))
                    if tech:
                        # One atomic update, constrained by unique technician/date/slot.
                        self.execute("UPDATE schedule SET technician_id=?,slot=?,status='CONFIRMED' WHERE visit_id=?",(tech["id"],target,vid))
                        action="RESCHEDULED";reason=f"Requested {target} available; visit moved atomically."
                    else:
                        action="HUMAN_HOLD";human=True;reason=f"All technicians occupied at {target}; keep original reservation on hold."
                status="HOLD" if human else "CONFIRMED"
                self.execute("UPDATE schedule SET status=? WHERE visit_id=?",(status,vid))
                self.execute("UPDATE visits SET status=? WHERE id=?",(status,vid))
            else:
                self.execute("UPDATE schedule SET status='HOLD' WHERE visit_id=?",(vid,))
                self.execute("UPDATE visits SET status='HOLD' WHERE id=?",(vid,))
            self.execute("INSERT INTO decisions VALUES (?,?,?,?,?)",(vid,action,reason,int(human),json.dumps(details,ensure_ascii=False)))
        return action,reason,human
    def fill_waitlist(self):
        """Only released original slots; initial empty capacity is not silently promised."""
        assigned=[]
        with self.transaction():
            for original in SEED["visits"]:
                tech,slot=original["tech"],original["slot"]
                if self.one("SELECT 1 AS occupied FROM schedule WHERE technician_id=? AND service_date=? AND slot=?",(tech,self.date,slot)):continue
                w=self.one("SELECT * FROM waiting_list WHERE status='WAITING' AND requested_slot=? ORDER BY priority LIMIT 1",(slot,))
                if not w:continue
                vid="WAIT-"+w["id"]
                self.execute("INSERT INTO visits VALUES (?,?,?,?,?)",(vid,w["customer_id"],self.date,"WAITLIST_ASSIGNED","Inspection"))
                self.execute("INSERT INTO schedule VALUES (?,?,?,?,?)",(tech,self.date,slot,vid,"WAITLIST_ASSIGNED"))
                self.execute("UPDATE waiting_list SET status='ASSIGNED' WHERE id=?",(w["id"],))
                assigned.append({"visit_id":vid,"waiting_id":w["id"],"technician_id":tech,"slot":slot,"reason":"Earliest compatible pre-authorized mock waiting-list request."})
        return assigned
    def schedule(self):return self.all(SCHEDULE_SQL,(self.date,))
    def responses(self):return self.all("SELECT * FROM call_responses ORDER BY visit_id,attempt")
    def waiting(self):return self.all("SELECT w.*,c.name FROM waiting_list w JOIN customers c ON w.customer_id=c.id ORDER BY priority")
    def close(self):self.conn.close()

class DocumentStore:
    """Same document shape/query in JSON local mode, PyMongo live mode, or mongomock tests."""
    def __init__(self,folder:Path,mongo_uri=None,mongo_client=None,namespace=None):
        self.folder=folder
        self.records={}
        self.collection=None
        self.client=None
        self.mode="JSON document simulation"
        if mongo_uri or mongo_client is not None:
            if mongo_client is None:
                from pymongo import MongoClient
                self.client=MongoClient(mongo_uri,serverSelectionTimeoutMS=5000)
                self.client.admin.command("ping")
                self.mode="MongoDB"
            else:
                self.client=mongo_client
                self.mode="MongoDB adapter test (mongomock)"
            self.collection=self.client[namespace or "repair_demo_"+uuid.uuid4().hex]["agent_decisions"]
            self.collection.create_index("human_required")
    def save(self,doc):
        doc=dict(doc); self.records[doc["_id"]]=doc
        if self.collection is not None:self.collection.replace_one({"_id":doc["_id"]},doc,upsert=True)
        self.flush()
    def flush(self):
        # Export alongside database records; atomic replacement avoids partial JSON.
        path=self.folder/"mongo_documents.json"
        temp=path.with_suffix(".tmp")
        temp.write_text(json.dumps(list(self.records.values()),ensure_ascii=False,indent=2),encoding="utf-8")
        temp.replace(path)
    def human_cases(self):
        if self.collection is not None:return list(self.collection.find(HUMAN_QUERY))
        return [r for r in self.records.values() if r["human_required"]]
