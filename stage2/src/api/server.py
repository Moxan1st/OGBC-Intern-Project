from fastapi import FastAPI, HTTPException, Query
from typing import List, Optional
import sqlite3
import os
import uvicorn

from src.db.store import (
    fetch_event_by_slug as db_fetch_event,
    fetch_markets_by_event,
    fetch_market_by_slug,
    fetch_trades_for_market,
    fetch_trades_by_token,
)

app = FastAPI(title="Polymarket Indexer API")


def get_db_conn():
    db_path = os.getenv("DB_PATH", "./data/demo_indexer.db")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


# ── Event endpoints ──

@app.get("/events/{slug}")
def get_event(slug: str):
    conn = get_db_conn()
    try:
        event = db_fetch_event(conn, slug)
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        return dict(event)
    finally:
        conn.close()


@app.get("/events/{slug}/markets")
def get_event_markets(slug: str):
    conn = get_db_conn()
    try:
        event = db_fetch_event(conn, slug)
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        markets = fetch_markets_by_event(conn, event['id'])
        return [dict(m) for m in markets]
    finally:
        conn.close()


# ── Market endpoints ──

@app.get("/markets/{slug}")
def get_market(slug: str):
    conn = get_db_conn()
    try:
        market = fetch_market_by_slug(conn, slug)
        if not market:
            raise HTTPException(status_code=404, detail="Market not found")
        return {
            "market_id": market['id'],
            "slug": market['slug'],
            "condition_id": market['condition_id'],
            "question_id": market['question_id'],
            "oracle": market['oracle'],
            "collateral_token": market['collateral_token'],
            "yes_token_id": market['yes_token_id'],
            "no_token_id": market['no_token_id'],
            "status": market['status'],
        }
    finally:
        conn.close()


@app.get("/markets/{slug}/trades")
def get_market_trades(
    slug: str,
    limit: int = Query(100, le=1000),
    cursor: int = Query(0, ge=0),
    fromBlock: Optional[int] = Query(None),
    toBlock: Optional[int] = Query(None),
):
    conn = get_db_conn()
    try:
        market = fetch_market_by_slug(conn, slug)
        if not market:
            raise HTTPException(status_code=404, detail="Market not found")

        trades = fetch_trades_for_market(
            conn, market['id'],
            limit=limit, offset=cursor,
            from_block=fromBlock, to_block=toBlock,
        )
        result = []
        for t in trades:
            result.append({
                "trade_id": t['id'],
                "market_id": t['market_id'],
                "tx_hash": t['tx_hash'],
                "log_index": t['log_index'],
                "block_number": t['block_number'],
                "timestamp": str(t['timestamp']),
                "maker": t['maker'],
                "taker": t['taker'],
                "side": t['side'],
                "outcome": t['outcome'],
                "price": str(float(t['price'])),
                "size": str(float(t['size'])),
            })
        return result
    finally:
        conn.close()


# ── Token endpoints ──

@app.get("/tokens/{token_id}/trades")
def get_token_trades(
    token_id: str,
    limit: int = Query(100, le=1000),
    cursor: int = Query(0, ge=0),
    fromBlock: Optional[int] = Query(None),
    toBlock: Optional[int] = Query(None),
):
    conn = get_db_conn()
    try:
        trades = fetch_trades_by_token(
            conn, token_id,
            limit=limit, offset=cursor,
            from_block=fromBlock, to_block=toBlock,
        )
        result = []
        for t in trades:
            result.append({
                "trade_id": t['id'],
                "market_id": t['market_id'],
                "tx_hash": t['tx_hash'],
                "log_index": t['log_index'],
                "block_number": t['block_number'],
                "timestamp": str(t['timestamp']),
                "maker": t['maker'],
                "taker": t['taker'],
                "side": t['side'],
                "outcome": t['outcome'],
                "price": str(float(t['price'])),
                "size": str(float(t['size'])),
            })
        return result
    finally:
        conn.close()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="./data/demo_indexer.db")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    os.environ["DB_PATH"] = args.db
    uvicorn.run(app, host="0.0.0.0", port=args.port)
