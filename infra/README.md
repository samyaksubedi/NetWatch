# infra/

Reserved for optional, deferred infrastructure (see docs/ARCHITECTURE.md
"Scaling path"): a `docker-compose.yml` for Postgres + Redis once SQLite and the
in-process event bus are outgrown.

The **engine stays native** regardless — it needs raw NIC access via Npcap,
which containers can't cleanly provide on Windows. Only storage, pub/sub, and
(optionally) the dashboard would move into containers.
