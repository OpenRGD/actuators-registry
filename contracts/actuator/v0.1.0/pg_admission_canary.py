"""Emit a validated TEST ONLY SQL canary for manual rollback on the shared DB."""
from test_pg_admission import candidate
from pg_admission import prepare
if __name__=="__main__":
    params,expected=prepare(*candidate(999))
    # Hex literals contain only public test data and pinned repository definitions.
    args=",".join("decode('"+x.hex()+"','hex')" for x in params)
    print("ACT02B2_LIVE_SQL BEGIN; SET LOCAL ROLE rgd_actuator_writer; SELECT actuator_registry.admit_candidate("+args+"); ROLLBACK;")
