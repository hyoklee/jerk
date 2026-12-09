"""Read the MM-CleanJerk dataset out of clio-core (CTE).

`clio-cae mm_cleanjerk.omni.yaml` range-read Dataset.zip on Zenodo and ingested,
under the tag prefix "jerk":
  jerk                                     blob "manifest": one line per object
                                           (path, size, file_id, zip member, tag)
  jerk/Dataset.zip/<file>.csv, code/...    a file stored as bytes: read_bytes(tag)
  jerk/Dataset.zip/sets/set_XXXX.h5/<group>
                                           blob "attributes": an HDF5 group's
                                           attributes as JSON (attributes(tag)),
                                           e.g. "metadata", "participant_metadata"
  jerk/Dataset.zip/sets/set_XXXX.h5/<group>/<dataset>
                                           an HDF5 dataset: read_array(tag) gives a
                                           numpy array; blob "description" holds
                                           "tensor<dtype, dims...>" (dtype also
                                           "S<n>" fixed or "vstring" variable-
                                           length strings), blob
                                           "attributes" its attributes as JSON
Environment: `source ./clio_env.sh` first (clio-core bin/ on PYTHONPATH and
LD_LIBRARY_PATH, CLIO_SERVER_CONF pointing at the runtime config).
"""
import io
import json
import os
import re

import numpy as np

import clio_cte_core_ext as cte

_DTYPES = {"float32": np.float32, "float64": np.float64, "int8": np.int8,
           "int16": np.int16, "int32": np.int32, "int64": np.int64,
           "uint8": np.uint8, "uint16": np.uint16, "uint32": np.uint32,
           "uint64": np.uint64}
_client = None
PREFIX = "jerk"
ZIP = "Dataset.zip"


def connect():
    """Attach to the running clio-core runtime (once per process)."""
    global _client
    if _client is None:
        if not cte.clio_init(cte.RuntimeMode.kClient, False):
            raise RuntimeError("clio_init failed: is the runtime up?")
        if not cte.initialize_cte(os.environ["CLIO_SERVER_CONF"], cte.PoolQuery.Local()):
            raise RuntimeError("initialize_cte failed")
        _client = cte.get_cte_client()
    return _client


def tags(regex):
    """Tag names matching a full-string regex, e.g. r"jerk/Dataset.zip/sets/set_0001.h5/.*"."""
    return connect().TagQuery(regex, 0, cte.PoolQuery.Local())


def blobs(tag_name):
    """Blob names stored under one tag."""
    connect()
    return list(cte.Tag(tag_name).GetContainedBlobs())


def _blob(tag, name):
    return tag.GetBlob(name, tag.GetBlobSize(name))


def _chunks(tag):
    names = [b for b in tag.GetContainedBlobs() if b.startswith("chunk_")]
    names.sort(key=lambda b: int(b[6:]))
    return b"".join(_blob(tag, b) for b in names)


def manifest(prefix=PREFIX):
    """Rows of the manifest: dicts with path, size, file_id, member, tag."""
    connect()
    text = _blob(cte.Tag(prefix), "manifest").decode()
    rows = []
    for line in text.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        path, size, file_id, member, tag = line.split("\t")
        rows.append(dict(path=path, size=int(size), file_id=int(file_id),
                         member=member, tag=tag))
    return rows


def describe(tag_name):
    """The "description" blob of a dataset tag, e.g. "tensor<float32, 6500, 26, 3>"."""
    connect()
    return _blob(cte.Tag(tag_name), "description").decode()


def attributes(tag_name):
    """HDF5 attributes stored with a file or dataset tag, as a dict ({} if none)."""
    connect()
    t = cte.Tag(tag_name)
    if "attributes" not in t.GetContainedBlobs():
        return {}
    return json.loads(_blob(t, "attributes").decode() or "{}")


def read_array(tag_name):
    """A dataset ingested by the HDF5 assimilator, as a numpy array."""
    connect()
    t = cte.Tag(tag_name)
    desc = _blob(t, "description").decode().strip()
    m = re.fullmatch(r"tensor<(\w+)((?:, *\d+)*)>", desc)
    if not m:
        raise ValueError(f"{tag_name}: unexpected description {desc!r}")
    kind = m.group(1)
    shape = tuple(int(x) for x in re.findall(r"\d+", m.group(2)))
    if kind == "vstring":  # variable-length strings, each NUL-terminated
        raw = _chunks(t)
        items = raw.split(b"\0")[:-1] if raw else []
        return np.array([x.decode("utf-8") for x in items], dtype=object).reshape(shape)
    dtype = np.dtype(kind) if re.fullmatch(r"S\d+", kind) else _DTYPES[kind]
    if 0 in shape:
        return np.zeros(shape, dtype)
    return np.frombuffer(_chunks(t), dtype=dtype).reshape(shape)


def read_bytes(tag_name):
    """A file ingested as binary (e.g. a CSV), as bytes."""
    connect()
    return _chunks(cte.Tag(tag_name))


def read_csv(name, **kw):
    """One of the root CSV tables by file name, as a pandas DataFrame."""
    import pandas as pd
    return pd.read_csv(io.BytesIO(read_bytes(f"{PREFIX}/{ZIP}/{name}")),
                       encoding="utf-8-sig", **kw)


def set_tag(set_id, dataset=""):
    """Tag of a set file, or of one of its datasets ("imu_data/accel")."""
    t = f"{PREFIX}/{ZIP}/sets/{set_id}.h5"
    return f"{t}/{dataset}" if dataset else t
