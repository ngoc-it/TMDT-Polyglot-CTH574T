const formatVnd = (val) => new Intl.NumberFormat("vi-VN").format(Number(val || 0)) + " đ";

export function renderConsoleDrawer(
    container,
    clusterStatus,
    outboxEvents,
    dashboardStats,
    categories,
    onClose,
    onTriggerSync,
    onCreateProduct
) {
    // Tranh xoa du lieu dang go trong form khi checkHealth() tu dong cap nhat moi 10 giay
    const activeEl = document.activeElement;
    if (activeEl && container.contains(activeEl) && activeEl.closest("#add-product-form")) {
        return;
    }

    const isMysqlUp = clusterStatus.mysql && clusterStatus.mysql.includes("UP");
    const isMongoUp = clusterStatus.mongodb && clusterStatus.mongodb.includes("UP");

    const mysqlStats = dashboardStats?.mysql || {};
    const mongoStats = dashboardStats?.mongodb || {};
    const queryMs = dashboardStats?.query_time_ms ?? "-";

    const categoryOptions = (categories || []).map(c =>
        `<option value="${c.category_id}">${c.name}</option>`
    ).join("") || `<option value="1">Mặc định</option>`;

    const eventsHtml = outboxEvents.length ? outboxEvents.slice(0, 12).map(ev => `
        <tr>
            <td class="font-monospace text-truncate" style="max-width: 90px;" title="${ev.event_id}">${ev.event_id.slice(0, 8)}...</td>
            <td><span class="badge bg-secondary">${ev.aggregate_type}</span></td>
            <td><code>${ev.event_type}</code></td>
            <td>
                <span class="badge ${ev.status === 'PROCESSED' ? 'bg-success' : 'bg-warning text-dark'}">${ev.status}</span>
            </td>
            <td class="small text-muted">${ev.processed_at ? ev.processed_at.slice(11, 19) : '-'}</td>
        </tr>
    `).join('') : '<tr><td colspan="5" class="text-center py-3 text-muted">Hàng đợi Outbox trống</td></tr>';

    container.innerHTML = `
        <div class="drawer-header bg-dark text-white">
            <div class="d-flex align-items-center gap-2">
                <i class="bi bi-cpu fs-5 text-primary"></i>
                <h6 class="fw-bold mb-0">Quản Trị & Giám Sát Cụm Phân Tán</h6>
            </div>
            <button type="button" class="btn-close btn-close-white" id="btn-close-console"></button>
        </div>
        <div class="drawer-body">
            <!-- 1. Thong ke tong hop da mo hinh (MySQL + MongoDB) -->
            <div class="mb-4">
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <h6 class="small fw-bold text-muted text-uppercase mb-0">Thống Kê Đa Mô Hình (Polyglot)</h6>
                    <span class="badge bg-light text-dark border" style="font-size: 0.7rem;">Query: ${queryMs} ms</span>
                </div>
                <div class="row g-2">
                    <div class="col-6">
                        <div class="p-2 rounded border bg-white">
                            <div class="text-muted" style="font-size: 0.7rem;">Doanh Thu (MySQL)</div>
                            <div class="fw-bold text-primary small">${formatVnd(mysqlStats.total_revenue)}</div>
                        </div>
                    </div>
                    <div class="col-6">
                        <div class="p-2 rounded border bg-white">
                            <div class="text-muted" style="font-size: 0.7rem;">Đơn Hàng / Tồn Kho (MySQL)</div>
                            <div class="fw-bold small">${mysqlStats.total_orders ?? 0} đơn &bull; ${mysqlStats.total_inventory_units ?? 0} sp</div>
                        </div>
                    </div>
                    <div class="col-6">
                        <div class="p-2 rounded border bg-white">
                            <div class="text-muted" style="font-size: 0.7rem;">Đánh Giá (MongoDB)</div>
                            <div class="fw-bold small">${mongoStats.total_reviews ?? 0} reviews &bull; ${mongoStats.average_rating ?? 0}/5</div>
                        </div>
                    </div>
                    <div class="col-6">
                        <div class="p-2 rounded border bg-white">
                            <div class="text-muted" style="font-size: 0.7rem;">Catalog Synced (MongoDB)</div>
                            <div class="fw-bold small">${mongoStats.catalog_synced_count ?? 0} items &bull; ${mysqlStats.pending_outbox ?? 0} pending</div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- 2. Form Them San Pham Moi (Demo Replication MySQL -> Outbox -> MongoDB) -->
            <div class="mb-4">
                <h6 class="small fw-bold text-muted text-uppercase mb-2">Thêm Sản Phẩm Mới (Demo Replication)</h6>
                <form id="add-product-form" class="p-3 rounded border bg-light d-flex flex-column gap-2">
                    <div class="row g-2">
                        <div class="col-7">
                            <input type="text" class="form-control form-control-sm" id="np-name" placeholder="Tên sản phẩm *" required>
                        </div>
                        <div class="col-5">
                            <input type="text" class="form-control form-control-sm" id="np-sku" placeholder="Mã SKU *" required>
                        </div>
                    </div>
                    <div class="row g-2">
                        <div class="col-5">
                            <select class="form-select form-select-sm" id="np-category">${categoryOptions}</select>
                        </div>
                        <div class="col-4">
                            <input type="number" class="form-control form-control-sm" id="np-price" placeholder="Giá (VNĐ) *" min="1000" step="1000" required>
                        </div>
                        <div class="col-3">
                            <input type="number" class="form-control form-control-sm" id="np-stock" placeholder="Kho *" min="0" value="20" required>
                        </div>
                    </div>
                    <input type="url" class="form-control form-control-sm" id="np-image" placeholder="URL hình ảnh (tùy chọn)">
                    <input type="text" class="form-control form-control-sm" id="np-desc" placeholder="Mô tả ngắn (tùy chọn)">
                    <button type="submit" class="btn btn-sm btn-primary fw-semibold mt-1" id="btn-submit-product">
                        <i class="bi bi-plus-circle me-1"></i> Lưu vào MySQL & Ghi Outbox
                    </button>
                </form>
            </div>

            <!-- 3. Trang thai cum phan tan -->
            <div class="mb-4">
                <h6 class="small fw-bold text-muted text-uppercase mb-2">Trạng Thái Cụm Phân Tán</h6>
                <div class="d-flex flex-column gap-2">
                    <div class="p-2 rounded border bg-light d-flex justify-content-between align-items-center">
                        <div>
                            <div class="fw-bold small">MySQL Group Replication</div>
                            <small class="text-muted" style="font-size: 0.72rem;">${clusterStatus.mysql || 'Checking...'}</small>
                        </div>
                        <span class="badge ${isMysqlUp ? 'bg-success' : 'bg-danger'}">
                            ${isMysqlUp ? 'ONLINE' : 'OFFLINE'}
                        </span>
                    </div>

                    <div class="p-2 rounded border bg-light d-flex justify-content-between align-items-center">
                        <div>
                            <div class="fw-bold small">MongoDB Replica Set</div>
                            <small class="text-muted" style="font-size: 0.72rem;">${clusterStatus.mongodb || 'Checking...'}</small>
                        </div>
                        <span class="badge ${isMongoUp ? 'bg-success' : 'bg-danger'}">
                            ${isMongoUp ? 'ONLINE' : 'OFFLINE'}
                        </span>
                    </div>
                </div>
            </div>

            <!-- 4. Outbox Stream -->
            <div>
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <h6 class="small fw-bold text-muted text-uppercase mb-0">Transactional Outbox Queue</h6>
                    <button class="btn btn-xs btn-outline-primary fw-semibold" id="btn-console-sync">
                        <i class="bi bi-play-circle me-1"></i> Sync Ngay
                    </button>
                </div>
                <div class="table-responsive border rounded bg-white" style="max-height: 240px; overflow-y: auto;">
                    <table class="table table-sm table-hover mb-0" style="font-size: 0.75rem;">
                        <thead class="table-light">
                            <tr>
                                <th>Event ID</th>
                                <th>Type</th>
                                <th>Action</th>
                                <th>Status</th>
                                <th>Time</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${eventsHtml}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    `;

    container.querySelector("#btn-close-console").onclick = onClose;
    container.querySelector("#btn-console-sync").onclick = onTriggerSync;

    const form = container.querySelector("#add-product-form");
    if (form && onCreateProduct) {
        form.onsubmit = async (e) => {
            e.preventDefault();
            const submitBtn = container.querySelector("#btn-submit-product");
            submitBtn.disabled = true;
            try {
                await onCreateProduct({
                    name: container.querySelector("#np-name").value.trim(),
                    sku: container.querySelector("#np-sku").value.trim(),
                    category_id: parseInt(container.querySelector("#np-category").value, 10),
                    base_price: parseFloat(container.querySelector("#np-price").value),
                    initial_stock: parseInt(container.querySelector("#np-stock").value, 10),
                    image_url: container.querySelector("#np-image").value.trim(),
                    description: container.querySelector("#np-desc").value.trim()
                });
                form.reset();
            } finally {
                submitBtn.disabled = false;
            }
        };
    }
}
