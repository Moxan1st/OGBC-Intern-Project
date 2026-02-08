import sqlite3
import os

def init_db(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Events table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug VARCHAR NOT NULL UNIQUE,
        title VARCHAR,
        neg_risk BOOLEAN DEFAULT 0,
        status VARCHAR,
        created_at TIMESTAMP
    )
    """)

    # Markets table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS markets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER,
        slug VARCHAR NOT NULL UNIQUE,
        condition_id VARCHAR,
        question_id VARCHAR,
        oracle VARCHAR,
        collateral_token VARCHAR,
        yes_token_id VARCHAR,
        no_token_id VARCHAR,
        enable_neg_risk BOOLEAN,
        status VARCHAR,
        created_at TIMESTAMP,
        FOREIGN KEY (event_id) REFERENCES events (id)
    )
    """)

    # Trades table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        market_id INTEGER,
        tx_hash VARCHAR,
        log_index INTEGER,
        block_number INTEGER,
        maker VARCHAR,
        taker VARCHAR,
        side VARCHAR,
        outcome VARCHAR,
        price DECIMAL,
        size DECIMAL,
        timestamp TIMESTAMP,
        UNIQUE(tx_hash, log_index),
        FOREIGN KEY (market_id) REFERENCES markets (id)
    )
    """)

    # Sync state table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sync_state (
        key VARCHAR PRIMARY KEY,
        last_block INTEGER,
        updated_at TIMESTAMP
    )
    """)

    conn.commit()
    return conn
