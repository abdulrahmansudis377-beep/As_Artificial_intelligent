import os
from pathlib import Path
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE=Path(__file__).resolve().parent
app=FastAPI(title="AS Artificial Intelligence")
app.mount("/static",StaticFiles(directory=BASE/"static"),name="static")
RULES="""You are AS, an assistant for learning, programming and general help. Support Dari, Persian, Pashto and English. Reply in the user's language. Be accurate; say when unsure. Never claim to browse or perform actions unless actually available."""
class Chat(BaseModel):
    message:str=Field(min_length=1,max_length=12000)
    history:list[dict]=Field(default_factory=list)
@app.get("/")
async def home(): return FileResponse(BASE/"static"/"index.html")
@app.get("/health")
async def health(): return {"status":"ok","app":"AS"}
@app.post("/api/chat")
async def chat(body:Chat):
    key=os.getenv("OPENAI_API_KEY"); model=os.getenv("OPENAI_MODEL")
    if not key or not model:
        raise HTTPException(503,"اتصال آنلاین هنوز تنظیم نشده است؛ کلید API و نام مدل باید در تنظیمات محرمانه سرور ثبت شوند.")
    items=[]
    for x in body.history[-12:]:
        if x.get("role") in ("user","assistant") and isinstance(x.get("content"),str):
            items.append({"role":x["role"],"content":x["content"][:12000]})
    items.append({"role":"user","content":body.message})
    try:
        async with httpx.AsyncClient(timeout=90) as c:
            r=await c.post("https://api.openai.com/v1/responses",headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},json={"model":model,"instructions":RULES,"input":items})
        if r.status_code>=400:
            try: msg=r.json().get("error",{}).get("message","خطا از سرویس هوش مصنوعی")
            except Exception: msg="خطا از سرویس هوش مصنوعی"
            raise HTTPException(502,str(msg)[:400])
        d=r.json(); out=d.get("output_text","")
        if not out:
            out="\n".join(p.get("text","") for o in d.get("output",[]) for p in o.get("content",[]) if p.get("type")=="output_text")
        return {"reply":out or "پاسخی دریافت نشد."}
    except HTTPException: raise
    except httpx.TimeoutException: raise HTTPException(504,"اتصال زمان‌بر شد؛ دوباره تلاش کن.")
    except Exception: raise HTTPException(502,"اتصال به سرویس هوش مصنوعی برقرار نشد.")
