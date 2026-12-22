#!/usr/bin/env python3
"""Usage: GH_TOKEN=... python3 upload.py FILE  -> prints a direct download link."""
import base64, json, os, sys, time, urllib.parse, urllib.request
REPO, BRANCH = "adam1442/upload-website", "files"
src = sys.argv[1]
path = f"u/{int(time.time() * 1000)}/{os.path.basename(src).replace(' ', '-')}"
quoted = urllib.parse.quote(path)
with open(src, "rb") as f:
    body = {"message": "upload", "branch": BRANCH, "content": base64.b64encode(f.read()).decode()}
req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/contents/{quoted}",
    data=json.dumps(body).encode(), method="PUT",
    headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"], "User-Agent": "uploader"})
urllib.request.urlopen(req)
print(f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{quoted}")
