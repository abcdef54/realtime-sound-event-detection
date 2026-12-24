"""Turn a Strix feature model into a constant table and a memory plan for net.c. gen.py MODEL.tflite OUTDIR"""
import ctypes, math, sys
import numpy as np, flatbuffers
from pathlib import Path
from ai_edge_litert import schema_py_generated as S
from tflite_micro.python.tflite_micro import runtime
HERE=Path(__file__).parent; H=ctypes.CDLL(str(HERE/"host/scratch.so")); BO=S.BuiltinOperator
I32=ctypes.c_int32
class D(ctypes.Structure): _fields_=[(k,I32) for k in("width","height","channels","extra")]
class P(ctypes.Structure): _fields_=[("io",I32),("oo",I32),("stride",I32*2),("padding",I32*2),("dilation",I32*2),("act",I32*2)]
class Q(ctypes.Structure): _fields_=[("io",I32),("oo",I32),("m",I32),("stride",I32*2),("padding",I32*2),("dilation",I32*2),("act",I32*2)]
def conv_scratch(ih,iw,ic,kh,kw,oh,ow,oc,st): return H.esp_nn_get_conv_scratch_size_esp32s3(*map(ctypes.byref,(D(iw,ih,ic,1),D(kw,kh,ic,0),D(ow,oh,oc,1),P(0,0,(st,st),(0,0),(0,0),(-128,127)))))
def dw_scratch(ih,iw,c,kh,kw,oh,ow,st): return H.esp_nn_get_depthwise_conv_scratch_size_esp32s3(*map(ctypes.byref,(D(iw,ih,c,1),D(kw,kh,0,0),D(ow,oh,c,1),Q(0,0,1,(st,st),(0,0),(0,0),(-128,127)))))
raw=Path(sys.argv[1]).read_bytes(); out=Path(sys.argv[2]); m=S.ModelT.InitFromPackedBuf(raw,0); g=m.subgraphs[0]; T=g.tensors; ops=g.operators
code=lambda o:max(m.operatorCodes[o.opcodeIndex].builtinCode,m.operatorCodes[o.opcodeIndex].deprecatedBuiltinCode)
data=lambda t,d:np.frombuffer(bytes(m.buffers[T[t].buffer].data),d)
sc=lambda t:float(np.float32(T[t].quantization.scale[0])); zp=lambda t:int(T[t].quantization.zeroPoint[0])
def quant(x):
    if x==0: return 0,0
    f,e=math.frexp(x); q=math.floor(f*2**31+0.5)
    if q==2**31: q//=2; e+=1
    return (0,0) if e<-31 else (int(q),e)
blob=bytearray()
def put(a):
    while len(blob)%16: blob.append(0)
    at=len(blob); blob.extend(np.ascontiguousarray(a).tobytes()); return at
def lut(o):
    k=S.ModelT.InitFromPackedBuf(raw,0); h=k.subgraphs[0]; q=h.operators[ops.index(o)] if False else h.operators[[id(x) for x in ops].index(id(o))]
    a,b=int(q.inputs[0]),int(q.outputs[0]); ta,tb=h.tensors[a],h.tensors[b]
    for t in(ta,tb): t.shape=[1,1,1,256]; t.shapeSignature=None
    h.tensors=[ta,tb]; q.inputs=[0]; q.outputs=[1]; h.operators=[q]; h.inputs=[0]; h.outputs=[1]; k.signatureDefs=None
    bld=flatbuffers.Builder(1<<21); bld.Finish(k.Pack(bld),b"TFL3"); i=runtime.Interpreter.from_bytes(bytes(bld.Output()),arena_size=1<<18)
    i.set_input(np.arange(-128,128,dtype=np.int8).reshape(1,1,1,256),0); i.invoke(); return i.get_output(0).ravel().astype(np.int8)
KIND=dict(CONV=0,DW=1,LUT=2,ADD=3,MUL=4,MEAN=5,STEM=6)
alias={}                                  # tensor -> the tensor whose bytes it is (RESHAPE), or PAD source
pads={}
nodes=[]
for n,o in enumerate(ops):
    c=code(o); a=alias.get(int(o.inputs[0]),int(o.inputs[0])); b=int(o.outputs[0])
    if c==BO.RESHAPE: alias[b]=a; continue
    if c==BO.PAD:
        p=data(int(o.inputs[1]),np.int32).reshape(4,2); assert p[1,0]==p[1,1]==p[2,0]==p[2,1] and zp(a)==zp(b); alias[b]=a; pads[b]=int(p[1,0]); continue
    i,u=[int(v) for v in T[a].shape],[int(v) for v in T[b].shape]; i=[1]*(4-len(i))+i; u=[1]*(4-len(u))+u
    d=dict(n=n,src=[a],dst=b,ih=i[1],iw=i[2],ic=i[3],oh=u[1],ow=u[2],oc=u[3],kh=1,kw=1,st=1,pt=0,zin=zp(a),zin2=0,zout=zp(b),amin=-128,amax=127,w=0,bias=0,mult=0,shift=0,m=[0]*3,s=[0]*3,group=0)
    if c in(BO.CONV_2D,BO.DEPTHWISE_CONV_2D):
        q=o.builtinOptions; w=int(o.inputs[1]); f=T[w].shape; W=data(w,np.int8).reshape(f); fs=np.asarray(T[w].quantization.scale,np.float32).astype(np.float64)
        d.update(kh=int(f[1]),kw=int(f[2]),st=int(q.strideH)); chans=d["oc"]; fs=np.broadcast_to(fs,(chans,)) if len(fs)==1 else fs
        given=pads.get(int(o.inputs[0]))
        if given is not None: assert q.padding==S.Padding.VALID; d["pt"]=given
        elif q.padding==S.Padding.SAME:
            tot=max(0,(d["oh"]-1)*d["st"]+d["kh"]-d["ih"]); tw=max(0,(d["ow"]-1)*d["st"]+d["kw"]-d["iw"]); assert tot%2==0 and tot==tw; d["pt"]=tot//2
        if q.fusedActivationFunction==1: d["amin"]=max(-128,d["zout"])
        else: assert q.fusedActivationFunction==0
        ms=[quant(sc(a)*float(v)/sc(b)) for v in fs]; d["mult"]=put(np.array([v[0] for v in ms],np.int32)); d["shift"]=put(np.array([v[1] for v in ms],np.int32)); d["bias"]=put(data(int(o.inputs[2]),np.int32))
        if c==BO.CONV_2D and d["kh"]==3:
            assert d["ic"]==1 and d["st"]==2; k=np.zeros((chans,16),np.int8)
            for r in range(3): k[:,4*r:4*r+3]=W[:,r,:,0]
            d["w"]=put(k); d["kind"]="STEM"
        elif c==BO.CONV_2D: assert d["kh"]==d["kw"]==1 and d["st"]==1; d["w"]=put(W); d["kind"]="CONV"
        else: d["kind"]="DW"; d["W"]=W[0]
    elif c in(BO.HARD_SWISH,BO.LOGISTIC): d["kind"]="LUT"; d["w"]=put(lut(o))
    elif c==BO.ADD:
        e=alias.get(int(o.inputs[1]),int(o.inputs[1])); d["src"].append(e); d["kind"]="ADD"; d["zin2"]=zp(e); t=2*max(sc(a),sc(e)); assert o.builtinOptions.fusedActivationFunction==0
        r=[quant(sc(a)/t),quant(sc(e)/t),quant(t/((1<<20)*sc(b)))]; d["m"]=[v[0] for v in r]; d["s"]=[v[1] for v in r]
    elif c==BO.MUL:
        e=alias.get(int(o.inputs[1]),int(o.inputs[1])); assert o.builtinOptions.fusedActivationFunction==0
        if np.prod(T[a].shape)<np.prod(T[e].shape): a,e=e,a
        i=[int(v) for v in T[a].shape]; d.update(ih=i[1],iw=i[2],ic=i[3],zin=zp(a)); d["src"]=[a,e]; d["kind"]="MUL"; d["zin2"]=zp(e); r=quant(sc(a)*sc(e)/sc(b)); d["m"][0],d["s"][0]=r
    elif c==BO.MEAN:
        cnt=d["ih"]*d["iw"]; mu,sh=quant(sc(a)/sc(b)); adj=min(63-(64-cnt.bit_length()),32,31+sh); assert adj>=0; d["m"][0]=int((mu<<adj)//cnt); d["s"][0]=sh-adj; d["kind"]="MEAN"; d["oc"]=d["ic"]; d["oh"]=d["ow"]=1
    else: raise SystemExit(f"operator {c}")
    nodes.append(d)
outs=[alias.get(int(t),int(t)) for t in g.outputs]
# The rolling part ends with the first operator before a MEAN: a straight chain with ADDs.
R=next(k for k,d in enumerate(nodes) if d["kind"]=="MEAN"); roll,rest=nodes[:R],nodes[R:]
# Means of long-lived tensors run at once, so that the tensors can go.
order=[]; todo=rest[:]; have={roll[-1]["dst"]}
while todo:
    k=next((x for x in todo if x["kind"]=="MEAN" and x["src"][0] in have),todo[0]); assert all(t in have for t in k["src"]); order.append(k); todo.remove(k); have.add(k["dst"])
rest=order
objs=[]                                   # size, first, last, setter
def obj(size,a,b,name): o=dict(size=(size+15)&~15,a=a,b=b,name=name); objs.append(o); return o
def dwput(d,G):                            # weights by channel group: (kh,kw,G) blocks
    d["w"]=put(np.concatenate([np.ascontiguousarray(d["W"][:,:,c:c+G]).ravel() for c in range(0,d["ic"],G)])); d["group"]=G
# rolling part: time 0
dst=roll[-1]["dst"]; scr=0
for k,d in enumerate(roll):
    d["save"]=None; row=d["ow"]*d["oc"]
    if d["kind"] in("STEM","DW"): d["o_tmp"]=obj(d["kh"]*(d["iw"]+2*d["pt"])*d["ic"]+16,0,0,f"window {d['n']}")
    if d["kind"]=="DW": dwput(d,d["ic"]); scr=max(scr,dw_scratch(d["kh"],d["iw"]+2*d["pt"],d["ic"],d["kh"],d["kw"],1,d["ow"],d["st"]))
    if d["kind"]=="CONV": scr=max(scr,conv_scratch(1,d["iw"],d["ic"],1,1,1,d["ow"],d["oc"],1))
    if d["kind"]=="STEM": scr=max(scr,1616+conv_scratch(1,d["ow"],16,1,1,1,d["ow"],d["oc"],1))
    if d["kind"] in("STEM","DW","CONV") and k<R-1: d["o_out"]=obj(row,0,0,f"row {d['n']}")
    else: d["o_out"]=roll[k-1]["o_out"] if k<R-1 else None
for d in roll:
    if d["kind"]=="ADD":
        prev=roll[roll.index(d)-1]["dst"]; other=[t for t in d["src"] if t!=prev][0]; maker=next(x for x in roll if x["dst"]==other); ring=obj(2*d["ow"]*d["oc"],0,0,f"skip {d['n']}"); maker["o_save"]=ring; d["o_in2"]=ring
        if d["src"][0]!=prev: d["m"]=[d["m"][1],d["m"][0],d["m"][2]]; d["s"]=[d["s"][1],d["s"][0],d["s"][2]]; d["zin"],d["zin2"]=d["zin2"],d["zin"]
rollscr=obj(scr,0,0,"rolling scratch")
# the rest: time 1..
size={d["dst"]:d["oh"]*d["ow"]*d["oc"] for d in nodes}; last={}
for k,d in enumerate(rest,1):
    for t in d["src"]: last[t]=k
for t in outs: last[t]=len(rest)+1
place={dst:obj(size[dst],0,last[dst],"rolled")}; roll[-1]["o_out"]=place[dst]; peak_g=int(sys.argv[3]) if len(sys.argv)>3 else 16
for k,d in enumerate(rest,1):
    a=d["src"][0]; s=0; same=False
    if d["kind"] in("LUT","MUL","ADD") or (d["kind"]=="DW" and d["st"]==1): same=last[a]==k
    if d["kind"]=="ADD" and not same and last[d["src"][1]]==k: d["src"].reverse(); d["m"][0:2]=d["m"][1::-1]; d["s"][0:2]=d["s"][1::-1]; d["zin"],d["zin2"]=d["zin2"],d["zin"]; a=d["src"][0]; same=True
    if same: place[d["dst"]]=place[a]; place[a]["b"]=max(place[a]["b"],last.get(d["dst"],k))
    else: place[d["dst"]]=obj(size[d["dst"]],k,last.get(d["dst"],k),f"t{d['n']}")
    if d["kind"]=="DW":
        G=peak_g if d["ic"]%peak_g==0 else 8; dwput(d,G); ph,pw=d["ih"]+2*d["pt"],d["iw"]+2*d["pt"]
        d["t2"]=(ph*pw*G+31)&~15; d["t3"]=d["t2"]+((d["oh"]*d["ow"]*G+15)&~15); s=d["t3"]+dw_scratch(ph,pw,G,d["kh"],d["kw"],d["oh"],d["ow"],d["st"])
    if d["kind"]=="CONV": s=conv_scratch(d["ih"],d["iw"],d["ic"],1,1,d["oh"],d["ow"],d["oc"],1)
    if s: d["o_tmp"]=obj(s+16,k,k,f"scratch {d['n']}")
    d["o_in"],d["o_out"]=place[d["src"][0]],place[d["dst"]]
    if len(d["src"])>1: d["o_in2"]=place[d["src"][1]]
for o in sorted(objs,key=lambda o:(-o["size"],o["a"])):
    busy=sorted((p["at"],p["at"]+p["size"]) for p in objs if "at" in p and p["a"]<=o["b"] and o["a"]<=p["b"]); at=0
    for x,y in busy:
        if at+o["size"]<=x: break
        at=max(at,y)
    o["at"]=at
total=max(o["at"]+o["size"] for o in objs); at=lambda d,k:d[k]["at"] if d.get(k) else -1
def live(t): return sum(o["size"] for o in objs if o["a"]<=t<=o["b"])
steps=sorted(((live(k),k) for k in range(len(rest)+1)),reverse=True)[:4]
print("arena",total,"constants",len(blob),"rolling part",live(0),"largest steps",[(v,"rolling" if k==0 else f"{rest[k-1]['kind']} {rest[k-1]['n']}") for v,k in steps])
def line(d):
    v=[KIND[d["kind"]],d["kh"],d["st"],d["pt"],d["group"],d["ih"],d["iw"],d["ic"],d["oh"],d["ow"],d["oc"],at(d,"o_in"),at(d,"o_in2"),at(d,"o_out"),at(d,"o_tmp"),at(d,"o_save"),d.get("t2",0),d.get("t3",0),d["w"],d["bias"],d["mult"],d["shift"],d["zin"],d["zin2"],d["zout"],d["amin"],d["amax"]]
    return "\t{"+", ".join(map(str,v))+", {"+", ".join(map(str,d["m"]))+"}, {"+", ".join(map(str,d["s"]))+"}},  // "+f"{d['n']} {d['kind']}"
out.mkdir(parents=True,exist_ok=True); (out/"net_blob.bin").write_bytes(blob)
(out/"net_table.h").write_text("// Made by gen.py. Do not edit.\n"+f"#define NET_ARENA {total}\n#define NET_ROLL {R}\n#define NET_ROLL_SCRATCH {rollscr['at']}\n#define NET_OPS {len(nodes)}\n#define NET_OUTPUTS {len(outs)}\n"
 f"const float net_in_scale = {sc(int(g.inputs[0]))!r}f;\nconst int net_in_zero = {zp(int(g.inputs[0]))};\n"
 "static const net_op_t net_ops[NET_OPS] = {\n"+"\n".join(line(d) for d in roll+rest)+"\n};\n"
 f"static const int32_t net_out_at[NET_OUTPUTS] = {{{', '.join(str(place[t]['at']) for t in outs)}}};\nstatic const int32_t net_out_len[NET_OUTPUTS] = {{{', '.join(str(int(np.prod(T[t].shape))) for t in outs)}}};\n")
