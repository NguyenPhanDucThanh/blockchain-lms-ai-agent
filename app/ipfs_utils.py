import os, io, json, hashlib, time
from typing import Tuple

# Optional IPFS client (works if a local daemon is running at /ip4/127.0.0.1/tcp/5001)
try:
    import ipfshttpclient  # type: ignore
    _HAS_IPFS = True
except Exception:
    ipfshttpclient = None
    _HAS_IPFS = False

IPFS_MULTIADDR = os.environ.get("IPFS_API_MULTIADDR", "/ip4/127.0.0.1/tcp/5001")

def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def upload_bytes(data: bytes, filename: str = "artifact.bin") -> Tuple[str, str]:
    """Upload bytes to IPFS if available; else store locally and return pseudo-CID.
    Returns (cid, uri) where uri = ipfs://<cid> (real or pseudo).
    """
    # Try real IPFS
    if _HAS_IPFS:
        try:
            client = ipfshttpclient.connect(IPFS_MULTIADDR)
            res = client.add_bytes(data)
            cid = res if isinstance(res, str) else str(res)
            return cid, f"ipfs://{cid}"
        except Exception:
            pass

    # Fallback: local store and pseudo CID (sha256)
    cid = _sha256(data)
    out_dir = os.path.join(os.path.dirname(__file__), "local_ipfs")
    os.makedirs(out_dir, exist_ok=True)
    # store by cid
    with open(os.path.join(out_dir, cid + "_" + filename), "wb") as f:
        f.write(data)
    return cid, f"ipfs://{cid}"

def upload_json(obj: dict, filename: str = "metadata.json") -> Tuple[str, str]:
    data = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode("utf-8")
    return upload_bytes(data, filename=filename)
