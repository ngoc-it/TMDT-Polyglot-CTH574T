import { ApiService } from "./services/apiService.js";
import { store } from "./state/store.js";
import { renderHeader } from "./components/Header.js";
import { renderHero } from "./components/Hero.js";
import { createProductCardHtml } from "./components/ProductCard.js";
import { renderProductDetailModal } from "./components/ProductDetailModal.js";
import { renderCartDrawer } from "./components/CartDrawer.js";
import { renderOrderHistory } from "./components/OrderHistory.js";
import { renderConsoleDrawer } from "./components/ConsoleDrawer.js";
import { showToast } from "./components/Toast.js";

// DOM Mount Points
const headerRoot = document.getElementById("header-root");
const heroRoot = document.getElementById("hero-root");
const categoryFilterRoot = document.getElementById("category-filter-root");
const productGridRoot = document.getElementById("product-grid");
const storeSection = document.getElementById("store-section");
const ordersSection = document.getElementById("orders-section");
const cartDrawerBackdrop = document.getElementById("cart-drawer-backdrop");
const cartDrawerPanel = document.getElementById("cart-drawer-panel");
const consoleDrawerBackdrop = document.getElementById("console-drawer-backdrop");
const consoleDrawerPanel = document.getElementById("console-drawer-panel");
const modalRoot = document.getElementById("modal-root");
const modalDialog = document.getElementById("modal-dialog-content");
const consoleTriggerBtn = document.getElementById("console-trigger-btn");

// 1. Reactive State Subscriber
store.subscribe((state) => {
    // Render Header with Cart Count
    const totalCartCount = state.cart.reduce((sum, it) => sum + it.quantity, 0);
    renderHeader(
        headerRoot,
        totalCartCount,
        () => openCartDrawer(),
        (term) => handleSearch(term),
        state.activeTab,
        (tab) => handleTabChange(tab)
    );

    // Switch between Store & Orders view
    if (state.activeTab === "store") {
        storeSection.style.display = "block";
        ordersSection.style.display = "none";
        renderCategoryFilters();
        renderFilteredProducts();
    } else if (state.activeTab === "orders") {
        storeSection.style.display = "none";
        ordersSection.style.display = "block";
        renderOrderHistory(ordersSection, state.orders);
    }

    // Cart Drawer State
    if (state.isCartOpen) {
        cartDrawerBackdrop.classList.add("open");
        renderCartDrawer(
            cartDrawerPanel,
            state.cart,
            () => closeCartDrawer(),
            (id, qty) => handleUpdateCartQty(id, qty),
            (method) => handleCheckout(method)
        );
    } else {
        cartDrawerBackdrop.classList.remove("open");
    }

    // Console Drawer State
    renderConsoleDrawer(
        consoleDrawerPanel,
        state.clusterStatus,
        state.outboxEvents,
        state.dashboardStats,
        state.categories,
        () => closeConsoleDrawer(),
        () => handleTriggerSync(),
        (payload) => handleCreateProduct(payload)
    );

    // Console trigger indicator
    const isUp = state.clusterStatus.mysql?.includes("UP") && state.clusterStatus.mongodb?.includes("UP");
    consoleTriggerBtn.innerHTML = `
        <span class="cluster-dot ${isUp ? 'online' : 'offline'}"></span>
        <span>Cluster: ${isUp ? 'Healthy' : 'Check'}</span>
    `;
});

function renderCategoryFilters() {
    const { categories, selectedCategory } = store.getState();
    const allPill = `<button class="filter-pill ${selectedCategory === null ? 'active' : ''}" data-id="">Tất Cả Sản Phẩm</button>`;
    const catPills = (categories || []).map(cat => `
        <button class="filter-pill ${selectedCategory === cat.category_id ? 'active' : ''}" data-id="${cat.category_id}">
            ${cat.name}
        </button>
    `).join('');

    categoryFilterRoot.innerHTML = allPill + catPills;

    categoryFilterRoot.querySelectorAll(".filter-pill").forEach(btn => {
        btn.onclick = () => {
            const rawId = btn.getAttribute("data-id");
            const catId = rawId ? parseInt(rawId) : null;
            store.setState({ selectedCategory: catId });
        };
    });
}

function renderFilteredProducts() {
    const { products, selectedCategory, searchTerm } = store.getState();
    let filtered = [...products];

    if (selectedCategory) {
        filtered = filtered.filter(p => p.category_id === selectedCategory);
    }

    if (searchTerm.trim()) {
        const query = searchTerm.toLowerCase();
        filtered = filtered.filter(p => p.name.toLowerCase().includes(query) || p.sku.toLowerCase().includes(query));
    }

    if (!filtered.length) {
        productGridRoot.innerHTML = `
            <div class="col-12 text-center py-5">
                <i class="bi bi-search fs-2 text-muted"></i>
                <p class="text-muted mt-2">Không tìm thấy sản phẩm nào khớp với lựa chọn.</p>
            </div>
        `;
        return;
    }

    productGridRoot.innerHTML = filtered.map(p => createProductCardHtml(p)).join('');

    // Attach Click Events
    productGridRoot.querySelectorAll(".btn-view-detail").forEach(btn => {
        btn.onclick = () => handleOpenDetail(parseInt(btn.getAttribute("data-id")));
    });

    productGridRoot.querySelectorAll(".btn-quick-add").forEach(btn => {
        btn.onclick = () => {
            const id = parseInt(btn.getAttribute("data-id"));
            const p = products.find(x => x.product_id === id);
            if (p) {
                try {
                    store.addToCart(p, 1);
                    showToast(`Đã thêm "${p.name}" vào giỏ hàng!`);
                } catch (e) {
                    showToast(e.message, "error");
                }
            }
        };
    });
}

// 3. Handlers
async function handleOpenDetail(productId) {
    modalRoot.classList.add("open");
    modalDialog.innerHTML = `<div class="text-center py-5"><div class="spinner-border text-primary"></div><p class="mt-2 text-muted">Đang tải chi tiết sản phẩm & đánh giá...</p></div>`;

    try {
        const res = await ApiService.getProductDetail(productId);
        if (!res.success) throw new Error(res.error);
        renderProductDetailModal(
            res.data,
            modalDialog,
            (prod, qty) => {
                try {
                    store.addToCart(prod, qty);
                    showToast(`Đã thêm ${qty} sản phẩm vào giỏ hàng!`);
                    modalRoot.classList.remove("open");
                } catch (err) {
                    showToast(err.message, "error");
                }
            },
            (pId, reviewData) => handleSubmitReview(pId, reviewData)
        );
    } catch (e) {
        modalDialog.innerHTML = `<div class="p-4 alert alert-danger">Lỗi: ${e.message}</div>`;
    }
}

async function handleSubmitReview(productId, reviewData) {
    try {
        const res = await ApiService.submitReview(productId, reviewData);
        if (!res.success) throw new Error(res.error);
        showToast("Cảm ơn bạn đã gửi đánh giá sản phẩm!");
        await handleOpenDetail(productId);
    } catch (e) {
        showToast(`Lỗi: ${e.message}`, "error");
    }
}

function handleUpdateCartQty(productId, newQty) {
    try {
        store.updateCartItemQuantity(productId, newQty);
    } catch (e) {
        showToast(e.message, "error");
    }
}

async function handleCheckout(paymentMethod) {
    const { cart } = store.getState();
    if (!cart.length) return;

    try {
        const items = cart.map(it => ({ product_id: it.product_id, quantity: it.quantity }));
        const res = await ApiService.placeOrder({
            user_id: 1,
            items: items,
            payment_method: paymentMethod
        });

        if (!res.success) throw new Error(res.error);

        showToast(`Đặt hàng #${res.data.order_id} thành công! Mã giao dịch: ${res.data.transaction_code}`);
        store.clearCart();
        closeCartDrawer();

        // Tải lại sản phẩm và đơn hàng
        await Promise.all([loadProducts(), loadOrders(), loadOutbox()]);
        handleTabChange("orders");
    } catch (e) {
        showToast(`Thanh toán thất bại: ${e.message}`, "error");
    }
}

function handleSearch(term) {
    store.setState({ searchTerm: term });
}

function handleTabChange(tab) {
    store.setState({ activeTab: tab });
    if (tab === "orders") {
        loadOrders();
    }
}

function openCartDrawer() { store.setState({ isCartOpen: true }); }
function closeCartDrawer() { store.setState({ isCartOpen: false }); }

function openConsoleDrawer() { consoleDrawerBackdrop.classList.add("open"); loadOutbox(); loadDashboard(); }
function closeConsoleDrawer() { consoleDrawerBackdrop.classList.remove("open"); }

async function handleTriggerSync() {
    try {
        const res = await ApiService.triggerOutboxSync();
        showToast(`Đã đồng bộ ${res.processed_count} sự kiện Outbox sang MongoDB.`);
        await Promise.all([loadOutbox(), loadDashboard()]);
    } catch (e) {
        showToast(`Lỗi đồng bộ: ${e.message}`, "error");
    }
}

async function handleCreateProduct(payload) {
    try {
        const res = await ApiService.createProduct(payload);
        if (res.success) {
            showToast(`Đã thêm sản phẩm #${res.data.product_id} (${res.data.sku}) vào MySQL & ghi Outbox.`);
            await Promise.all([loadProducts(), loadOutbox(), loadDashboard()]);
        } else {
            showToast(`Không thể thêm sản phẩm: ${res.error}`, "error");
        }
    } catch (e) {
        showToast(`Lỗi thêm sản phẩm: ${e.message}`, "error");
    }
}

// 4. Data Loaders
async function checkHealth() {
    try {
        const res = await ApiService.getHealth();
        store.setState({ clusterStatus: res.status });
    } catch (e) {
        store.setState({ clusterStatus: { mysql: "DOWN", mongodb: "DOWN" } });
    }
}

async function loadCategories() {
    try {
        const res = await ApiService.getCategories();
        if (res.success) store.setState({ categories: res.data });
    } catch (e) {
        console.error("Failed to load categories", e);
    }
}

async function loadProducts() {
    try {
        const res = await ApiService.getProducts(0, 50);
        if (res.success) store.setState({ products: res.data });
    } catch (e) {
        console.error("Failed to load products", e);
    }
}

async function loadOrders() {
    try {
        const res = await ApiService.getOrders(1);
        if (res.success) store.setState({ orders: res.data });
    } catch (e) {
        console.error("Failed to load orders", e);
    }
}

async function loadOutbox() {
    try {
        const res = await ApiService.getOutboxEvents();
        if (res.success) store.setState({ outboxEvents: res.data });
    } catch (e) {
        console.error("Failed to load outbox", e);
    }
}

async function loadDashboard() {
    try {
        const res = await ApiService.getDashboard();
        if (res.success) store.setState({ dashboardStats: res.data });
    } catch (e) {
        console.error("Failed to load dashboard", e);
    }
}

// 5. Bootstrap
renderHero(heroRoot, (id) => handleOpenDetail(id));
consoleTriggerBtn.onclick = openConsoleDrawer;
cartDrawerBackdrop.onclick = (e) => {
    if (e.target === cartDrawerBackdrop) closeCartDrawer();
};
consoleDrawerBackdrop.onclick = (e) => {
    if (e.target === consoleDrawerBackdrop) closeConsoleDrawer();
};

checkHealth();
loadCategories();
loadProducts();
loadOrders();
loadOutbox();
loadDashboard();
setInterval(checkHealth, 10000);
