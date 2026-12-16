# PROJECT MAP: TMDT - Distributed E-Commerce Database

## 1. Overview & Architecture
- **Topic**: Distributed E-Commerce System (MySQL Group Replication + MongoDB Replica Set)
- **Course**: Advanced Database Systems (CTH574T - Cao học K33, Đại học Cần Thơ)
- **Architecture**: ASP.NET Core 8 MVC (IBookStore) + Polyglot Persistence (MySQL Group Replication + MongoDB Replica Set) + Transactional Outbox

## 2. Directory Structure
```
d:\Cao học K33\CSDL nâng cao\Đồ án\TMDT\
├── .agents\
│   └── skills.json                # Toolkit skill registration
├── database\                      # IBookStore MySQL dump, MongoDB indexes & query samples
│   ├── mysql\ecommerce_db_ibookstore.sql
│   ├── mongodb\ecommerce_nosql_indexes.js
│   └── VI_DU_TRUY_VAN_PHAN_TAN.md
├── IBookStore\                    # Main Web App: ASP.NET Core 8 MVC (MySQL 10 tables + MongoDB rs0 + Outbox)
│   ├── run_ibookstore.bat         # 1-click launcher (Port 5000)
│   └── BookStore\                 # EF Core Pomelo MySQL + MongoDB.Driver + ClusterApiController + Admin Monitor
├── deploy\                        # Multi-node LAN/ZeroTier deployment package (11 files)
│   ├── setup_firewall.bat         # 1-click batch firewall setup (Run as admin)
│   ├── enable_mysql_group_replication.bat # Dynamic 2-5 node MySQL GR setup
│   ├── quan_ly_cum_mysql.bat      # Interactive MySQL GR cluster manager (2-5 nodes)
│   ├── quan_ly_cum_mongo.bat      # Interactive MongoDB RS cluster manager (2-7 nodes)
│   ├── mysql\                     # Group Replication configs & dynamic scripts
│   ├── mongodb\                   # Replica set configs & init scripts
│   └── HUONG_DAN_TRIEN_KHAI_NHOM.md # Step-by-step 5-PC runbook
├── docs\                          # Technical report & ERD diagrams
│   ├── BAO_CAO_KY_THUAT_CTH574T.md # 7-chapter technical report (12-15 pages)
│   └── SO_DO_CSDL_ERD.md          # MySQL 10-table ERD + Polyglot diagram
├── tests\                         # Integration, failover & benchmark test suites
│   ├── integration\               # 20-case full CRUD & E2E test suite + CSV
│   ├── benchmark\                 # Cluster benchmark & replication lag + CSV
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
