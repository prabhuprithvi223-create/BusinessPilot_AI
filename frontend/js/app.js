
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

        if (dashboard) {
            dashboard.style.display = "none";
        }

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
                !row.classList.contains("table-empty") &&
                !row.classList.contains("no-results-row") &&
                row.cells.length >= 3
            );
    }

    // Automatically add categories found in product data.
    function populateProductCategories() {

        if (!categoryFilter) return;

        const rows = getProductRows();

        const existingCategories = Array.from(categoryFilter.options)
            .map(option => option.value.toLowerCase());

        const categories = [
            ...new Set(
                rows.map(row => row.cells[2].textContent.trim())
                    .filter(category => category !== "")
            )
        ];

        categories.forEach(category => {

            if (!existingCategories.includes(category.toLowerCase())) {

                const option = document.createElement("option");

                option.value = category;
                option.textContent = category;

                categoryFilter.appendChild(option);
            }
        });
    }

    // Search by product name, SKU or category.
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
                selectedCategory === "" ||
                category === selectedCategory;

            const shouldShow = matchesSearch && matchesCategory;

            row.style.display = shouldShow ? "" : "none";

            if (shouldShow) {
                visibleCount++;
            }
        });

        // Handle the original empty-table message.
        const emptyRow = productsTableBody.querySelector(".table-empty");

        if (emptyRow) {
            emptyRow.style.display = rows.length === 0 ? "" : "none";
        }

        // Show a message if no products match the filters.
        let noResultsRow = productsTableBody.querySelector(".no-results-row");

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

    // Listen for user input.
    if (productSearch) {
        productSearch.addEventListener("input", filterProducts);
    }

    if (categoryFilter) {
        categoryFilter.addEventListener("change", filterProducts);
    }

    // Run once when the page loads.
    populateProductCategories();
    filterProducts();

    // Allow future backend product loading code to refresh filters.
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

    productForm.reset();
    productFormMessage.textContent = "";
    productModal.style.display = "flex";
}

function hideProductModal() {
    if (!productModal) return;

    productModal.style.display = "none";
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

// Close when clicking outside the form.
if (productModal) {
    productModal.addEventListener("click", event => {
        if (event.target === productModal) {
            hideProductModal();
        }
    });
}

// Validate the product form.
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
            productFormMessage.textContent =
                "Please enter valid product details.";
            return;
        }

        productFormMessage.textContent =
            "Details validated. Backend connection is pending, so this product has not been saved.";

        console.log("Validated product form:", product);
    });
}

    console.log("BusinessPilot AI frontend initialized successfully.");
    console.log("Product search and category filtering initialized.");

});
