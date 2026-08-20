-- Upgraded Schema for the Global Governor
CREATE TABLE IF NOT EXISTS audit_cache (
    semantic_hash TEXT PRIMARY KEY,
    result TEXT,
    hamiltonian_state_vector REAL,
    vulnerability_confidence REAL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
