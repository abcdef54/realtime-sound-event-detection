"""Memory of every operator of a model on the ESP32-S3: tensors alive, plus the ESP-NN scratch. plan.py MODEL [MIN_KB]"""
import ctypes, sys, numpy as np
from pathlib import Path
from ai_edge_litert.interpreter import Interpreter, OpResolverType
from ai_edge_litert import schema_py_generated as S
H=ctypes.CDLL(str(Path(__file__).parent/"host/scratch.so"))
class D(ctypes.Structure): _fields_=[(k,ctypes.c_int32) for k in("width","height","channels","extra")]
class P(ctypes.Structure): _fields_=[("in_offset",ctypes.c_int32),("out_offset",ctypes.c_int32),("stride",ctypes.c_int32*2),("padding",ctypes.c_int32*2),("dilation",ctypes.c_int32*2),("act",ctypes.c_int32*2)]
class Q(ctypes.Structure): _fields_=[("in_offset",ctypes.c_int32),("out_offset",ctypes.c_int32),("ch_mult",ctypes.c_int32),("stride",ctypes.c_int32*2),("padding",ctypes.c_int32*2),("dilation",ctypes.c_int32*2),("act",ctypes.c_int32*2)]
NAME={v:k for k,v in vars(S.BuiltinOperator).items() if isinstance(v,int)}
def ops(raw):
    m=S.ModelT.InitFromPackedBuf(raw,0); g=m.subgraphs[0]; T=g.tensors
    n=lambda t:int(np.prod(T[t].shape))*{S.TensorType.INT8:1,S.TensorType.INT32:4}[T[t].type]
    first={int(g.inputs[0]):-1}; last={}
    for k,o in enumerate(g.operators):
        for x in o.outputs: first.setdefault(int(x),k)
        for x in o.inputs:
            if int(x) in first: last[int(x)]=k
    for o in g.outputs: last[int(o)]=len(g.operators)
    rows=[]
    for k,o in enumerate(g.operators):
        c=m.operatorCodes[o.opcodeIndex]; name=NAME[max(c.builtinCode,c.deprecatedBuiltinCode)]; i=T[o.inputs[0]].shape; u=T[o.outputs[0]].shape; s=0; f=None; pad=None
        if "CONV_2D" in name:
            f=T[o.inputs[1]].shape; q=o.builtinOptions; same=q.padding==S.Padding.SAME
            pad=[max(0,(u[a]-1)*st+f[a]-i[a])//2 if same else 0 for a,st in((2,q.strideW),(1,q.strideH))]
            i_,f_,u_=D(i[2],i[1],i[3],1),D(f[2],f[1],f[3] if name=="CONV_2D" else 0,0),D(u[2],u[1],u[3],1)
            if name=="CONV_2D":
                p=P(0,0,(q.strideW,q.strideH),tuple(pad),(0,0),(-128,127)); s=H.esp_nn_get_conv_scratch_size_esp32s3(ctypes.byref(i_),ctypes.byref(f_),ctypes.byref(u_),ctypes.byref(p))
            else:
                p=Q(0,0,q.depthMultiplier,(q.strideW,q.strideH),tuple(pad),(0,0),(-128,127)); s=H.esp_nn_get_depthwise_conv_scratch_size_esp32s3(ctypes.byref(i_),ctypes.byref(f_),ctypes.byref(u_),ctypes.byref(p))
        live=sum(n(t) for t in first if first[t]<=k<=last.get(t,first[t]))
        rows.append((k,name,list(map(int,i)),None if f is None else list(map(int,f)),list(map(int,u)),pad,(o.builtinOptions.strideH if f is not None else None),live,s))
    return rows
if __name__=="__main__":
    r=ops(Path(sys.argv[1]).read_bytes()); lim=float(sys.argv[2])*1000 if len(sys.argv)>2 else 0
    for x in r:
        if x[7]+x[8]>=lim: print(x[0],x[1],"in",x[2],"f",x[3],"out",x[4],"pad",x[5],"stride",x[6],"live",x[7],"scratch",x[8],"sum",x[7]+x[8])
    print("peak",max(x[7]+x[8] for x in r),"tensors only",max(x[7] for x in r))
