"""
quantum_oracle_verify.py — INDEPENDENT verification harness for quantum_algebra.
================================================================================
Drop this file into the quantum_algebra package directory and run it. It imports
your REAL gates.py / pauli_core.py and checks them against a full-unitary oracle
that shares no code with the symbolic engine. Any disagreement is a real bug.

Two layers:
  1. Circuit sweep   — every {Z_i, X_i} generator through all 5 benchmark circuits
  2. Single-gate fuzz — every joint Pauli input through each gate (exercises the
                        Toffoli off-diagonal-control branch and the CR tables)

Verified result at time of writing: 50/50 circuit generators + 432/432 fuzz.
"""
import numpy as np, itertools, math
from functools import reduce
from pauli_core import PauliSum, PauliTerm          # <-- your real module
import gates as G                                    # <-- your real module

I2=np.eye(2,dtype=complex); X=np.array([[0,1],[1,0]],complex)
Y=np.array([[0,-1j],[1j,0]],complex); Z=np.array([[1,0],[0,-1]],complex)
H=(X+Z)/math.sqrt(2); S=np.array([[1,0],[0,1j]],complex)
P0=np.array([[1,0],[0,0]],complex); P1=np.array([[0,0],[0,1]],complex); PI=math.pi
RX=lambda t:math.cos(t/2)*I2-1j*math.sin(t/2)*X
RY=lambda t:math.cos(t/2)*I2-1j*math.sin(t/2)*Y
RZ=lambda t:math.cos(t/2)*I2-1j*math.sin(t/2)*Z

def embed(n,wires,M):
    k=len(wires); big=np.kron(M,np.eye(2**(n-k),dtype=complex)) if n>k else M.astype(complex)
    order=list(wires)+[q for q in range(n) if q not in wires]
    pos={a:p for p,a in enumerate(order)}; src=[pos[d] for d in range(n)]
    T=big.reshape((2,)*(2*n)); return np.transpose(T,src+[n+s for s in src]).reshape(2**n,2**n)
cx=lambda n,c,t:embed(n,[c],P0)+embed(n,[c,t],np.kron(P1,X))
cz=lambda n,c,t:embed(n,[c],P0)+embed(n,[c,t],np.kron(P1,Z))
swap=lambda n,a,b:0.5*(embed(n,[a],I2)+embed(n,[a,b],np.kron(X,X))+embed(n,[a,b],np.kron(Y,Y))+embed(n,[a,b],np.kron(Z,Z)))
iswap=lambda n,a,b:embed(n,[a,b],np.array([[1,0,0,0],[0,0,1j,0],[0,1j,0,0],[0,0,0,1]],complex))
def ccx(n,c1,c2,t):
    M=np.eye(8,dtype=complex); M[6,6]=0;M[6,7]=1;M[7,7]=0;M[7,6]=1; return embed(n,[c1,c2,t],M)
def cru(n,c,t,U):
    M=np.zeros((4,4),complex); M[0,0]=M[1,1]=1
    M[2,2],M[2,3],M[3,2],M[3,3]=U[0,0],U[0,1],U[1,0],U[1,1]; return embed(n,[c,t],M)

def build_U(n,circ):
    U=np.eye(2**n,dtype=complex)
    tbl={"H":lambda w,t:embed(n,[w[0]],H),"S":lambda w,t:embed(n,[w[0]],S),
         "X":lambda w,t:embed(n,[w[0]],X),"Y":lambda w,t:embed(n,[w[0]],Y),
         "Z":lambda w,t:embed(n,[w[0]],Z),"RX":lambda w,t:embed(n,[w[0]],RX(t)),
         "RY":lambda w,t:embed(n,[w[0]],RY(t)),"RZ":lambda w,t:embed(n,[w[0]],RZ(t)),
         "CX":lambda w,t:cx(n,w[0],w[1]),"CZ":lambda w,t:cz(n,w[0],w[1]),
         "SWAP":lambda w,t:swap(n,w[0],w[1]),"ISWAP":lambda w,t:iswap(n,w[0],w[1]),
         "CCX":lambda w,t:ccx(n,w[0],w[1],w[2]),"CRX":lambda w,t:cru(n,w[0],w[1],RX(t)),
         "CRY":lambda w,t:cru(n,w[0],w[1],RY(t)),"CRZ":lambda w,t:cru(n,w[0],w[1],RZ(t))}
    for name,w,th in circ: U=tbl[name](w,th)@U
    return U

_PB={"I":I2,"X":X,"Y":Y,"Z":Z}
pauli_mat=lambda n,s:reduce(np.kron,[_PB[c] for c in s])
def decompose(n,M,tol=1e-9):
    out={}
    for c in itertools.product("IXYZ",repeat=n):
        s="".join(c); v=np.trace(pauli_mat(n,s).conj().T@M)/(2**n)
        if abs(v)>tol: out[s]=v
    return out

def engine_image(n,circ,gen):
    ps=PauliSum([PauliTerm(1,tuple(gen))],n)
    for name,w,th in circ:
        fn=G.GATE_DISPATCH[name]
        if name in("H","S","X","Y","Z"): ps=fn(ps,w[0])
        elif name in("RX","RY","RZ"): ps=fn(ps,w[0],th)
        elif name in("CX","CZ","SWAP","ISWAP"): ps=fn(ps,w[0],w[1])
        elif name=="CCX": ps=fn(ps,w[0],w[1],w[2])
        else: ps=fn(ps,w[0],w[1],th)
    return {k:v for k,v in ps.as_dict().items()} if hasattr(ps,"as_dict") else _psdict(ps)
def _psdict(ps):  # fallback if your PauliSum lacks as_dict()
    import sympy as sp; d={}
    for t in ps.terms: d["".join(t.paulis)]=d.get("".join(t.paulis),0)+complex(sp.N(t.coeff))
    return {k:v for k,v in d.items() if abs(v)>1e-9}
def diff(a,b,tol=1e-6):
    ks=set(a)|set(b); return [(k,a.get(k,0),b.get(k,0)) for k in ks if abs(a.get(k,0)-b.get(k,0))>tol]

CIRCUITS={
 "QAlgo-3":(4,[("H",[0],None),("H",[1],None),("H",[2],None),("H",[3],None),("CX",[3,2],None),
   ("CX",[1,3],None),("H",[3],None),("H",[0],None),("H",[1],None),("CX",[2,3],None),("RZ",[3],0.7)]),
 "EC-1":(6,[("H",[0],None),("H",[3],None),("CX",[0,1],None),("CX",[3,4],None),("H",[1],None),
   ("CX",[1,2],None),("CRZ",[2,5],PI/4),("H",[2],None),("CRX",[0,3],PI/4),("CZ",[1,4],None),
   ("CRZ",[4,5],PI/8),("H",[5],None),("CCX",[0,1,2],None),("CRY",[3,5],PI/4),("H",[4],None),
   ("CRX",[1,5],PI/8),("CX",[2,3],None),("H",[0],None)]),
 "EC-2":(5,[("H",[0],None),("CX",[0,1],None),("CRZ",[0,2],PI/2),("H",[2],None),("CX",[2,3],None),
   ("CRZ",[1,4],PI/4),("CRX",[3,4],PI/4),("H",[4],None),("SWAP",[0,2],None),("CRY",[1,3],PI/8),
   ("CX",[0,4],None),("H",[1],None)]),
 "EC-2-Real":(6,[("Z",[1],None),("RZ",[3],PI/4),("CRX",[5,3],PI/4),("RX",[1],PI/8),("Z",[2],None),
   ("CCX",[4,0,1],None),("RX",[2],PI/4),("CZ",[2,4],None),("RZ",[0],PI/4),("CCX",[0,3,2],None),
   ("CCX",[4,3,5],None),("CRY",[2,5],PI/8),("Z",[1],None),("SWAP",[3,5],None),("CZ",[2,1],None),
   ("X",[0],None),("ISWAP",[0,3],None)]),
 "ML-1":(4,[("RY",[0],PI/4),("RY",[1],PI/4),("RY",[2],PI/2),("RY",[3],PI/8),("CX",[0,1],None),
   ("CX",[2,3],None),("RZ",[1],PI/4),("RZ",[3],PI/4)]),
}

def run():
    total=ok=0
    for name,(n,circ) in CIRCUITS.items():
        U=build_U(n,circ); c=0
        for q in range(n):
            for p in("Z","X"):
                gen=["I"]*q+[p]+["I"]*(n-q-1)
                d=diff(decompose(n,U@pauli_mat(n,"".join(gen))@U.conj().T), engine_image(n,circ,gen))
                total+=1
                if d: print(f"  MISMATCH {name} {p}{q}: {d}")
                else: ok+=1; c+=1
        print(f"{name:12s}: {c}/{2*n} match")
    # fuzz
    fchecks=fok=0
    def fuzz(n,Umat,fn,args,k):
        nonlocal fchecks,fok
        for combo in itertools.product("IXYZ",repeat=k):
            gen="".join(combo)
            o=decompose(n,Umat@pauli_mat(n,gen)@Umat.conj().T)
            ps=PauliSum([PauliTerm(1,tuple(gen))],n); e=_psdict(fn(ps,*args))
            fchecks+=1; fok+= (0==len(diff(o,e)))
    fuzz(3,ccx(3,0,1,2),G.apply_CCX,(0,1,2),3)
    fuzz(4,ccx(4,3,1,2),G.apply_CCX,(3,1,2),4)
    th=0.9128
    fuzz(2,cru(2,0,1,RZ(th)),G.apply_CRZ,(0,1,th),2)
    fuzz(2,cru(2,0,1,RX(th)),G.apply_CRX,(0,1,th),2)
    fuzz(2,cru(2,0,1,RY(th)),G.apply_CRY,(0,1,th),2)
    for f,U in [(G.apply_CX,cx(2,0,1)),(G.apply_CZ,cz(2,0,1)),(G.apply_SWAP,swap(2,0,1)),(G.apply_ISWAP,iswap(2,0,1))]:
        fuzz(2,U,f,(0,1),2)
    print(f"\nCircuit sweep: {ok}/{total}   |   Single-gate fuzz: {fok}/{fchecks}")
    assert ok==total and fok==fchecks, "ENGINE DISAGREES WITH ORACLE"
    print("ALL INDEPENDENT CHECKS PASS")

if __name__=="__main__":
    run()
