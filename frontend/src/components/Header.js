export function renderHeader(container, cartCount = 0, onOpenCart, onSearch, activeTab = "store", onTabChange) {
    container.innerHTML = `
        <div class="container d-flex justify-content-between align-items-center">
            <!-- Brand Logo -->
            <a href="#" class="brand-logo" id="nav-brand">
                <div class="brand-logo-icon">N</div>
                <span>NEXUS STORE</span>
            </a>

            <!-- Search Bar -->
            <div class="search-input-wrap d-none d-md-block">
                <i class="bi bi-search search-icon"></i>
                <input type="text" id="global-search" placeholder="Tìm kiếm tai nghe, điện thoại, laptop...">
            </div>

            <!-- Navigation Links & Actions -->
            <div class="d-flex align-items-center gap-3">
                <a href="#" class="nav-link-custom ${activeTab === 'store' ? 'active' : ''}" id="nav-tab-store">
                    <i class="bi bi-grid me-1"></i> Gian Hàng
                </a>
                <a href="#" class="nav-link-custom ${activeTab === 'orders' ? 'active' : ''}" id="nav-tab-orders">
                    <i class="bi bi-receipt me-1"></i> Đơn Hàng Của Tôi
                </a>

                <!-- Cart Button -->
                <button class="btn-cart-trigger" id="btn-open-cart">
                    <i class="bi bi-bag"></i>
                    <span>Giỏ Hàng</span>
                    <span class="cart-badge-count" id="cart-counter">${cartCount}</span>
                </button>
            </div>
        </div>
    `;

    // Events
    container.querySelector("#nav-brand").onclick = (e) => {
        e.preventDefault();
        onTabChange("store");
    };
    container.querySelector("#nav-tab-store").onclick = (e) => {
        e.preventDefault();
        onTabChange("store");
    };
    container.querySelector("#nav-tab-orders").onclick = (e) => {
        e.preventDefault();
        onTabChange("orders");
    };
    container.querySelector("#btn-open-cart").onclick = onOpenCart;

    const searchInput = container.querySelector("#global-search");
    if (searchInput) {
        searchInput.oninput = (e) => onSearch(e.target.value);
    }
}
