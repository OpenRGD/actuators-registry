# ACT-02B.2A — Shared Database ACL Reconciliation

Candidate security audit; independent branch from ACT-02B.2 exact 7062f95931191be8f0a5440038a736714cba70d5. 2026-11-29. No permanent shared ACL changes, production login or credentials.

## Observed on the shared OpenRGD DB

Both ACT roles remain NOLOGIN/NOINHERIT/NOBYPASSRLS. On each role: public has 159 executable routines, including four SECURITY DEFINER; no table DML grants in the scoped inventory. net has two tables with read/write grants, one sequence and twelve invoker routines. PUBLIC provides these rights. pg_net 0.19.5 and net objects are owned by supabase_admin; postgres is not superuser, not a member, and lacks USAGE grant option on net. No attempt to assume managed roles, invoke network functions, read their data or disable extensions. PostgreSQL has no role-specific deny overriding PUBLIC.

Public functions are can_access_robot, get_public_robots, handle_new_user and is_super_admin. All have explicit grants for anon/authenticated/service_role in addition to PUBLIC. Metadata dependency scan found 11 RLS policies referencing the helpers and one auth.users trigger using handle_new_user. Text scan is not exhaustive; no live request replay or authentication test. A transactional rollback-only rehearsal revoked PUBLIC EXECUTE on these exact four functions; each ACT role lost EXECUTE and all three named API roles retained EXECUTE. This demonstrates ACL behavior only. It does not prove other callers (including managed roles and triggers) remain safe after permanent change. No permanent revoke applied, because the shared application-owner regression gate and managed net gate remain open.

## Reconciliation / activation gate

1. Legacy robot/auth owner: review all function call sites, RLS policy and auth trigger behavior; explicitly preserve intended principals only; validate positive and negative behavior in isolated/preview DB. Rehearsal SQL is not an approved production migration.
2. Platform owner/Supabase support: obtain documented least-privilege treatment of managed net schema (including table, sequence and routine rights; extension upgrade behavior). No blanket REVOKE or extension alteration by ACT. If provider cannot isolate roles, evaluate a separately isolated database rather than issue a broad login or reuse service_role.
3. Re-run scoped ACL inventory including schema CREATE, table/column rights, sequence rights and executable routines. Review all remaining routine allowlists; security definers and any unapproved object access remain blockers. System catalog privileges excluded from this application-schema audit, not a universal isolation proof. Include the future login itself and inherited/membership SET rights before activation.
4. Only then provision server-only TLS verify-full dedicated credentials, authenticate as the real service login and verify actual end-to-end admission and negative cross-schema tests. No user-provided JWT or service_role shortcut. Keep public publication HOLD independently.

## Outcome

Discovery and public ACL rehearsal PASS. Production login **HOLD**: managed net ACL plus owner review. No live login, no durable cross-schema change. Scope is metadata and ACL, not proof of exploitation or a global project security audit.
