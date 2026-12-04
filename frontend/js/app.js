
// ==========================================
// BUSINESSPILOT AI - FRONTEND APPLICATION
// ==========================================

document.addEventListener("DOMContentLoaded", () => {

    // ======================================
    // 1. DASHBOARD NAVIGATION
    // ======================================

    const navLinks = document.querySelectorAll(".nav-link");
    const dashboard = document.getElementById("dashboard");
    const moduleSections = document.querySelectorAll(".module-section");
    const quickActionButtons = document.querySelectorAll(".action-card");

    function showSection(sectionId) {

        if (dashboard) dashboard.style.display = "none";

        moduleSections.forEach(section => {
            section.style.display = "none";
        });

        if (sectionId === "dashboard") {
            if (dashboard) dashboard.style.display = "block";
        } else {
            const selectedSection = document.getElementById(sectionId);

            if (selectedSection) {
                selectedSection.style.display = "block";
            } else if (dashboard) {
                dashboard.style.display = "block";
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

            const sectionId = link.getAttribute("href").substring(1);
            showSection(sectionId);
        });
    });

    quickActionButtons.forEach(button => {
        button.addEventListener("click", () => {
            showSection(button.dataset.section);
        });
    });

    const initialSection = window.location.hash.substring(1);

    if (initialSection && document.getElementById(initialSection)) {
        showSection(initialSection);
    } else {
        showSection("dashboard");
    }


    // ======================================
    // 2. PRODUCT SEARCH AND FILTER
    // ======================================

    const productSearch = document.getElementById("product-search");
    const categoryFilter = document.getElementById("product-category-filter");
    const productsTableBody = document.getElementById("products-table-body");

    function getProductRows() {

        if (!productsTableBody) return [];

        return Array.from(productsTableBody.querySelectorAll("tr"))
            .filter(row =>
                !row.classList.contains("no-results-row") &&
                !row.querySelector(".table-empty") &&
                row.cells.length >= 3
            );
    }

    function populateProductCategories() {

        if (!categoryFilter) return;

        const rows = getProductRows();
        const currentValue = categoryFilter.value;

        const categories = [
            ...new Set(
                rows.map(row => row.cells[2].textContent.trim())
                    .filter(Boolean)
            )
        ];

        categoryFilter.innerHTML = '<option value="">All Categories</option>';

        categories.forEach(category => {
            const option = document.createElement("option");
            option.value = category;
            option.textContent = category;
            categoryFilter.appendChild(option);
        });

        categoryFilter.value = categories.includes(currentValue)
            ? currentValue
            : "";
    }

    function filterProducts() {

        if (!productsTableBody) return;

        const searchTerm = productSearch
            ? productSearch.value.trim().toLowerCase()
            : "";

        const selectedCategory = categoryFilter
            ? categoryFilter.value.trim().toLowerCase()
            : "";

        const rows = getProductRows();
        let visibleCount = 0;

        rows.forEach(row => {

            const productName = row.cells[0].textContent.toLowerCase();
            const sku = row.cells[1].textContent.toLowerCase();
            const category = row.cells[2].textContent.trim().toLowerCase();

            const matchesSearch =
                productName.includes(searchTerm) ||
                sku.includes(searchTerm) ||
                category.includes(searchTerm);

            const matchesCategory =
                !selectedCategory || category === selectedCategory;

            const visible = matchesSearch && matchesCategory;

            row.style.display = visible ? "" : "none";

            if (visible) visibleCount++;
        });

        const emptyRow = productsTableBody.querySelector(".table-empty");

        if (emptyRow) {
            emptyRow.closest("tr").style.display =
                rows.length === 0 ? "" : "none";
        }

        let noResultsRow =
            productsTableBody.querySelector(".no-results-row");

        if (rows.length > 0 && visibleCount === 0) {

            if (!noResultsRow) {
                noResultsRow = document.createElement("tr");
                noResultsRow.className = "no-results-row";

                noResultsRow.innerHTML = `
                    <td colspan="7" class="table-empty">
                        No matching products found.
                    </td>
                `;

                productsTableBody.appendChild(noResultsRow);
            }

            noResultsRow.style.display = "";

        } else if (noResultsRow) {
            noResultsRow.style.display = "none";
        }
    }

    if (productSearch) {
        productSearch.addEventListener("input", filterProducts);
    }

    if (categoryFilter) {
        categoryFilter.addEventListener("change", filterProducts);
    }

    populateProductCategories();
    filterProducts();

    window.filterProducts = function () {
        populateProductCategories();
        filterProducts();
    };


    // ======================================
    // 3. ADD PRODUCT FORM
    // ======================================

    const addProductButton = document.getElementById("add-product-btn");
    const productModal = document.getElementById("product-modal");
    const closeProductModal = document.getElementById("close-product-modal");
    const cancelProductButton = document.getElementById("cancel-product-btn");
    const productForm = document.getElementById("product-form");
    const productFormMessage = document.getElementById("product-form-message");

    function openProductModal() {

        if (!productModal) return;

        if (productForm) productForm.reset();
        if (productFormMessage) productFormMessage.textContent = "";

        productModal.style.display = "flex";
    }

    function hideProductModal() {
        if (productModal) productModal.style.display = "none";
    }

    if (addProductButton) {
        addProductButton.addEventListener("click", openProductModal);
    }

    if (closeProductModal) {
        closeProductModal.addEventListener("click", hideProductModal);
    }

    if (cancelProductButton) {
        cancelProductButton.addEventListener("click", hideProductModal);
    }

    if (productModal) {
        productModal.addEventListener("click", event => {
            if (event.target === productModal) hideProductModal();
        });
    }

    if (productForm) {

        productForm.addEventListener("submit", event => {
            event.preventDefault();

            const product = {
                name: document.getElementById("product-name").value.trim(),
                sku: document.getElementById("product-sku").value.trim(),
                category: document.getElementById("product-category").value.trim(),
                price: Number(document.getElementById("product-price").value),
                stock: Number(document.getElementById("product-stock").value),
                unit: document.getElementById("product-unit").value
            };

            if (
                !product.name ||
                !product.sku ||
                !product.category ||
                !Number.isFinite(product.price) ||
                product.price <= 0 ||
                !Number.isInteger(product.stock) ||
                product.stock < 0
            ) {
                if (productFormMessage) {
                    productFormMessage.textContent =
                        "Please enter valid product details.";
                }
                return;
            }

            if (productFormMessage) {
                productFormMessage.textContent =
                    "Details validated. Backend connection is pending, so this product has not been saved.";
            }

            console.log("Validated product form:", product);
        });
    }


    // ======================================
    // 4. INVENTORY SEARCH AND FILTERS
    // ======================================

    const inventorySearch = document.getElementById("inventory-search");
    const inventoryCategoryFilter =
        document.getElementById("inventory-category-filter");
    const inventoryStatusFilter =
        document.getElementById("inventory-status-filter");
    const inventoryTableBody =
        document.getElementById("inventory-table-body");

    function getInventoryRows() {

        if (!inventoryTableBody) return [];

        return Array.from(inventoryTableBody.querySelectorAll("tr"))
            .filter(row =>
                !row.classList.contains("no-results-row") &&
                !row.querySelector(".table-empty") &&
                row.cells.length >= 6
            );
    }

    function populateInventoryCategories() {

        if (!inventoryCategoryFilter) return;

        const currentValue = inventoryCategoryFilter.value;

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
            const option = document.createElement("option");
            option.value = category;
            option.textContent = category;
            inventoryCategoryFilter.appendChild(option);
        });

        inventoryCategoryFilter.value = categories.includes(currentValue)
            ? currentValue
            : "";
    }

    function updateInventorySummary() {

        const rows = getInventoryRows();

        let totalUnits = 0;
        let lowStock = 0;
        let outOfStock = 0;

        rows.forEach(row => {

            const quantity = Number(row.cells[3].textContent.trim()) || 0;
            const status = row.cells[5].textContent.trim().toLowerCase();

            totalUnits += quantity;

            if (status.includes("out of stock") || quantity === 0) {
                outOfStock++;
            } else if (status.includes("low stock")) {
                lowStock++;
            }
        });

        const totalProductsElement =
            document.getElementById("inventory-total-products");

        const totalUnitsElement =
            document.getElementById("inventory-total-units");

        const lowStockElement =
            document.getElementById("inventory-low-stock");

        const outOfStockElement =
            document.getElementById("inventory-out-of-stock");

        if (totalProductsElement) totalProductsElement.textContent = rows.length;
        if (totalUnitsElement) totalUnitsElement.textContent = totalUnits;
        if (lowStockElement) lowStockElement.textContent = lowStock;
        if (outOfStockElement) outOfStockElement.textContent = outOfStock;

        const alertMessage =
            document.getElementById("inventory-alert-message");

        if (alertMessage) {
            if (rows.length === 0) {
                alertMessage.textContent =
                    "Inventory alerts will appear when inventory data is connected.";
            } else if (lowStock + outOfStock > 0) {
                alertMessage.textContent =
                    `${lowStock} low-stock item(s) and ${outOfStock} out-of-stock item(s) need attention.`;
            } else {
                alertMessage.textContent =
                    "All listed products currently have sufficient stock.";
            }
        }
    }

    function filterInventory() {

        if (!inventoryTableBody) return;

        const searchTerm = inventorySearch
            ? inventorySearch.value.trim().toLowerCase()
            : "";

        const selectedCategory = inventoryCategoryFilter
            ? inventoryCategoryFilter.value.trim().toLowerCase()
            : "";

        const selectedStatus = inventoryStatusFilter
            ? inventoryStatusFilter.value.trim().toLowerCase()
            : "";

        const rows = getInventoryRows();
        let visibleCount = 0;

        rows.forEach(row => {

            const name = row.cells[0].textContent.toLowerCase();
            const sku = row.cells[1].textContent.toLowerCase();
            const category = row.cells[2].textContent.trim().toLowerCase();
            const status = row.cells[5].textContent.trim().toLowerCase();

            const matchesSearch =
                name.includes(searchTerm) ||
                sku.includes(searchTerm) ||
                category.includes(searchTerm);

            const matchesCategory =
                !selectedCategory || category === selectedCategory;

            const matchesStatus =
                !selectedStatus || status.includes(selectedStatus);

            const visible =
                matchesSearch && matchesCategory && matchesStatus;

            row.style.display = visible ? "" : "none";

            if (visible) visibleCount++;
        });

        const emptyCell = inventoryTableBody.querySelector(".table-empty");

        if (emptyCell) {
            emptyCell.closest("tr").style.display =
                rows.length === 0 ? "" : "none";
        }

        let noResultsRow =
            inventoryTableBody.querySelector(".no-results-row");

        if (rows.length > 0 && visibleCount === 0) {

            if (!noResultsRow) {
                noResultsRow = document.createElement("tr");
                noResultsRow.className = "no-results-row";

                noResultsRow.innerHTML = `
                    <td colspan="7" class="table-empty">
                        No matching inventory items found.
                    </td>
                `;

                inventoryTableBody.appendChild(noResultsRow);
            }

            noResultsRow.style.display = "";

        } else if (noResultsRow) {
            noResultsRow.style.display = "none";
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

    populateInventoryCategories();
    updateInventorySummary();
    filterInventory();

    // Refresh after future backend inventory data is loaded.
    window.refreshInventory = function () {
        populateInventoryCategories();
        updateInventorySummary();
        filterInventory();
        populateStockProductOptions();
    };


    // ======================================
    // 5. UPDATE STOCK POPUP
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
        const productRows = getProductRows();

        stockProduct.innerHTML =
            '<option value="">Select a product</option>';

        productRows.forEach(row => {

            const name = row.cells[0].textContent.trim();
            const sku = row.cells[1].textContent.trim();

            if (!name) return;

            const option = document.createElement("option");

            option.value = sku || name;
            option.textContent = sku ? `${name} (${sku})` : name;

            stockProduct.appendChild(option);
        });

        const existingOption = Array.from(stockProduct.options)
            .find(option => option.value === currentValue);

        if (existingOption) stockProduct.value = currentValue;
    }

    function openStockModal() {

        if (!stockModal) return;

        if (stockForm) stockForm.reset();
        if (stockFormMessage) stockFormMessage.textContent = "";

        populateStockProductOptions();

        stockModal.style.display = "flex";
    }

    function hideStockModal() {
        if (stockModal) stockModal.style.display = "none";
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
            if (event.target === stockModal) hideStockModal();
        });
    }

    if (stockForm) {

        stockForm.addEventListener("submit", event => {
            event.preventDefault();

            const product = stockProduct ? stockProduct.value : "";

            const action =
                document.getElementById("stock-action").value;

            const quantity =
                Number(document.getElementById("stock-quantity").value);

            const reason =
                document.getElementById("stock-reason").value;

            if (!product) {
                if (stockFormMessage) {
                    stockFormMessage.textContent =
                        "Please select a product first.";
                }
                return;
            }

            if (!Number.isInteger(quantity) || quantity <= 0) {
                if (stockFormMessage) {
                    stockFormMessage.textContent =
                        "Please enter a valid whole-number quantity greater than zero.";
                }
                return;
            }

            const stockUpdate = {
                product,
                action,
                quantity,
                reason
            };

            console.log("Validated stock update:", stockUpdate);

            if (stockFormMessage) {
                stockFormMessage.textContent =
                    "Stock details validated. Backend connection is pending, so inventory has not been changed.";
            }
        });
    }


    // ======================================
    // 6. CUSTOMER MANAGEMENT
    // ======================================

    const addCustomerButton = document.getElementById("add-customer-btn");
    const customerModal = document.getElementById("customer-modal");
    const customerForm = document.getElementById("customer-form");
    const customerFormMessage = document.getElementById("customer-form-message");

    function hideCustomerModal() {
        if (customerModal) customerModal.style.display = "none";
    }

    if (addCustomerButton) {
        addCustomerButton.addEventListener("click", () => {
            customerForm.reset();
            customerFormMessage.textContent = "";
            customerModal.style.display = "flex";
        });
    }

    ["close-customer-modal", "cancel-customer-btn"].forEach(id => {
        const button = document.getElementById(id);
        if (button) button.addEventListener("click", hideCustomerModal);
    });

    if (customerModal) {
        customerModal.addEventListener("click", event => {
            if (event.target === customerModal) hideCustomerModal();
        });
    }

    if (customerForm) {
        customerForm.addEventListener("submit", event => {
            event.preventDefault();

            const customer = {
                name: document.getElementById("customer-name").value.trim(),
                type: document.getElementById("customer-type").value,
                phone: document.getElementById("customer-phone").value.trim(),
                email: document.getElementById("customer-email").value.trim(),
                address: document.getElementById("customer-address").value.trim()
            };

            if (!customer.name || !/^[0-9+\-\s()]{7,15}$/.test(customer.phone)) {
                customerFormMessage.textContent =
                    "Enter a valid customer name and phone number.";
                return;
            }

            if (customer.email &&
                !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(customer.email)) {
                customerFormMessage.textContent =
                    "Enter a valid email address.";
                return;
            }

            customerFormMessage.textContent =
                "Customer details validated. Backend connection is pending; customer has not been saved.";

            console.log("Validated customer:", customer);
        });
    }

    // Customer table search and type filter
    const customerSearch = document.getElementById("customer-search");
    const customerTypeFilter = document.getElementById("customer-type-filter");
    const customersTableBody = document.getElementById("customers-table-body");

    function filterCustomers() {
        if (!customersTableBody) return;

        const search = customerSearch ? customerSearch.value.toLowerCase().trim() : "";
        const type = customerTypeFilter ? customerTypeFilter.value.toLowerCase() : "";

        const rows = Array.from(customersTableBody.querySelectorAll("tr"))
            .filter(row => !row.querySelector(".table-empty") && row.cells.length >= 5);

        let visible = 0;

        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            const matchesSearch = text.includes(search);
            const matchesType = !type || row.cells[1].textContent.trim().toLowerCase() === type;

            row.style.display = matchesSearch && matchesType ? "" : "none";

            if (matchesSearch && matchesType) visible++;
        });

        const emptyRow = customersTableBody.querySelector(".table-empty");
        if (emptyRow) emptyRow.closest("tr").style.display = rows.length ? "none" : "";

        let message = customersTableBody.querySelector(".no-results-row");

        if (rows.length && visible === 0) {
            if (!message) {
                message = document.createElement("tr");
                message.className = "no-results-row";
                message.innerHTML = '<td colspan="6" class="table-empty">No matching customers found.</td>';
                customersTableBody.appendChild(message);
            }
            message.style.display = "";
        } else if (message) {
            message.style.display = "none";
        }
    }

    if (customerSearch) customerSearch.addEventListener("input", filterCustomers);
    if (customerTypeFilter) customerTypeFilter.addEventListener("change", filterCustomers);

    window.filterCustomers = filterCustomers;


    // ======================================
    // 7. ENQUIRY MANAGEMENT
    // ======================================

    const addEnquiryButton = document.getElementById("add-enquiry-btn");
    const enquirySearch = document.getElementById("enquiry-search");
    const enquiryStatusFilter = document.getElementById("enquiry-status-filter");
    const enquiriesTableBody = document.getElementById("enquiries-table-body");

    if (addEnquiryButton) {
        addEnquiryButton.addEventListener("click", () => {
            alert("Enquiry form will be connected to the backend API.");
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

        const rows = Array.from(enquiriesTableBody.querySelectorAll("tr"))
            .filter(row =>
                row.cells.length >= 6 &&
                !row.querySelector(".table-empty")
            );

        let visible = 0;

        rows.forEach(row => {
            const matchesSearch = row.textContent.toLowerCase().includes(search);
            const matchesStatus =
                !status || row.cells[5].textContent.trim().toLowerCase() === status;

            row.style.display = matchesSearch && matchesStatus ? "" : "none";

            if (matchesSearch && matchesStatus) visible++;
        });

        let message = enquiriesTableBody.querySelector(".no-results-row");

        if (rows.length && visible === 0) {
            if (!message) {
                message = document.createElement("tr");
                message.className = "no-results-row";
                message.innerHTML =
                    '<td colspan="7" class="table-empty">No matching enquiries found.</td>';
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

    window.filterEnquiries = filterEnquiries;


    // ======================================
    // 8. QUOTATION MANAGEMENT
    // ======================================

    const addQuotationButton = document.getElementById("add-quotation-btn");
    const quotationSearch = document.getElementById("quotation-search");
    const quotationStatusFilter = document.getElementById("quotation-status-filter");
    const quotationsTableBody = document.getElementById("quotations-table-body");

    if (addQuotationButton) {
        addQuotationButton.addEventListener("click", () => {
            alert("Quotation creation will be connected to the backend API.");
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

        const rows = Array.from(quotationsTableBody.querySelectorAll("tr"))
            .filter(row =>
                row.cells.length >= 6 &&
                !row.querySelector(".table-empty")
            );

        let visible = 0;

        rows.forEach(row => {
            const matchesSearch = row.textContent.toLowerCase().includes(search);
            const matchesStatus =
                !status || row.cells[5].textContent.trim().toLowerCase() === status;

            row.style.display = matchesSearch && matchesStatus ? "" : "none";

            if (matchesSearch && matchesStatus) visible++;
        });

        let message = quotationsTableBody.querySelector(".no-results-row");

        if (rows.length && visible === 0) {
            if (!message) {
                message = document.createElement("tr");
                message.className = "no-results-row";
                message.innerHTML =
                    '<td colspan="7" class="table-empty">No matching quotations found.</td>';
                quotationsTableBody.appendChild(message);
            }
            message.style.display = "";
        } else if (message) {
            message.style.display = "none";
        }
    }

    if (quotationSearch) {
        quotationSearch.addEventListener("input", filterQuotations);
    }

    if (quotationStatusFilter) {
        quotationStatusFilter.addEventListener("change", filterQuotations);
    }

    window.filterQuotations = filterQuotations;

    // ======================================
    // 9. ORDER MANAGEMENT
    // ======================================

    const refreshOrdersButton = document.getElementById("refresh-orders-btn");
    const orderSearch = document.getElementById("order-search");
    const orderStatusFilter = document.getElementById("order-status-filter");
    const ordersTableBody = document.getElementById("orders-table-body");

    if (refreshOrdersButton) {
        refreshOrdersButton.addEventListener("click", () => {
            alert("Order refresh will be connected to the backend API.");
        });
    }

    function filterOrders() {
        if (!ordersTableBody) return;

        const search = orderSearch
            ? orderSearch.value.toLowerCase().trim()
            : "";

        const status = orderStatusFilter
            ? orderStatusFilter.value.toLowerCase()
            : "";

        const rows = Array.from(ordersTableBody.querySelectorAll("tr"))
            .filter(row =>
                row.cells.length >= 6 &&
                !row.querySelector(".table-empty")
            );

        let visible = 0;

        rows.forEach(row => {
            const matchesSearch = row.textContent.toLowerCase().includes(search);
            const matchesStatus =
                !status || row.cells[5].textContent.trim().toLowerCase() === status;

            row.style.display = matchesSearch && matchesStatus ? "" : "none";

            if (matchesSearch && matchesStatus) visible++;
        });

        let message = ordersTableBody.querySelector(".no-results-row");

        if (rows.length && visible === 0) {
            if (!message) {
                message = document.createElement("tr");
                message.className = "no-results-row";
                message.innerHTML =
                    '<td colspan="7" class="table-empty">No matching orders found.</td>';
                ordersTableBody.appendChild(message);
            }
            message.style.display = "";
        } else if (message) {
            message.style.display = "none";
        }
    }

    if (orderSearch) {
        orderSearch.addEventListener("input", filterOrders);
    }

    if (orderStatusFilter) {
        orderStatusFilter.addEventListener("change", filterOrders);
    }

    window.filterOrders = filterOrders;

    // ======================================
    // 10. PAYMENTS MANAGEMENT
    // ======================================

    const paymentSearch = document.getElementById("payment-search");
    const paymentStatusFilter = document.getElementById("payment-status-filter");
    const paymentsTableBody = document.getElementById("payments-table-body");

    function filterPayments() {
        if (!paymentsTableBody) return;

        const search = paymentSearch ? paymentSearch.value.toLowerCase().trim() : "";
        const status = paymentStatusFilter ? paymentStatusFilter.value.toLowerCase() : "";

        const rows = Array.from(paymentsTableBody.querySelectorAll("tr"))
            .filter(row => row.cells.length >= 7 && !row.querySelector(".table-empty"));

        let visible = 0;

        rows.forEach(row => {
            const matchSearch = row.textContent.toLowerCase().includes(search);
            const matchStatus = !status || row.cells[6].textContent.trim().toLowerCase() === status;

            row.style.display = matchSearch && matchStatus ? "" : "none";
            if (matchSearch && matchStatus) visible++;
        });

        let message = paymentsTableBody.querySelector(".no-results-row");

        if (rows.length && visible === 0) {
            if (!message) {
                message = document.createElement("tr");
                message.className = "no-results-row";
                message.innerHTML = '<td colspan="7" class="table-empty">No matching payments found.</td>';
                paymentsTableBody.appendChild(message);
            }
            message.style.display = "";
        } else if (message) {
            message.style.display = "none";
        }
    }

    if (paymentSearch) paymentSearch.addEventListener("input", filterPayments);
    if (paymentStatusFilter) paymentStatusFilter.addEventListener("change", filterPayments);

    const refreshPaymentsButton = document.getElementById("refresh-payments-btn");
    if (refreshPaymentsButton) {
        refreshPaymentsButton.addEventListener("click", () => {
            alert("Payment refresh will be connected to the backend API.");
        });
    }

    window.filterPayments = filterPayments;


    // ======================================
    // 11. OWNER APPROVAL MANAGEMENT
    // ======================================

    const approvalSearch = document.getElementById("approval-search");
    const approvalStatusFilter = document.getElementById("approval-status-filter");
    const approvalsTableBody = document.getElementById("approvals-table-body");

    function filterApprovals() {
        if (!approvalsTableBody) return;

        const search = approvalSearch ? approvalSearch.value.toLowerCase().trim() : "";
        const status = approvalStatusFilter ? approvalStatusFilter.value.toLowerCase() : "";

        const rows = Array.from(approvalsTableBody.querySelectorAll("tr"))
            .filter(row => row.cells.length >= 6 && !row.querySelector(".table-empty"));

        let visible = 0;

        rows.forEach(row => {
            const matchSearch = row.textContent.toLowerCase().includes(search);
            const matchStatus = !status || row.cells[5].textContent.trim().toLowerCase() === status;

            row.style.display = matchSearch && matchStatus ? "" : "none";
            if (matchSearch && matchStatus) visible++;
        });

        let message = approvalsTableBody.querySelector(".no-results-row");

        if (rows.length && visible === 0) {
            if (!message) {
                message = document.createElement("tr");
                message.className = "no-results-row";
                message.innerHTML = '<td colspan="7" class="table-empty">No matching approval requests found.</td>';
                approvalsTableBody.appendChild(message);
            }
            message.style.display = "";
        } else if (message) {
            message.style.display = "none";
        }
    }

    if (approvalSearch) approvalSearch.addEventListener("input", filterApprovals);
    if (approvalStatusFilter) approvalStatusFilter.addEventListener("change", filterApprovals);

    const refreshApprovalsButton = document.getElementById("refresh-approvals-btn");
    if (refreshApprovalsButton) {
        refreshApprovalsButton.addEventListener("click", () => {
            alert("Approval requests will be loaded from the backend API.");
        });
    }

    if (approvalsTableBody) {
        approvalsTableBody.addEventListener("click", event => {
            const button = event.target.closest("button");
            if (!button) return;

            if (button.classList.contains("approve-btn")) {
                alert("Approval must be submitted to the backend for authorization.");
            }

            if (button.classList.contains("reject-btn")) {
                alert("Rejection must be submitted to the backend for authorization.");
            }
        });
    }

    window.filterApprovals = filterApprovals;


    // ======================================
    // 12. AI ASSISTANT INTERFACE
    // ======================================

    const aiChatForm = document.getElementById("ai-chat-form");
    const aiChatInput = document.getElementById("ai-chat-input");
    const aiChatMessages = document.getElementById("ai-chat-messages");
    const aiChatMessage = document.getElementById("ai-chat-message");

    if (aiChatForm) {
        aiChatForm.addEventListener("submit", event => {
            event.preventDefault();

            const question = aiChatInput.value.trim();
            if (!question) return;

            const userMessage = document.createElement("p");
            const userLabel = document.createElement("strong");
            userLabel.textContent = "You: ";
            userMessage.appendChild(userLabel);
            userMessage.appendChild(document.createTextNode(question));
            aiChatMessages.appendChild(userMessage);

            const pendingMessage = document.createElement("p");
            pendingMessage.textContent =
                "AI backend connection is pending. Your question has not been processed.";
            aiChatMessages.appendChild(pendingMessage);

            aiChatInput.value = "";
            aiChatMessage.textContent = "";
            aiChatMessages.scrollTop = aiChatMessages.scrollHeight;
        });
    }


    // ======================================
    // 13. REPORTS
    // ======================================

    const generateReportButton = document.getElementById("generate-report-btn");
    const reportMessage = document.getElementById("report-message");

    if (generateReportButton) {
        generateReportButton.addEventListener("click", () => {
            const startDate = document.getElementById("report-start-date").value;
            const endDate = document.getElementById("report-end-date").value;
            const reportType = document.getElementById("report-type").value;

            if (startDate && endDate && startDate > endDate) {
                reportMessage.textContent = "Start date cannot be after end date.";
                return;
            }

            reportMessage.textContent =
                reportType.charAt(0).toUpperCase() + reportType.slice(1) +
                " report is ready for backend integration. No report has been generated yet.";
        });
    }


    // ======================================
    // 14. BUSINESS SETTINGS
    // ======================================

    const settingsForm = document.getElementById("settings-form");
    const settingsMessage = document.getElementById("settings-message");

    if (settingsForm) {
        settingsForm.addEventListener("submit", event => {
            event.preventDefault();

            settingsMessage.textContent =
                "Settings form validated. Backend connection is pending; changes have not been saved.";
        });
    }


    // ======================================
    // 6. INITIALIZATION
    // ======================================

    console.log("BusinessPilot AI frontend initialized successfully.");
    console.log("Product search and filtering initialized.");
    console.log("Inventory search, filters and stock form initialized.");

});
