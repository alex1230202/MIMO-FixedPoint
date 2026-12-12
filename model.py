"""Complex simulation and integer reference for the 2x2 detector."""
import numpy as np

LABELS = np.arange(16)
SIGNS = 1-2*((LABELS[:,None] >> np.arange(4)) & 1)
SYMBOLS = SIGNS[:,::2] + 1j*SIGNS[:,1::2]
POPCOUNT = np.array([k.bit_count() for k in range(16)])


def link(seed,n,rho,db):
    rng = np.random.default_rng(seed)
    sent = rng.integers(16,size=n)
    h = (rng.normal(size=(n,2,2))+1j*rng.normal(size=(n,2,2)))/np.sqrt(2)
    h[:,:,1] = rho*h[:,:,0]+np.sqrt(1-rho**2)*h[:,:,1]
    g = h/2  # absorbs 1/sqrt(2) total power split and QPSK normalization
    noise = (rng.normal(size=(n,2))+1j*rng.normal(size=(n,2)))/np.sqrt(2)
    y = (g@SYMBOLS[sent,:,None])[:,:,0]+noise*10**(-db/20)
    return sent,g,y


def linear(g,y,variance):
    gh = g.conj().transpose(0,2,1)
    a = gh@g + (variance/2)*np.eye(2)
    x = np.linalg.solve(a,gh@y[:,:,None])[:,:,0]
    return ((x.real<0)@[1,4])+((x.imag<0)@[2,8])


def float_metrics(g,y):
    return np.sum(abs(y[:,:,None]-g@SYMBOLS.T)**2,axis=1)


def words(g,y):
    z = np.column_stack([y,g.reshape(-1,4)])
    return np.stack([z.real,z.imag],axis=2).reshape(-1,12)


def quantize(a,w,span=4):
    # A shared binary exponent cancels from the hard ML decision.
    if span=='block':
        peak = np.max(abs(a),axis=1,keepdims=True)
        scale = 2.**np.floor(np.log2((2**(w-1)-1)/np.maximum(peak,1e-12)))
    else:
        scale = 2**(w-1)/span
    codes = np.rint(a*scale)
    clipped = np.clip(codes,-2**(w-1),2**(w-1)-1)
    return clipped.astype(np.int64), (codes!=clipped).any(axis=1)


def metrics(v):
    # Real block representation. No complex or floating-point operations.
    a = np.asarray(v,dtype=np.int64)
    matrix = np.empty((len(a),4,4),dtype=np.int64)
    h = a[:,4:].reshape(-1,2,2,2)
    matrix[:,::2,::2] = matrix[:,1::2,1::2] = h[:,:,:,0]
    matrix[:,::2,1::2] = -h[:,:,:,1]
    matrix[:,1::2,::2] = h[:,:,:,1]
    delta = a[:,:4,None] - matrix@SIGNS.T
    return (delta*delta).sum(axis=1)


def vectors(w):
    rng = np.random.default_rng(9017+w)
    # Every one of 4096 rail combinations, exact ties and broad random codes.
    rails = (((np.arange(4096)[:,None]>>np.arange(12))&1)*(2**w-1))-2**(w-1)
    uniform = rng.integers(-2**(w-1),2**(w-1),size=(4096,12))
    _,g,y = link(781,4096,.95,12)
    air,_ = quantize(words(g,y),w)
    return np.vstack([np.zeros((1,12),int),rails,uniform,air])
