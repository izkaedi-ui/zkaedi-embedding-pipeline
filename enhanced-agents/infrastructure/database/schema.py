"""
schema.py — Relational Database Schema & Constraint Definitions
===============================================================
Defines table structures and the 5 essential uniqueness constraints:
  1. UNIQUE(api_keys.key_hash)
  2. UNIQUE(processed_webhooks.provider, event_id)
  3. UNIQUE(ledger_entries.provider, provider_reference, event_type)
  4. UNIQUE(usage_reservations.idempotency_key)
  5. UNIQUE(audit_events.sequence_number)
"""

from typing import List

TABLE_DDL_STATEMENTS: List[str] = [
    """
    CREATE TABLE IF NOT EXISTS customers (
        id VARCHAR(128) PRIMARY KEY,
        email VARCHAR(255) NOT NULL,
        name VARCHAR(255),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS subscriptions (
        id VARCHAR(128) PRIMARY KEY,
        customer_id VARCHAR(128) NOT NULL,
        tier VARCHAR(32) NOT NULL,
        billing_model VARCHAR(32) NOT NULL,
        status VARCHAR(32) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES customers(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS api_keys (
        id VARCHAR(128) PRIMARY KEY,
        customer_id VARCHAR(128) NOT NULL,
        key_hash VARCHAR(64) UNIQUE NOT NULL,
        key_prefix VARCHAR(32) NOT NULL,
        status VARCHAR(32) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_used_at TIMESTAMP,
        revoked_at TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES customers(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS usage_reservations (
        id VARCHAR(128) PRIMARY KEY,
        customer_id VARCHAR(128) NOT NULL,
        subscription_id VARCHAR(128) NOT NULL,
        requested_units INT NOT NULL,
        idempotency_key VARCHAR(128) UNIQUE NOT NULL,
        status VARCHAR(32) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS processed_webhooks (
        id VARCHAR(128) PRIMARY KEY,
        provider VARCHAR(64) NOT NULL,
        event_id VARCHAR(128) NOT NULL,
        processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT unique_webhook_event UNIQUE (provider, event_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS ledger_entries (
        id VARCHAR(128) PRIMARY KEY,
        customer_id VARCHAR(128) NOT NULL,
        subscription_id VARCHAR(128) NOT NULL,
        amount_usd DECIMAL(12, 4) NOT NULL,
        currency VARCHAR(8) DEFAULT 'USD',
        event_type VARCHAR(64) NOT NULL,
        provider VARCHAR(64) NOT NULL,
        provider_reference VARCHAR(128) NOT NULL,
        effective_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT unique_ledger_entry UNIQUE (provider, provider_reference, event_type)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_events (
        sequence_number INT UNIQUE NOT NULL,
        event_id VARCHAR(128) PRIMARY KEY,
        occurred_at VARCHAR(64) NOT NULL,
        actor_id VARCHAR(128) NOT NULL,
        action VARCHAR(64) NOT NULL,
        previous_hash VARCHAR(64) NOT NULL,
        event_hash VARCHAR(64) NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS outbox_events (
        id VARCHAR(128) PRIMARY KEY,
        event_type VARCHAR(64) NOT NULL,
        payload TEXT NOT NULL,
        status VARCHAR(32) DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        processed_at TIMESTAMP
    );
    """
]
