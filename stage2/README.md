# Polymarket Stage 2: 链上市场与交易索引器

本项目实现了针对 Polymarket 的链上数据索引器，能够发现新市场、同步历史交易数据、持久化存储到数据库，并提供 REST API 查询接口。

## 目录结构

```
stage2/
├── src/
│   ├── api/
│   │   └── server.py      # 任务 B/C：FastAPI 查询接口
│   ├── db/
│   │   ├── schema.py      # 数据库表结构
│   │   └── store.py       # 数据库操作封装
│   ├── indexer/
│   │   ├── gamma.py       # Gamma API 客户端
│   │   └── run.py         # 任务 A：索引器核心逻辑
│   ├── ctf/               # 阶段一复用的 CTF 逻辑
│   ├── abis.py            # ABI 定义
│   ├── trade_decoder.py   # 阶段一复用的交易解码
│   └── demo.py            # 综合演示脚本
├── data/                  # 数据存储目录 (SQLite DB)
├── requirements.txt       # 依赖列表
├── .env.example           # 环境变量示例
└── README.md              # 本文档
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

确保 `RPC_URL` 指向有效的 Polygon RPC 节点。

### 3. 运行索引器 Demo

使用演示脚本索引指定交易所在的区块数据：

```bash
python -m src.demo \
    --tx-hash 0x916cad96dd5c219997638133512fd17fe7c1ce72b830157e4fd5323cf4f19946 \
    --event-slug will-there-be-another-us-government-shutdown-by-january-31 \
    --reset-db \
    --output ./data/demo_output.json
```

查看输出结果：

```bash
cat data/demo_output.json
```

### 4. 启动 API 服务

索引完成后，启动 API 服务器查询数据：

```bash
python -m src.api.server --port 8000
```

访问 API 文档：`http://localhost:8000/docs`

测试查询：
```bash
curl http://localhost:8000/markets/will-there-be-another-us-government-shutdown-by-january-31
```

## 功能说明

### 任务 A: 索引器构建 (`src/indexer/run.py`)
- **Market Discovery**: 自动通过 Gamma API 发现新市场并计算链上参数入库。
- **Backfill/Sync**: 支持按区块范围扫描 `OrderFilled` 事件。
- **Decoding**: 复用阶段一解码器解析交易详情。
- **Storage**: 使用 SQLite 存储市场和交易数据，支持断点续传。

### 任务 B/C: API 服务 (`src/api/server.py`)
- 基于 FastAPI 提供 REST 接口。
- 支持按 Slug 查询市场详情。
- 支持按市场或 Token ID 分页查询历史交易。
