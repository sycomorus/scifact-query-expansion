"""Generate pseudo-documents using only claim text, never evidence documents."""
import argparse
import csv
import hashlib
import json
import platform
import time
from pathlib import Path

from .data import digest, read_jsonl, write_json

MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
SYSTEM = "You write hypothetical scientific abstracts for a literature retrieval system."
PROMPT = """Write a short hypothetical scientific abstract (60-90 words) relevant to the claim below.
Include biomedical terminology and alternative expressions that would help find research supporting or refuting the claim.
Preserve the entities and the topic. Do not invent paper titles, author names, citations or numerical results.
Output only the abstract, without a preamble. This text is a search aid, not factual evidence.

Claim: {query}"""
MODEL_FILES = ["config.json", "generation_config.json", "tokenizer.json", "tokenizer_config.json",
               "vocab.json", "merges.txt", "model.safetensors", "README.md", "LICENSE"]


def fetch_model(model_dir):
    import requests
    model_dir = Path(model_dir)
    receipt = model_dir / "download_receipt.json"
    if receipt.exists():
        saved = json.loads(receipt.read_text())
        if saved["model"] == MODEL and saved["revision"] == REVISION and all(
                (model_dir / f).is_file() for f in MODEL_FILES):
            return
    # Direct GET also works behind proxies that break Hub's HEAD metadata checks.
    model_dir.mkdir(parents=True, exist_ok=True)
    api = requests.get(f"https://huggingface.co/api/models/{MODEL}/revision/{REVISION}",
                       params={"blobs": "true"}, timeout=60)
    api.raise_for_status()
    info = api.json()
    if info["sha"] != REVISION:
        raise ValueError("Model revision mismatch")
    files = {x["rfilename"]: x for x in info["siblings"]}

    def verified(path, spec):
        if not path.is_file() or path.stat().st_size != spec["size"]:
            return False
        if "lfs" in spec:
            return digest(path) == spec["lfs"]["sha256"]
        content = path.read_bytes()
        return hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest() == spec["blobId"]

    for filename in MODEL_FILES:
        path, spec = model_dir / filename, files[filename]
        if verified(path, spec):
            continue
        print(f"Downloading {filename} ({spec['size'] / 1e6:.1f} MB)", flush=True)
        temp = path.with_suffix(path.suffix + ".part")
        for attempt in range(3):
            try:
                with requests.get(f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{filename}",
                                  params={"download": "true", "attempt": attempt},
                                  stream=True, timeout=(30, 120)) as response:
                    response.raise_for_status()
                    with temp.open("wb") as out:
                        for block in response.iter_content(1024 * 1024):
                            out.write(block)
                if not verified(temp, spec):
                    raise ValueError(f"Model file checksum mismatch: {filename}")
                temp.replace(path)
                break
            except (requests.RequestException, ValueError):
                if attempt == 2:
                    raise
    write_json(receipt, {"model": MODEL, "revision": REVISION,
                         "sha256": {f: digest(model_dir / f) for f in MODEL_FILES}})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="data/scifact")
    parser.add_argument("--split", choices=["train", "test"], default="test")
    parser.add_argument("--output", default="artifacts/expansions.test.jsonl")
    parser.add_argument("--model-dir", default="models/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--device", default="auto", help="auto, cpu, cuda:0, ...")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--max-new-tokens", type=int, default=128)
    parser.add_argument("--limit", type=int, help="Smoke test only; use a separate output")
    parser.add_argument("--download-only", action="store_true")
    args = parser.parse_args()
    if args.batch_size < 1 or args.max_new_tokens < 1 or (args.limit is not None and args.limit < 1):
        parser.error("batch-size, max-new-tokens and limit must be positive")
    fetch_model(args.model_dir)
    if args.download_only:
        print(f"Verified model at {args.model_dir}")
        return
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    # Only use qrels' query IDs to select the public split, not evidence IDs or labels.
    queries = read_jsonl(Path(args.data) / "queries.jsonl")
    with (Path(args.data) / "qrels" / f"{args.split}.tsv").open() as f:
        ids = sorted({row["query-id"] for row in csv.DictReader(f, delimiter="\t")})
    if args.limit:
        ids = ids[:args.limit]
    config = {"model": MODEL, "revision": REVISION, "system": SYSTEM, "prompt_template": PROMPT,
              "split": args.split, "query_ids": ids, "queries_sha256": digest(Path(args.data) / "queries.jsonl"),
              "max_new_tokens": args.max_new_tokens, "batch_size": args.batch_size,
              "do_sample": False, "num_beams": 1, "seed": 42}
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    metadata = output.with_suffix(".meta.json")
    existing = {}
    if output.exists() and output.stat().st_size:
        if not metadata.exists() or json.loads(metadata.read_text())["config"] != config:
            raise ValueError("Existing output has a different configuration; choose a new output path")
        with output.open(encoding="utf-8") as f:
            for line in f:
                item = json.loads(line)
                qid = item["query_id"]
                if qid in existing or qid not in ids or item["query"] != queries[qid]["text"]:
                    raise ValueError("Duplicate, stale or mismatched cached generation")
                if not item["pseudo_document"].strip():
                    raise ValueError("Empty cached generation")
                existing[qid] = item
    pending = [qid for qid in ids if qid not in existing]
    if not pending:
        print(f"All {len(ids)} queries already cached")
        return
    device = args.device
    if device == "auto":
        device = (f"cuda:{max(range(torch.cuda.device_count()), key=lambda i: torch.cuda.mem_get_info(i)[0])}"
                  if torch.cuda.is_available() else "cpu")
    dtype = torch.float32 if device == "cpu" else torch.float16
    torch.manual_seed(42)
    torch.set_num_threads(4)
    tokenizer = AutoTokenizer.from_pretrained(args.model_dir, local_files_only=True, padding_side="left")
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    start = time.perf_counter()
    model = AutoModelForCausalLM.from_pretrained(args.model_dir, local_files_only=True,
                                               torch_dtype=dtype, attn_implementation="sdpa").to(device).eval()
    load_s = time.perf_counter() - start
    previous = json.loads(metadata.read_text()) if metadata.exists() and existing else {}
    sessions = previous.get("sessions", [])
    session = {"device": device, "dtype": str(dtype), "python": platform.python_version(),
               "torch": torch.__version__, "transformers": transformers.__version__,
               "model_load_seconds": load_s,
               "gpu": torch.cuda.get_device_name(device) if device.startswith("cuda") else None,
               "generated_queries": 0, "generation_seconds": 0.0}
    sessions.append(session)
    write_json(metadata, {"config": config, "sessions": sessions})
    for offset in range(0, len(pending), args.batch_size):
        batch_ids = pending[offset:offset + args.batch_size]
        prompts = [tokenizer.apply_chat_template([
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": PROMPT.format(query=queries[qid]["text"])}],
            tokenize=False, add_generation_prompt=True) for qid in batch_ids]
        inputs = tokenizer(prompts, padding=True, return_tensors="pt").to(device)
        if device.startswith("cuda"):
            torch.cuda.synchronize(device)
        started = time.perf_counter()
        with torch.inference_mode():
            generated = model.generate(**inputs, max_new_tokens=args.max_new_tokens, do_sample=False,
                                       num_beams=1, temperature=None, top_p=None, top_k=None,
                                       pad_token_id=tokenizer.pad_token_id)
        if device.startswith("cuda"):
            torch.cuda.synchronize(device)
        elapsed = time.perf_counter() - started
        session["generation_seconds"] += elapsed
        records = []
        for qid, sequence in zip(batch_ids, generated):
            new = sequence[inputs["input_ids"].shape[1]:].tolist()
            eos_ids = model.generation_config.eos_token_id
            eos_ids = set(eos_ids if isinstance(eos_ids, list) else [eos_ids])
            stop = next((i for i, token in enumerate(new) if token in eos_ids), len(new))
            text = tokenizer.decode(new[:stop], skip_special_tokens=True).strip()
            if not text:
                raise ValueError(f"Empty generation for {qid}; batch not written")
            records.append({"query_id": qid, "query": queries[qid]["text"], "pseudo_document": text,
                            "generated_tokens": stop, "hit_token_limit": stop == args.max_new_tokens,
                            "batch_seconds_per_query": elapsed / len(batch_ids)})
        with output.open("a", encoding="utf-8") as f:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        session["generated_queries"] += len(batch_ids)
        write_json(metadata, {"config": config, "sessions": sessions})
        print(f"Generated {len(existing) + offset + len(batch_ids)}/{len(ids)} on {device}; "
              f"batch {elapsed:.2f}s", flush=True)


if __name__ == "__main__":
    main()
