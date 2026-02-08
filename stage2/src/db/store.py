import sqlite3
from typing import Dict, Any, List, Optional
import datetime


def upsert_event(conn: sqlite3.Connection, event: Dict[str, Any]) -> int:
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM events WHERE slug = ?", (event['slug'],))
    row = cursor.fetchone()

    if row:
        event_id = row[0] if isinstance(row, tuple) else row['id']
        cursor.execute("""
            UPDATE events SET title = ?, neg_risk = ?, status = ?
            WHERE id = ?
        """, (
            event.get('title'), event.get('neg_risk', False),
            event.get('status'), event_id
        ))
    else:
        cursor.execute("""
            INSERT INTO events (slug, title, neg_risk, status, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            event['slug'], event.get('title'), event.get('neg_risk', False),
            event.get('status'), event.get('created_at', datetime.datetime.now())
        ))
        event_id = cursor.lastrowid

    conn.commit()
    return event_id


def fetch_event_by_slug(conn: sqlite3.Connection, slug: str) -> Optional[Dict[str, Any]]:
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM events WHERE slug = ?", (slug,))
    row = cursor.fetchone()
    if row:
        return dict(row)
    return None


def fetch_markets_by_event(conn: sqlite3.Connection, event_id: int) -> List[Dict[str, Any]]:
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM markets WHERE event_id = ?", (event_id,))
    rows = cursor.fetchall()
    return [dict(row) for row in rows]


def upsert_market(conn: sqlite3.Connection, market: Dict[str, Any]) -> int:
    cursor = conn.cursor()

    # Check if exists
    cursor.execute("SELECT id FROM markets WHERE slug = ?", (market['slug'],))
    row = cursor.fetchone()

    if row:
        market_id = row[0] if isinstance(row, tuple) else row['id']
        # Update
        cursor.execute("""
            UPDATE markets SET
            event_id = COALESCE(?, event_id),
            condition_id = ?, question_id = ?, oracle = ?,
            collateral_token = ?, yes_token_id = ?, no_token_id = ?,
            enable_neg_risk = ?, status = ?
            WHERE id = ?
        """, (
            market.get('event_id'),
            market.get('condition_id'), market.get('question_id'), market.get('oracle'),
            market.get('collateral_token'), market.get('yes_token_id'), market.get('no_token_id'),
            market.get('enable_neg_risk'), market.get('status'),
            market_id
        ))
    else:
        # Insert
        cursor.execute("""
            INSERT INTO markets (
                event_id, slug, condition_id, question_id, oracle, collateral_token,
                yes_token_id, no_token_id, enable_neg_risk, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            market.get('event_id'),
            market['slug'], market.get('condition_id'), market.get('question_id'),
            market.get('oracle'), market.get('collateral_token'),
            market.get('yes_token_id'), market.get('no_token_id'),
            market.get('enable_neg_risk'), market.get('status'),
            market.get('created_at', datetime.datetime.now())
        ))
        market_id = cursor.lastrowid

    conn.commit()
    return market_id


def insert_trades(conn: sqlite3.Connection, trades: List[Dict[str, Any]]) -> int:
    cursor = conn.cursor()
    inserted = 0
    for trade in trades:
        try:
            cursor.execute("""
                INSERT INTO trades (
                    market_id, tx_hash, log_index, block_number, maker, taker,
                    side, outcome, price, size, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trade['market_id'], trade['tx_hash'], trade['log_index'],
                trade['block_number'], trade['maker'], trade['taker'],
                trade['side'], trade['outcome'], trade['price'], trade['size'],
                trade['timestamp']
            ))
            inserted += 1
        except sqlite3.IntegrityError:
            # Skip duplicates (idempotent)
            pass
    conn.commit()
    return inserted


def fetch_market_by_slug(conn: sqlite3.Connection, slug: str) -> Optional[Dict[str, Any]]:
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM markets WHERE slug = ?", (slug,))
    row = cursor.fetchone()
    if row:
        return dict(row)
    return None


def fetch_market_by_token_id(conn: sqlite3.Connection, token_id: str) -> Optional[Dict[str, Any]]:
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM markets WHERE yes_token_id = ? OR no_token_id = ?", (token_id, token_id))
    row = cursor.fetchone()
    if row:
        return dict(row)
    return None


def fetch_all_markets(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM markets")
    rows = cursor.fetchall()
    return [dict(row) for row in rows]


def fetch_trades_for_market(
    conn: sqlite3.Connection,
    market_id: int,
    limit: int = 100,
    offset: int = 0,
    from_block: Optional[int] = None,
    to_block: Optional[int] = None
) -> List[Dict[str, Any]]:
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = "SELECT * FROM trades WHERE market_id = ?"
    params: list = [market_id]

    if from_block is not None:
        query += " AND block_number >= ?"
        params.append(from_block)
    if to_block is not None:
        query += " AND block_number <= ?"
        params.append(to_block)

    query += " ORDER BY block_number DESC, log_index DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(query, params)
    rows = cursor.fetchall()
    return [dict(row) for row in rows]


def fetch_trades_by_token(
    conn: sqlite3.Connection,
    token_id: str,
    limit: int = 100,
    offset: int = 0,
    from_block: Optional[int] = None,
    to_block: Optional[int] = None
) -> List[Dict[str, Any]]:
    market = fetch_market_by_token_id(conn, token_id)
    if not market:
        return []

    outcome = "YES" if market['yes_token_id'] == token_id else "NO"

    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = "SELECT * FROM trades WHERE market_id = ? AND outcome = ?"
    params: list = [market['id'], outcome]

    if from_block is not None:
        query += " AND block_number >= ?"
        params.append(from_block)
    if to_block is not None:
        query += " AND block_number <= ?"
        params.append(to_block)

    query += " ORDER BY block_number DESC, log_index DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(query, params)
    rows = cursor.fetchall()
    return [dict(row) for row in rows]


def update_sync_state(conn: sqlite3.Connection, key: str, last_block: int):
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO sync_state (key, last_block, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET
        last_block = excluded.last_block,
        updated_at = excluded.updated_at
    """, (key, last_block, datetime.datetime.now()))
    conn.commit()


def get_sync_state(conn: sqlite3.Connection, key: str) -> Optional[int]:
    cursor = conn.cursor()
    cursor.execute("SELECT last_block FROM sync_state WHERE key = ?", (key,))
    row = cursor.fetchone()
    if row:
        return row[0] if isinstance(row, tuple) else row['last_block']
    return None
