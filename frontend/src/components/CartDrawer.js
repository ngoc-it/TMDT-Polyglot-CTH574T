export function renderCartDrawer(container, cartItems, onClose, onUpdateQty, onCheckout) {
    const totalAmount = cartItems.reduce((sum, item) => sum + (item.base_price * item.quantity), 0);

    const itemsHtml = cartItems.length ? cartItems.map(item => `
        <div class="cart-item-row">
            <img src="${item.image_url || 'https://images.unsplash.com/photo-1546435770-a3e426bf472b?w=600'}" class="cart-item-img" alt="${item.name}">
            <div class="flex-grow-1">
                <h6 class="fw-bold mb-1 small text-truncate" style="max-width: 180px;">${item.name}</h6>
                <div class="text-primary fw-bold small mb-2">${(item.base_price * item.quantity).toLocaleString('vi-VN')} đ</div>
                <div class="d-flex justify-content-between align-items-center">
                    <div class="qty-stepper">
                        <button class="btn-qty-minus" data-id="${item.product_id}">-</button>
                        <span>${item.quantity}</span>
                        <button class="btn-qty-plus" data-id="${item.product_id}" ${item.quantity >= item.max_stock ? 'disabled' : ''}>+</button>
                    </div>
                    <button class="btn btn-link text-danger p-0 small btn-remove-item" data-id="${item.product_id}" title="Xóa">
                        <i class="bi bi-trash"></i>
                    </button>
                </div>
            </div>
        </div>
    `).join('') : `
        <div class="text-center py-5">
            <i class="bi bi-bag-x fs-1 text-muted"></i>
            <p class="text-muted mt-2">Giỏ hàng của bạn đang trống.</p>
        </div>
    `;

    container.innerHTML = `
        <div class="drawer-header">
            <h5 class="fw-bold mb-0"><i class="bi bi-bag me-2"></i>Giỏ Hàng Của Bạn</h5>
            <button type="button" class="btn-close" id="btn-close-drawer"></button>
        </div>
        <div class="drawer-body">
            ${itemsHtml}
            ${cartItems.length ? `
                <div class="mt-4 pt-3 border-top">
                    <h6 class="fw-bold small mb-2">Thông Tin Giao Hàng</h6>
                    <input type="text" id="order-customer-name" class="form-control form-control-sm mb-2" placeholder="Họ và tên người nhận" value="Nguyễn Văn A">
                    <input type="text" id="order-customer-phone" class="form-control form-control-sm mb-2" placeholder="Số điện thoại" value="0901234567">
                    <input type="text" id="order-customer-address" class="form-control form-control-sm mb-3" placeholder="Địa chỉ nhận hàng" value="Đại học Cần Thơ, TP. Cần Thơ">

                    <h6 class="fw-bold small mb-2">Phương Thức Thanh Toán</h6>
                    <select id="order-payment-method" class="form-select form-select-sm mb-3">
                        <option value="MOCK_BANKING">Chuyển khoản Ngân hàng (Mô phỏng)</option>
                        <option value="COD">Thanh toán khi nhận hàng (COD)</option>
                        <option value="E_WALLET">Ví điện tử MoMo / ZaloPay</option>
                    </select>
                </div>
            ` : ''}
        </div>
        ${cartItems.length ? `
            <div class="drawer-footer">
                <div class="d-flex justify-content-between mb-3">
                    <span class="text-muted fw-semibold">Tổng thanh toán:</span>
                    <span class="fs-4 fw-bold text-primary">${totalAmount.toLocaleString('vi-VN')} đ</span>
                </div>
                <button class="btn btn-primary w-100 py-2 fw-bold" id="btn-execute-checkout">
                    <i class="bi bi-check-circle me-1"></i> Xác Nhận Đặt Hàng
                </button>
            </div>
        ` : ''}
    `;

    // Event Listeners
    container.querySelector("#btn-close-drawer").onclick = onClose;

    container.querySelectorAll(".btn-qty-minus").forEach(btn => {
        btn.onclick = () => {
            const id = parseInt(btn.getAttribute("data-id"));
            const it = cartItems.find(x => x.product_id === id);
            if (it) onUpdateQty(id, it.quantity - 1);
        };
    });

    container.querySelectorAll(".btn-qty-plus").forEach(btn => {
        btn.onclick = () => {
            const id = parseInt(btn.getAttribute("data-id"));
            const it = cartItems.find(x => x.product_id === id);
            if (it) onUpdateQty(id, it.quantity + 1);
        };
    });

    container.querySelectorAll(".btn-remove-item").forEach(btn => {
        btn.onclick = () => {
            const id = parseInt(btn.getAttribute("data-id"));
            onUpdateQty(id, 0);
        };
    });

    const checkoutBtn = container.querySelector("#btn-execute-checkout");
    if (checkoutBtn) {
        checkoutBtn.onclick = () => {
            const paymentMethod = container.querySelector("#order-payment-method").value;
            onCheckout(paymentMethod);
        };
    }
}
