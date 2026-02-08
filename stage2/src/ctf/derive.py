from web3 import Web3
from dataclasses import dataclass

@dataclass
class BinaryPositions:
    condition_id: str
    yes_token_id: str
    no_token_id: str

def derive_condition_id(oracle: str, question_id: str, outcome_slot_count: int) -> str:
    """
    Calculates the condition ID from the oracle, question ID, and outcome slot count.
    """
    encoded = Web3.solidity_keccak(
        ['address', 'bytes32', 'uint256'],
        [Web3.to_checksum_address(oracle), question_id, outcome_slot_count]
    )
    return Web3.to_hex(encoded)

def derive_collection_id(parent_collection_id: str, condition_id: str, index_set: int) -> str:
    """
    Calculates the collection ID from the parent collection ID, condition ID, and index set.
    """
    encoded = Web3.solidity_keccak(
        ['bytes32', 'bytes32', 'uint256'],
        [parent_collection_id, condition_id, index_set]
    )
    return Web3.to_hex(encoded)

def derive_position_id(collateral_token: str, collection_id: str) -> str:
    """
    Calculates the position ID (Token ID) from the collateral token and collection ID.
    """
    encoded = Web3.solidity_keccak(
        ['address', 'bytes32'],
        [Web3.to_checksum_address(collateral_token), collection_id]
    )
    return Web3.to_hex(encoded)

def derive_binary_positions(
    oracle: str,
    question_id: str,
    collateral_token: str,
    outcome_slot_count: int = 2
) -> BinaryPositions:
    """
    Derives the condition ID and YES/NO token IDs for a binary market.
    """
    condition_id = derive_condition_id(oracle, question_id, outcome_slot_count)
    
    # Parent collection ID is 0 for base conditions
    parent_collection_id = "0x" + "0" * 64
    
    # YES index set: 1 (0b01) - first outcome
    collection_id_yes = derive_collection_id(parent_collection_id, condition_id, 1)
    
    # NO index set: 2 (0b10) - second outcome
    collection_id_no = derive_collection_id(parent_collection_id, condition_id, 2)
    
    yes_token_id = derive_position_id(collateral_token, collection_id_yes)
    no_token_id = derive_position_id(collateral_token, collection_id_no)
    
    return BinaryPositions(
        condition_id=condition_id,
        yes_token_id=yes_token_id,
        no_token_id=no_token_id
    )
