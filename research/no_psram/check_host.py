"""Compare net.c with TFLite Micro on this PC. check_host.py STEP: every STEP-th recording of results/real_life."""
import ctypes,sys,numpy as np
from pathlib import Path
from rsed.runtime.mel import log_mel
from rsed.detector.features import FeatureLayout
from tflite_micro.python.tflite_micro import runtime
N=Path(__file__).parent; B=Path("src/rsed/resources/detectors/strix_4.0"); L=FeatureLayout.load(B/"features.json"); lib=ctypes.CDLL(str(N/"host/net.so"))
size=ctypes.c_int.in_dll(lib,"net_arena_bytes").value; lib.net_output.restype=ctypes.POINTER(ctypes.c_int8)
ref=runtime.Interpreter.from_file(str(B/"features_int8.tflite"),arena_size=2<<20); buf=np.zeros(size+64,np.int8); base=buf.ctypes.data; at=(-base)%16; bad=n=0
for f in sorted(Path("results/real_life").glob("*/pcm.npy"))[::int(sys.argv[1])]:
    p=np.load(f)
    for a in range(0,min(len(p)-64000,12*32000),64000):
        x=L.quantise_input(np.asarray(log_mel(p[a:a+64000]))).astype(np.int8).copy(); buf[:]=np.random.default_rng(n).integers(-128,127,len(buf)); guard=buf[at+size:].copy(); lib.net_run(x.ctypes.data_as(ctypes.c_void_p),ctypes.c_void_p(base+at))
        ref.set_input(x.reshape(1,128,200,1),0); ref.invoke(); n+=1; ln=ctypes.c_int()
        got=[np.ctypeslib.as_array(lib.net_output(ctypes.c_void_p(base+at),k,ctypes.byref(ln)),(ln.value,)).copy() for k in range(lib.net_outputs())]
        w=[k for k in range(len(got)) if not np.array_equal(got[k],ref.get_output(k).ravel())]; bad+=bool(w)
        assert np.array_equal(guard,buf[at+size:]),"wrote past the arena"
        if w and bad<3: print(f.parent.name,a,"outputs that differ",w,[int(np.abs(got[k].astype(int)-ref.get_output(k).ravel()).max()) for k in w])
print(n,"windows,",bad,"different; arena",size)
