#!/usr/bin/env python3
"""Dedicated, restricted stdio MCP over the existing shared-memory CLI."""
import json, os, sys, subprocess, fcntl
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CLI=ROOT/'shared_memory.py'
DB = Path(os.environ.get("MEMORY_FILE_PATH", ROOT / "data" / "memory.jsonl")).expanduser().resolve()
READ_ONLY = "--read-only" in sys.argv[1:]
def schema(props, required):
    return {"type":"object","properties":props,"required":required,"additionalProperties":False}
s={"type":"string","minLength":1}
tools=[
 {"name":"search","description":"Search relevant shared memories, default 3 previews; open selected names for full text.","inputSchema":schema({"query":s,"limit":{"type":"integer","minimum":1,"maximum":20,"default":3},"offset":{"type":"integer","minimum":0,"default":0}},["query"]),"annotations":{"readOnlyHint":True}},
 {"name":"open","description":"Open selected memories. For task memories return only latest checkpoint unless history is explicitly requested.","inputSchema":schema({"names":{"type":"array","items":s,"minItems":1,"maxItems":20},"history":{"type":"boolean","default":False}},["names"]),"annotations":{"readOnlyHint":True}},
 {"name":"remember","description":"Save a new important fact, preference, decision or complete task checkpoint. Do not save credentials or unchanged information. Verifies the write.","inputSchema":schema({"name":s,"kind":{"type":"string","enum":["preference","fact","decision","task"]},"text":{"type":"string","minLength":1,"maxLength":16000},"client":s,"source":s,"supersedes":s},["name","kind","text","client","source"]),"annotations":{"readOnlyHint":False,"destructiveHint":False,"openWorldHint":False}}
]
if READ_ONLY:
    tools = [tool for tool in tools if tool["name"] != "remember"]

def string(a,k,maximum=16000):
    v=a[k]
    if not isinstance(v,str) or not v.strip() or len(v)>maximum or "\x00" in v: raise ValueError("Invalid "+k)
    return v
def integer(a,k,default,minimum,maximum):
    v=a.get(k,default)
    if type(v) is not int or not minimum<=v<=maximum: raise ValueError("Invalid "+k)
    return str(v)
def call(name,a):
    spec=next((t for t in tools if t['name']==name),None)
    if not spec or not isinstance(a,dict): raise ValueError("Unknown tool or invalid arguments")
    sch=spec['inputSchema']
    if set(a)-set(sch['properties']) or not set(sch['required'])<=set(a): raise ValueError("Unexpected or missing arguments")
    if name=='search':
        args=['search','--limit',integer(a,'limit',3,1,20),'--offset',integer(a,'offset',0,0,100000),'--',string(a,'query',2000)]
    elif name=='open':
        ns=a['names']; h=a.get('history',False)
        if not isinstance(ns,list) or not 1<=len(ns)<=20 or type(h) is not bool: raise ValueError("Invalid names/history")
        args=['open']+(['--history'] if h else [])+['--']+[string({'n':n},'n',1000) for n in ns]
    else:
        kind=string(a,'kind',20)
        if kind not in ('preference','fact','decision','task'): raise ValueError("Invalid kind")
        args=['remember','--kind='+kind,'--name='+string(a,'name',1000),'--text='+string(a,'text'),'--client='+string(a,'client',200),'--source='+string(a,'source',2000)]
        if 'supersedes' in a: args+=['--supersedes='+string(a,'supersedes',2000)]
    # Serialize this dedicated endpoint's calls across sessions.
    DB.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(DB.with_name(DB.name + ".mcp.lock"), os.O_CREAT | os.O_RDWR, 0o600)
    with os.fdopen(fd,'w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        p=subprocess.run([sys.executable,str(CLI),*args],env={**os.environ,'MEMORY_FILE_PATH':str(DB)},capture_output=True,text=True,timeout=120)
    if p.returncode: raise RuntimeError("Shared memory operation failed; inspect local logs if necessary.")
    result=json.loads(p.stdout)
    return {"content":[{"type":"text","text":json.dumps(result,ensure_ascii=False,separators=(',',':'))}]}
def handle(req):
    method=req.get('method'); p=req.get('params') or {}
    if method=='initialize':
        versions=('2024-11-05','2025-03-26','2025-06-18','2025-11-25')
        v=p.get('protocolVersion')
        return {"protocolVersion":v if v in versions else '2025-03-26',"capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"shared-memory","version":"1.0.0"},"instructions":"Search only at new/resumed tasks or topic changes, default 3 previews; open selected memories. Save important new preferences, decisions, corrections and meaningful task checkpoints only. Do not store secrets, full conversations or unrelated third-party sensitive data."}
    if method=='ping': return {}
    if method=='tools/list': return {"tools":tools}
    if method=='tools/call':
        try: return call(p.get('name'),p.get('arguments',{}))
        except Exception as e: return {"isError":True,"content":[{"type":"text","text":str(e) if isinstance(e,(ValueError,RuntimeError)) else "Memory operation failed."}]}
    raise KeyError(method)
for line in sys.stdin:
    try:
        req=json.loads(line)
        if not isinstance(req,dict) or 'id' not in req: continue
        try: result={"jsonrpc":"2.0","id":req['id'],"result":handle(req)}
        except KeyError: result={"jsonrpc":"2.0","id":req['id'],"error":{"code":-32601,"message":"Method not found"}}
        print(json.dumps(result,ensure_ascii=False,separators=(',',':')),flush=True)
    except Exception:
        print(json.dumps({"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Invalid request"}}),flush=True)
