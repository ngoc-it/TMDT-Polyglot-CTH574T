# PROJECT MAP: TMDT - Distributed E-Commerce Database

## 1. Overview & Architecture
- **Topic**: Distributed E-Commerce System (MySQL Group Replication + MongoDB Replica Set)
- **Course**: Advanced Database Systems (CTH574T - Cao học K33, Đại học Cần Thơ)
- **Architecture**: Enterprise Layered Architecture + Polyglot Persistence + Component-based ESM Frontend

## 2. Directory Structure
```
d:\Cao học K33\CSDL nâng cao\Đồ án\TMDT\
├── .agents\
│   └── skills.json                # Toolkit skill registration
├── database\                      # DDL, indexes, replication configs
│   ├── mysql\schema\              # Schema with covering & composite indexes
│   └── mongodb\schema\            # Collections with aggregation indexes
├── backend\                       # Layered Enterprise Architecture
│   ├── core\                      # Config, connection pooling, exceptions
│   ├── repositories\              # Data Access Layer (MySQL DAO, Mongo DAO)
│   ├── services\                  # Polyglot orchestrator & transaction manager
│   ├── controllers\               # REST Blueprints (products, orders, admin, health)
│   ├── workers\                   # Transactional Outbox background worker
│   └── app.py                     # Application Factory (create_app)
├── frontend\                      # Component-Based Modern Frontend
│   ├── public\index.html          # Semantic HTML shell (no inline spaghetti)
│   └── src\                       # ES Modules (ESM)
│       ├── styles\                # Design tokens (variables, components, layout)
│       ├── services\              # Centralized API service layer
│       ├── state\                 # Reactive Store (state management)
│       └── components\            # Header, ProductCard, DetailModal, OutboxTable
├── deploy\                        # Multi-node LAN deployment package
│   ├── setup_firewall.bat         # 1-click batch firewall setup (Run as admin)
│   ├── enable_mysql_group_replication.bat # Dynamic 2-5 node MySQL GR setup
│   ├── quan_ly_cum_mysql.bat      # Interactive MySQL GR cluster manager (2-5 nodes)
│   ├── quan_ly_cum_mongo.bat      # Interactive MongoDB RS cluster manager (2-7 nodes)
│   ├── mysql\                     # Group Replication configs & dynamic scripts
│   ├── mongodb\                   # Replica set configs & init scripts
│   └── HUONG_DAN_TRIEN_KHAI_NHOM.md # Step-by-step 5-PC runbook
├── docs\                          # Technical report draft & screenshots
│   └── BAO_CAO_KY_THUAT_CTH574T.md # 7-chapter technical report draft (10-15 pages)
├── tests\                         # Integration, failover & benchmark test suites
│   ├── integration\               # End-to-end polyglot & outbox pipeline tests
│   └── failover\                  # MySQL GR & MongoDB RS failover timers (CSV)
├── run_app.bat                    # 1-click launcher for Web Server & Outbox Worker
├── AGENTS.md                      # Always-on workspace rules & skill router
└── PROJECT_MAP.md                 # Project map index (< 80 lines)
```

## 3. Key CSDL Nâng Cao Principles Implemented
- **No `SELECT *`**: Explicit column projections on all repository queries.
- **Covering & Composite Indexes**: `idx_products_status_cat_id`, `idx_inventory_product_qty`.
- **Keyset Pagination**: $O(1)$ cursor pagination (`product_id > last_id LIMIT N`) instead of $O(N)$ `OFFSET`.
- **Concurrency Control**: `SELECT ... FOR UPDATE` row-level locking for inventory integrity.
- **Transactional Outbox with `SKIP LOCKED`**: High-concurrency polling without worker deadlocks.
- **Optimized MongoDB Pipeline**: Early index `$match` + `$project` before grouping.
