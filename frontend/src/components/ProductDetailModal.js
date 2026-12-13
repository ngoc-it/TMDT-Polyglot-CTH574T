export function renderProductDetailModal(product, container, onAddToCart, onReview) {
    const isAvailable = product.quantity_available > 0;
    const metrics = product.metrics || { average_rating: 0, total_reviews: 0 };
    const reviews = product.reviews || [];
    const defaultImg = "https://images.unsplash.com/photo-1546435770-a3e426bf472b?w=600";

    const reviewsHtml = reviews.length ? reviews.map(r => `
        <div class="border-bottom pb-3 mb-3">
            <div class="d-flex justify-content-between align-items-center mb-1">
                <span class="fw-bold small">${r.user_name}</span>
                <span class="text-warning small">${Array.from({length: 5}, (_, i) => `<i class="bi bi-star${i < r.rating ? '-fill' : ''}"></i>`).join('')}</span>
            </div>
            ${r.title ? `<div class="fw-semibold small text-secondary mb-1">${r.title}</div>` : ''}
            <p class="small text-muted mb-2">${r.comment}</p>
            ${r.images && r.images.length ? `
                <div class="d-flex gap-2">
                    ${r.images.map(img => `<img src="${img}" style="width: 60px; height: 60px; object-fit: cover; border-radius: 6px;">`).join('')}
                </div>
            ` : ''}
        </div>
    `).join('') : '<p class="text-muted small">Chưa có đánh giá nào. Hãy là người đầu tiên đánh giá sản phẩm này!</p>';

    container.innerHTML = `
        <div class="p-4">
            <div class="d-flex justify-content-end mb-2">
                <button type="button" class="btn-close" id="btn-close-modal"></button>
            </div>

            <div class="row g-4">
                <!-- Media Column -->
                <div class="col-md-5">
                    <div style="border-radius: 12px; overflow: hidden; background: #f8fafc; height: 320px;" class="border mb-3">
                        <img src="${product.image_url || defaultImg}" alt="${product.name}" style="width: 100%; height: 100%; object-fit: cover;">
                    </div>
                    <div class="d-flex justify-content-between align-items-center bg-light p-3 rounded border">
                        <div>
                            <div class="small text-muted">Tình trạng kho</div>
                            <span class="stock-indicator ${isAvailable ? 'stock-in' : 'stock-out'}">
                                ${isAvailable ? `Sẵn sàng giao (${product.quantity_available} cái)` : 'Hết hàng'}
                            </span>
                        </div>
                        <div class="text-end">
                            <div class="small text-muted">Mã sản phẩm</div>
                            <span class="font-monospace small fw-bold">${product.sku}</span>
                        </div>
                    </div>
                </div>

                <!-- Info & Purchase Column -->
                <div class="col-md-7">
                    <span class="badge bg-secondary mb-2">${product.category_name}</span>
                    <h3 class="fw-bold mb-2">${product.name}</h3>
                    
                    <div class="d-flex align-items-center gap-2 mb-3">
                        <span class="text-warning fw-bold fs-5"><i class="bi bi-star-fill me-1"></i>${metrics.average_rating} / 5</span>
                        <span class="text-muted small">(${metrics.total_reviews} lượt đánh giá từ khách hàng)</span>
                    </div>

                    <div class="fs-2 fw-bold text-primary mb-3">
                        ${product.base_price.toLocaleString('vi-VN')} đ
                    </div>

                    <p class="text-secondary small mb-4">
                        ${product.description || 'Sản phẩm công nghệ cao cấp chính hãng, bảo hành 12 tháng tại các trung tâm ủy quyền toàn quốc.'}
                    </p>

                    <!-- Add to Cart Action -->
                    <div class="d-flex gap-2 mb-4 pb-3 border-bottom">
                        <div class="input-group" style="width: 140px;">
                            <span class="input-group-text">SL</span>
                            <input type="number" id="detail-qty" class="form-control" value="1" min="1" max="${product.quantity_available}">
                        </div>
                        <button class="btn btn-primary fw-bold flex-grow-1" id="btn-modal-add-cart" ${!isAvailable ? 'disabled' : ''}>
                            <i class="bi bi-bag-plus me-1"></i> Thêm Vào Giỏ Hàng
                        </button>
                    </div>

                    <!-- Customer Reviews (MongoDB Aggregated) -->
                    <div>
                        <h6 class="fw-bold mb-3"><i class="bi bi-chat-left-text me-2"></i>Đánh Giá Từ Khách Hàng</h6>
                        <div style="max-height: 200px; overflow-y: auto;" class="pe-2 mb-3">
                            ${reviewsHtml}
                        </div>

                        <!-- Write Review Form -->
                        <div class="p-3 bg-light rounded border">
                            <h6 class="small fw-bold mb-2">Viết đánh giá của bạn:</h6>
                            <div class="row g-2 mb-2">
                                <div class="col-sm-6">
                                    <input type="text" id="rev-name" class="form-control form-control-sm" placeholder="Họ và tên" value="Khách Hàng">
                                </div>
                                <div class="col-sm-6">
                                    <select id="rev-rating" class="form-select form-select-sm">
                                        <option value="5">5 Sao (Xuất sắc)</option>
                                        <option value="4">4 Sao (Hài lòng)</option>
                                        <option value="3">3 Sao (Bình thường)</option>
                                    </select>
                                </div>
                            </div>
                            <input type="text" id="rev-title" class="form-control form-control-sm mb-2" placeholder="Tiêu đề (ví dụ: Âm thanh rất hay)">
                            <textarea id="rev-comment" class="form-control form-control-sm mb-2" rows="2" placeholder="Chi tiết cảm nhận..."></textarea>
                            <button class="btn btn-sm btn-outline-success fw-bold w-100" id="btn-submit-review">
                                Gửi Đánh Giá
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;

    // Event Handlers
    container.querySelector("#btn-close-modal").onclick = () => {
        document.getElementById("modal-root").classList.remove("open");
    };

    const addCartBtn = container.querySelector("#btn-modal-add-cart");
    if (addCartBtn) {
        addCartBtn.onclick = () => {
            const qty = parseInt(container.querySelector("#detail-qty").value) || 1;
            onAddToCart(product, qty);
        };
    }

    container.querySelector("#btn-submit-review").onclick = () => {
        const name = container.querySelector("#rev-name").value;
        const rating = parseInt(container.querySelector("#rev-rating").value);
        const title = container.querySelector("#rev-title").value;
        const comment = container.querySelector("#rev-comment").value;

        if (!comment.trim()) {
            alert("Vui lòng nhập nội dung đánh giá!");
            return;
        }

        onReview(product.product_id, { user_name: name, rating, title, comment });
    };
}
