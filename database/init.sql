CREATE TABLE IF NOT EXISTS evidence_item (
  id INTEGER PRIMARY KEY,
  evidence_no TEXT,
  title TEXT,
  evidence_type TEXT,
  source_desc TEXT,
  file_path TEXT,
  sha256_hash TEXT,
  owner_id TEXT,
  status TEXT
);

CREATE TABLE IF NOT EXISTS preservation_record (
  id INTEGER PRIMARY KEY,
  evidence_id TEXT,
  action_type TEXT,
  operator_id TEXT,
  action_at TEXT,
  hash_before TEXT,
  hash_after TEXT,
  note TEXT
);

CREATE TABLE IF NOT EXISTS custody_transfer (
  id INTEGER PRIMARY KEY,
  evidence_id TEXT,
  from_user_id TEXT,
  to_user_id TEXT,
  transfer_reason TEXT,
  transfer_status TEXT,
  confirmed_at TEXT
);

CREATE TABLE IF NOT EXISTS access_grant (
  id INTEGER PRIMARY KEY,
  evidence_id TEXT,
  grantee_id TEXT,
  permission_scope TEXT,
  expires_at TEXT,
  grant_status TEXT,
  granted_by TEXT
);

CREATE TABLE IF NOT EXISTS audit_event (
  id INTEGER PRIMARY KEY,
  actor_id TEXT,
  entity_type TEXT,
  entity_id TEXT,
  event_type TEXT,
  ip_address TEXT,
  user_agent TEXT,
  created_at TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
  id INTEGER PRIMARY KEY,
  actor TEXT,
  action TEXT,
  target_type TEXT,
  target_id TEXT,
  created_at TEXT
);
