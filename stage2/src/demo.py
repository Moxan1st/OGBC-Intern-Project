import typer
import json
import os
import sqlite3
from web3 import Web3
from dotenv import load_dotenv

from src.db.schema import init_db
from src.indexer.run import run_indexer
from src.db.store import fetch_market_by_slug, fetch_trades_for_market, fetch_all_markets

load_dotenv()

app = typer.Typer()

@app.command()
def main(
    tx_hash: str = typer.Option(None, "--tx-hash"),
    event_slug: str = typer.Option(..., "--event-slug"),
    from_block: int = typer.Option(None, "--from-block"),
    to_block: int = typer.Option(None, "--to-block"),
    reset_db: bool = typer.Option(False, "--reset-db"),
    db_path: str = typer.Option(None, "--db"),
    output: str = typer.Option(None, "--output")
):
    # Setup DB
    final_db_path = db_path or os.getenv("DB_PATH", "./data/demo_indexer.db")
    if reset_db and os.path.exists(final_db_path):
        os.remove(final_db_path)

    conn = init_db(final_db_path)

    # Setup Web3
    rpc_url = os.getenv("RPC_URL")
    if not rpc_url:
        print("RPC_URL not set in .env")
        return
    w3 = Web3(Web3.HTTPProvider(rpc_url))

    # If tx_hash provided, determine block range from it (Demo Mode)
    if tx_hash:
        try:
            tx = w3.eth.get_transaction(tx_hash)
            block_number = tx['blockNumber']
            from_block = block_number
            to_block = block_number
            print(f"Using block {block_number} from tx {tx_hash}")
        except Exception as e:
            print(f"Error fetching tx: {e}")
            return

    # Run Indexer
    count = run_indexer(w3, conn, event_slug, from_block, to_block, reset_db)

    # Query results for demo output
    # Try to find a market that matches the event_slug or find the first market
    market = fetch_market_by_slug(conn, event_slug)
    if not market:
        # The event_slug might be an event slug, not a market slug
        # Get the first market we discovered
        all_markets = fetch_all_markets(conn)
        if all_markets:
            market = all_markets[0]

    trades = []
    sample_trades = []
    if market:
        trades = fetch_trades_for_market(conn, market['id'], limit=10)
        for t in trades:
            # Determine token_id from outcome and market
            if t['outcome'] == 'YES':
                token_id = market.get('yes_token_id', '')
            else:
                token_id = market.get('no_token_id', '')
            sample_trades.append({
                "tx_hash": t['tx_hash'],
                "log_index": t['log_index'],
                "block_number": t['block_number'],
                "timestamp": str(t['timestamp']),
                "side": t['side'],
                "outcome": t['outcome'],
                "price": str(float(t['price'])),
                "size": str(float(t['size'])),
                "token_id": token_id,
            })

    result = {
        "stage2": {
            "from_block": from_block,
            "to_block": to_block,
            "inserted_trades": count,
            "market_slug": market['slug'] if market else event_slug,
            "market_id": market['id'] if market else None,
            "sample_trades": sample_trades,
            "db_path": final_db_path
        }
    }

    print(json.dumps(result, indent=2, default=str))

    if output:
        os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
        with open(output, 'w') as f:
            json.dump(result, f, indent=2, default=str)
            print(f"Output saved to {output}")

if __name__ == "__main__":
    app()
