export function renderOrderHistory(container, orders) {
    if (!orders || !orders.length) {
        container.innerHTML = `
            <div class="text-center py-5">
                <i class="bi bi-receipt-cutoff fs-1 text-muted"></i>
                <h5 class="fw-bold mt-3">Bạn chưa có đơn hàng nào</h5>
                <p class="text-muted">Hãy dạo quanh gian hàng và đặt mua các sản phẩm công nghệ yêu thích!</p>
            </div>
        `;
        return;
    }

    const cardsHtml = orders.map(ord => `
        <div class="order-history-card">
            <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3 pb-2 border-bottom">
                <div>
                    <span class="fw-bold fs-5 text-primary">Đơn hàng #${ord.order_id}</span>
                    <span class="text-muted small ms-2">• Ngày đặt: ${ord.created_at ? new Date(ord.created_at).toLocaleString('vi-VN') : '-'}</span>
                </div>
                <div>
                    <span class="badge ${ord.order_status === 'PAID' ? 'bg-success' : 'bg-warning text-dark'}">
                        ${ord.order_status === 'PAID' ? 'Đã thanh toán (ACID)' : ord.order_status}
                    </span>
                </div>
            </div>

            <div class="row g-3 align-items-center">
                <div class="col-md-4">
                    <div class="small text-muted">Mã Giao Dịch Ngân Hàng</div>
                    <span class="font-monospace fw-bold text-dark">${ord.transaction_code || 'TXN_PENDING'}</span>
                </div>
                <div class="col-md-4">
                    <div class="small text-muted">Phương Thức Thanh Toán</div>
                    <span class="fw-semibold">${ord.payment_method || 'MOCK_BANKING'}</span>
                </div>
                <div class="col-md-4 text-md-end">
                    <div class="small text-muted">Tổng Tiền Giao Dịch</div>
                    <span class="fs-5 fw-bold text-primary">${ord.total_amount.toLocaleString('vi-VN')} đ</span>
                </div>
            </div>
        </div>
    `).join('');

    container.innerHTML = `
        <div>
            <div class="d-flex justify-content-between align-items-center mb-4">
                <h4 class="fw-bold mb-0"><i class="bi bi-clock-history me-2"></i>Lịch Sử Giao Dịch & Đơn Hàng</h4>
                <span class="badge bg-light text-dark border">${orders.length} đơn hàng</span>
            </div>
            ${cardsHtml}
        </div>
    `;
}
