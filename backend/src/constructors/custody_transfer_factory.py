def create_custody_transfer_dto(**overrides):
    row = {"id":1,"evidence_id":1,"from_user_id":1,"to_user_id":1,"transfer_reason":"transfer reason 1","transfer_status":"SEALED","confirmed_at":"2026-06-11T09:00:00Z"}
    row.update(overrides)
    return row
