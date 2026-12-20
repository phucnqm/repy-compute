"""Standalone public Compute benchmark: one fixed cold sample, no retry."""
import hashlib,json,os,platform,re,sys,time
from pathlib import Path
import urllib.request

MODELS={"qwen7":("qwen2.5:7b-instruct-q4_K_M","845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e")}
BRIEF="""Direct a silent 24-second miniature film in three eight-second shots. Two tiny mechanics in a clock workshop must repair a stalled clock. Initially they interfere by pulling the same gear in opposite directions. Then they discover the interference. Finally one steadies the gear while the other releases the jam, and the clock moves. Invent specific visible actions and discoveries, not dialogue. Each shot reveals new information. Use varied motivated camera choices and visible character movement. Maintain consistent characters and geography. For every shot, beat, action and reveal must each be a complete English sentence of at least four words and at most 220 characters, ending with punctuation. A beat describes what happens, not a one-word label or timestamp. Action describes a visible movement. Reveal describes what the audience learns. Choose at least two distinct framings and two camera motions across the three shots. Give a short title (1-100 characters). Return only the requested JSON."""
FIELDS=("beat","action","reveal","framing","camera_motion")
FRAMES=("wide","medium","close","detail","overhead")
MOTIONS=("hold","push in","pull back","pan","tilt","track")
SCHEMA={"type":"object","additionalProperties":False,"required":["title","shots"],"properties":{"title":{"type":"string","minLength":1,"maxLength":100},"shots":{"type":"array","minItems":3,"maxItems":3,"items":{"type":"object","additionalProperties":False,"required":list(FIELDS),"properties":{k:{"type":"string",**({"enum":list(FRAMES)} if k=="framing" else {"enum":list(MOTIONS)} if k=="camera_motion" else {"minLength":1,"maxLength":220,"description":"Complete English sentence of at least four words, ending with punctuation."})} for k in FIELDS}}}}}

def require(ok,why):
    if not ok: raise ValueError(why)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def parse(raw):
    def unique(pairs):
        out={}
        for k,v in pairs:
            require(k not in out,"duplicate JSON key")
            out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=unique)

def screen(plan):
    require(type(plan) is dict and set(plan)=={"title","shots"},"plan shape")
    require(type(plan["title"]) is str and bool(plan["title"].strip()) and 1<=len(plan["title"])<=100,"title")
    shots=plan["shots"]
    require(type(shots) is list and len(shots)==3,"shot count")
    flags=[]
    for i,s in enumerate(shots):
        require(type(s) is dict and set(s)==set(FIELDS),"shot shape")
        require(all(type(v) is str and bool(v.strip()) and 1<=len(v)<=220 for v in s.values()),"field bounds")
        require(s["framing"] in FRAMES and s["camera_motion"] in MOTIONS,"camera enum")
        for k in ("beat","action","reveal"):
            v=s[k].strip()
            if len(v.split())<4 or not re.search(r"[.!?]$",v) or re.search(r"\b(the|and|of|to|a|an|for|in|with)[.!?]?$",v,re.I):
                flags.append(f"shot {i+1} {k}: possible fragment")
            if not v.isascii(): flags.append(f"shot {i+1} {k}: review non-ASCII")
    diversity={k:len({s[k].strip().casefold() for s in shots}) for k in FIELDS}
    for k in FIELDS:
        if diversity[k]<(2 if k in ("framing","camera_motion") else 3): flags.append(k+" repetition")
    return dict(flags=flags,diversity=diversity,editorial_status="MANUAL_REVIEW" if not flags else "HEURISTIC_HOLD")

def api(route,body=None,timeout=10):
    require(route in ("tags","ps","generate"),"local route")
    req=urllib.request.Request("http://127.0.0.1:11434/api/"+route,data=None if body is None else json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=timeout) as r:
        return parse(r.read(2000000))

def verify(root,model,prefix):
    raw=(root/"manifest.json").read_bytes();pin=sha(raw)
    require(pin==prefix,"published model identity mismatch")
    upstream=parse(raw)
    local=(root/"models/manifests/registry.ollama.ai/library"/model.replace(":","/")).read_bytes()
    doc=parse(local);layers=doc["layers"];n=len(upstream["layers"])
    require(doc["config"]==upstream["config"] and layers[:n]==upstream["layers"] and len(layers) in (n,n+1),"model drift")
    if len(layers)>n: require(layers[-1]["digest"]=="sha256:"+pin,"extra layer drift")
    for item in [doc["config"],*layers]:
        require(re.fullmatch("sha256:[0-9a-f]{64}",item["digest"]),"blob ID")
        p=root/"models/blobs"/item["digest"].replace(":","-")
        require(p.stat().st_size==item["size"],"size")
        with p.open("rb") as f: require("sha256:"+hashlib.file_digest(f,"sha256").hexdigest()==item["digest"],"blob digest")
    m,=api("tags")["models"]
    require(m["name"]==model and m["digest"] in (pin,sha(local)) and not m.get("remote_host") and not m.get("remote_model"),"model identity")
    require(not api("ps")["models"],"not cold")
    return pin,{pin,sha(local)}

def run(key,root,out):
    model,prefix=MODELS[key];pin,ids=verify(root,model,prefix)
    report=dict(schema="repy.compute.creative-benchmark.v2",run_id=os.environ["GITHUB_RUN_ID"],revision=os.environ["GITHUB_SHA"],model=model,manifest_sha256=pin,runtime_sha256=(root/"runtime.sha256").read_text().strip(),arch=platform.machine(),cpu_count=os.cpu_count(),memory=Path("/proc/meminfo").read_text().splitlines()[0],brief_sha256=sha(BRIEF.encode()),schema_sha256=sha(json.dumps(SCHEMA,sort_keys=True,separators=(",",":")).encode()),call_limit=1,output_limit=640,deadline_seconds=180,status="RESERVED",production_authorized=False)
    with out.open("x") as f: json.dump(report,f)
    start=time.monotonic_ns()
    try:
        body=dict(model=model,prompt=BRIEF,stream=False,format=SCHEMA,keep_alive="2m",options=dict(num_gpu=0,num_ctx=2048,num_predict=640,temperature=0,seed=17,num_thread=4))
        r=api("generate",body,timeout=175);elapsed=time.monotonic_ns()-start
        report.update(provider_response=r,wall_ns=elapsed,within_60s=elapsed<=60000000000)
        require(elapsed<=180000000000,"deadline exceeded")
        require(r.get("model")==model and r.get("done") is True and r.get("done_reason")=="stop","nonterminal or truncated")
        require(type(r.get("eval_count")) is int and 1<=r["eval_count"]<=640,"output bound")
        resident,=api("ps")["models"]
        require(resident["name"]==model and resident["digest"].removeprefix("sha256:") in ids,"resident identity")
        report["residency"]=resident
        report["plan"]=parse(r["response"]);report["screen"]=screen(report["plan"]);report["status"]="STRUCTURAL_PASS"
    except Exception as exc:
        report.update(status="FAIL_OR_UNKNOWN",failure=type(exc).__name__,detail=str(exc)[:250]);raise
    finally:
        report.setdefault("wall_ns",time.monotonic_ns()-start)
        out.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n")

if __name__=="__main__":
    require(len(sys.argv)==4 and sys.argv[1] in MODELS,"fixed benchmark key required")
    run(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
