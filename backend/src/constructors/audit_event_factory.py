def create_audit_event_dto(**overrides):
    row = {"id":1,"actor_id":1,"entity_type":"EMAIL","entity_id":1,"event_type":"EMAIL","ip_address":"ip address 1","user_agent":"user agent 1","created_at":"2026-06-11T09:00:00Z"}
    row.update(overrides)
    return row
