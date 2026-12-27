"""Compose a 180-second narrated walkthrough from verified live UI screenshots."""
import subprocess, json, tempfile, textwrap
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent/"output/shramii/Shramii_Voice_AI_Agent_Demo.mp4"
SCREENS=ROOT/"evidence/screens"
SCENES=[
("01_ready",12,"Voice AI Agent","10 bookings · 3 technicians · 4 waitlisted","A text simulation with optional browser speech. No real calls.","Service Flow is a voice AI agent simulation for a repair service. Ten bookings, three technicians and four waitlisted customers are handled by a stateful agent graph. All data is fictional."),
("02_schedule",19,"The dispatch result","8 of 8 mandatory scenarios passed","3 ready visits · 7 HOLD reservations · 2 waitlist assignments.","I run all ten visits using the real PostgreSQL and MongoDB adapters. Three slots are ready for dispatch: one original confirmation and two compatible waiting list assignments. Seven reserved slots remain on human hold; they are not dispatched. Two initially empty slots remain available."),
("03_invalid",12,"01 · Invalid key","Customer presses 7","Wrong key saved; retry prompt; human hold if no valid choice.","The calling agent saves every attempt. Pressing seven triggers a retry prompt. With no valid selection the case is held for human review, rather than assuming confirmation."),
("04_no_answer",11,"02 · No answer","No response","A null response is persisted; original reservation remains HOLD.","An unanswered call is a recorded null response, not a confirmation. The technician reservation remains on hold, so no automated dispatch happens."),
("05_unavailable",14,"03 · Changed intent","“Actually, I will not be home”","Latest explicit unavailability releases the slot and creates a handoff.","The customer first presses one, then says they will not be home. Later explicit availability overrides the original keypad choice. The seat is released, and a human handles the rescheduling follow up."),
("06_vague",12,"04 · Ambiguous time","“Come sometime after lunch, maybe”","Preferred time stays null; clarification and human review.","For vague timing, the detail agent keeps the preferred slot null. The system does not infer a two hour window from the words after lunch, maybe."),
("07_full",14,"05 · Capacity conflict","Requested 11:00–13:00","All three technicians occupied. Original reservation retained.","The requested eleven to thirteen window is occupied for all three technicians. The decision agent checks capacity in a database transaction, keeps the old reservation, and routes the conflict to human review."),
("08_urgent",13,"06 · Urgent hazard","Burning smell from microwave","Flag urgency; stop use and route to human; no normal dispatch.","A burning smell is detected as an urgent hazard. The agent advises stopping use, escalates the case to a human, and prevents an ordinary automated dispatch."),
("09_unknown",13,"07 · Unknown cost","“How much will the repair cost?”","FAQ has inspection fee only. No invented repair quote.","The retrieval agent consults a short source tagged FAQ and price list. The final repair price is absent, so it refuses to invent an answer and sends the case to a human."),
("10_optout",13,"08 · Do not call","“Do not call me again”","Consent flag persisted; no repeat automated calls.","Opt out is separate from cancellation. The customer consent flag is persisted in PostgreSQL and further automated calls are suppressed. The visit is held for appropriate human review."),
("12_json",16,"Bilingual structured data","Hindi confirmation · V10","Pydantic-validated issue, landmark, exact slot and policy flags.","The detail agent accepts Hindi and English. This Hindi example extracts the appliance issue, landmark and exact preferred slot into a validated schema. The original appointment is confirmed. Ten bilingual training samples are included, with no model training."),
("13_database",16,"Database evidence","PostgreSQL 16.2 + MongoDB 7.0.14","Duplicate-slot insert rejected; 12 docs; 8 human-query matches.","PostgreSQL holds customers, visits, capacity, and responses. A unique technician, date and slot key rejected a deliberate duplicate insert. MongoDB stores twelve nested audit documents. The human required query returned eight matches in the live database."),
("14_flow",15,"Graph & next steps","LangGraph · LangChain · LangSmith","18 automated tests passed. Integration design and trace publisher included.","The graph conditionally connects calling, detail, decision, human handoff and persistence. Eighteen automated tests pass. The integration design covers signed webhooks and safe retries. Local trace evidence is included; hosted Lang Smith sharing requires an account key.")
]
assert sum(s[1] for s in SCENES)==180
fontdir=Path("/usr/share/fonts/truetype/dejavu")
def font(n,b=False):return ImageFont.truetype(str(fontdir/("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf")),n)
def wrap(draw,text,f,maxw):
    out=[];line=""
    for word in text.split():
        test=(line+" "+word).strip()
        if draw.textlength(test,font=f)>maxw and line:out.append(line);line=word
        else:line=test
    if line:out.append(line)
    return out
def lines(draw,x,y,value,f,maxw,color,leading):
    for line in wrap(draw,value,f,maxw):
        draw.text((x,y),line,font=f,fill=color);y+=leading
    return y
def call(cmd):subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def duration(path):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(path)]))
OUT.parent.mkdir(parents=True,exist_ok=True)
script=["# Three-minute narrated demo","Captured from live mock UI using PostgreSQL and MongoDB. Narration is synthesized; no actual customer phone audio.\n"]
with tempfile.TemporaryDirectory(prefix="shramii-demo-") as tmp:
    tmp=Path(tmp);clips=[];elapsed=0
    for i,(screen,seconds,title,sub,summary,narration) in enumerate(SCENES,1):
        im=Image.new("RGB",(1920,1080),"#102D35");d=ImageDraw.Draw(im)
        d.rounded_rectangle((25,85,1439,979),radius=18,fill="#F0F5F5")
        screenshot=Image.open(SCREENS/(screen+".png")).convert("RGB");screenshot.thumbnail((1404,878),Image.Resampling.LANCZOS)
        im.paste(screenshot,(30+(1404-screenshot.width)//2,93+(878-screenshot.height)//2))
        d.text((30,20),"SERVICEFLOW",font=font(29,True),fill="#93E3D4")
        d.text((305,26),"SHRAMII  /  AI/ML INTERNSHIP ASSIGNMENT",font=font(18,True),fill="#C0D4D7")
        d.text((1550,24),"PRASAD PATIL",font=font(21,True),fill="#FFFFFF")
        d.rounded_rectangle((1460,85,1890,979),radius=18,fill="#193E47")
        d.text((1490,118),f"DEMO  {i:02d}/{len(SCENES):02d}",font=font(18,True),fill="#80DDC9")
        y=lines(d,1490,165,title,font(36,True),365,"#FFFFFF",46)+23
        y=lines(d,1490,y,sub,font(24,True),365,"#9FE6D7",32)+28
        d.line((1490,y,1858,y),fill="#4F6971",width=2);y+=25
        y=lines(d,1490,y,summary,font(24),365,"#E6F0F1",34)+30
        d.text((1490,y),"NARRATION",font=font(15,True),fill="#80DDC9");y+=30
        y=lines(d,1490,y,narration,font(18),365,"#D4E3E5",25)
        if y>950:raise ValueError((title,y))
        d.text((32,1000),"ACTUAL EXECUTED UI  •  MOCK CUSTOMERS ONLY  •  NO REAL PHONE CALLS",font=font(18,True),fill="#CADEE0")
        d.text((1760,1001),f"{elapsed//60:02d}:{elapsed%60:02d}",font=font(24,True),fill="#93E3D4")
        d.rounded_rectangle((30,1043,1890,1053),radius=5,fill="#36565D")
        d.rounded_rectangle((30,1043,30+int(1860*(elapsed+seconds)/180),1053),radius=5,fill="#1BA994")
        frame=tmp/f"{i:02d}.png";im.save(frame)
        speech=tmp/f"{i:02d}.txt";speech.write_text(narration,encoding="utf-8")
        wav=tmp/f"{i:02d}.wav";call(["ffmpeg","-y","-f","lavfi","-i",f"flite=textfile={speech}:voice=slt",str(wav)])
        rawdur=duration(wav);tempo=max(1,rawdur/(seconds-.65))
        if tempo>1.5:print("Fast narration",title,rawdur,seconds,flush=True)
        clip=tmp/f"{i:02d}.mp4"
        call(["ffmpeg","-y","-loop","1","-framerate","12","-i",str(frame),"-i",str(wav),"-t",str(seconds),"-af",f"atempo={tempo:.5f},apad,atrim=duration={seconds}","-c:v","libx264","-preset","ultrafast","-crf","22","-pix_fmt","yuv420p","-r","12","-threads","2","-c:a","aac","-ar","48000","-b:a","96k",str(clip)])
        clips.append(clip);script.append(f"## {elapsed//60:02d}:{elapsed%60:02d} - {title}\n\n{narration}\n");elapsed+=seconds
        print(f"Scene {i}: {seconds}s, voice {rawdur:.1f}s",flush=True)
    concat=tmp/"concat.txt";concat.write_text("\n".join(f"file '{p}'" for p in clips),encoding="utf-8")
    call(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-t","180","-c","copy","-movflags","+faststart",str(OUT)])
(ROOT/"docs/DEMO_SCRIPT.md").write_text("\n".join(script),encoding="utf-8")
print(OUT,duration(OUT),flush=True)
