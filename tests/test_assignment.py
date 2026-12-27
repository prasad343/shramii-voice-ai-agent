import json,sqlite3
from pathlib import Path
import pytest
from repair_agent.runner import run_batch,scenarios
from repair_agent.extraction import extract,retrieve_faq
from repair_agent.models import Details
from repair_agent.storage import DATA,RelationalStore

@pytest.fixture(scope="module")
def batch(tmp_path_factory):
    return run_batch(tmp_path_factory.mktemp("batch"),date="2026-12-28",mode="mock",database_url="",mongo_uri="")

@pytest.mark.parametrize("case_number",range(1,9))
def test_eight_required_cases(batch,case_number):
    expected=scenarios()[case_number-1]
    actual=batch["results"][case_number-1]
    assert actual["passed"] and actual["action"]==expected.expected_action
    assert actual["call_response"]==expected.expected
    if case_number==1:assert batch["call_responses"][0]["raw_response"]=="7"
    if case_number==2:assert batch["call_responses"][1]["raw_response"] is None
    if case_number==3:assert all(s["visit_id"]!="V03" for s in batch["schedule"])
    if case_number==4:assert actual["details"]["preferred_slot"] is None
    if case_number==5:assert next(s for s in batch["schedule"] if s["visit_id"]=="V05")["slot"]=="09:00-11:00"
    if case_number==6:assert actual["details"]["urgency"]
    if case_number==7:assert actual["retrieved_faq"]==[] and "no invented price" in actual["reason"]
    if case_number==8:assert actual["details"]["do_not_call"]

def test_seed_and_waitlist(batch):
    assert len(batch["before"])==10 and len(batch["waitlist"])==4
    assert len(batch["waitlist_assignments"])==2
    assert [w["waiting_id"] for w in batch["waitlist_assignments"]]==["W01","W02"]
    assert len(batch["human_cases"])==8
    assert len(batch["call_responses"])==10
    assert sum(s["status"]=="HOLD" for s in batch["schedule"])==7
    assert sum(s["status"] in ("CONFIRMED","WAITLIST_ASSIGNED") for s in batch["schedule"])==3

def test_no_double_booking(batch):
    keys=[(x["technician_id"],x["service_date"],x["slot"]) for x in batch["schedule"]]
    assert len(keys)==len(set(keys))
    assert len({x["visit_id"] for x in batch["schedule"]})==len(keys)

def test_database_constraint(tmp_path):
    s=RelationalStore(tmp_path,"2026-12-28",database_url="")
    with pytest.raises(sqlite3.IntegrityError):
        with s.transaction():
            s.execute("INSERT INTO visits VALUES (?,?,?,?,?)",("V99","C14",s.date,"BOOKED","Test"))
            s.execute("INSERT INTO schedule VALUES (?,?,?,?,?)",("T1",s.date,"09:00-11:00","V99","BOOKED"))
    assert s.one("SELECT * FROM visits WHERE id=?",("V99",)) is None
    s.close()

def test_hindi_and_schema(batch):
    d=Details.model_validate(batch["results"][-1]["details"])
    assert d.language=="hi" and d.landmark and d.preferred_slot=="11:00-13:00"
    assert batch["results"][-1]["action"]=="CONFIRMED"

def test_known_and_unknown_faq():
    answer,ids=retrieve_faq("What is the inspection fee?","en")
    assert "299" in answer and ids==["FAQ-02"]
    assert retrieve_faq("How much will the repair cost?","en")== (None,[])
    assert retrieve_faq("जांच शुल्क क्या है?","hi")[1]==["FAQ-02"]

def test_reschedule_available(tmp_path):
    s=scenarios()[4].model_copy(update={"turns":["Issue: washer leaking; Landmark: City Mall; Slot: 14:00-16:00"],"expected_action":"RESCHEDULED"})
    r=run_batch(tmp_path,[s],date="2026-12-28",mode="mock",database_url="",mongo_uri="")
    assert r["results"][0]["passed"]
    assert next(x for x in r["schedule"] if x["visit_id"]=="V05")["technician_id"]=="T3"

def test_retry_recorded(tmp_path):
    s=scenarios()[0].model_copy(update={"retry_key":"2","expected":"CANCEL","expected_action":"RELEASE"})
    r=run_batch(tmp_path,[s],date="2026-12-28",mode="mock",database_url="",mongo_uri="")
    assert r["results"][0]["passed"] and [x["response_code"] for x in r["call_responses"]]==["WRONG_KEY","CANCEL"]

def test_optout_at_keypad(tmp_path):
    s=scenarios()[0].model_copy(update={"key":"Do not call me again","expected":"OPT_OUT","expected_action":"OPT_OUT_HOLD"})
    r=run_batch(tmp_path,[s],date="2026-12-28",mode="mock",database_url="",mongo_uri="")
    assert r["results"][0]["passed"]
    with sqlite3.connect(tmp_path/"schedule.sqlite3") as c:assert c.execute("SELECT do_not_call FROM customers WHERE id='C01'").fetchone()[0]==1

def test_controlled_fault(tmp_path):
    s=scenarios()[-1].model_copy(update={"id":"controlled-failure","inject_fault":True})
    r=run_batch(tmp_path,[s],date="2026-12-28",mode="mock",database_url="",mongo_uri="")
    assert r["results"][0]["human_required"] and r["results"][0]["error"]=="RuntimeError"
    trace=json.loads((tmp_path/"controlled-failure_trace.json").read_text(encoding="utf-8"))
    assert trace["status"]=="failed" and any(e["event"]=="chain_error" for e in trace["callback_events"])

def test_training_jsonl():
    rows=[json.loads(l) for l in (DATA/"training_examples.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows)==10
    assert any(Details.model_validate(x["output"]).language=="hi" for x in rows)
    assert all(Details.model_validate(x["output"])==extract([x["input"]]) for x in rows)
