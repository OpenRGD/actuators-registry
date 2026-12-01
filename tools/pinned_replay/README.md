# ACT-02B.3B.4A — Pinned validator replay kit

Public-code-only offline handoff. No commercial draft, private manifest, private digest, source document or report is included in GitHub or its Actions artifacts. Pinned upstream fefb64f6b99cdff602b796b174a56426116bf6e9, exact tree and ten imported blobs; dependencies are downloaded only for the public code kit. CI executes synthetic fixtures only. A successful CI is not evidence that the six private drafts were replayed.

Download the `act-pinned-validator-replay-kit` artifact from the successful workflow run. Unzip into a new directory outside the private lab. Linux x86_64 CPython 3.12 and 3.13 wheelhouses (other platforms need their own dependency environment). From kit:

```sh
sha256sum -c SHA256SUMS
git clone --branch act-pinned-replay upstream.bundle upstream
git -C upstream rev-parse HEAD
python3.12 -m venv .venv
.venv/bin/python -m pip install --no-index --find-links wheelhouse -r requirements.resolved.txt
umask 077
.venv/bin/python -I -B replay_private.py --checkout "$PWD/upstream" --lab-zip /path/to/ACT-02B3B3-private-lab.zip --out /private/path/semantic-report.private.json
```

For CPython 3.13, use python3.13, wheelhouse-cp313 and requirements.resolved.cp313.txt instead.

The runner reads a bounded ZIP in memory, validates paths, exact commit and tree, required Git blobs, dependency version, manifest digest pins, schema bytes and per-draft hashes. Executes original A/model-pin, B and C validators independently. Private output includes error and normalized report per stage; do not commit it. The original archive remains unchanged. 18 stages (6 x 3), all must pass for candidate semantic acceptance. Structural validity is not truth, rights clearance, identity allocation, physical applicability, admission or publication. No SQL or deployment. Original dataset, rights and production writer HOLD. 
