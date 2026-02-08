import os
import json
import typer
from web3 import Web3
from dotenv import load_dotenv
from typing import Optional

from src.abis import CONDITIONAL_TOKENS_ABI
from src.ctf.derive import derive_binary_positions, derive_collection_id, derive_position_id
from src.indexer.gamma import fetch_market_by_slug

load_dotenv()

app = typer.Typer()

# Polymarket uses USDC.e on Polygon
USDC_E_ADDRESS = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"

def get_web3():
    rpc_url = os.getenv("RPC_URL")
    if not rpc_url:
        raise ValueError("RPC_URL not found in .env")
    return Web3(Web3.HTTPProvider(rpc_url))

def decode_market(
    market_slug: Optional[str] = None,
    tx_hash: Optional[str] = None,
    log_index: Optional[int] = None,
    output_file: Optional[str] = None
):
    result = {}
    
    if market_slug:
        # Fetch from Gamma API
        market_data = fetch_market_by_slug(market_slug)
        if not market_data:
            print(f"Market not found for slug: {market_slug}")
            return
        
        condition_id = market_data.get('conditionId')
        question_id = market_data.get('questionID')
        
        if condition_id:
            # Manually derive token IDs starting from conditionId
            # This skips derive_condition_id step since we trust Gamma's conditionId
            # But we still calculate collection/position IDs to verify/show logic.
            
            parent_collection_id = "0x" + "0" * 64
            
            # YES index set: 1
            col_yes = derive_collection_id(parent_collection_id, condition_id, 1)
            # NO index set: 2
            col_no = derive_collection_id(parent_collection_id, condition_id, 2)
            
            yes_id = derive_position_id(USDC_E_ADDRESS, col_yes)
            no_id = derive_position_id(USDC_E_ADDRESS, col_no)
            
            result = {
                "conditionId": condition_id,
                "questionId": question_id,
                "outcomeSlotCount": 2,
                "collateralToken": USDC_E_ADDRESS,
                "yesTokenId": yes_id,
                "noTokenId": no_id,
                "gamma": market_data
            }
        else:
            print("Gamma data missing conditionId")
            return

    elif tx_hash:
        w3 = get_web3()
        try:
            receipt = w3.eth.get_transaction_receipt(tx_hash)
        except Exception as e:
            print(f"Error fetching receipt: {e}")
            return
            
        ctf = w3.eth.contract(abi=CONDITIONAL_TOKENS_ABI)
        
        found = False
        for log in receipt['logs']:
            try:
                event_data = ctf.events.ConditionPreparation().process_log(log)
                if log_index is not None and log['logIndex'] != log_index:
                    continue
                
                args = event_data['args']
                condition_id = args['conditionId'].hex()
                oracle = args['oracle']
                question_id = args['questionId'].hex()
                outcome_slot_count = args['outcomeSlotCount']
                
                # Derive tokens using full chain
                positions = derive_binary_positions(
                    oracle, 
                    args['questionId'], # Pass bytes directly
                    USDC_E_ADDRESS, 
                    outcome_slot_count
                )
                
                result = {
                    "conditionId": positions.condition_id,
                    "oracle": oracle,
                    "questionId": question_id,
                    "outcomeSlotCount": outcome_slot_count,
                    "collateralToken": USDC_E_ADDRESS,
                    "yesTokenId": positions.yes_token_id,
                    "noTokenId": positions.no_token_id
                }
                found = True
                break
            except Exception:
                continue
        
        if not found:
            print("ConditionPreparation event not found in tx")
            return
            
    else:
        print("Please provide --market-slug or --tx-hash")
        return

    print(json.dumps(result, indent=2))
    
    if output_file:
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=2)

@app.command()
def main(
    market_slug: Optional[str] = typer.Option(None, "--market-slug"),
    tx_hash: Optional[str] = typer.Option(None, "--tx-hash"),
    log_index: Optional[int] = typer.Option(None, "--log-index"),
    output: Optional[str] = typer.Option(None, "--output")
):
    decode_market(market_slug, tx_hash, log_index, output)

if __name__ == "__main__":
    app()
