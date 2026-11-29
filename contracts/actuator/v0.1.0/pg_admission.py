"""Trusted ACT-01A/B validator -> private PostgreSQL admission. Not a public service."""
from __future__ import annotations
import os
from validate import ROOT, parse, Invalid, model_pin
from assertions import inspect_bundle, definition_pins, sha, require

PROFILE="ACT-02B.2-PRIVATE-ADMISSION-V1"
LOGIN="rgd_actuator_ingest_login"
SQL="SELECT actuator_registry.admit_candidate(%s,%s,%s,%s)"

def prepare(model_raw,bundle_raw,source_bytes=None):
    report=inspect_bundle(model_raw,bundle_raw,source_bytes)
    model=parse(model_raw)
    require(model["data_class"]=="unreviewed_candidate","PRIVATE_CANDIDATE_REQUIRED")
    require(not model["model_id"].startswith("urn:openrgd:actuator:model:00000000-0000-4000-8000-"),
            "FIXTURE_NAMESPACE_REJECTED")
    ontology=(ROOT/"ontology.json").read_bytes()
    policy=(ROOT/"assertion-policy.json").read_bytes()
    require(report["definition_pins"]==definition_pins()=={
        "ontology_sha256":sha(ontology),"assertion_policy_sha256":sha(policy)},"DEFINITION_PIN_MISMATCH")
    expected={"model_pin":report["model_pin"],"bundle_digest":report["bundle_digest"],
              "definition_pins":report["definition_pins"],"state":"PRIVATE_CANDIDATE",
              "admission_profile":PROFILE,"identity_verified":False,"evidence_verified":False,
              "rights_verified":False,"publication_authorized":False,"physical_execution_authorized":False}
    return (model_raw,bundle_raw,ontology,policy),expected

def admit(connection,model_raw,bundle_raw,source_bytes=None,*,rollback_only=False):
    """Validation runs before SQL. No caller-selected roles, no admin commit."""
    import psycopg
    from psycopg.pq import TransactionStatus
    params,expected=prepare(model_raw,bundle_raw,source_bytes)
    require(connection.info.transaction_status==TransactionStatus.IDLE,
            "EXCLUSIVE_IDLE_CONNECTION_REQUIRED")
    with connection.transaction(force_rollback=rollback_only):
        principal=connection.execute("SELECT session_user::text,current_user::text").fetchone()
        require(principal==(LOGIN,LOGIN) or (rollback_only and principal==("postgres","postgres")),
                "DEDICATED_LOGIN_REQUIRED")
        connection.execute("SET LOCAL ROLE rgd_actuator_writer")
        row=connection.execute(SQL,params).fetchone()
        require(row is not None and row[0]==expected,"ADMISSION_RECEIPT_MISMATCH")
    return {**expected,"persisted":not rollback_only}

def connect_and_admit(model_raw,bundle_raw,source_bytes=None):
    """Future server-only deployment. No credential or TLS relaxation in repository."""
    import psycopg
    from psycopg.conninfo import conninfo_to_dict
    dsn=os.environ.get("RGD_ACTUATOR_DB_DSN")
    require(bool(dsn),"DEDICATED_DSN_REQUIRED")
    config=conninfo_to_dict(dsn)
    require(config.get("user")==LOGIN and config.get("sslmode")=="verify-full",
            "DEDICATED_TLS_CONNECTION_REQUIRED")
    with psycopg.connect(dsn,autocommit=True,connect_timeout=10) as conn:
        return admit(conn,model_raw,bundle_raw,source_bytes)
