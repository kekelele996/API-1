seed = {
  "evidenceItem": [
    {
      "id": 1,
      "evidence_no": "evidence no 1",
      "title": "title 1",
      "evidence_type": "EMAIL",
      "source_desc": "source desc 1",
      "file_path": "file path 1",
      "sha256_hash": "sha256 hash 1",
      "owner_id": 1,
      "status": "SEALED"
    },
    {
      "id": 2,
      "evidence_no": "evidence no 2",
      "title": "title 2",
      "evidence_type": "CHAT_LOG",
      "source_desc": "source desc 2",
      "file_path": "file path 2",
      "sha256_hash": "sha256 hash 2",
      "owner_id": 2,
      "status": "VERIFIED"
    },
    {
      "id": 3,
      "evidence_no": "evidence no 3",
      "title": "title 3",
      "evidence_type": "CONTRACT",
      "source_desc": "source desc 3",
      "file_path": "file path 3",
      "sha256_hash": "sha256 hash 3",
      "owner_id": 3,
      "status": "DRAFT"
    }
  ],
  "preservationRecord": [
    {
      "id": 1,
      "evidence_id": 1,
      "action_type": "EMAIL",
      "operator_id": 1,
      "action_at": "2026-06-11T09:00:00Z",
      "hash_before": "hash before 1",
      "hash_after": "hash after 1",
      "note": "note 1"
    },
    {
      "id": 2,
      "evidence_id": 2,
      "action_type": "CHAT_LOG",
      "operator_id": 2,
      "action_at": "2026-06-12T09:00:00Z",
      "hash_before": "hash before 2",
      "hash_after": "hash after 2",
      "note": "note 2"
    },
    {
      "id": 3,
      "evidence_id": 3,
      "action_type": "CONTRACT",
      "operator_id": 3,
      "action_at": "2026-06-13T09:00:00Z",
      "hash_before": "hash before 3",
      "hash_after": "hash after 3",
      "note": "note 3"
    }
  ],
  "custodyTransfer": [
    {
      "id": 1,
      "evidence_id": 1,
      "from_user_id": 1,
      "to_user_id": 1,
      "transfer_reason": "transfer reason 1",
      "transfer_status": "SEALED",
      "confirmed_at": "2026-06-11T09:00:00Z"
    },
    {
      "id": 2,
      "evidence_id": 2,
      "from_user_id": 2,
      "to_user_id": 2,
      "transfer_reason": "transfer reason 2",
      "transfer_status": "VERIFIED",
      "confirmed_at": "2026-06-12T09:00:00Z"
    },
    {
      "id": 3,
      "evidence_id": 3,
      "from_user_id": 3,
      "to_user_id": 3,
      "transfer_reason": "transfer reason 3",
      "transfer_status": "DRAFT",
      "confirmed_at": "2026-06-13T09:00:00Z"
    }
  ],
  "accessGrant": [
    {
      "id": 1,
      "evidence_id": 1,
      "grantee_id": 1,
      "permission_scope": "permission scope 1",
      "expires_at": "2026-06-11T09:00:00Z",
      "grant_status": "SEALED",
      "granted_by": "granted by 1"
    },
    {
      "id": 2,
      "evidence_id": 2,
      "grantee_id": 2,
      "permission_scope": "permission scope 2",
      "expires_at": "2026-06-12T09:00:00Z",
      "grant_status": "VERIFIED",
      "granted_by": "granted by 2"
    },
    {
      "id": 3,
      "evidence_id": 3,
      "grantee_id": 3,
      "permission_scope": "permission scope 3",
      "expires_at": "2026-06-13T09:00:00Z",
      "grant_status": "DRAFT",
      "granted_by": "granted by 3"
    }
  ],
  "auditEvent": [
    {
      "id": 1,
      "actor_id": 1,
      "entity_type": "EMAIL",
      "entity_id": 1,
      "event_type": "EMAIL",
      "ip_address": "ip address 1",
      "user_agent": "user agent 1",
      "created_at": "2026-06-11T09:00:00Z"
    },
    {
      "id": 2,
      "actor_id": 2,
      "entity_type": "CHAT_LOG",
      "entity_id": 2,
      "event_type": "CHAT_LOG",
      "ip_address": "ip address 2",
      "user_agent": "user agent 2",
      "created_at": "2026-06-12T09:00:00Z"
    },
    {
      "id": 3,
      "actor_id": 3,
      "entity_type": "CONTRACT",
      "entity_id": 3,
      "event_type": "CONTRACT",
      "ip_address": "ip address 3",
      "user_agent": "user agent 3",
      "created_at": "2026-06-13T09:00:00Z"
    }
  ]
}
