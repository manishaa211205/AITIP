import hashlib, math, re
from urllib.parse import urlparse

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(v)))

def entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts=[0]*256
    for b in data: counts[b]+=1
    n=len(data)
    return -sum((c/n)*math.log2(c/n) for c in counts if c)

def extract_urls(text: str):
    pattern=r'https?://[^\s<>"\']+|www\.[^\s<>"\']+'
    return re.findall(pattern, text, flags=re.I)

def domain_from_url(url: str) -> str:
    val=url if '://' in url else 'http://'+url
    try:
        return (urlparse(val).hostname or '').lower()
    except Exception:
        return ''
