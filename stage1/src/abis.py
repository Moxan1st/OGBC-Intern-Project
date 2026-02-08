CTF_EXCHANGE_ABI = [
    {
        "anonymous": False,
        "inputs": [
            {
                "indexed": True,
                "internalType": "bytes32",
                "name": "orderHash",
                "type": "bytes32"
            },
            {
                "indexed": True,
                "internalType": "address",
                "name": "maker",
                "type": "address"
            },
            {
                "indexed": True,
                "internalType": "address",
                "name": "taker",
                "type": "address"
            },
            {
                "indexed": False,
                "internalType": "uint256",
                "name": "makerAssetId",
                "type": "uint256"
            },
            {
                "indexed": False,
                "internalType": "uint256",
                "name": "takerAssetId",
                "type": "uint256"
            },
            {
                "indexed": False,
                "internalType": "uint256",
                "name": "makerAmountFilled",
                "type": "uint256"
            },
            {
                "indexed": False,
                "internalType": "uint256",
                "name": "takerAmountFilled",
                "type": "uint256"
            },
            {
                "indexed": False,
                "internalType": "uint256",
                "name": "fee",
                "type": "uint256"
            }
        ],
        "name": "OrderFilled",
        "type": "event"
    }
]

CONDITIONAL_TOKENS_ABI = [
    {
        "anonymous": False,
        "inputs": [
            {
                "indexed": True,
                "internalType": "bytes32",
                "name": "conditionId",
                "type": "bytes32"
            },
            {
                "indexed": True,
                "internalType": "address",
                "name": "oracle",
                "type": "address"
            },
            {
                "indexed": True,
                "internalType": "bytes32",
                "name": "questionId",
                "type": "bytes32"
            },
            {
                "indexed": False,
                "internalType": "uint256",
                "name": "outcomeSlotCount",
                "type": "uint256"
            }
        ],
        "name": "ConditionPreparation",
        "type": "event"
    }
]
