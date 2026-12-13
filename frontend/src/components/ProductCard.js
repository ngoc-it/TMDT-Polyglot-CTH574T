export function createProductCardHtml(product) {
    const isAvailable = product.quantity_available > 0;
    const defaultImg = "https://images.unsplash.com/photo-1546435770-a3e426bf472b?w=600&auto=format&fit=crop&q=80";

    return `
        <div class="product-item-card">
            <!-- Media -->
            <div class="product-media-container">
                <img src="${product.image_url || defaultImg}" alt="${product.name}" loading="lazy">
            </div>

            <!-- Content -->
            <div class="product-info-wrap">
                <div class="product-meta-row">
                    <span class="text-muted small fw-semibold">${product.category_name}</span>
                    <span class="stock-indicator ${isAvailable ? 'stock-in' : 'stock-out'}">
                        ${isAvailable ? `Còn ${product.quantity_available}` : 'Hết hàng'}
                    </span>
                </div>

                <h5 class="fw-bold mb-1 text-truncate" title="${product.name}">${product.name}</h5>
                <p class="text-muted small mb-3">Mã SKU: ${product.sku}</p>

                <div class="mt-auto pt-3 border-top d-flex justify-content-between align-items-center">
                    <div>
                        <div class="small text-muted">Giá niêm yết</div>
                        <div class="price-display">${product.base_price.toLocaleString('vi-VN')} đ</div>
                    </div>
                    <div class="d-flex gap-2">
                        <button class="btn btn-outline-secondary btn-sm btn-view-detail" data-id="${product.product_id}" title="Xem chi tiết & đánh giá">
                            <i class="bi bi-eye"></i>
                        </button>
                        <button class="btn btn-action-primary btn-sm btn-quick-add" data-id="${product.product_id}" ${!isAvailable ? 'disabled' : ''} title="Thêm vào giỏ hàng">
                            <i class="bi bi-bag-plus me-1"></i> Mua
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
}
