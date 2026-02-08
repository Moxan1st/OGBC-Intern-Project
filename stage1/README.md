# Polymarket Stage 1: 链上数据解码

本项目实现了 Polymarket 链上数据的解码工具，包括交易日志解析 (Trade Decoder) 和市场参数解析 (Market Decoder)。

## 目录结构

```
stage1/
├── src/
│   ├── abis.py           # 合约 ABI 定义
│   ├── trade_decoder.py  # 任务 A：交易解码器
│   ├── market_decoder.py # 任务 B：市场解码器
│   ├── demo.py           # 综合演示脚本
│   ├── ctf/              # 条件代币框架逻辑
│   │   └── derive.py     # Token ID 计算
│   └── indexer/          # 数据获取
│       └── gamma.py      # Gamma API 客户端
├── data/                 # 输出数据目录
├── requirements.txt      # 依赖列表
├── .env.example          # 环境变量示例
└── README.md             # 本文档
```

## 快速开始

### 1. 环境准备

确保已安装 Python 3.8+。

```bash
# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`：

```bash
cp .env.example .env
```

默认配置使用了公共 Polygon RPC (`https://polygon-rpc.com`)。如需更好性能，请替换为 Alchemy 或 Infura 的 API URL。

### 3. 运行验证

使用提供的演示脚本运行完整流程：

```bash
python -m src.demo \
    --tx-hash 0x916cad96dd5c219997638133512fd17fe7c1ce72b830157e4fd5323cf4f19946 \
    --event-slug will-there-be-another-us-government-shutdown-by-january-31 \
    --output ./data/demo_output.json
```

查看输出结果：

```bash
cat data/demo_output.json
```

## 功能说明

### 任务 A: 交易解码器 (`src/trade_decoder.py`)
解析 Polymarket 的 `OrderFilled` 事件，提取交易双方、资产 ID、成交数量，并自动计算：
- `price`: 成交价格 (USDC)
- `side`: 买卖方向 (BUY/SELL)
- `token_id`: 涉及的头寸 Token ID

### 任务 B: 市场解码器 (`src/market_decoder.py`)
根据市场 Slug 或链上创建日志，推导市场的核心参数：
- `conditionId`: 条件 ID
- `yesTokenId` / `noTokenId`: YES 和 NO 结果的 ERC1155 Token ID
- `questionId`, `oracle` 等元数据

该模块实现了 Gnosis Conditional Tokens Framework 的完整推导逻辑。
