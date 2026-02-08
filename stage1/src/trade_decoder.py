import os
import json
import typer
from web3 import Web3
from dotenv import load_dotenv
from decimal import Decimal
from typing import Optional

from src.abis import CTF_EXCHANGE_ABI

load_dotenv()

app = typer.Typer()

def get_web3():
    rpc_url = os.getenv("RPC_URL")
    if not rpc_url:
        raise ValueError("RPC_URL not found in .env")
    return Web3(Web3.HTTPProvider(rpc_url))

def decode_trade(tx_hash: str, output_file: Optional[str] = None):
    w3 = get_web3()
    try:
        receipt = w3.eth.get_transaction_receipt(tx_hash)
    except Exception as e:
        print(f"Error getting receipt: {e}")
        return

    # Create contract object to decode logs
    # We don't need the exact address, just the ABI to decode the logs matching the event signature
    ctf_exchange = w3.eth.contract(abi=CTF_EXCHANGE_ABI)
    
    decoded_trades = []
    
    for log in receipt['logs']:
        try:
            # process_log will try to decode the log using the event ABI
            # It throws if the log topics don't match
            event_data = ctf_exchange.events.OrderFilled().process_log(log)
            
            args = event_data['args']
            exchange_address = log['address']
            
            # Filter out logs where taker is the exchange itself (avoid double counting)
            if args['taker'].lower() == exchange_address.lower():
                continue
                
            maker_asset_id = args['makerAssetId']
            taker_asset_id = args['takerAssetId']
            maker_amount = Decimal(args['makerAmountFilled'])
            taker_amount = Decimal(args['takerAmountFilled'])
            
            price = Decimal(0)
            token_id = ""
            side = ""
            
            # makerAssetId == 0 => Maker pays USDC (BUY Order)
            if maker_asset_id == 0:
                # Price = USDC / Token
                price = maker_amount / taker_amount if taker_amount > 0 else 0
                token_id = hex(taker_asset_id)
                side = "BUY"
            # takerAssetId == 0 => Taker pays USDC (SELL Order)
            elif taker_asset_id == 0:
                # Price = USDC / Token
                price = taker_amount / maker_amount if maker_amount > 0 else 0
                token_id = hex(maker_asset_id)
                side = "SELL"
            else:
                # Ignore Token-to-Token trades for this simplified decoder
                continue
                
            trade = {
                "tx_hash": tx_hash,
                "log_index": log['logIndex'],
                "exchange": exchange_address,
                "maker": args['maker'],
                "taker": args['taker'],
                "maker_asset_id": str(maker_asset_id),
                "taker_asset_id": str(taker_asset_id),
                "maker_amount": str(maker_amount),
                "taker_amount": str(taker_amount),
                "price": str(price),
                "token_id": token_id,
                "side": side
            }
            decoded_trades.append(trade)
            
        except Exception:
            # Log does not match OrderFilled or decode failed
            continue

    print(json.dumps(decoded_trades, indent=2))
    
    if output_file:
        # Ensure directory exists
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, 'w') as f:
            json.dump(decoded_trades, f, indent=2)

@app.command()
def main(tx_hash: str = typer.Option(..., "--tx-hash"), output: Optional[str] = typer.Option(None, "--output")):
    decode_trade(tx_hash, output)

if __name__ == "__main__":
    app()
