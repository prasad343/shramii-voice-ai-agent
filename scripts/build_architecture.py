from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
import json, math
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/Architecture_and_Integration.pdf"
W,H=792,612
for n,f in [("Body","DejaVuSans.ttf"),("Bold","DejaVuSans-Bold.ttf")]:
    pdfmetrics.registerFont(TTFont(n,"/usr/share/fonts/truetype/dejavu/"+f))
pdfmetrics.registerFontFamily("Body",normal="Body",bold="Bold")
c=canvas.Canvas(str(OUT),pagesize=(W,H))
c.setTitle("ServiceFlow | architecture, integration and verified results");c.setAuthor("Prasad Patil")
ink="#183942";teal="#097D6F";light="#E7F4F2";muted="#617982";line="#D8E3E4";amber="#A56218";amberbg="#FFF2DE";paper="#F5F8F8"
def col(x):return HexColor(x)
def text(x,y,s,size=10,font="Body",color=ink):
    c.setFillColor(col(color));c.setFont(font,size);c.drawString(x,H-y,s)
def rect(x,y,w,h,fill,stroke=None,r=9):
    c.setFillColor(col(fill));c.setStrokeColor(col(stroke or fill));c.roundRect(x,H-y-h,w,h,r,fill=1,stroke=bool(stroke))
def para(x,y,w,s,size=10,leading=14,color=ink,maxh=None):
    p=Paragraph(s,ParagraphStyle("p",fontName="Body",fontSize=size,leading=leading,textColor=col(color),spaceAfter=0))
    _,h=p.wrap(w,500)
    if maxh and h>maxh:raise ValueError((s,h,maxh))
    p.drawOn(c,x,H-y-h);return h
def node(x,y,w,h,title,body,fill=light,stroke="#B9DCD6"):
    rect(x,y,w,h,fill,stroke);text(x+11,y+19,title,11,"Bold");para(x+11,y+26,w-22,body,9,12,muted,maxh=h-28)
def arrow(x1,y1,x2,y2,color=teal):
    c.setStrokeColor(col(color));c.setFillColor(col(color));c.setLineWidth(1.65);c.line(x1,H-y1,x2,H-y2)
    a=math.atan2(y2-y1,x2-x1);p=c.beginPath();p.moveTo(x2,H-y2)
    for d in [2.65,-2.65]:
        qx=x2+7*math.cos(a+d);qy=y2+7*math.sin(a+d);p.lineTo(qx,H-qy)
    p.close();c.drawPath(p,fill=1,stroke=0)
def header(num,section,title,subtitle):
    c.setFillColor(col(paper));c.rect(0,0,W,H,fill=1,stroke=0)
    rect(0,0,W,11,teal,r=0)
    text(32,32,"SERVICEFLOW  /  SHRAMII AI/ML INTERNSHIP",9,"Bold",teal)
    text(32,67,title,25,"Bold")
    text(32,86,subtitle,10,"Body",muted)
    c.setStrokeColor(col(line));c.line(32,H-99,760,H-99)
    text(32,590,"PRASAD PATIL   /   VOICE AI AGENT   /   MOCK DATA ONLY",8,"Bold",muted)
    text(708,590,f"{section}  {num}/3",8,"Bold",muted)
def block(x,y,w,h,title,body):
    rect(x,y,w,h,"#FFFFFF",line)
    text(x+12,y+19,title,10,"Bold",teal)
    para(x+12,y+27,w-24,body,9,12,ink,maxh=h-28)
# Page 1
header(1,"FLOW","Agent flow","Stateful LangGraph routing, structured extraction, policy-driven scheduling and audit evidence")
node(36,120,205,68,"1  Calling agent","DTMF simulation; save every attempt in SQL.")
node(291,120,205,68,"2  Detail agent","Hindi / English reply; Pydantic schema, LangChain and FAQ RAG.")
node(546,120,205,68,"3  Decision agent","Rules and transaction; verify requested technician slot.")
arrow(241,154,291,154);arrow(496,154,546,154)
text(246,139,"1 / 3",9,"Bold",teal)
# bypass line
c.setStrokeColor(col(muted));c.setLineWidth(1.4);c.line(138,H-188,138,H-220);c.line(138,H-220,570,H-220);arrow(570,220,570,188,muted)
rect(243,205,260,23,paper,r=3);text(250,220,"2 / invalid / no answer / opt-out",10,"Bold",muted)
node(36,252,205,70,"Detail-agent RAG","4 source-tagged bilingual FAQ documents; repair quote absent.","#FFFFFF",line)
node(291,252,205,70,"Human handoff","Unclear, urgent, full slot or opt-out. HOLD blocks dispatch.",amberbg,"#F0CD9B")
node(546,252,205,70,"Audit persistence","SQL outcome; Mongo transcript, extracted JSON and decision reason.")
# decision branches from right
arrow(648,188,648,252);c.setStrokeColor(col(amber));c.line(648,H-235,393,H-235);arrow(393,235,393,252,amber)
arrow(496,287,546,287,amber)
text(47,244,"Retrieves exact facts",8,"Bold",muted)
node(546,374,205,70,"Waitlist after batch","Only compatible released seats; FIFO priority, unique capacity key.")
arrow(648,322,648,374)
block(36,374,236,100,"State and conditional edges","State holds call response, conversation, details, retrieved IDs, human flag and graph path. Cancel and failed keypad events bypass extraction.")
block(291,374,205,100,"Safety policy","Opt-out overrides booking intent; hazards and ambiguous slots are escalated. Explicit unavailability frees the original seat.")
rect(36,500,715,48,"#173D46",r=9)
text(50,519,"RUN OUTPUT",9,"Bold","#A3E6D8");para(50,525,680,"10 original decisions + 2 waitlist assignments. 7 reservations on HOLD; 3 visits dispatch-ready. No live calls.",10,13,"#FFFFFF")
c.showPage()
# Page 2
header(2,"DESIGN","Booking-platform integration","Design only: proposed API contracts and failure handling for the existing booking platform")
node(36,115,163,73,"Booking platform","GET booked visits; consent and versioned appointment data.","#FFFFFF",line)
node(235,115,163,73,"Telephony adapter","POST /calls; provider callbacks and speech/DTMF events.","#FFFFFF",line)
node(434,115,163,73,"Event ingress","POST /webhooks/call-events; validate signature and event ID.","#FFFFFF",line)
node(635,115,120,73,"Agent graph","Queue execution; state, policy and trace.")
arrow(199,151,235,151);arrow(398,151,434,151);arrow(597,151,635,151)
node(36,218,223,80,"PostgreSQL","customers, visits, technicians, waiting_list, call_responses, schedule, decisions.",light)
node(284,218,223,80,"MongoDB","agent_decisions: transcript, extracted JSON, source IDs, reason and human flag.",light)
node(532,218,223,80,"Human / notification","POST /human-cases; urgent flag; consent-aware status notification.",amberbg,"#F0CD9B")
c.setStrokeColor(col(teal));c.line(695,H-188,695,H-201);c.line(147,H-201,695,H-201)
for x in (147,395,643):arrow(x,201,x,218)
block(36,320,351,99,"API and reservation contract","GET /availability?date=&amp;slot= before decision. POST /visits/{id}/decision with action, preferred slot, expected version and idempotency key. Return 409 on stale or full slot; keep original HOLD.")
block(404,320,351,99,"Database consistency","Transaction + unique (technician_id, service_date, slot) and unique visit_id. Add webhook_events and outbox with unique event IDs; idempotent Mongo consumer and reconciliation.")
block(36,431,351,105,"Failure and escalation","Retry only transient 5xx/timeouts with exponential backoff. Dead-letter unknown/failed events, notify operator, and hold uncertain appointments. No further automated calls after opt-out.")
block(404,431,351,105,"Privacy and observability","Validate webhook signatures, authenticate APIs, encrypt real PII and enforce retention. Log correlation IDs, redacted transcript metadata, LangSmith traces and human outcome. Mock data only for the assignment.")
c.showPage()
# Page 3
header(3,"RESULTS","Verified assignment results","Actual PostgreSQL 16.2 / MongoDB 7.0.14 execution, using deterministic mock extraction")
r=json.loads((ROOT/"evidence/live_run/run_result.json").read_text(encoding="utf-8"))
for i,(num,label) in enumerate([("8/8","Mandatory cases"),("18/18","Automated tests"),("2","Waitlist assignments"),("8","Human review cases")]):
    x=36+i*181
    rect(x,114,170,58,"#FFFFFF",line);text(x+11,141,num,22,"Bold",teal);text(x+11,157,label,9,"Body",muted)
headers=["CASE","BEHAVIOUR","DECISION","RATIONALE"]
xs=[42,87,258,385]
rect(36,187,720,24,"#173D46",r=5)
for x,h in zip(xs,headers):text(x,203,h,9,"Bold","#FFFFFF")
short=[
"Invalid key logged; retry prompt, no dispatch.","Null response saved; no dispatch.",
"Later unavailability overrides confirm; release slot.","Ambiguous time stays null; request clarification.",
"All 3 technicians busy; original reservation retained.","Urgent hazard escalated; no normal dispatch.",
"No verified repair quote; no invented cost.","DNC flag persisted; hold for human follow-up.",
"Explicit cancellation frees slot.","Complete Hindi details; original slot confirmed."]
for i,res in enumerate(r["results"]):
    y=212+i*29
    if i%2==0:rect(36,y,720,28,"#FFFFFF",r=3)
    text(43,y+17,f"{i+1:02}",9,"Bold",teal)
    text(87,y+17,res["title"],9,"Bold")
    text(258,y+17,res["action"],8.6,"Bold",amber if res["human_required"] else teal)
    para(385,y+6,356,short[i],8.9,11,ink,maxh=22)
block(36,511,351,50,"PostgreSQL verified","Duplicate slot insert rejected and rolled back; DNC persisted.")
block(404,511,351,50,"MongoDB verified","12 saved documents; real human_required query matched 8.")
c.showPage();c.save()
print(OUT)
