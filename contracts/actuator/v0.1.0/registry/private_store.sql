-- ACT-02A local prototype. No production authorization or public view.
BEGIN IMMEDIATE;
CREATE TABLE artifact (
 digest TEXT PRIMARY KEY NOT NULL,
 payload BLOB NOT NULL,
 CHECK(typeof(payload)='blob')
);
CREATE TABLE model_revision (
 model_id TEXT NOT NULL,
 revision INTEGER NOT NULL CHECK(revision>=1),
 digest TEXT NOT NULL REFERENCES artifact(digest),
 predecessor_digest TEXT REFERENCES artifact(digest),
 data_class TEXT NOT NULL CHECK(data_class IN ('synthetic_fixture','unreviewed_candidate')),
 PRIMARY KEY(model_id,revision),
 UNIQUE(digest),
 CHECK((revision=1 AND predecessor_digest IS NULL) OR (revision>1 AND predecessor_digest IS NOT NULL))
);
CREATE TABLE assertion_bundle (
 digest TEXT PRIMARY KEY NOT NULL REFERENCES artifact(digest),
 model_digest TEXT NOT NULL REFERENCES model_revision(digest)
);
CREATE TABLE private_snapshot (
 digest TEXT PRIMARY KEY NOT NULL REFERENCES artifact(digest)
);
CREATE TRIGGER immutable_artifact_update BEFORE UPDATE ON artifact BEGIN SELECT RAISE(ABORT,'immutable candidate record'); END;
CREATE TRIGGER immutable_artifact_delete BEFORE DELETE ON artifact BEGIN SELECT RAISE(ABORT,'immutable candidate record'); END;
CREATE TRIGGER immutable_model_revision_update BEFORE UPDATE ON model_revision BEGIN SELECT RAISE(ABORT,'immutable candidate record'); END;
CREATE TRIGGER immutable_model_revision_delete BEFORE DELETE ON model_revision BEGIN SELECT RAISE(ABORT,'immutable candidate record'); END;
CREATE TRIGGER immutable_assertion_bundle_update BEFORE UPDATE ON assertion_bundle BEGIN SELECT RAISE(ABORT,'immutable candidate record'); END;
CREATE TRIGGER immutable_assertion_bundle_delete BEFORE DELETE ON assertion_bundle BEGIN SELECT RAISE(ABORT,'immutable candidate record'); END;
CREATE TRIGGER immutable_private_snapshot_update BEFORE UPDATE ON private_snapshot BEGIN SELECT RAISE(ABORT,'immutable candidate record'); END;
CREATE TRIGGER immutable_private_snapshot_delete BEFORE DELETE ON private_snapshot BEGIN SELECT RAISE(ABORT,'immutable candidate record'); END;
PRAGMA user_version=1;
COMMIT;
