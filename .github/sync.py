from concurrent.futures import ThreadPoolExecutor
from hashlib import md5
import mimetypes
import os
from pathlib import Path
import re

import boto3
from botocore.exceptions import ClientError
from botocore.config import Config

bucket = os.environ["AWS_BUCKET"]
if bucket != "naihe-blogcdn":
    raise ValueError("Unexpected BlogCDN bucket")
s3 = boto3.client("s3", endpoint_url="https://s3.bitiful.net", region_name="cn-east-1",
                  config=Config(connect_timeout=10, retries={"max_attempts": 3}, max_pool_connections=12))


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
        if obj["ETag"].strip('"') != etag:
            return None
        return (obj.get("CacheControl") == cache
                and obj["ContentType"] == mime)

    try:
        state = matches()
        if state:
            return 0
    except ClientError as exc:
        if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
        state = None
    params = dict(Bucket=bucket, Key=key, ContentType=mime, CacheControl=cache)
    if state is False:
        try:
            s3.copy_object(**params, CopySource={"Bucket": bucket, "Key": key},
                           MetadataDirective="REPLACE", CopySourceIfMatch=f'"{etag}"')
            if matches():
                return 1
        except ClientError as exc:
            if exc.response["ResponseMetadata"]["HTTPStatusCode"] not in (400, 405, 501):
                raise
    s3.put_object(**params, Body=content)
    if not matches():
        raise RuntimeError(f"Verification failed for {key}")
    return 1


assets = [Path(name) for name in ("avatar.webp", "background.webp", "index.html")]
for folder in ("badge", "fonts", "img", "js", "pdf"):
    assets.extend(p for p in Path(folder).rglob("*") if p.is_file() and p.stat().st_size)


def priority(path):
    if path.suffix in {".css", ".html"}:
        return 2
    if path.parent.name in {"split", "thumb", "mobile"} or path.name.startswith("home-"):
        return 0
    return 1


with ThreadPoolExecutor(max_workers=12) as pool:
    for group in range(3):
        batch = [path for path in assets if priority(path) == group]
        changed = sum(pool.map(upload, batch))
        print(f"Verified {len(batch)} assets, uploaded or updated {changed}", flush=True)
