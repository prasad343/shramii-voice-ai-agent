"""Actual LangGraph orchestration with explicit policy routing and human handoff."""
import os
from langgraph.graph import StateGraph, START, END
from .models import State, Details
from .extraction import extract, guardrails, retrieve_faq

CALL_PROMPT="Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule."
DETAIL_PROMPT="Please tell me the appliance problem, a nearby address landmark, and your preferred two-hour slot."
HI_CALL="कल की विजिट पक्की करने के लिए 1, रद्द करने के लिए 2, और समय बदलने के लिए 3 दबाएं।"
HI_DETAIL="कृपया उपकरण की समस्या, नजदीकी पहचान और अपना पसंदीदा दो घंटे का समय बताएं।"
VALID={"1":"CONFIRM","2":"CANCEL","3":"RESCHEDULE"}

def message(role,text):return {"role":role,"text":text}
def key_code(raw):
    if raw is None or not str(raw).strip():return "NO_ANSWER"
    if guardrails(str(raw))["dnc"]:return "OPT_OUT"
    return VALID.get(str(raw).strip(),"WRONG_KEY")

def build_graph(sql_store,doc_store,mode="mock"):
    def calling_agent(s:State):
        sc=s["scenario"];v=s["visit"];hi=v["language"]=="hi"
        path=s["path"]+["calling_agent"]
        if v["do_not_call"]:
            return {"call_response":"OPT_OUT","transcript":[message("system","Suppressed: do-not-call already set.")],"path":path}
        transcript=[message("agent",HI_CALL if hi else CALL_PROMPT)]
        raw=sc.get("key");code=key_code(raw)
        sql_store.record_call(v["id"],1,raw,code)
        transcript.append(message("customer",raw if raw is not None else "[No answer]"))
        if code=="WRONG_KEY":
            transcript.append(message("agent","Invalid option. Please press 1, 2 or 3."))
            if sc.get("retry_key") is not None:
                raw=sc["retry_key"];code=key_code(raw)
                sql_store.record_call(v["id"],2,raw,code)
                transcript.append(message("customer",raw))
        replies={"CONFIRM":"Thank you. I will collect your visit details.","CANCEL":"Your cancellation request is recorded.","RESCHEDULE":"I'll check available time windows.","NO_ANSWER":"No answer recorded; no dispatch confirmation.","WRONG_KEY":"No valid selection; a human will review.","OPT_OUT":"I have recorded your request not to receive further calls."}
        transcript.append(message("agent",replies[code]))
        return {"call_response":code,"transcript":transcript,"path":path}

    def detail_agent(s:State):
        sc=s["scenario"];v=s["visit"]
        if sc.get("inject_fault"):raise RuntimeError("Controlled detail-provider timeout for failed trace (simulation)")
        turns=sc.get("turns",[])
        transcript=s["transcript"]+[message("agent",HI_DETAIL if v["language"]=="hi" else DETAIL_PROMPT)]
        for turn in turns:transcript.append(message("customer",turn))
        d=extract(turns,mode);answer=None;sources=[]
        if d.question and not (d.urgency or d.do_not_call or d.availability=="unavailable"):
            answer,sources=retrieve_faq(d.question,d.language)
            if answer:
                transcript.append(message("agent",f"{answer} [Source: {sources[0]}]"))
            else:
                transcript.append(message("agent","I could not find a verified answer in our FAQ. A human will follow up."))
        if d.urgency:
            transcript.append(message("agent","For safety, stop using the appliance. If there is immediate danger, contact local emergency services. I will escalate this urgently."))
        elif d.do_not_call:
            transcript.append(message("agent","Understood. We will not make further automated calls."))
        elif not all([d.appliance_problem,d.landmark,d.preferred_slot]) and not d.question and d.availability!="unavailable":
            missing=[k for k,val in {"appliance problem":d.appliance_problem,"landmark":d.landmark,"exact two-hour slot":d.preferred_slot}.items() if not val]
            transcript.append(message("agent","Could you clarify: "+", ".join(missing)+"? I won't confirm an uncertain appointment."))
        return {"details":d.model_dump(),"faq_answer":answer,"retrieved":sources,"transcript":transcript,"path":s["path"]+["detail_agent"]}

    def decision_agent(s:State):
        d=Details.model_validate(s.get("details",{}))
        code=s["call_response"];human=False
        if d.do_not_call or code=="OPT_OUT":
            action,reason,human="OPT_OUT_HOLD","Opt-out recorded; suppress automated calls and retain visit for human review.",True
        elif d.urgency:
            action,reason,human="HUMAN_HOLD","Urgent appliance hazard; stop normal dispatch and escalate to a human.",True
        elif d.availability=="unavailable":
            action,reason,human="RELEASE_HUMAN","Customer explicitly unavailable; release original slot and request human rescheduling.",True
        elif code=="CANCEL":
            action,reason="RELEASE","Explicit cancellation frees the technician slot."
        elif code in ("NO_ANSWER","WRONG_KEY"):
            action,reason,human="HUMAN_HOLD",("No answer; reserve but do not dispatch." if code=="NO_ANSWER" else "Invalid keypad response; reserve but do not dispatch."),True
        elif d.question and not s.get("retrieved"):
            action,reason,human="HUMAN_HOLD","FAQ contains no verified repair quote; no invented price; human follow-up.",True
        elif not all([d.appliance_problem,d.landmark,d.preferred_slot]):
            action,reason,human="HUMAN_HOLD","Required details incomplete or preferred time ambiguous; request clarification.",True
        else:action,reason="CONFIRM_OR_MOVE","Complete details; validate technician capacity."
        action,reason,human=sql_store.decide(s["visit"]["id"],action,reason,d.model_dump(),human)
        transcript=s["transcript"]+[message("agent",reason)]
        return {"action":action,"reason":reason,"human_required":human,"details":d.model_dump(),"transcript":transcript,"path":s["path"]+["decision_agent"]}

    def human_handoff(s:State):
        return {"path":s["path"]+["human_handoff"],"transcript":s["transcript"]+[message("system","Queued for human review. No automated dispatch on HOLD.")]}

    def persist(s:State):
        path=s["path"]+["persist"]
        doc={"_id":s["visit"]["id"],"run_id":s["run_id"],"scenario":s["scenario"]["id"],"customer_id":s["visit"]["customer_id"],
             "call_response":s["call_response"],"transcript":s["transcript"],"extracted_json":s["details"],
             "retrieved_faq":s.get("retrieved",[]),"decision":s["action"],"human_required":s["human_required"],"reason":s["reason"],"graph_path":path}
        doc_store.save(doc)
        return {"path":path}

    builder=StateGraph(State)
    for name,node in [("calling_agent",calling_agent),("detail_agent",detail_agent),("decision_agent",decision_agent),("human_handoff",human_handoff),("persist",persist)]:
        builder.add_node(name,node)
    builder.add_edge(START,"calling_agent")
    builder.add_conditional_edges("calling_agent",lambda s:"detail" if s["call_response"] in ("CONFIRM","RESCHEDULE") else "decision",{"detail":"detail_agent","decision":"decision_agent"})
    builder.add_edge("detail_agent","decision_agent")
    builder.add_conditional_edges("decision_agent",lambda s:"human" if s["human_required"] else "persist",{"human":"human_handoff","persist":"persist"})
    builder.add_edge("human_handoff","persist")
    builder.add_edge("persist",END)
    return builder.compile()
