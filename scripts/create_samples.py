"""Regenerate illustrative bilingual JSONL examples; labels are deterministic, not trained."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from repair_agent.extraction import deterministic_extract
examples=[
"Fridge not cooling; Landmark: Metro Gate 2; Slot: 09:00-11:00",
"Issue: washing machine leaking; Landmark: Lake Road; Slot: 14:00-16:00",
"समस्या: फ्रिज ठंडा नहीं कर रहा; पहचान: स्कूल के पास; समय: 09:00-11:00",
"समस्या: वॉशिंग मशीन पानी नहीं निकाल रही; पहचान: सिटी मॉल; समय: 11:00-13:00",
"Issue: AC not working; Landmark: River Park; Come sometime after lunch, maybe",
"Actually, I will not be home",
"Microwave has a burning smell; Landmark: Green Park; Slot: 16:00-18:00",
"Do not call me again",
"How much will the repair cost?",
"समस्या: मशीन नहीं चल रही; पहचान: बस स्टैंड; समय: 14:00-16:00"
]
out=Path(__file__).resolve().parents[1]/"data"/"training_examples.jsonl"
out.write_text("\n".join(json.dumps({"input":x,"output":deterministic_extract(x).model_dump()},ensure_ascii=False) for x in examples)+"\n",encoding="utf-8")
print(out)
