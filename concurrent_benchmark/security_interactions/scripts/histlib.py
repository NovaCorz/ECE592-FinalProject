"""Readers and estimators for the dudect_gcm_hist output (security_interactions/).
All statistics are computed exactly from 1-tick histograms of the samples dudect pushed to its tests.
Samples >= HMAX ticks (interrupts, preemption) are kept as overflow count/sum/sumsq; they enter uncropped
moments but never a cropped estimate (every cropping threshold used here is far below HMAX)."""
import gzip, json, pathlib
import numpy as np

REC = None


def load(prefix):
    """-> meta (json), H (chunks x 2 x HMAX uint32 counts), OV (chunks x 2 x 3 [n,sum,sumsq]), hdr (chunks x 4)."""
    prefix = pathlib.Path(prefix)
    meta = json.load(open(f"{prefix}.json"))
    hmax = meta["hmax"]
    p = pathlib.Path(f"{prefix}.hist.gz")
    raw = gzip.open(p).read() if p.exists() else open(f"{prefix}.hist", "rb").read()
    rec = 16 + 8 * hmax + 48
    k = len(raw) // rec
    assert k * rec == len(raw), "truncated histogram file"
    hdr = np.empty((k, 4), np.int32)
    H = np.empty((k, 2, hmax), np.uint32)
    OV = np.empty((k, 2, 3))
    for i in range(k):
        b = raw[i * rec:(i + 1) * rec]
        hdr[i] = np.frombuffer(b[:16], np.int32)
        H[i] = np.frombuffer(b[16:16 + 8 * hmax], np.uint32).reshape(2, hmax)
        OV[i] = np.frombuffer(b[16 + 8 * hmax:], np.float64).reshape(2, 3)
    return meta, H, OV, hdr


V = None


def _v(h):
    global V
    if V is None or len(V) != h.shape[-1]:
        V = np.arange(h.shape[-1], dtype=np.float64)
    return V


def moments(h, below=None):
    """n, mean, var of a 1-D histogram restricted to values < below."""
    v = _v(h)
    if below is not None:
        h = h[:int(below)]
        v = v[:int(below)]
    h = h.astype(np.float64)
    n = h.sum()
    m = (h * v).sum() / n
    var = (h * (v - m) ** 2).sum() / (n - 1)
    return n, m, var


def welch(h0, h1, below=None):
    n0, m0, v0 = moments(h0, below)
    n1, m1, v1 = moments(h1, below)
    se = np.sqrt(v0 / n0 + v1 / n1)
    return dict(n0=n0, n1=n1, m0=m0, m1=m1, sd0=np.sqrt(v0), sd1=np.sqrt(v1), delta=m1 - m0, se=se, t=(m1 - m0) / se)


def threshold(hpool, ovn, q):
    """Smallest integer T such that the fraction of pooled samples < T is >= q (overflow counted at the top)."""
    c = np.cumsum(hpool.astype(np.float64))
    tot = c[-1] + ovn
    return int(np.searchsorted(c, q * tot) + 1)


def quantile(h, ovn, q):
    c = np.cumsum(h.astype(np.float64))
    return float(np.searchsorted(c, q * (c[-1] + ovn)))


def dudect_t_from_hist(H, OV, percentiles):
    """Recompute dudect's raw and cropped t-tests from the summed histograms (pipeline validation).
    dudect crops with 'difference < percentile'; raw test includes overflow samples."""
    h = H.sum(0).astype(np.float64)
    ov = OV.sum(0)
    v = _v(h[0])
    out = []
    # raw test with overflow
    st = []
    for c in (0, 1):
        n = h[c].sum() + ov[c, 0]
        s = (h[c] * v).sum() + ov[c, 1]
        ss = (h[c] * v * v).sum() + ov[c, 2]
        m = s / n
        st.append((n, m, (ss - n * m * m) / (n - 1)))
    out.append((st[1][1] - st[0][1]) / np.sqrt(st[0][2] / st[0][0] + st[1][2] / st[1][0]))
    for p in percentiles:
        w = welch(h[0], h[1], below=p)
        out.append(w["t"])
    return np.array(out)
