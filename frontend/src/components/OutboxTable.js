export function renderOutboxTable(container, events, onTriggerSync) {
    const rowsHtml = events.length ? events.map(ev => `
        <tr>
            <td class="font-monospace text-truncate" style="max-width: 130px;" title="${ev.event_id}">${ev.event_id}</td>
            <td><span class="badge bg-secondary">${ev.aggregate_type}</span></td>
            <td class="fw-bold">#${ev.aggregate_id}</td>
            <td><code>${ev.event_type}</code></td>
            <td>
                <span class="badge ${ev.status === 'PROCESSED' ? 'bg-success' : (ev.status === 'PENDING' ? 'bg-warning text-dark' : 'bg-danger')}">
                    ${ev.status}
                </span>
            </td>
            <td><span class="badge bg-light text-dark border">${ev.retry_count}</span></td>
            <td class="text-muted small">${ev.created_at || '-'}</td>
            <td class="text-muted small">${ev.processed_at || '-'}</td>
        </tr>
    `).join('') : `
        <tr>
            <td colspan="8" class="text-center py-5 text-muted">
                Chưa có sự kiện nào trong hàng đợi Outbox. Hãy thử đặt 1 đơn hàng để kích hoạt!
            </td>
        </tr>
    `;

    container.innerHTML = `
        <div class="outbox-card">
            <div class="p-3 bg-white border-bottom d-flex justify-content-between align-items-center flex-wrap gap-2">
                <div>
                    <h5 class="fw-bold mb-0">Hàng Đợi Sự Kiện Transactional Outbox (MySQL ⟷ MongoDB)</h5>
                    <small class="text-muted">Minh chứng cho cơ chế Đảm bảo tính nhất quán cuối cùng (Eventual Consistency)</small>
                </div>
                <div class="d-flex gap-2">
                    <button class="btn btn-sm btn-outline-primary fw-semibold" id="btn-sync-now">
                        <i class="bi bi-play-circle me-1"></i> Kích Hoạt Đồng Bộ Ngay
                    </button>
                    <button class="btn btn-sm btn-light border fw-semibold" id="btn-refresh-outbox">
                        <i class="bi bi-arrow-clockwise me-1"></i> Làm Mới
                    </button>
                </div>
            </div>
            <div class="table-responsive">
                <table class="table-modern">
                    <thead>
                        <tr>
                            <th>Event ID</th>
                            <th>Thực Thể</th>
                            <th>Mã Khóa</th>
                            <th>Loại Sự Kiện</th>
                            <th>Trạng Thái</th>
                            <th>Retry</th>
                            <th>Thời Gian Tạo</th>
                            <th>Thời Gian Xử Lý</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${rowsHtml}
                    </tbody>
                </table>
            </div>
        </div>
    `;

    container.querySelector("#btn-sync-now").onclick = onTriggerSync;
}
