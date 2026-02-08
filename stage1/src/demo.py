import typer
import json
import os
import subprocess
import sys
from typing import Optional

app = typer.Typer()

@app.command()
def main(
    tx_hash: str = typer.Option(..., "--tx-hash"),
    event_slug: str = typer.Option(..., "--event-slug"),
    output: Optional[str] = typer.Option(None, "--output")
):
    print(f"Running Demo for Tx: {tx_hash} and Market: {event_slug}")
    
    trade_output_file = "data/temp_trades.json"
    market_output_file = "data/temp_market.json"
    
    # Ensure data dir exists
    os.makedirs("data", exist_ok=True)
    
    print("Decoding Trades...")
    try:
        subprocess.run([
            sys.executable, "-m", "src.trade_decoder",
            "--tx-hash", tx_hash,
            "--output", trade_output_file
        ], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error running trade decoder: {e}")

    print("Decoding Market...")
    try:
        subprocess.run([
            sys.executable, "-m", "src.market_decoder",
            "--market-slug", event_slug,
            "--output", market_output_file
        ], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error running market decoder: {e}")
    
    # Read back results
    trades = []
    market = {}
    
    if os.path.exists(trade_output_file):
        with open(trade_output_file, 'r') as f:
            trades = json.load(f)
            
    if os.path.exists(market_output_file):
        with open(market_output_file, 'r') as f:
            market = json.load(f)
            
    # Combine
    combined = {
        "stage1": {
            "tx_hash": tx_hash,
            "trades": trades,
            "market": market
        }
    }
    
    print(json.dumps(combined, indent=2))
    
    if output:
        with open(output, 'w') as f:
            json.dump(combined, f, indent=2)
            print(f"Output saved to {output}")

if __name__ == "__main__":
    app()
