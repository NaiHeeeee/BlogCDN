from concurrent.futures import ThreadPoolExecutor
from hashlib import md5
import mimetypes
import os
from pathlib import Path
import re

import boto3
from botocore.exceptions import ClientError

bucket = os.environ["AWS_BUCKET"]
if bucket != "naihe-blogcdn":
    raise ValueError("Unexpected BlogCDN bucket")
s3 = boto3.client("s3", endpoint_url="https://s3.bitiful.net", region_name="cn-east-1")


def upload(path):
    key = path.as_posix()
    content = path.read_bytes()
    etag = md5(content).hexdigest()
    mime = mimetypes.guess_type(key)[0] or "application/octet-stream"
    if re.search(r"/(?:[\w-]+-)?[0-9a-f]{10,12}\.woff2$", key):
        cache = "public, max-age=31536000, immutable"
    elif path.suffix in {".css", ".js"}:
        cache = "public, max-age=3600, must-revalidate"
    elif path.suffix == ".html":
        cache = "no-cache"
    else:
        cache = "public, max-age=2592000"

    def matches():
        obj = s3.head_object(Bucket=bucket, Key=key)
        return (obj["ETag"].strip('"') == etag and obj.get("CacheControl") == cache
                and obj["ContentType"] == mime)

    try:
        if matches():
            return 0
    except ClientError as exc:
        if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
    s3.put_object(Bucket=bucket, Key=key, Body=content, ContentType=mime, CacheControl=cache)
    if not matches():
        raise RuntimeError(f"Verification failed for {key}")
    return 1


assets = [Path(name) for name in ("avatar.webp", "background.webp", "index.html")]
for folder in ("badge", "fonts", "img", "js", "pdf"):
    assets.extend(p for p in Path(folder).rglob("*") if p.is_file() and p.stat().st_size)
with ThreadPoolExecutor(max_workers=6) as pool:
    changed = sum(pool.map(upload, [p for p in assets if p.suffix not in {".css", ".html"}]))
for page in assets:
    if page.suffix in {".css", ".html"}:
        changed += upload(page)
print(f"Verified {len(assets)} assets, uploaded {changed}")
