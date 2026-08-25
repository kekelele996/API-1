def create_access_grant_dto(**overrides):
    row = {"id":1,"evidence_id":1,"grantee_id":1,"permission_scope":"permission scope 1","expires_at":"2026-06-11T09:00:00Z","grant_status":"SEALED","granted_by":"granted by 1"}
    row.update(overrides)
    return row
