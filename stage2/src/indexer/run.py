import time
import datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any
from web3 import Web3
from web3.middleware import ExtraDataToPOAMiddleware
import sqlite3

from src.abis import CTF_EXCHANGE_ABI
from src.indexer.gamma import fetch_event_by_slug, fetch_markets_for_event, fetch_market_by_slug as gamma_fetch_market
from src.ctf.derive import derive_collection_id, derive_position_id
from src.db.store import (
    upsert_event, upsert_market, insert_trades,
    fetch_market_by_token_id, fetch_all_markets,
    update_sync_state, get_sync_state,
    fetch_market_by_slug as db_fetch_market,
    fetch_event_by_slug as db_fetch_event,
)

# Constants
USDC_E_ADDRESS = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"
CTF_EXCHANGE = "0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E"
NEG_RISK_CTF_EXCHANGE = "0xC5d563A36AE78145C45a50134d48A1215220f80a"
NEG_RISK_ADAPTER = "0xd91E80cF2E7be2e162c6513ceD06f1dD0dA35296"


def _compute_token_ids(condition_id: str, neg_risk: bool = False) -> tuple:
    """Compute YES/NO token IDs from condition_id."""
    if neg_risk:
        parent_collection_id = derive_collection_id(
            "0x" + "0" * 64,
            # For neg-risk, the parent is derived from the NegRiskAdapter's condition
            # But Polymarket neg-risk uses a different parent structure
            # For simplicity, we use the condition_id directly with zeros parent
            "0x" + "0" * 64,
            0
        )
        # Actually for neg-risk, positions use the NegRiskAdapter address as collateral
        col_yes = derive_collection_id("0x" + "0" * 64, condition_id, 1)
        col_no = derive_collection_id("0x" + "0" * 64, condition_id, 2)
        yes_id = derive_position_id(NEG_RISK_ADAPTER, col_yes)
        no_id = derive_position_id(NEG_RISK_ADAPTER, col_no)
    else:
        parent_collection_id = "0x" + "0" * 64
        col_yes = derive_collection_id(parent_collection_id, condition_id, 1)
        col_no = derive_collection_id(parent_collection_id, condition_id, 2)
        yes_id = derive_position_id(USDC_E_ADDRESS, col_yes)
        no_id = derive_position_id(USDC_E_ADDRESS, col_no)

    return yes_id, no_id


def discover_markets(conn: sqlite3.Connection, event_slug: str) -> List[int]:
    """
    Market Discovery: fetch event + markets from Gamma API,
    compute token IDs, store in DB. Returns list of market IDs.
    """
    print(f"[Discovery] Fetching event: {event_slug}")
    event_data = fetch_event_by_slug(event_slug)

    market_ids = []

    if event_data:
        # Save event
        neg_risk = event_data.get('negRisk', False)
        event_id = upsert_event(conn, {
            "slug": event_slug,
            "title": event_data.get('title', ''),
            "neg_risk": neg_risk,
            "status": "active" if event_data.get('active') else "closed",
            "created_at": event_data.get('createdAt'),
        })

        gamma_markets = event_data.get('markets', [])
        if not gamma_markets:
            # Fallback: try as market slug
            m = gamma_fetch_market(event_slug)
            if m:
                gamma_markets = [m]

        for mkt in gamma_markets:
            condition_id = mkt.get('conditionId')
            if not condition_id:
                print(f"  [Warning] Market missing conditionId: {mkt.get('slug', '?')}")
                continue

            # Use clobTokenIds from Gamma if available
            clob_ids = mkt.get('clobTokenIds')
            if clob_ids and isinstance(clob_ids, list) and len(clob_ids) >= 2:
                yes_id = clob_ids[0]
                no_id = clob_ids[1]
            else:
                # Compute from conditionId
                is_neg = mkt.get('negRisk', neg_risk)
                yes_id, no_id = _compute_token_ids(condition_id, is_neg)

            # Also verify computed tokens match Gamma's if both are available
            if clob_ids and isinstance(clob_ids, list) and len(clob_ids) >= 2:
                computed_yes, computed_no = _compute_token_ids(
                    condition_id, mkt.get('negRisk', neg_risk)
                )
                if computed_yes != clob_ids[0] or computed_no != clob_ids[1]:
                    print(f"  [Warning] Token ID mismatch for {mkt.get('slug', '?')}:")
                    print(f"    Gamma:    YES={clob_ids[0][:20]}... NO={clob_ids[1][:20]}...")
                    print(f"    Computed: YES={computed_yes[:20]}... NO={computed_no[:20]}...")
                    # Trust Gamma's values as they're the authoritative source for CLOB token IDs
                    yes_id = clob_ids[0]
                    no_id = clob_ids[1]

            market_slug = mkt.get('slug', '')
            if not market_slug:
                # Some markets may not have slug, use groupItemTitle or conditionId
                market_slug = mkt.get('groupItemTitle', condition_id[:16])

            db_market = {
                "event_id": event_id,
                "slug": market_slug,
                "condition_id": condition_id,
                "question_id": mkt.get('questionID', ''),
                "oracle": mkt.get('umaResolutionStatus', {}).get('oracle', '') if isinstance(mkt.get('umaResolutionStatus'), dict) else '',
                "collateral_token": USDC_E_ADDRESS,
                "yes_token_id": yes_id,
                "no_token_id": no_id,
                "enable_neg_risk": mkt.get('negRisk', neg_risk),
                "status": "active" if mkt.get('active') else "closed",
                "created_at": mkt.get('createdAt'),
            }

            mid = upsert_market(conn, db_market)
            market_ids.append(mid)
            print(f"  [Discovery] Market '{market_slug}' -> id={mid}")
    else:
        # Event not found, try as market slug directly
        print(f"[Discovery] Event not found, trying as market slug: {event_slug}")
        mkt = gamma_fetch_market(event_slug)
        if mkt:
            condition_id = mkt.get('conditionId')
            if condition_id:
                neg_risk = mkt.get('negRisk', False)
                clob_ids = mkt.get('clobTokenIds')
                if clob_ids and isinstance(clob_ids, list) and len(clob_ids) >= 2:
                    yes_id = clob_ids[0]
                    no_id = clob_ids[1]
                else:
                    yes_id, no_id = _compute_token_ids(condition_id, neg_risk)

                db_market = {
                    "slug": event_slug,
                    "condition_id": condition_id,
                    "question_id": mkt.get('questionID', ''),
                    "oracle": '',
                    "collateral_token": USDC_E_ADDRESS,
                    "yes_token_id": yes_id,
                    "no_token_id": no_id,
                    "enable_neg_risk": neg_risk,
                    "status": "active" if mkt.get('active') else "closed",
                    "created_at": mkt.get('createdAt'),
                }
                mid = upsert_market(conn, db_market)
                market_ids.append(mid)
                print(f"  [Discovery] Market '{event_slug}' -> id={mid}")

    print(f"[Discovery] Total markets discovered: {len(market_ids)}")
    return market_ids


def _build_token_map(conn: sqlite3.Connection) -> Dict[str, Dict[str, Any]]:
    """Build a map from token_id -> { market_id, outcome }."""
    token_map: Dict[str, Dict[str, Any]] = {}
    markets = fetch_all_markets(conn)
    for m in markets:
        if m.get('yes_token_id'):
            token_map[m['yes_token_id']] = {"market_id": m['id'], "outcome": "YES"}
        if m.get('no_token_id'):
            token_map[m['no_token_id']] = {"market_id": m['id'], "outcome": "NO"}
    return token_map


def run_indexer(
    w3: Web3,
    conn: sqlite3.Connection,
    event_slug: str,
    from_block: Optional[int] = None,
    to_block: Optional[int] = None,
    reset_db: bool = False
) -> int:
    """
    Main indexer entry point.
    1. Discovers markets via Gamma API
    2. Scans OrderFilled events in the given block range
    3. Matches trades to markets by token ID
    4. Stores trades and updates sync state
    Returns number of inserted trades.
    """
    # Phase 1: Market Discovery
    market_ids = discover_markets(conn, event_slug)
    if not market_ids:
        print("Failed to discover any markets.")
        return 0

    # Build token lookup map
    token_map = _build_token_map(conn)
    print(f"[Indexer] Token map has {len(token_map)} entries")

    # Phase 2: Determine block range
    if from_block is None:
        last = get_sync_state(conn, event_slug)
        if last:
            from_block = last + 1
        else:
            from_block = w3.eth.block_number - 1000

    if to_block is None:
        to_block = w3.eth.block_number

    from_block = int(from_block)
    to_block = int(to_block)

    # Inject PoA middleware for Polygon
    try:
        w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
    except ValueError:
        pass  # Already injected

    print(f"[Indexer] Scanning blocks {from_block} to {to_block}...")

    # Phase 3: Fetch OrderFilled logs
    ctf_exchange = w3.eth.contract(abi=CTF_EXCHANGE_ABI)
    event_signature_hash = w3.keccak(
        text="OrderFilled(bytes32,address,address,uint256,uint256,uint256,uint256,uint256)"
    ).hex()

    all_trades: List[Dict[str, Any]] = []
    block_timestamps: Dict[int, datetime.datetime] = {}

    # Scan in batches to avoid RPC limits
    batch_size = 10000
    current = from_block

    while current <= to_block:
        batch_end = min(current + batch_size - 1, to_block)
        retries = 0
        max_retries = 3

        while retries <= max_retries:
            try:
                logs = w3.eth.get_logs({
                    "fromBlock": current,
                    "toBlock": batch_end,
                    "address": [
                        Web3.to_checksum_address(CTF_EXCHANGE),
                        Web3.to_checksum_address(NEG_RISK_CTF_EXCHANGE),
                    ],
                    "topics": [event_signature_hash]
                })
                break
            except Exception as e:
                retries += 1
                if retries > max_retries:
                    print(f"[Error] Failed after {max_retries} retries for blocks {current}-{batch_end}: {e}")
                    logs = []
                    break
                wait = 2 ** retries
                print(f"[Retry] {e}, waiting {wait}s...")
                time.sleep(wait)

        print(f"  Blocks {current}-{batch_end}: {len(logs)} logs")

        for log in logs:
            try:
                event_data = ctf_exchange.events.OrderFilled().process_log(log)
                args = event_data['args']

                # Filter self-trades (exchange as taker)
                if args['taker'].lower() == log['address'].lower():
                    continue

                maker_asset_id = args['makerAssetId']
                taker_asset_id = args['takerAssetId']

                if maker_asset_id == 0:  # BUY
                    if args['takerAmountFilled'] == 0:
                        continue
                    price = Decimal(args['makerAmountFilled']) / Decimal(args['takerAmountFilled'])
                    token_id_int = taker_asset_id
                    side = "BUY"
                    size = Decimal(args['takerAmountFilled']) / Decimal(10**6)
                elif taker_asset_id == 0:  # SELL
                    if args['makerAmountFilled'] == 0:
                        continue
                    price = Decimal(args['takerAmountFilled']) / Decimal(args['makerAmountFilled'])
                    token_id_int = maker_asset_id
                    side = "SELL"
                    size = Decimal(args['makerAmountFilled']) / Decimal(10**6)
                else:
                    continue

                token_id_hex = hex(token_id_int)

                # Look up in token map
                match = token_map.get(token_id_hex)
                if not match:
                    # Try dynamic discovery for unknown tokens
                    continue

                # Get block timestamp
                bn = log['blockNumber']
                if bn not in block_timestamps:
                    try:
                        block = w3.eth.get_block(bn)
                        block_timestamps[bn] = datetime.datetime.utcfromtimestamp(block['timestamp'])
                    except Exception:
                        block_timestamps[bn] = datetime.datetime.utcnow()

                trade = {
                    "market_id": match['market_id'],
                    "tx_hash": log['transactionHash'].hex(),
                    "log_index": log['logIndex'],
                    "block_number": bn,
                    "maker": args['maker'],
                    "taker": args['taker'],
                    "side": side,
                    "outcome": match['outcome'],
                    "price": float(price),
                    "size": float(size),
                    "timestamp": block_timestamps[bn].isoformat(),
                    "token_id": token_id_hex,
                }
                all_trades.append(trade)

            except Exception as e:
                print(f"  [Error] Processing log: {e}")
                continue

        current = batch_end + 1

    # Phase 4: Store trades
    inserted = 0
    if all_trades:
        print(f"[Indexer] Inserting {len(all_trades)} trades...")
        inserted = insert_trades(conn, all_trades)
        print(f"[Indexer] Inserted {inserted} new trades ({len(all_trades) - inserted} duplicates skipped)")

    # Phase 5: Update sync state
    update_sync_state(conn, event_slug, to_block)
    print(f"[Indexer] Sync state updated to block {to_block}")

    return inserted
