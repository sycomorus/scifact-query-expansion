"""Download the official BEIR archive and validate IDs before evaluation."""
import csv
import hashlib
import json
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

URL = "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip"
MD5 = "5f7d1de60b170fc8027bb7898e2efca1"
FILES = ("corpus.jsonl", "queries.jsonl", "qrels/train.tsv", "qrels/test.tsv")


def digest(path, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def download(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    archive = root / "scifact.zip"
    if not archive.exists() or digest(archive, "md5") != MD5:
        temp = archive.with_suffix(".zip.part")
        print(f"Downloading {URL}", flush=True)
        with urllib.request.urlopen(URL, timeout=120) as response, temp.open("wb") as out:
            while block := response.read(1024 * 1024):
                out.write(block)
        if digest(temp, "md5") != MD5:
            raise ValueError("Archive checksum mismatch; partial download was not extracted")
        temp.replace(archive)
    target = root / "scifact"
    # Extract only these known paths, never arbitrary paths from an archive.
    with zipfile.ZipFile(archive) as z:
        for name in FILES:
            output = target / name
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(z.read("scifact/" + name))
    corpus, queries, qrels = load(target, "test")
    _, _, train = load(target, "train")
    if set(train) & set(qrels):
        raise ValueError("Train/test query IDs overlap")
    manifest = {
        "source": URL, "download_checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "archive_md5": MD5, "archive_sha256": digest(archive),
        "files_sha256": {name: digest(target / name) for name in FILES},
        "documents": len(corpus), "queries_in_file": len(queries),
        "test_queries": len(qrels), "train_queries": len(train),
        "test_positive_judgments": sum(len(v) for v in qrels.values()),
        "note": "BEIR test is the retrieval benchmark split; not SciFact's original hidden test.",
        "upstream": "https://github.com/allenai/scifact",
        "license_reference": "https://github.com/allenai/scifact/blob/master/LICENSE.md",
    }
    write_json(root / "manifest.json", manifest)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


def read_jsonl(path):
    result = {}
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            key = str(item["_id"])
            if key in result:
                raise ValueError(f"Duplicate ID {key} in {path}")
            result[key] = item
    return result


def load(root, split="test"):
    root = Path(root)
    corpus = read_jsonl(root / "corpus.jsonl")
    queries = read_jsonl(root / "queries.jsonl")
    qrels = {}
    with (root / "qrels" / f"{split}.tsv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            qid, did, rel = str(row["query-id"]), str(row["corpus-id"]), int(row["score"])
            if qid not in queries or did not in corpus:
                raise ValueError(f"Unresolved qrel {qid}/{did}")
            if rel > 0:
                if did in qrels.setdefault(qid, {}):
                    raise ValueError(f"Duplicate qrel {qid}/{did}")
                qrels[qid][did] = rel
    if not corpus or not qrels:
        raise ValueError("Empty corpus or positive qrels")
    return corpus, queries, qrels
