// ==========================================
// BUSINESSPILOT AI - COMPLETE FRONTEND
// Connected to Flask + MySQL Backend
// ==========================================

document.addEventListener("DOMContentLoaded", () => {

    // ======================================
    // 0. COMMON HELPERS
    // ======================================

    let productsCache = [];
    let customersCache = [];

    async function showError(message, error) {
        console.error(message, error);
        alert(message + (error?.message ? "\n" + error.message : ""));
    }

    function setMessage(element, message, isError = false) {
        if (!element) return;

        element.textContent = message;
        element.style.color = isError ? "red" : "green";
    }

    function addTableRow(tableBody, values) {

        const row = document.createElement("tr");

        values.forEach(value => {
            const cell = document.createElement("td");
            cell.textContent = value ?? "-";
            row.appendChild(cell);
        });

        tableBody.appendChild(row);

        return row;
    }

    function showEmptyMessage(tableBody, message, columns = 7) {

        if (!tableBody) return;

        tableBody.innerHTML = `
            <tr>
                <td colspan="${columns}" class="table-empty">
                    ${message}
                </td>
            </tr>
        `;
    }

    function formatCurrency(value) {
        return "₹" + Number(value || 0).toFixed(2);
    }

    function getArray(data) {
        return Array.isArray(data) ? data : [];
    }


    // ======================================
    // 1. DASHBOARD NAVIGATION
    // ======================================

    const navLinks = document.querySelectorAll(".nav-link");
    const dashboard = document.getElementById("dashboard");
    const moduleSections = document.querySelectorAll(".module-section");
    const quickActionButtons = document.querySelectorAll(".action-card");

    function showSection(sectionId) {

        if (dashboard) {
            dashboard.style.display = "none";
        }

        moduleSections.forEach(section => {
            section.style.display = "none";
        });

        if (sectionId === "dashboard") {

            if (dashboard) {
                dashboard.style.display = "block";
            }

        } else {

            const selectedSection =
                document.getElementById(sectionId);

            if (selectedSection) {
                selectedSection.style.display = "block";
            } else if (dashboard) {
                dashboard.style.display = "block";
                sectionId = "dashboard";
            }
        }

        navLinks.forEach(link => {

            link.classList.remove("active");

            if (link.getAttribute("href") === `#${sectionId}`) {
                link.classList.add("active");
            }

        });

        history.replaceState(null, "", `#${sectionId}`);
    }

    navLinks.forEach(link => {

        link.addEventListener("click", event => {

            event.preventDefault();

            const sectionId =
                link.getAttribute("href").substring(1);

            showSection(sectionId);

        });

    });

    quickActionButtons.forEach(button => {

        button.addEventListener("click", () => {

            const sectionId = button.dataset.section;

            if (sectionId) {
                showSection(sectionId);
            }

        });

    });

    const initialSection =
        window.location.hash.substring(1);

    if (
        initialSection &&
        document.getElementById(initialSection)
    ) {
        showSection(initialSection);
    } else {
        showSection("dashboard");
    }


    // ======================================
    // 2. PRODUCTS MANAGEMENT
    // ======================================

    const productSearch =
        document.getElementById("product-search");

    const categoryFilter =
        document.getElementById("product-category-filter");

    const productsTableBody =
        document.getElementById("products-table-body");

    const addProductButton =
        document.getElementById("add-product-btn");

    const productModal =
        document.getElementById("product-modal");

    const closeProductModal =
        document.getElementById("close-product-modal");

    const cancelProductButton =
        document.getElementById("cancel-product-btn");

    const productForm =
        document.getElementById("product-form");

    const productFormMessage =
        document.getElementById("product-form-message");


    // ======================================
    // LOAD PRODUCT CATEGORIES
    // ======================================

    async function loadProductCategories() {

        const categoryDropdown =
            document.getElementById("product-category");

        const categoryCount =
            document.getElementById("category-count");

        try {

            const categories =
                getArray(await apiGet("/categories"));

            console.log("Categories loaded:", categories);

            if (categoryCount) {
                categoryCount.textContent = categories.length;
            }

            // Product form dropdown

            if (categoryDropdown) {

                const currentValue = categoryDropdown.value;

                categoryDropdown.innerHTML =
                    '<option value="">Select Category</option>';

                categories.forEach(category => {

                    const option =
                        document.createElement("option");

                    option.value = category.category_id;
                    option.textContent = category.category_name;

                    categoryDropdown.appendChild(option);

                });

                categoryDropdown.value = currentValue;
            }

            // Product category filter

            if (categoryFilter) {

                const currentFilter = categoryFilter.value;

                categoryFilter.innerHTML =
                    '<option value="">All Categories</option>';

                categories.forEach(category => {

                    const option =
                        document.createElement("option");

                    option.value = category.category_name;
                    option.textContent = category.category_name;

                    categoryFilter.appendChild(option);

                });

                categoryFilter.value = currentFilter;

            }

        } catch (error) {

            console.error("Category loading failed:", error);

            if (categoryCount) {
                categoryCount.textContent = "0";
            }

        }
    }


    // ======================================
    // PRODUCT TABLE HELPERS
    // ======================================

    function getProductRows() {

        if (!productsTableBody) return [];

        return Array.from(
            productsTableBody.querySelectorAll("tr")
        ).filter(row =>

            !row.classList.contains("no-results-row") &&
            !row.querySelector(".table-empty") &&
            row.cells.length >= 3

        );
    }


    function populateProductCategories() {

        if (!categoryFilter) return;

        const currentValue = categoryFilter.value;

        const categories = [
            ...new Set(
                productsCache
                    .map(product => product.category_name)
                    .filter(Boolean)
            )
        ];

        categoryFilter.innerHTML =
            '<option value="">All Categories</option>';

        categories.forEach(category => {

            const option =
                document.createElement("option");

            option.value = category;
            option.textContent = category;

            categoryFilter.appendChild(option);

        });

        categoryFilter.value =
            categories.includes(currentValue)
                ? currentValue
                : "";

    }


    // ======================================
    // FILTER PRODUCTS
    // ======================================

    function filterProducts() {

        if (!productsTableBody) return;

        const search = productSearch
            ? productSearch.value.trim().toLowerCase()
            : "";

        const category = categoryFilter
            ? categoryFilter.value.trim().toLowerCase()
            : "";

        const rows = getProductRows();

        let visible = 0;

        rows.forEach(row => {

            const name =
                row.cells[0].textContent.toLowerCase();

            const sku =
                row.cells[1].textContent.toLowerCase();

            const rowCategory =
                row.cells[2].textContent.toLowerCase();

            const matchesSearch =
                name.includes(search) ||
                sku.includes(search) ||
                rowCategory.includes(search);

            const matchesCategory =
                !category || rowCategory === category;

            const show =
                matchesSearch && matchesCategory;

            row.style.display = show ? "" : "none";

            if (show) visible++;

        });

        let message =
            productsTableBody.querySelector(".no-results-row");

        if (rows.length && visible === 0) {

            if (!message) {

                message = document.createElement("tr");

                message.className = "no-results-row";

                message.innerHTML = `
                    <td colspan="7" class="table-empty">
                        No matching products found.
                    </td>
                `;

                productsTableBody.appendChild(message);
            }

            message.style.display = "";

        } else if (message) {

            message.style.display = "none";

        }
    }

    if (productSearch) {
        productSearch.addEventListener("input", filterProducts);
    }

    if (categoryFilter) {
        categoryFilter.addEventListener("change", filterProducts);
    }


    // ======================================
    // LOAD PRODUCTS FROM BACKEND
    // ======================================

    async function loadProductsFromBackend() {

        try {

            const products =
                getArray(await apiGet("/products"));

            console.log("Products loaded:", products);

            // Save products for stock management

            productsCache = products;

            // Update total products

            const productCount =
                document.getElementById("product-count");

            if (productCount) {
                productCount.textContent = products.length;
            }

            // Calculate unique categories

            const uniqueCategories = [
                ...new Set(
                    products
                        .map(product => product.category_name)
                        .filter(Boolean)
                )
            ];

            const categoryCount =
                document.getElementById("category-count");

            if (categoryCount) {
                categoryCount.textContent =
                    uniqueCategories.length;
            }

            // Calculate low stock products

            const lowStockProducts =
                products.filter(product =>

                    Number(product.stock_quantity || 0) <=
                    Number(product.minimum_stock || 0)

                );

            const lowStockCount =
                document.getElementById("low-stock-count");

            if (lowStockCount) {
                lowStockCount.textContent =
                    lowStockProducts.length;
            }

            // Render product table

            if (!productsTableBody) return;

            productsTableBody.innerHTML = "";

            if (products.length === 0) {

                showEmptyMessage(
                    productsTableBody,
                    "No products available.",
                    7
                );

                populateProductCategories();

                return;
            }

            products.forEach(product => {

                addTableRow(productsTableBody, [

                    product.product_name,
                    product.sku,
                    product.category_name,
                    formatCurrency(product.selling_price),
                    Number(product.stock_quantity || 0) +
                        " " + (product.unit || ""),
                    product.minimum_stock,
                    product.brand || "-"

                ]);

            });

            populateProductCategories();

            filterProducts();

            // Update stock product dropdown

            populateStockProductOptions();

            console.log("Product dashboard updated successfully.");

        } catch (error) {

            console.error("Products loading failed:", error);

        }
    }


    // ======================================
    // PRODUCT MODAL
    // ======================================

    function openProductModal() {

        if (!productModal) return;

        if (productForm) {
            productForm.reset();
        }

        setMessage(productFormMessage, "");

        productModal.style.display = "flex";

        loadProductCategories();
    }

    function hideProductModal() {

        if (productModal) {
            productModal.style.display = "none";
        }

    }

    if (addProductButton) {
        addProductButton.addEventListener(
            "click",
            openProductModal
        );
    }

    if (closeProductModal) {
        closeProductModal.addEventListener(
            "click",
            hideProductModal
        );
    }

    if (cancelProductButton) {
        cancelProductButton.addEventListener(
            "click",
            hideProductModal
        );
    }

    if (productModal) {

        productModal.addEventListener("click", event => {

            if (event.target === productModal) {
                hideProductModal();
            }

        });

    }


    // ======================================
    // ADD PRODUCT
    // ======================================

    if (productForm) {

        productForm.addEventListener("submit", async event => {

            event.preventDefault();

            const productData = {

                product_name:
                    document.getElementById("product-name").value.trim(),

                sku:
                    document.getElementById("product-sku").value.trim(),

                category_id:
                    Number(document.getElementById("product-category").value),

                purchase_price:
                    Number(document.getElementById("product-purchase-price").value),

                selling_price:
                    Number(document.getElementById("product-price").value),

                stock_quantity:
                    Number(document.getElementById("product-stock").value),

                minimum_stock:
                    Number(document.getElementById("product-minimum-stock").value),

                unit:
                    document.getElementById("product-unit").value

            };

            if (
                !productData.product_name ||
                !productData.sku ||
                !productData.category_id ||
                !Number.isFinite(productData.purchase_price) ||
                productData.purchase_price <= 0 ||
                !Number.isFinite(productData.selling_price) ||
                productData.selling_price <= 0 ||
                !Number.isFinite(productData.stock_quantity) ||
                productData.stock_quantity < 0 ||
                !Number.isFinite(productData.minimum_stock) ||
                productData.minimum_stock < 0
            ) {

                setMessage(
                    productFormMessage,
                    "Please enter valid product details.",
                    true
                );

                return;
            }

            try {

                setMessage(
                    productFormMessage,
                    "Saving product..."
                );

                const result =
                    await apiPost("/products", productData);

                setMessage(
                    productFormMessage,
                    "Product saved successfully! Product ID: " +
                    result.product_id
                );

                await loadProductsFromBackend();

                await loadInventory();

                productForm.reset();

            } catch (error) {

                setMessage(
                    productFormMessage,
                    error.message,
                    true
                );

            }

        });

    }


    // ======================================
    // 3. INVENTORY MANAGEMENT
    // ======================================

    const inventorySearch =
        document.getElementById("inventory-search");

    const inventoryCategoryFilter =
        document.getElementById("inventory-category-filter");

    const inventoryStatusFilter =
        document.getElementById("inventory-status-filter");

    const inventoryTableBody =
        document.getElementById("inventory-table-body");


    async function loadInventory() {

        if (!inventoryTableBody) return;

        try {

            const inventory =
                getArray(await apiGet("/inventory"));

            inventoryTableBody.innerHTML = "";

            if (!inventory.length) {

                showEmptyMessage(
                    inventoryTableBody,
                    "No inventory available.",
                    6
                );

                updateInventorySummary([]);

                return;
            }

            inventory.forEach(item => {

                const quantity =
                    Number(item.stock_quantity || 0);

                const minimum =
                    Number(item.minimum_stock || 0);

                let status = "In Stock";

                if (quantity === 0) {

                    status = "Out of Stock";

                } else if (quantity <= minimum) {

                    status = "Low Stock";

                }

                addTableRow(inventoryTableBody, [

                    item.product_name,
                    item.sku || "-",
                    item.category_name || "-",
                    quantity,
                    item.unit || "-",
                    status

                ]);

            });

            populateInventoryCategories();

            updateInventorySummary(inventory);

            filterInventory();

        } catch (error) {

            showError("Unable to load inventory.", error);

        }

    }


    function getInventoryRows() {

        if (!inventoryTableBody) return [];

        return Array.from(
            inventoryTableBody.querySelectorAll("tr")
        ).filter(row =>

            !row.classList.contains("no-results-row") &&
            !row.querySelector(".table-empty") &&
            row.cells.length >= 6

        );

    }


    function populateInventoryCategories() {

        if (!inventoryCategoryFilter) return;

        const currentValue =
            inventoryCategoryFilter.value;

        const categories = [
            ...new Set(
                getInventoryRows()
                    .map(row => row.cells[2].textContent.trim())
                    .filter(Boolean)
            )
        ];

        inventoryCategoryFilter.innerHTML =
            '<option value="">All Categories</option>';

        categories.forEach(category => {

            const option =
                document.createElement("option");

            option.value = category;
            option.textContent = category;

            inventoryCategoryFilter.appendChild(option);

        });

        inventoryCategoryFilter.value =
            categories.includes(currentValue)
                ? currentValue
                : "";

    }


    function updateInventorySummary(inventory = []) {

        const totalProducts = inventory.length;

        const totalUnits = inventory.reduce(
            (sum, item) =>
                sum + Number(item.stock_quantity || 0),
            0
        );

        const lowStock = inventory.filter(item =>

            Number(item.stock_quantity) > 0 &&
            Number(item.stock_quantity) <=
                Number(item.minimum_stock)

        ).length;

        const outOfStock = inventory.filter(item =>

            Number(item.stock_quantity) === 0

        ).length;

        const elements = {

            "inventory-total-products": totalProducts,
            "inventory-total-units": totalUnits,
            "inventory-low-stock": lowStock,
            "inventory-out-of-stock": outOfStock

        };

        Object.entries(elements).forEach(([id, value]) => {

            const element = document.getElementById(id);

            if (element) {
                element.textContent = value;
            }

        });

        const alertMessage =
            document.getElementById("inventory-alert-message");

        if (alertMessage) {

            alertMessage.textContent =
                lowStock || outOfStock
                    ? `${lowStock} low-stock item(s) and ${outOfStock} out-of-stock item(s) need attention.`
                    : "All listed products currently have sufficient stock.";

        }

    }


    function filterInventory() {

        if (!inventoryTableBody) return;

        const search = inventorySearch
            ? inventorySearch.value.trim().toLowerCase()
            : "";

        const category = inventoryCategoryFilter
            ? inventoryCategoryFilter.value.toLowerCase()
            : "";

        const status = inventoryStatusFilter
            ? inventoryStatusFilter.value.toLowerCase()
            : "";

        const rows = getInventoryRows();

        let visible = 0;

        rows.forEach(row => {

            const matchesSearch =
                row.textContent.toLowerCase().includes(search);

            const matchesCategory =
                !category ||
                row.cells[2].textContent.toLowerCase() === category;

            const matchesStatus =
                !status ||
                row.cells[5].textContent.toLowerCase().includes(status);

            const show =
                matchesSearch && matchesCategory && matchesStatus;

            row.style.display = show ? "" : "none";

            if (show) visible++;

        });

        let message =
            inventoryTableBody.querySelector(".no-results-row");

        if (rows.length && visible === 0) {

            if (!message) {

                message = document.createElement("tr");

                message.className = "no-results-row";

                message.innerHTML = `
                    <td colspan="7" class="table-empty">
                        No matching inventory items found.
                    </td>
                `;

                inventoryTableBody.appendChild(message);

            }

            message.style.display = "";

        } else if (message) {

            message.style.display = "none";

        }

    }


    if (inventorySearch) {
        inventorySearch.addEventListener("input", filterInventory);
    }

    if (inventoryCategoryFilter) {
        inventoryCategoryFilter.addEventListener("change", filterInventory);
    }

    if (inventoryStatusFilter) {
        inventoryStatusFilter.addEventListener("change", filterInventory);
    }


    // ======================================
    // 4. UPDATE STOCK
    // ======================================

    const updateStockButton =
        document.getElementById("update-stock-btn");

    const stockModal =
        document.getElementById("stock-modal");

    const closeStockModal =
        document.getElementById("close-stock-modal");

    const cancelStockButton =
        document.getElementById("cancel-stock-btn");

    const stockForm =
        document.getElementById("stock-form");

    const stockFormMessage =
        document.getElementById("stock-form-message");

    const stockProduct =
        document.getElementById("stock-product");


    function populateStockProductOptions() {

        if (!stockProduct) return;

        const currentValue = stockProduct.value;

        stockProduct.innerHTML =
            '<option value="">Select a product</option>';

        productsCache.forEach(product => {

            const option =
                document.createElement("option");

            option.value = product.product_id;

            option.textContent =
                `${product.product_name} (${product.sku || product.product_id})`;

            stockProduct.appendChild(option);

        });

        if (currentValue) {
            stockProduct.value = currentValue;
        }

    }


    function openStockModal() {

        if (!stockModal) return;

        if (stockForm) stockForm.reset();

        setMessage(stockFormMessage, "");

        populateStockProductOptions();

        stockModal.style.display = "flex";

    }


    function hideStockModal() {

        if (stockModal) {
            stockModal.style.display = "none";
        }

    }


    if (updateStockButton) {
        updateStockButton.addEventListener("click", openStockModal);
    }

    if (closeStockModal) {
        closeStockModal.addEventListener("click", hideStockModal);
    }

    if (cancelStockButton) {
        cancelStockButton.addEventListener("click", hideStockModal);
    }

    if (stockModal) {

        stockModal.addEventListener("click", event => {

            if (event.target === stockModal) {
                hideStockModal();
            }

        });

    }


    if (stockForm) {

        stockForm.addEventListener("submit", async event => {

            event.preventDefault();

            const productId = Number(stockProduct?.value);

            const action =
                document.getElementById("stock-action").value;

            const quantity =
                Number(document.getElementById("stock-quantity").value);

            const reason =
                document.getElementById("stock-reason").value;

            if (
                !productId ||
                !Number.isInteger(quantity) ||
                quantity <= 0
            ) {

                setMessage(
                    stockFormMessage,
                    "Select a product and enter a valid quantity.",
                    true
                );

                return;
            }

            const product = productsCache.find(item =>

                Number(item.product_id) === productId

            );

            if (!product) {

                setMessage(
                    stockFormMessage,
                    "Selected product was not found.",
                    true
                );

                return;
            }

            let newQuantity =
                Number(product.stock_quantity);

            if (action === "Add") {

                newQuantity += quantity;

            } else if (action === "Remove") {

                newQuantity -= quantity;

            } else if (action === "Set") {

                newQuantity = quantity;

            }

            if (newQuantity < 0) {

                setMessage(
                    stockFormMessage,
                    "Stock cannot become negative.",
                    true
                );

                return;
            }

            try {

                setMessage(
                    stockFormMessage,
                    "Updating stock..."
                );

                await apiPut(
                    `/inventory/update/${productId}`,
                    {
                        quantity: newQuantity,
                        reason: reason || "Manual stock update"
                    }
                );

                setMessage(
                    stockFormMessage,
                    "Stock updated successfully."
                );

                await loadProductsFromBackend();

                await loadInventory();

                stockForm.reset();

            } catch (error) {

                setMessage(
                    stockFormMessage,
                    error.message,
                    true
                );

            }

        });

    }


    // ======================================
    // 5. CUSTOMERS MANAGEMENT
    // ======================================

    const addCustomerButton =
        document.getElementById("add-customer-btn");

    const customerModal =
        document.getElementById("customer-modal");

    const customerForm =
        document.getElementById("customer-form");

    const customerFormMessage =
        document.getElementById("customer-form-message");

    const customersTableBody =
        document.getElementById("customers-table-body");

    const customerSearch =
        document.getElementById("customer-search");

    const customerTypeFilter =
        document.getElementById("customer-type-filter");
        function updateCustomerSummary(customers = []) {

    const totalCustomers = customers.length;

    const businessCustomers = customers.filter(customer =>
        String(customer.customer_type || customer.type || "").toLowerCase() === "business"
    ).length;

    const individualCustomers = customers.filter(customer =>
        String(customer.customer_type || customer.type || "").toLowerCase() === "individual"
    ).length;

    const summary = {
        "customer-count": totalCustomers,
        "business-customer-count": businessCustomers,
        "individual-customer-count": individualCustomers
    };

    Object.entries(summary).forEach(([id, value]) => {
        const element = document.getElementById(id);

        if (element) {
            element.textContent = value;
        }
    });
}


    async function loadCustomers() {

    if (!customersTableBody) return;

    try {

        customersCache = await apiGet("/customers");

        customersTableBody.innerHTML = "";

        // Update customer summary cards
        updateCustomerSummary(customersCache);

        if (!customersCache.length) {
            showEmptyMessage(
                customersTableBody,
                "No customers available.",
                6
            );
            return;
        }

        customersCache.forEach(customer => {

            const customerType =
                customer.customer_type ||
                customer.type ||
                "Not Specified";

            const row = addTableRow(customersTableBody, [
                customer.customer_name || "-",
                customerType,
                customer.phone || "-",
                customer.email || "-",
                customer.address || "-",
                customer.customer_id || "-"
            ]);

        });

        filterCustomers();

        console.log("Customers loaded successfully:", customersCache);

    } catch (error) {

        showError("Unable to load customers.", error);

    }
}


    function hideCustomerModal() {

        if (customerModal) {
            customerModal.style.display = "none";
        }

    }


    if (addCustomerButton) {

        addCustomerButton.addEventListener("click", () => {

            if (customerForm) {
                customerForm.reset();
            }

            setMessage(customerFormMessage, "");

            if (customerModal) {
                customerModal.style.display = "flex";
            }

        });

    }


    ["close-customer-modal", "cancel-customer-btn"].forEach(id => {

        const button = document.getElementById(id);

        if (button) {
            button.addEventListener("click", hideCustomerModal);
        }

    });


    if (customerModal) {

        customerModal.addEventListener("click", event => {

            if (event.target === customerModal) {
                hideCustomerModal();
            }

        });

    }


    if (customerForm) {

        customerForm.addEventListener("submit", async event => {

            event.preventDefault();

            const customerData = {

                customer_name:
                    document.getElementById("customer-name").value.trim(),

                phone:
                    document.getElementById("customer-phone").value.trim(),

                email:
                    document.getElementById("customer-email").value.trim(),

                address:
                    document.getElementById("customer-address").value.trim()

            };

            if (
                !customerData.customer_name ||
                !customerData.phone
            ) {

                setMessage(
                    customerFormMessage,
                    "Customer name and phone are required.",
                    true
                );

                return;
            }

            try {

                setMessage(
                    customerFormMessage,
                    "Saving customer..."
                );

                await apiPost("/customers", customerData);

                setMessage(
                    customerFormMessage,
                    "Customer saved successfully."
                );

                await loadCustomers();

                await loadDashboard();

                customerForm.reset();

            } catch (error) {

                setMessage(
                    customerFormMessage,
                    error.message,
                    true
                );

            }

        });

    }


    function filterCustomers() {

        if (!customersTableBody) return;

        const search = customerSearch
            ? customerSearch.value.toLowerCase().trim()
            : "";

        const type = customerTypeFilter
            ? customerTypeFilter.value.toLowerCase()
            : "";

        const rows = Array.from(
            customersTableBody.querySelectorAll("tr")
        ).filter(row =>

            !row.querySelector(".table-empty") &&
            !row.classList.contains("no-results-row") &&
            row.cells.length >= 5

        );

        let visible = 0;

        rows.forEach(row => {

            const matchesSearch =
                row.textContent.toLowerCase().includes(search);

            const matchesType =
                !type ||
                row.cells[1].textContent.toLowerCase() === type;

            const show =
                matchesSearch && matchesType;

            row.style.display = show ? "" : "none";

            if (show) visible++;

        });

        let message =
            customersTableBody.querySelector(".no-results-row");

        if (rows.length && visible === 0) {

            if (!message) {

                message = document.createElement("tr");

                message.className = "no-results-row";

                message.innerHTML = `
                    <td colspan="6" class="table-empty">
                        No matching customers found.
                    </td>
                `;

                customersTableBody.appendChild(message);

            }

            message.style.display = "";

        } else if (message) {

            message.style.display = "none";

        }

    }


    if (customerSearch) {
        customerSearch.addEventListener("input", filterCustomers);
    }

    if (customerTypeFilter) {
        customerTypeFilter.addEventListener("change", filterCustomers);
    }


    // ======================================
    // 6. ENQUIRIES MANAGEMENT
    // ======================================

    const addEnquiryButton =
        document.getElementById("add-enquiry-btn");

    const enquirySearch =
        document.getElementById("enquiry-search");

    const enquiryStatusFilter =
        document.getElementById("enquiry-status-filter");

    const enquiriesTableBody =
        document.getElementById("enquiries-table-body");


    async function loadEnquiries() {

        if (!enquiriesTableBody) return;

        try {

            const enquiries =
                getArray(await apiGet("/enquiries"));

            enquiriesTableBody.innerHTML = "";

            if (!enquiries.length) {

                showEmptyMessage(
                    enquiriesTableBody,
                    "No enquiries available.",
                    6
                );

                return;
            }

            enquiries.forEach(enquiry => {

                const row = addTableRow(enquiriesTableBody, [

                    enquiry.enquiry_id,
                    enquiry.customer_name || enquiry.customer_id,
                    enquiry.customer_message,
                    enquiry.created_at || "-",
                    enquiry.enquiry_status

                ]);

                const actionCell =
                    document.createElement("td");

                const button =
                    document.createElement("button");

                button.textContent = "Update Status";
                button.className = "secondary-btn";
                button.dataset.enquiryId = enquiry.enquiry_id;

                actionCell.appendChild(button);

                row.appendChild(actionCell);

            });

            filterEnquiries();

        } catch (error) {

            showError("Unable to load enquiries.", error);

        }

    }


    if (addEnquiryButton) {

        addEnquiryButton.addEventListener("click", async () => {

            const customerId =
                prompt("Enter customer ID:");

            if (!customerId) return;

            const customerMessage =
                prompt("Enter customer enquiry:");

            if (!customerMessage) return;

            try {

                await apiPost("/enquiries", {

                    customer_id: Number(customerId),
                    customer_message: customerMessage

                });

                alert("Enquiry saved successfully.");

                await loadEnquiries();

                await loadDashboard();

            } catch (error) {

                showError("Unable to save enquiry.", error);

            }

        });

    }


    if (enquiriesTableBody) {

        enquiriesTableBody.addEventListener("click", async event => {

            const button =
                event.target.closest("button[data-enquiry-id]");

            if (!button) return;

            const status = prompt(
                "Enter new enquiry status (Pending, In Progress, Resolved):"
            );

            if (!status) return;

            try {

                await apiPut(
                    `/enquiries/${button.dataset.enquiryId}/status`,
                    {
                        enquiry_status: status
                    }
                );

                alert("Enquiry status updated.");

                await loadEnquiries();

                await loadDashboard();

            } catch (error) {

                showError("Unable to update enquiry status.", error);

            }

        });

    }


    function filterEnquiries() {

        if (!enquiriesTableBody) return;

        const search = enquirySearch
            ? enquirySearch.value.toLowerCase().trim()
            : "";

        const status = enquiryStatusFilter
            ? enquiryStatusFilter.value.toLowerCase()
            : "";

        const rows = Array.from(
            enquiriesTableBody.querySelectorAll("tr")
        ).filter(row =>

            row.cells.length >= 5 &&
            !row.querySelector(".table-empty") &&
            !row.classList.contains("no-results-row")

        );

        let visible = 0;

        rows.forEach(row => {

            const matchesSearch =
                row.textContent.toLowerCase().includes(search);

            const matchesStatus =
                !status ||
                row.cells[4].textContent.toLowerCase() === status;

            const show =
                matchesSearch && matchesStatus;

            row.style.display = show ? "" : "none";

            if (show) visible++;

        });

        let message =
            enquiriesTableBody.querySelector(".no-results-row");

        if (rows.length && visible === 0) {

            if (!message) {

                message = document.createElement("tr");

                message.className = "no-results-row";

                message.innerHTML = `
                    <td colspan="6" class="table-empty">
                        No matching enquiries found.
                    </td>
                `;

                enquiriesTableBody.appendChild(message);

            }

            message.style.display = "";

        } else if (message) {

            message.style.display = "none";

        }

    }


    if (enquirySearch) {
        enquirySearch.addEventListener("input", filterEnquiries);
    }

    if (enquiryStatusFilter) {
        enquiryStatusFilter.addEventListener("change", filterEnquiries);
    }


    // ======================================
    // 7. QUOTATIONS MANAGEMENT
    // ======================================

    const addQuotationButton =
        document.getElementById("add-quotation-btn");

    const quotationSearch =
        document.getElementById("quotation-search");

    const quotationStatusFilter =
        document.getElementById("quotation-status-filter");

    const quotationsTableBody =
        document.getElementById("quotations-table-body");


    async function loadQuotations() {

        if (!quotationsTableBody) return;

        try {

            const quotations =
                getArray(await apiGet("/quotations"));

            quotationsTableBody.innerHTML = "";

            if (!quotations.length) {

                showEmptyMessage(
                    quotationsTableBody,
                    "No quotations available.",
                    7
                );

                return;
            }

            quotations.forEach(quotation => {

                const row = addTableRow(quotationsTableBody, [

                    quotation.quotation_id,
                    quotation.customer_name || quotation.customer_id,
                    formatCurrency(quotation.total_amount),
                    quotation.created_at || "-",
                    quotation.quotation_status,
                    quotation.approval_status || "-"

                ]);

                const cell =
                    document.createElement("td");

                const submitButton =
                    document.createElement("button");

                submitButton.textContent = "Submit for Approval";
                submitButton.className = "secondary-btn";
                submitButton.dataset.quotationId =
                    quotation.quotation_id;

                cell.appendChild(submitButton);

                row.appendChild(cell);

            });

            filterQuotations();

        } catch (error) {

            showError("Unable to load quotations.", error);

        }

    }


    if (addQuotationButton) {

        addQuotationButton.addEventListener("click", async () => {

            const customerId =
                prompt("Enter customer ID:");

            if (!customerId) return;

            const itemsText = prompt(
                "Enter items as product ID and quantity, separated by commas.\nExample: 2:10,4:2"
            );

            if (!itemsText) return;

            try {

                const items = itemsText.split(",").map(item => {

                    const parts = item.split(":");

                    return {

                        product_id: Number(parts[0]?.trim()),
                        quantity: Number(parts[1]?.trim())

                    };

                });

                if (items.some(item =>

                    !item.product_id ||
                    !Number.isFinite(item.quantity) ||
                    item.quantity <= 0

                )) {

                    alert("Invalid product ID or quantity.");

                    return;
                }

                const result = await apiPost("/quotations", {

                    customer_id: Number(customerId),
                    items

                });

                alert(
                    "Quotation created successfully. Quotation ID: " +
                    result.quotation_id
                );

                await loadQuotations();

            } catch (error) {

                showError("Unable to create quotation.", error);

            }

        });

    }


    if (quotationsTableBody) {

        quotationsTableBody.addEventListener("click", async event => {

            const button =
                event.target.closest("button[data-quotation-id]");

            if (!button) return;

            try {

                await apiPost(
                    `/quotations/${button.dataset.quotationId}/submit`,
                    {}
                );

                alert("Quotation submitted for approval.");

                await loadQuotations();

                await loadApprovals();

            } catch (error) {

                showError("Unable to submit quotation.", error);

            }

        });

    }


    function filterQuotations() {

        if (!quotationsTableBody) return;

        const search = quotationSearch
            ? quotationSearch.value.toLowerCase().trim()
            : "";

        const status = quotationStatusFilter
            ? quotationStatusFilter.value.toLowerCase()
            : "";

        const rows = Array.from(
            quotationsTableBody.querySelectorAll("tr")
        ).filter(row =>

            row.cells.length >= 6 &&
            !row.querySelector(".table-empty") &&
            !row.classList.contains("no-results-row")

        );

        let visible = 0;

        rows.forEach(row => {

            const matchesSearch =
                row.textContent.toLowerCase().includes(search);

            const matchesStatus =
                !status ||
                row.cells[4].textContent.toLowerCase() === status;

            const show =
                matchesSearch && matchesStatus;

            row.style.display = show ? "" : "none";

            if (show) visible++;

        });

    }


    if (quotationSearch) {
        quotationSearch.addEventListener("input", filterQuotations);
    }

    if (quotationStatusFilter) {
        quotationStatusFilter.addEventListener("change", filterQuotations);
    }


    // ======================================
    // 8. ORDERS MANAGEMENT
    // ======================================

    const refreshOrdersButton =
        document.getElementById("refresh-orders-btn");

    const orderSearch =
        document.getElementById("order-search");

    const orderStatusFilter =
        document.getElementById("order-status-filter");

    const ordersTableBody =
        document.getElementById("orders-table-body");


    async function loadOrders() {

        if (!ordersTableBody) return;

        try {

            const orders =
                getArray(await apiGet("/orders"));

            ordersTableBody.innerHTML = "";

            if (!orders.length) {

                showEmptyMessage(
                    ordersTableBody,
                    "No orders available.",
                    6
                );

                return;
            }

            orders.forEach(order => {

                addTableRow(ordersTableBody, [

                    order.order_id,
                    order.customer_name || order.customer_id,
                    formatCurrency(order.total_amount),
                    order.order_date || order.created_at || "-",
                    order.order_status,
                    order.payment_status || "-"

                ]);

            });

            filterOrders();

        } catch (error) {

            showError("Unable to load orders.", error);

        }

    }


    if (refreshOrdersButton) {
        refreshOrdersButton.addEventListener("click", loadOrders);
    }


    function filterOrders() {

        if (!ordersTableBody) return;

        const search = orderSearch
            ? orderSearch.value.toLowerCase().trim()
            : "";

        const status = orderStatusFilter
            ? orderStatusFilter.value.toLowerCase()
            : "";

        const rows = Array.from(
            ordersTableBody.querySelectorAll("tr")
        ).filter(row =>

            row.cells.length >= 5 &&
            !row.querySelector(".table-empty")

        );

        rows.forEach(row => {

            const matchesSearch =
                row.textContent.toLowerCase().includes(search);

            const matchesStatus =
                !status ||
                row.cells[4].textContent.toLowerCase() === status;

            row.style.display =
                matchesSearch && matchesStatus ? "" : "none";

        });

    }


    if (orderSearch) {
        orderSearch.addEventListener("input", filterOrders);
    }

    if (orderStatusFilter) {
        orderStatusFilter.addEventListener("change", filterOrders);
    }


    // ======================================
    // 9. PAYMENTS MANAGEMENT
    // ======================================

    const paymentSearch =
        document.getElementById("payment-search");

    const paymentStatusFilter =
        document.getElementById("payment-status-filter");

    const paymentsTableBody =
        document.getElementById("payments-table-body");

    const refreshPaymentsButton =
        document.getElementById("refresh-payments-btn");


    async function loadPayments() {

        if (!paymentsTableBody) return;

        try {

            const payments =
                getArray(await apiGet("/payments"));

            paymentsTableBody.innerHTML = "";

            if (!payments.length) {

                showEmptyMessage(
                    paymentsTableBody,
                    "No payments available.",
                    7
                );

                return;
            }

            payments.forEach(payment => {

                addTableRow(paymentsTableBody, [

                    payment.payment_id,
                    payment.order_id,
                    payment.customer_name || "-",
                    formatCurrency(payment.amount),
                    payment.payment_method,
                    payment.payment_date || "-",
                    payment.payment_status

                ]);

            });

            filterPayments();

        } catch (error) {

            showError("Unable to load payments.", error);

        }

    }


    if (refreshPaymentsButton) {
        refreshPaymentsButton.addEventListener("click", loadPayments);
    }


    function filterPayments() {

        if (!paymentsTableBody) return;

        const search = paymentSearch
            ? paymentSearch.value.toLowerCase().trim()
            : "";

        const status = paymentStatusFilter
            ? paymentStatusFilter.value.toLowerCase()
            : "";

        const rows = Array.from(
            paymentsTableBody.querySelectorAll("tr")
        ).filter(row =>

            row.cells.length >= 7 &&
            !row.querySelector(".table-empty")

        );

        rows.forEach(row => {

            const matchesSearch =
                row.textContent.toLowerCase().includes(search);

            const matchesStatus =
                !status ||
                row.cells[6].textContent.toLowerCase() === status;

            row.style.display =
                matchesSearch && matchesStatus ? "" : "none";

        });

    }


    if (paymentSearch) {
        paymentSearch.addEventListener("input", filterPayments);
    }

    if (paymentStatusFilter) {
        paymentStatusFilter.addEventListener("change", filterPayments);
    }


    // ======================================
    // 10. OWNER APPROVALS
    // ======================================

    const approvalSearch =
        document.getElementById("approval-search");

    const approvalStatusFilter =
        document.getElementById("approval-status-filter");

    const approvalsTableBody =
        document.getElementById("approvals-table-body");

    const refreshApprovalsButton =
        document.getElementById("refresh-approvals-btn");


    async function loadOrderApprovals() {

        if (!approvalsTableBody) return;

        try {

            const approvals =
                getArray(await apiGet("/approvals/pending"));

            approvals.forEach(approval => {

                const row = addTableRow(approvalsTableBody, [

                    approval.approval_id,
                    approval.order_id,
                    approval.customer_name || "-",
                    approval.total_amount
                        ? formatCurrency(approval.total_amount)
                        : "-",
                    approval.approval_status || "Pending",
                    approval.created_at || "-"

                ]);

                const cell =
                    document.createElement("td");

                const approve =
                    document.createElement("button");

                approve.textContent = "Approve";
                approve.className = "approve-btn";
                approve.dataset.approvalId =
                    approval.approval_id;

                const reject =
                    document.createElement("button");

                reject.textContent = "Reject";
                reject.className = "reject-btn";
                reject.dataset.approvalId =
                    approval.approval_id;

                cell.append(approve, reject);

                row.appendChild(cell);

            });

        } catch (error) {

            console.error("Order approval loading error:", error);

        }

    }


    async function loadQuotationApprovals() {

        if (!approvalsTableBody) return;

        try {

            const approvals =
                getArray(
                    await apiGet("/approvals/quotations/pending")
                );

            approvals.forEach(approval => {

                const row = addTableRow(approvalsTableBody, [

                    approval.approval_id,
                    "Quotation " + (approval.quotation_id || ""),
                    approval.customer_name || "-",
                    approval.total_amount
                        ? formatCurrency(approval.total_amount)
                        : "-",
                    approval.approval_status || "Pending",
                    approval.created_at || "-"

                ]);

                const cell =
                    document.createElement("td");

                const approve =
                    document.createElement("button");

                approve.textContent = "Approve Quotation";
                approve.className = "approve-quotation-btn";
                approve.dataset.approvalId =
                    approval.approval_id;

                const reject =
                    document.createElement("button");

                reject.textContent = "Reject";
                reject.className = "reject-quotation-btn";
                reject.dataset.approvalId =
                    approval.approval_id;

                cell.append(approve, reject);

                row.appendChild(cell);

            });

        } catch (error) {

            console.error("Quotation approval loading error:", error);

        }

    }


    // Load both approval types without overwriting either table

    async function loadApprovals() {

        if (!approvalsTableBody) return;

        approvalsTableBody.innerHTML = "";

        await loadOrderApprovals();

        await loadQuotationApprovals();

        filterApprovals();

    }


    async function decideApproval(
        approvalId,
        decision,
        isQuotation
    ) {

        try {

            const endpoint = isQuotation
                ? `/approvals/quotations/${approvalId}/decision`
                : `/approvals/${approvalId}/decision`;

            await apiPost(endpoint, { decision });

            alert(`${decision} successfully.`);

            await loadApprovals();

            await loadOrders();

            await loadDashboard();

        } catch (error) {

            showError("Unable to process approval.", error);

        }

    }


    if (approvalsTableBody) {

        approvalsTableBody.addEventListener("click", event => {

            const button =
                event.target.closest("button");

            if (!button) return;

            const id = button.dataset.approvalId;

            if (!id) return;

            if (button.classList.contains("approve-btn")) {
                decideApproval(id, "Approved", false);
            }

            if (button.classList.contains("reject-btn")) {
                decideApproval(id, "Rejected", false);
            }

            if (button.classList.contains("approve-quotation-btn")) {
                decideApproval(id, "Approved", true);
            }

            if (button.classList.contains("reject-quotation-btn")) {
                decideApproval(id, "Rejected", true);
            }

        });

    }


    function filterApprovals() {

        if (!approvalsTableBody) return;

        const search = approvalSearch
            ? approvalSearch.value.toLowerCase().trim()
            : "";

        const status = approvalStatusFilter
            ? approvalStatusFilter.value.toLowerCase()
            : "";

        const rows = Array.from(
            approvalsTableBody.querySelectorAll("tr")
        ).filter(row =>

            row.cells.length >= 6 &&
            !row.querySelector(".table-empty")

        );

        rows.forEach(row => {

            const matchesSearch =
                row.textContent.toLowerCase().includes(search);

            const matchesStatus =
                !status ||
                row.cells[4].textContent.toLowerCase() === status;

            row.style.display =
                matchesSearch && matchesStatus ? "" : "none";

        });

    }


    if (approvalSearch) {
        approvalSearch.addEventListener("input", filterApprovals);
    }

    if (approvalStatusFilter) {
        approvalStatusFilter.addEventListener("change", filterApprovals);
    }

    if (refreshApprovalsButton) {
        refreshApprovalsButton.addEventListener("click", loadApprovals);
    }


    // ======================================
    // 11. CREATE ORDER FROM APPROVED QUOTATION
    // ======================================

    async function createOrderFromQuotation() {

        const quotationId =
            prompt("Enter approved quotation ID:");

        if (!quotationId) return;

        if (!Number.isInteger(Number(quotationId))) {
            alert("Enter a valid quotation ID.");
            return;
        }

        try {

            const result = await apiPost(
                `/quotations/${Number(quotationId)}/create-order`,
                {}
            );

            alert(
                "Order created successfully. Order ID: " +
                result.order_id
            );

            await loadOrders();

            await loadApprovals();

            await loadDashboard();

        } catch (error) {

            showError(
                "Unable to create order from quotation.",
                error
            );

        }

    }


    // ======================================
    // 12. RECORD PAYMENT
    // ======================================

    async function recordPayment() {

        const orderId =
            prompt("Enter order ID:");

        if (!orderId) return;

        const amount =
            Number(prompt("Enter payment amount:"));

        if (!Number.isFinite(amount) || amount <= 0) {

            alert("Enter a valid payment amount.");

            return;
        }

        const paymentMethod = prompt(
            "Enter payment method: Cash, UPI, Card, Bank Transfer"
        );

        if (!paymentMethod) return;

        try {

            const result = await apiPost("/payments", {

                order_id: Number(orderId),
                amount,
                payment_method: paymentMethod

            });

            alert(
                "Payment recorded successfully.\nRemaining balance: " +
                formatCurrency(result.remaining_balance)
            );

            await loadPayments();

            await loadOrders();

            await loadDashboard();

        } catch (error) {

            showError("Unable to record payment.", error);

        }

    }


    // ======================================
    // 13. AI ASSISTANT
    // ======================================

    const aiChatForm =
        document.getElementById("ai-chat-form");

    const aiChatInput =
        document.getElementById("ai-chat-input");

    const aiChatMessages =
        document.getElementById("ai-chat-messages");

    const aiChatMessage =
        document.getElementById("ai-chat-message");


    function addChatMessage(label, message) {

        if (!aiChatMessages) return;

        const paragraph =
            document.createElement("p");

        const strong =
            document.createElement("strong");

        strong.textContent = label + ": ";

        paragraph.appendChild(strong);

        paragraph.appendChild(
            document.createTextNode(String(message))
        );

        aiChatMessages.appendChild(paragraph);

        aiChatMessages.scrollTop =
            aiChatMessages.scrollHeight;

    }


    if (aiChatForm) {

        aiChatForm.addEventListener("submit", async event => {

            event.preventDefault();

            const question =
                aiChatInput.value.trim();

            if (!question) return;

            addChatMessage("You", question);

            aiChatInput.value = "";

            setMessage(aiChatMessage, "AI is thinking...");

            try {

                const result = await apiPost("/ai/enquiry", {

                    customer_message: question

                });

                const answer =
                    result.response ||
                    result.answer ||
                    result.message ||
                    JSON.stringify(result);

                addChatMessage("BusinessPilot AI", answer);

                setMessage(aiChatMessage, "");

            } catch (error) {

                addChatMessage(
                    "BusinessPilot AI",
                    error.message
                );

                setMessage(
                    aiChatMessage,
                    "AI request failed.",
                    true
                );

            }

        });

    }


    // AI quotation creation

    async function createAIQuotation() {

        const customerId =
            prompt("Enter customer ID:");

        if (!customerId) return;

        const message = prompt(
            "Describe what the customer wants.\nExample: I need 10 LED bulbs and 2 ceiling fans."
        );

        if (!message) return;

        try {

            const result = await apiPost("/ai/quotation", {

                customer_id: Number(customerId),
                customer_message: message

            });

            alert(
                "AI quotation created.\nQuotation ID: " +
                result.quotation_id
            );

            await loadQuotations();

        } catch (error) {

            showError(
                "AI quotation generation failed.",
                error
            );

        }

    }


    // AI restock recommendations

    async function loadAIRestockRecommendations() {

        try {

            const result =
                await apiGet("/ai/restock-recommendations");

            alert(
                "AI Restock Recommendations:\n\n" +
                JSON.stringify(result, null, 2)
            );

        } catch (error) {

            showError(
                "Unable to get AI restock recommendations.",
                error
            );

        }

    }


    // AI customer reply

    async function generateAICustomerReply() {

        const message =
            prompt("Enter the customer's message:");

        if (!message) return;

        try {

            const result = await apiPost(
                "/ai/customer-reply",
                {
                    customer_message: message
                }
            );

            alert(
                result.reply ||
                result.response ||
                result.message ||
                JSON.stringify(result, null, 2)
            );

        } catch (error) {

            showError(
                "Unable to generate AI customer reply.",
                error
            );

        }

    }


    // ======================================
    // 14. DASHBOARD DATA
    // ======================================

    


    // ======================================
// LOAD LOW STOCK PRODUCTS
// ======================================

// ======================================
// LOAD DASHBOARD INVENTORY ALERTS
// ======================================

async function loadLowStock() {

    try {
        const result = await apiGet("/dashboard/low-stock");

        const products = Array.isArray(result)
            ? result
            : result.products || result.data || [];

        const container = document.getElementById("inventory-alerts");

        if (!container) return;

        if (products.length === 0) {

            container.innerHTML = `
                <div class="empty-icon">✓</div>
                <h4>Inventory looks good</h4>
                <p>No low-stock products found.</p>
            `;

            return;
        }

        container.classList.remove("empty-state");

        container.innerHTML = `
            <h4>${products.length} products need attention</h4>

            ${products.map(product => `
                <div class="inventory-alert-item">
                    <strong>${product.product_name || "--"}</strong>
                    <p>
                        SKU: ${product.sku || "--"} |
                        Stock: ${product.stock_quantity ?? 0} |
                        Minimum: ${product.minimum_stock ?? 0}
                    </p>
                </div>
            `).join("")}
        `;

    } catch (error) {
        console.error("Low stock loading error:", error);
    }
}
// ======================================
// LOAD DASHBOARD SUMMARY
// ======================================

// ======================================
// LOAD DASHBOARD SUMMARY
// ======================================

async function loadDashboard() {

    try {
        console.log("Loading dashboard...");

        const results = await Promise.allSettled([
            apiGet("/dashboard/summary"),
            apiGet("/enquiries"),
            apiGet("/quotations"),
            apiGet("/orders"),
            apiGet("/payments")
        ]);

        function getResult(index) {
            if (results[index].status === "fulfilled") {
                return results[index].value;
            }

            console.error("Dashboard API error:", results[index].reason);
            return null;
        }

        function getArray(data) {
            if (Array.isArray(data)) return data;
            if (Array.isArray(data?.data)) return data.data;
            if (Array.isArray(data?.products)) return data.products;
            return [];
        }

        function update(id, value) {
            const element = document.getElementById(id);

            if (element) {
                element.textContent = value;
            }
        }

        const summary = getResult(0) || {};
        const enquiries = getArray(getResult(1));
        const quotations = getArray(getResult(2));
        const orders = getArray(getResult(3));
        const payments = getArray(getResult(4));

        // ======================================
        // PRODUCTS AND CUSTOMERS
        // ======================================

        update("total-products", summary.total_products ?? "--");
        update("total-customers", summary.total_customers ?? "--");

        // ======================================
        // ENQUIRIES
        // ======================================

        const totalEnquiries = enquiries.length;

        const newEnquiries = enquiries.filter(item =>
            ["Received", "New"].includes(item.enquiry_status)
        ).length;

        const pendingEnquiries = enquiries.filter(item =>
            ["Received", "Processing", "Pending"].includes(item.enquiry_status)
        ).length;

        const convertedEnquiries = enquiries.filter(item =>
            item.enquiry_status === "Converted"
        ).length;

        update("enquiry-count", totalEnquiries);
        update("new-enquiry-count", newEnquiries);
        update("pending-enquiry-count", pendingEnquiries);
        update("converted-enquiry-count", convertedEnquiries);

        // Dashboard pending enquiries card
        update("pending-enquiries", pendingEnquiries);

        // ======================================
        // QUOTATIONS
        // ======================================

        const totalQuotations = quotations.length;

        const draftQuotations = quotations.filter(item =>
            item.quotation_status === "Draft"
        ).length;

        const sentQuotations = quotations.filter(item =>
            item.quotation_status === "Sent"
        ).length;

        const acceptedQuotations = quotations.filter(item =>
            item.quotation_status === "Accepted"
        ).length;

        update("quotation-count", totalQuotations);
        update("draft-quotation-count", draftQuotations);
        update("sent-quotation-count", sentQuotations);
        update("accepted-quotation-count", acceptedQuotations);

        // ======================================
        // ORDERS
        // ======================================

        update("order-count", orders.length);

        update(
            "pending-order-count",
            orders.filter(item =>
                item.order_status === "Pending"
            ).length
        );

        update(
            "processing-order-count",
            orders.filter(item =>
                item.order_status === "Processing"
            ).length
        );

        update(
            "completed-order-count",
            orders.filter(item =>
                item.order_status === "Completed"
            ).length
        );

        // ======================================
        // PAYMENTS
        // ======================================

        const receivedPayments = payments
            .filter(item => item.payment_status === "Paid")
            .reduce((sum, item) => sum + Number(item.amount || 0), 0);

        const pendingPayments = payments
            .filter(item => item.payment_status === "Pending")
            .reduce((sum, item) => sum + Number(item.amount || 0), 0);

        const failedPayments = payments.filter(item =>
            item.payment_status === "Failed"
        ).length;

        update("payment-count", payments.length);

        update(
            "payment-received",
            formatCurrency(receivedPayments)
        );

        update(
            "payment-pending",
            formatCurrency(pendingPayments)
        );

        update("payment-failed", failedPayments);

        // ======================================
        // APPROVALS
        // ======================================

        update(
            "pending-approvals",
            summary.pending_approvals ?? 0
        );

        // ======================================
        // REPORTS
        // ======================================

        update(
            "report-total-sales",
            formatCurrency(summary.total_revenue ?? 0)
        );

        update(
            "report-total-orders",
            orders.length
        );

        update(
            "report-total-customers",
            summary.total_customers ?? 0
        );

        update(
            "report-low-stock",
            summary.low_stock_products ?? 0
        );

        console.log("Dashboard loaded successfully.");

    } catch (error) {
        console.error("Dashboard loading error:", error);
    }
}

    // ======================================
    // 15. INVENTORY HISTORY
    // ======================================

    async function loadInventoryHistory() {

        try {

            const history =
                await apiGet("/inventory/history");

            console.log("Inventory history:", history);

        } catch (error) {

            console.error(
                "Inventory history loading error:",
                error
            );

        }

    }


    // ======================================
    // 16. REPORTS
    // ======================================

    const generateReportButton =
        document.getElementById("generate-report-btn");

    const reportMessage =
        document.getElementById("report-message");


    if (generateReportButton) {

        generateReportButton.addEventListener("click", () => {

            const startDate =
                document.getElementById("report-start-date")?.value;

            const endDate =
                document.getElementById("report-end-date")?.value;

            const reportType =
                document.getElementById("report-type")?.value;

            if (
                startDate &&
                endDate &&
                startDate > endDate
            ) {

                setMessage(
                    reportMessage,
                    "Start date cannot be after end date.",
                    true
                );

                return;
            }

            setMessage(
                reportMessage,
                "Report data is available through the connected dashboard and management APIs. A report-export endpoint is not currently part of the backend."
            );

            console.log("Selected report:", {
                startDate,
                endDate,
                reportType
            });

        });

    }


    // ======================================
    // 17. BUSINESS SETTINGS
    // ======================================

    const settingsForm =
        document.getElementById("settings-form");

    const settingsMessage =
        document.getElementById("settings-message");


    if (settingsForm) {

        settingsForm.addEventListener("submit", event => {

            event.preventDefault();

            setMessage(
                settingsMessage,
                "Settings are not connected to a settings API in the current backend."
            );

        });

    }


    // ======================================
    // 18. INITIALIZATION
    // ======================================

    async function initializeApplication() {

        console.log(
            "BusinessPilot AI frontend starting..."
        );

        // Load product categories first so dropdowns
        // are available when the user opens the product form.

        await Promise.allSettled([

            loadProductCategories(),
            loadProductsFromBackend(),
            loadInventory(),
            loadCustomers(),
            loadEnquiries(),
            loadQuotations(),
            loadOrders(),
            loadPayments(),
            loadApprovals(),
            loadDashboard(),
            loadLowStock(),
            loadInventoryHistory()

        ]);

        console.log(
            "BusinessPilot AI frontend initialized successfully."
        );

    }


    // ======================================
    // 19. EXPOSE FUNCTIONS
    // ======================================

    window.loadProductsFromBackend =
        loadProductsFromBackend;

    window.loadProductCategories =
        loadProductCategories;

    window.loadInventory =
        loadInventory;

    window.loadCustomers =
        loadCustomers;

    window.loadEnquiries =
        loadEnquiries;

    window.loadQuotations =
        loadQuotations;

    window.loadOrders =
        loadOrders;

    window.loadPayments =
        loadPayments;

    window.loadApprovals =
        loadApprovals;

    window.loadOrderApprovals =
        loadOrderApprovals;

    window.createOrderFromQuotation =
        createOrderFromQuotation;

    window.recordPayment =
        recordPayment;

    window.createAIQuotation =
        createAIQuotation;

    window.loadAIRestockRecommendations =
        loadAIRestockRecommendations;

    window.generateAICustomerReply =
        generateAICustomerReply;

    window.filterCustomers =
        filterCustomers;

    window.filterEnquiries =
        filterEnquiries;

    window.filterQuotations =
        filterQuotations;

    window.filterOrders =
        filterOrders;

    window.filterPayments =
        filterPayments;


    // Start application

    initializeApplication();

});