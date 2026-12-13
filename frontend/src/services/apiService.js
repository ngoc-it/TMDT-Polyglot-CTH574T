/**
 * API Service Layer
 * Quan ly giao tiep HTTP tap trung voi Backend API
 */

const API_BASE = "";

export const ApiService = {
    async getHealth() {
        const res = await fetch(`${API_BASE}/api/health`);
        return await res.json();
    },

    async getCategories() {
        const res = await fetch(`${API_BASE}/api/products/categories`);
        return await res.json();
    },

    async getProducts(lastId = 0, limit = 20, categoryId = null) {
        let url = `${API_BASE}/api/products?last_id=${lastId}&limit=${limit}`;
        if (categoryId) url += `&category_id=${categoryId}`;
        const res = await fetch(url);
        return await res.json();
    },

    async getProductDetail(productId) {
        const res = await fetch(`${API_BASE}/api/products/${productId}`);
        return await res.json();
    },

    async placeOrder(payload) {
        const res = await fetch(`${API_BASE}/api/orders`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        return await res.json();
    },

    async getOrders(userId = 1) {
        const res = await fetch(`${API_BASE}/api/orders?user_id=${userId}`);
        return await res.json();
    },

    async submitReview(productId, payload) {
        const res = await fetch(`${API_BASE}/api/products/${productId}/reviews`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        return await res.json();
    },

    async getOutboxEvents() {
        const res = await fetch(`${API_BASE}/api/admin/outbox`);
        return await res.json();
    },

    async triggerOutboxSync() {
        const res = await fetch(`${API_BASE}/api/admin/outbox/sync-now`, {
            method: "POST"
        });
        return await res.json();
    },

    async getDashboard() {
        const res = await fetch(`${API_BASE}/api/admin/dashboard`);
        return await res.json();
    },

    async createProduct(payload) {
        const res = await fetch(`${API_BASE}/api/products`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        return await res.json();
    }
};
