# ACT-02B — Live private foundation evidence

2026-11-29. Applied named migration `20261129165953_act_02b_private_foundation` to existing OpenRGD PostgreSQL 17.6 project, EU central. Source SQL in this branch at 5ea40a995f8776203fc159de3d5a88e94bc20a70. No schema exposure settings modified, no external credentials or application grants created.

Rollback-only SQL checks completed without error: missing predecessor rejected, invalid SHA-256 rejected, update rejected, API roles denied. Postflight: all five tables RLS=true, FORCE RLS=true, zero policies; anon/authenticated/service_role have no listed DML grants. All five tables empty. Existing catalog counts remain 25 organizations, 10 products, 10 sources, 5601 research staging records. Counts are not a full checksum of legacy schemas. Only dedicated new schema DDL was applied.

Security advisor: five intentional INFO RLS-enabled-no-policy findings in actuator_registry; no other findings attributed to new schema in returned report. Other project-wide warnings not remediated in this scope. https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy

Gate: live closed foundation PASS; production authenticated admission service, authorization roles, validation against exact model/bundle bytes, concurrency and recovery tests, catalog identity reconciliation, public release and API HOLD. Owner/admin is trusted, can bypass RLS and modify DDL. No claims of HTTP endpoint testing, complete production conformance or fresh Python regression run. No production data admitted. Next ACT-02B.2 explicit private writer and validated transactional admission.
