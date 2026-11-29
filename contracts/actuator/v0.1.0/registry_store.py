"""ACT-02A: transactional local private prototype. NO public publication path."""
from __future__ import annotations
from contextlib import contextmanager
import json
from pathlib import Path
import re
import sqlite3

from validate import (ROOT, Invalid, VOCAB, parse, model_pin, read_model,
                      read_pin, verify_successor, _schema, _shape, _revision)
from assertions import inspect_bundle, sha, require, definition_pins

PROFILE = "OPENRGD_ACTUATOR_PRIVATE_SNAPSHOT_JSON_BYTES_SHA256_V0_1"
SCHEMA = _schema("private-snapshot.schema.json")
DB_SCHEMA = ROOT / "registry" / "private_store.sql"
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
MAX_PAGE = 50
MAX_SNAPSHOT_ARTIFACT_BYTES = 16 * 1024 * 1024

def encoded(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, allow_nan=False,
                       separators=(",",":"))+"\n").encode("utf-8")

def digest_value(value):
    require(isinstance(value,str) and DIGEST.fullmatch(value) is not None,"INVALID_DIGEST")
    return value

class PrivateStore:
    """Single local trusted process / operator DB. No network, user ACL or public service."""
    def __init__(self,path):
        self.db=sqlite3.connect(path, timeout=5, isolation_level=None)
        self.db.execute("PRAGMA foreign_keys=ON")
        try:
            version=self.db.execute("PRAGMA user_version").fetchone()[0]
            if version==0:
                require(not self.db.execute("SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchone(),
                        "UNRECOGNIZED_DATABASE")
                self.db.executescript(DB_SCHEMA.read_text(encoding="utf-8"))
            else:
                require(version==1,"UNSUPPORTED_DATABASE_VERSION")
            require(self.db.execute("PRAGMA foreign_keys").fetchone()[0]==1,"FOREIGN_KEYS_DISABLED")
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()
    def __enter__(self):
        return self
    def __exit__(self,*args):
        self.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def _put(self,raw):
        key=sha(raw)
        old=self.db.execute("SELECT payload FROM artifact WHERE digest=?",(key,)).fetchone()
        if old is None:
            self.db.execute("INSERT INTO artifact(digest,payload) VALUES(?,?)",(key,raw))
        else:
            require(old[0]==raw,"ARTIFACT_BYTES_MISMATCH")
        return key

    def _get(self,key):
        digest_value(key)
        row=self.db.execute("SELECT payload FROM artifact WHERE digest=?",(key,)).fetchone()
        require(row is not None,"ARTIFACT_NOT_FOUND")
        require(isinstance(row[0],bytes) and sha(row[0])==key,"ARTIFACT_INTEGRITY_FAILURE")
        return row[0]

    def _definitions(self):
        pins=definition_pins()
        for name,key in (("ontology.json","ontology_sha256"),("assertion-policy.json","assertion_policy_sha256")):
            require(self._put((ROOT/name).read_bytes())==pins[key],"DEFINITION_PIN_MISMATCH")
        return pins

    def stage(self, model_raw, bundle_raw, source_bytes=None):
        """Atomic A/B validation and insert; byte-identical replay is idempotent."""
        inspected=inspect_bundle(model_raw,bundle_raw,source_bytes)
        model,_=read_model(model_raw)
        pin=inspected["model_pin"]
        prior=model["predecessor"]
        with self.transaction():
            self._definitions()
            existing=self.db.execute("SELECT digest,data_class,predecessor_digest FROM model_revision WHERE model_id=? AND revision=?",
                                     (pin["model_id"],pin["revision"])).fetchone()
            wanted=(pin["digest"],model["data_class"],None if prior is None else prior["digest"])
            if existing is not None:
                require(existing==wanted and self._get(pin["digest"])==model_raw,"MODEL_REVISION_CONFLICT")
            else:
                if prior is not None:
                    prev=self.db.execute("SELECT digest,data_class FROM model_revision WHERE model_id=? AND revision=?",
                                         (prior["model_id"],prior["revision"])).fetchone()
                    require(prev==(prior["digest"],model["data_class"]),"PREDECESSOR_NOT_ADMITTED")
                    verify_successor(self._get(prior["digest"]),model_raw)
                self._put(model_raw)
                self.db.execute("INSERT INTO model_revision(model_id,revision,digest,data_class,predecessor_digest) VALUES(?,?,?,?,?)",
                                (pin["model_id"],pin["revision"],*wanted))
            bundle_digest=self._put(bundle_raw)
            require(bundle_digest==inspected["bundle_digest"],"BUNDLE_DIGEST_MISMATCH")
            current=self.db.execute("SELECT model_digest FROM assertion_bundle WHERE digest=?",(bundle_digest,)).fetchone()
            if current is None:
                self.db.execute("INSERT INTO assertion_bundle VALUES(?,?)",(bundle_digest,pin["digest"]))
            else:
                require(current[0]==pin["digest"],"BUNDLE_MODEL_MISMATCH")
        # Raw source documents are deliberately not persisted, nor is byte match treated as rights proof.
        return {"model_pin":pin,"bundle_digest":bundle_digest,"state":"PRIVATE_CANDIDATE",
                "publication_authorized":False,"physical_execution_authorized":False}

    def _check_snapshot_budget(self, selections):
        keys={s["model_pin"]["digest"] for s in selections}
        keys.update(d for s in selections for d in s["bundle_digests"])
        total=0
        for key in keys:
            row=self.db.execute("SELECT length(payload) FROM artifact WHERE digest=?",(key,)).fetchone()
            require(row is not None,"ARTIFACT_NOT_FOUND")
            total+=row[0]
            require(total<=MAX_SNAPSHOT_ARTIFACT_BYTES,"SNAPSHOT_ARTIFACT_BUDGET")

    def _resolve(self,selection, data_class):
        pin=read_pin(encoded(selection["model_pin"]))
        row=self.db.execute("SELECT digest,data_class FROM model_revision WHERE model_id=? AND revision=?",
                            (pin["model_id"],pin["revision"])).fetchone()
        require(row==(pin["digest"],data_class),"MODEL_NOT_IN_PRIVATE_STORE_OR_CLASS_MISMATCH")
        model_raw=self._get(pin["digest"])
        require(model_pin(model_raw)==pin,"STORED_MODEL_PIN_MISMATCH")
        model,_=read_model(model_raw)
        require(model["data_class"]==data_class,"STORED_MODEL_CLASS_MISMATCH")
        claims=[]
        for key in selection["bundle_digests"]:
            match=self.db.execute("SELECT model_digest FROM assertion_bundle WHERE digest=?",(key,)).fetchone()
            require(match==(pin["digest"],),"BUNDLE_NOT_BOUND_TO_MODEL")
            raw=self._get(key)
            report=inspect_bundle(model_raw,raw)
            require(report["bundle_digest"]==key,"BUNDLE_DIGEST_MISMATCH")
            claims.append((key,parse(raw),report))
        return model,claims

    def seal_preview(self,data_class,selections):
        """No implicit latest or automatic inclusion of evidence. Explicit private set."""
        require(isinstance(selections,list) and len(selections)<=64,"INVALID_SELECTIONS")
        candidate={"schema_version":"0.1.0-candidate","record_kind":"actuator_private_snapshot",
                   "maturity":"candidate","visibility":"private_preview","data_class":data_class,
                   "digest_profile":PROFILE,"definition_pins":definition_pins(),"models":selections,
                   "publication_authorized":False,"physical_execution_authorized":False}
        _shape(SCHEMA,candidate)
        for s in selections:_revision(s["model_pin"]["revision"])
        ids=[x["model_pin"]["model_id"] for x in selections]
        require(len(set(ids))==len(ids),"DUPLICATE_MODEL_IN_SNAPSHOT")
        candidate["models"]=sorted([{"model_pin":s["model_pin"],"bundle_digests":sorted(s["bundle_digests"])}
                                   for s in selections],key=lambda s:s["model_pin"]["model_id"])
        raw=encoded(candidate)
        # Match A's bounded strict parser on persisted snapshot.
        parse(raw)
        with self.transaction():
            self._definitions()
            self._check_snapshot_budget(candidate["models"])
            for selection in candidate["models"]:
                self._resolve(selection,data_class)
            key=self._put(raw)
            self.db.execute("INSERT OR IGNORE INTO private_snapshot VALUES(?)",(key,))
        return key

    def read_snapshot(self,key):
        digest_value(key)
        require(self.db.execute("SELECT 1 FROM private_snapshot WHERE digest=?",(key,)).fetchone() is not None,
                "PRIVATE_SNAPSHOT_NOT_FOUND")
        raw=self._get(key)
        m=parse(raw);_shape(SCHEMA,m)
        require(m["definition_pins"]==definition_pins(),"READER_DEFINITION_VERSION_UNSUPPORTED")
        for d in m["definition_pins"].values():self._get(d)
        ids=[s["model_pin"]["model_id"] for s in m["models"]]
        require(ids==sorted(set(ids)),"SNAPSHOT_ORDER_OR_DUPLICATE")
        self._check_snapshot_budget(m["models"])
        for s in m["models"]:
            require(s["bundle_digests"]==sorted(set(s["bundle_digests"])),"BUNDLE_ORDER_OR_DUPLICATE")
            self._resolve(s,m["data_class"])
        return m

    def read_member(self,snapshot_digest,artifact_digest):
        """Private only; membership and integrity checked. Not a public blob resolver."""
        m=self.read_snapshot(snapshot_digest)
        allowed=set(m["definition_pins"].values())|{snapshot_digest}
        for s in m["models"]:
            allowed.add(s["model_pin"]["digest"]);allowed.update(s["bundle_digests"])
        require(artifact_digest in allowed,"ARTIFACT_NOT_IN_SNAPSHOT")
        return self._get(artifact_digest)

    def query(self,snapshot_digest,*,query="",energy_domain=None,quantity=None,limit=20,cursor=None):
        """Stable private page. Quantity filter means declared, not known/comparable."""
        require(type(limit) is int and 1<=limit<=MAX_PAGE,"INVALID_LIMIT")
        require(isinstance(query,str) and len(query)<=128,"INVALID_QUERY")
        require(energy_domain is None or energy_domain in VOCAB["terms"]["energy_domain"],"INVALID_DOMAIN")
        require(quantity is None or quantity in VOCAB["quantities"],"INVALID_QUANTITY")
        filters={"query":query,"energy_domain":energy_domain,"quantity":quantity}
        after=None
        if cursor is not None:
            require(isinstance(cursor,dict) and set(cursor)=={"snapshot_digest","filters","after_model_id"} and
                    cursor["snapshot_digest"]==snapshot_digest and cursor["filters"]==filters and
                    isinstance(cursor["after_model_id"],str),"CURSOR_SCOPE_MISMATCH")
            after=cursor["after_model_id"]
        m=self.read_snapshot(snapshot_digest)
        rows=[]
        for s in m["models"]:
            model,claims=self._resolve(s,m["data_class"])
            declared=sorted({a["quantity"] for _,b,_ in claims for a in b["assertions"]})
            domains=sorted({x["domain"] for x in model["energy_ports"]})
            if query.casefold() not in model["identity"]["model_name"].casefold():continue
            if energy_domain is not None and energy_domain not in domains:continue
            if quantity is not None and quantity not in declared:continue
            # Count competing subjects across bundle boundaries without selecting values.
            subjects={}
            for key,b,_ in claims:
                for a in b["assertions"]:
                    if a["value"]["state"]!="known":continue
                    subject=(a["quantity"],a["target"]["kind"],a["target"]["ref"],a["rating"])
                    subjects.setdefault(subject,[]).append({"bundle_digest":key,"assertion_ref":a["id"]})
            groups=[v for v in subjects.values() if len(v)>1]
            rows.append({"model_pin":s["model_pin"],"model_name":model["identity"]["model_name"],
                         "data_class":m["data_class"],"energy_domains":domains,
                         "declared_quantities":declared,"bundle_digests":s["bundle_digests"],
                         "multiple_claim_groups":groups,"comparability_verified":False})
        if after is not None:
            require(after in {x["model_pin"]["model_id"] for x in rows},"CURSOR_POSITION_NOT_FOUND")
            rows=[x for x in rows if x["model_pin"]["model_id"]>after]
        page=rows[:limit]
        next_cursor=None if len(rows)<=limit else {"snapshot_digest":snapshot_digest,"filters":filters,
                                                   "after_model_id":page[-1]["model_pin"]["model_id"]}
        return {"visibility":"private_preview","snapshot_digest":snapshot_digest,"items":page,
                "next_cursor":next_cursor,"publication_authorized":False}

def public_catalog():
    """Deliberate fail-closed stub. No DB argument, no fallback, no private data."""
    return 503,{"code":"PUBLICATION_NOT_ENABLED"}
