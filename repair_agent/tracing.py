"""Local callback evidence from actual LangChain/LangGraph executions."""
from datetime import datetime,timezone
from langchain_core.callbacks import BaseCallbackHandler

class LocalTrace(BaseCallbackHandler):
    def __init__(self): self.events=[]
    def _event(self,kind,run_id,parent_run_id=None,**kw):
        self.events.append({"event":kind,"run_id":str(run_id),"parent_run_id":str(parent_run_id) if parent_run_id else None,
                            "time":datetime.now(timezone.utc).isoformat(),**kw})
    def on_chain_start(self,serialized,inputs,*,run_id,parent_run_id=None,**kwargs):
        self._event("chain_start",run_id,parent_run_id,name=kwargs.get("name") or (serialized or {}).get("name","chain"))
    def on_chain_end(self,outputs,*,run_id,parent_run_id=None,**kwargs):
        self._event("chain_end",run_id,parent_run_id)
    def on_chain_error(self,error,*,run_id,parent_run_id=None,**kwargs):
        self._event("chain_error",run_id,parent_run_id,error=type(error).__name__,message=str(error))
    def on_retriever_start(self,serialized,query,*,run_id,parent_run_id=None,**kwargs):
        self._event("retriever_start",run_id,parent_run_id,name=kwargs.get("name","faq_retrieval"),query=query)
    def on_retriever_end(self,documents,*,run_id,parent_run_id=None,**kwargs):
        self._event("retriever_end",run_id,parent_run_id,document_ids=[d.metadata.get("id") for d in documents])
