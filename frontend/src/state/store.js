/**
 * Central Reactive Store
 * Quan ly toan bo State: Gio hang, Don hang, Bo loc, Tim kiem, He thong
 */

class Store {
    constructor() {
        this.state = {
            clusterStatus: { mysql: "Checking...", mongodb: "Checking..." },
            categories: [],
            products: [],
            filteredProducts: [],
            cart: JSON.parse(localStorage.getItem("cart") || "[]"),
            orders: [],
            activeTab: "store", // "store" | "orders" | "console"
            selectedProduct: null,
            outboxEvents: [],
            dashboardStats: null,
            selectedCategory: null,
            searchTerm: "",
            isCartOpen: false
        };
        this.listeners = new Set();
    }

    getState() {
        return this.state;
    }

    setState(partialState) {
        this.state = { ...this.state, ...partialState };
        if (partialState.cart !== undefined) {
            localStorage.setItem("cart", JSON.stringify(this.state.cart));
        }
        this.notify();
    }

    addToCart(product, quantity = 1) {
        const cart = [...this.state.cart];
        const existingIdx = cart.findIndex(item => item.product_id === product.product_id);

        if (existingIdx >= 0) {
            const newQty = cart[existingIdx].quantity + quantity;
            if (newQty <= product.quantity_available) {
                cart[existingIdx].quantity = newQty;
            } else {
                throw new Error(`Kho chỉ còn ${product.quantity_available} sản phẩm!`);
            }
        } else {
            if (quantity <= product.quantity_available) {
                cart.push({
                    product_id: product.product_id,
                    name: product.name,
                    base_price: product.base_price,
                    image_url: product.image_url,
                    sku: product.sku,
                    quantity: quantity,
                    max_stock: product.quantity_available
                });
            } else {
                throw new Error(`Kho chỉ còn ${product.quantity_available} sản phẩm!`);
            }
        }

        this.setState({ cart, isCartOpen: true });
    }

    updateCartItemQuantity(productId, newQty) {
        let cart = [...this.state.cart];
        if (newQty <= 0) {
            cart = cart.filter(it => it.product_id !== productId);
        } else {
            const item = cart.find(it => it.product_id === productId);
            if (item) {
                if (newQty <= item.max_stock) {
                    item.quantity = newQty;
                } else {
                    throw new Error(`Kho chỉ còn ${item.max_stock} sản phẩm!`);
                }
            }
        }
        this.setState({ cart });
    }

    clearCart() {
        this.setState({ cart: [] });
    }

    subscribe(listener) {
        this.listeners.add(listener);
        return () => this.listeners.delete(listener);
    }

    notify() {
        for (const listener of this.listeners) {
            listener(this.state);
        }
    }
}

export const store = new Store();
