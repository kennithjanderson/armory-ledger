document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("ammunition-form");
    if (!form) return;

    const saveButton = document.getElementById("ammunition-save");
    const errorElement = document.getElementById("ammunition-form-error");
    const dateInput = document.getElementById("acquired-date");
    const manufacturerSearch = document.getElementById("manufacturer-search");
    const manufacturerId = document.getElementById("manufacturer-id");
    const manufacturerResults = document.getElementById("manufacturer-results");
    const manufacturerModal = document.getElementById("manufacturer-modal");
    const manufacturerModalName = document.getElementById("new-manufacturer-name");
    const manufacturerModalError = document.getElementById("manufacturer-modal-error");
    const manufacturerModalSave = document.getElementById("manufacturer-modal-save");
    const manufacturerModalCancel = document.getElementById("manufacturer-modal-cancel");
    const manufacturerModalClose = document.getElementById("manufacturer-modal-close");
    const modal = document.getElementById("duplicate-ammunition-modal");
    const list = document.getElementById("duplicate-ammunition-list");
    const ammunitionTypeInput = document.getElementById("ammunition-type");
    const priceModeInput = document.getElementById("acquisition-price-mode");
    const priceValueInput = document.getElementById("acquisition-price-value");
    const priceLabel = document.getElementById("acquisition-price-label");
    const priceCalculation = document.getElementById("acquisition-price-calculation");
    let pendingPayload = null;
    let manufacturerSearchTimer = null;

    if (!dateInput.value) {
        const now = new Date();
        dateInput.value = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
    }

    const optionalValue = (id) => document.getElementById(id).value.trim() || null;

    function updateTypeFields() {
        const shotgun = ammunitionTypeInput?.value === "shotgun";
        for (const id of ["grain-weight-field", "projectile-type-field"]) {
            const field = document.getElementById(id);
            if (field) field.hidden = shotgun;
        }
        for (const id of ["shell-length-field", "shot-size-field", "shot-type-field"]) {
            const field = document.getElementById(id);
            if (field) field.hidden = !shotgun;
        }
        const caliberLabel = document.getElementById("caliber-label");
        if (caliberLabel) caliberLabel.textContent = shotgun ? "Caliber / Gauge" : "Caliber";
        const caliberPlaceholder = document.getElementById("caliber-placeholder");
        if (caliberPlaceholder) caliberPlaceholder.textContent = shotgun ? "Select caliber / gauge" : "Select caliber";
    }

    if (ammunitionTypeInput) {
        ammunitionTypeInput.addEventListener("change", updateTypeFields);
        updateTypeFields();
    }

    function updatePriceSummary() {
        if (!priceModeInput || !priceValueInput || !priceLabel || !priceCalculation) return;
        const mode = priceModeInput.value;
        const amount = Number(priceValueInput.value);
        const quantity = Number(document.getElementById("quantity").value);
        priceLabel.textContent = mode === "per_round" ? "Price per round (USD)" : "Total purchase price (USD)";
        priceCalculation.textContent = "";
        if (!priceValueInput.value || !Number.isFinite(amount) || amount < 0 || !Number.isInteger(quantity) || quantity <= 0) return;
        const money = (value) => `$${value.toFixed(2)}`;
        const rate = (value) => `$${value.toFixed(4).replace(/0+$/, "").replace(/\.$/, "")}`;
        if (mode === "per_round") {
            priceCalculation.textContent = `Total for ${quantity.toLocaleString()} rounds: ${money(amount * quantity)}.`;
        } else {
            priceCalculation.textContent = `Effective price: ${rate(amount / quantity)} per round.`;
        }
    }
    priceModeInput?.addEventListener("change", updatePriceSummary);
    priceValueInput?.addEventListener("input", updatePriceSummary);
    document.getElementById("quantity")?.addEventListener("input", updatePriceSummary);
    updatePriceSummary();

    function addManufacturerOption(name, id, label = "Select manufacturer") {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "lookup-option";
        button.dataset.manufacturerId = id;
        button.dataset.manufacturerName = name;
        const caption = document.createElement("span");
        caption.className = "lookup-label";
        caption.textContent = label;
        const value = document.createElement("strong");
        value.textContent = name;
        button.append(caption, value);
        manufacturerResults.append(button);
    }

    function renderManufacturerResults(data, term) {
        manufacturerResults.replaceChildren();
        if (data.exact) {
            addManufacturerOption(data.exact.name, data.exact.id, "Manufacturer found");
            return;
        }
        for (const item of data.similar || []) {
            addManufacturerOption(item.name, item.id, "Possible match");
        }
        const create = document.createElement("button");
        create.type = "button";
        create.className = "lookup-option lookup-option-create";
        create.dataset.createManufacturer = term;
        create.textContent = `+ Add “${term}” as a manufacturer`;
        manufacturerResults.append(create);
    }

    async function searchManufacturers(term) {
        if (term.length < 2) {
            manufacturerResults.replaceChildren();
            return;
        }
        const status = document.createElement("div");
        status.className = "lookup-status";
        status.textContent = "Searching manufacturers…";
        manufacturerResults.replaceChildren(status);
        try {
            const response = await fetch(`/firearms/manufacturer-search?q=${encodeURIComponent(term)}`, {
                headers: { "Accept": "application/json" },
            });
            if (!response.ok) throw new Error(`Search failed with status ${response.status}`);
            renderManufacturerResults(await response.json(), term);
        } catch (error) {
            console.error(error);
            const failure = document.createElement("div");
            failure.className = "lookup-status lookup-error";
            failure.textContent = "Manufacturer search is currently unavailable.";
            manufacturerResults.replaceChildren(failure);
        }
    }

    manufacturerSearch.addEventListener("input", () => {
        manufacturerId.value = "";
        clearTimeout(manufacturerSearchTimer);
        const term = manufacturerSearch.value.trim();
        manufacturerSearchTimer = setTimeout(() => searchManufacturers(term), 250);
    });

    manufacturerResults.addEventListener("click", async (event) => {
        const option = event.target.closest("button");
        if (!option) return;
        if (option.dataset.manufacturerId) {
            manufacturerId.value = option.dataset.manufacturerId;
            manufacturerSearch.value = option.dataset.manufacturerName;
            manufacturerResults.replaceChildren();
            return;
        }
        const name = option.dataset.createManufacturer;
        if (!name) return;
        manufacturerModalName.value = name;
        manufacturerModalError.textContent = "";
        manufacturerModal.hidden = false;
        requestAnimationFrame(() => {
            manufacturerModalName.focus();
            manufacturerModalName.select();
        });
    });

    function closeManufacturerModal() {
        manufacturerModal.hidden = true;
        manufacturerModalError.textContent = "";
        manufacturerSearch.focus();
    }

    async function saveManufacturer() {
        const name = manufacturerModalName.value.trim();
        if (!name) {
            manufacturerModalError.textContent = "Manufacturer name is required.";
            manufacturerModalName.focus();
            return;
        }

        manufacturerModalSave.disabled = true;
        manufacturerModalSave.textContent = "Adding...";
        manufacturerModalError.textContent = "";
        try {
            const response = await fetch("/firearms/manufacturers", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                body: JSON.stringify({ name }),
            });
            const data = await response.json();
            if (!response.ok || !data?.success || !data?.manufacturer) {
                manufacturerModalError.textContent =
                    data?.error || data?.detail || "Unable to add manufacturer.";
                return;
            }

            manufacturerId.value = data.manufacturer.id;
            manufacturerSearch.value = data.manufacturer.name;
            manufacturerResults.replaceChildren();
            closeManufacturerModal();
        } catch (error) {
            console.error(error);
            manufacturerModalError.textContent = "Unable to add manufacturer.";
        } finally {
            manufacturerModalSave.disabled = false;
            manufacturerModalSave.textContent = "Add Manufacturer";
        }
    }

    manufacturerModalSave.addEventListener("click", saveManufacturer);
    manufacturerModalCancel.addEventListener("click", closeManufacturerModal);
    manufacturerModalClose.addEventListener("click", closeManufacturerModal);
    manufacturerModal.addEventListener("click", (event) => {
        if (event.target === manufacturerModal) closeManufacturerModal();
    });
    manufacturerModalName.addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
            event.preventDefault();
            saveManufacturer();
        }
    });
    const closeModal = () => {
        modal.hidden = true;
        pendingPayload = null;
        saveButton.focus();
    };

    function showSuggestions(suggestions) {
        list.replaceChildren();
        for (const suggestion of suggestions) {
            const item = document.createElement("article");
            item.className = "duplicate-ammunition-option";
            const details = document.createElement("div");
            const title = document.createElement("strong");
            const specs = suggestion.ammunition_type === "shotgun"
                ? [suggestion.shell_length_inches ? `${Number(suggestion.shell_length_inches)} in` : null,
                    suggestion.shot_size, suggestion.shot_type].filter(Boolean).join(" · ")
                : [suggestion.grain_weight ? `${suggestion.grain_weight} gr` : null,
                    suggestion.projectile_type].filter(Boolean).join(" · ");
            title.textContent = `${suggestion.brand} · ${suggestion.caliber}${suggestion.ammunition_type === "shotgun" ? " · Shotgun" : ""}${specs ? ` · ${specs}` : ""}`;
            const quantity = document.createElement("p");
            quantity.textContent = `On hand: ${suggestion.quantity_on_hand.toLocaleString()} rounds · Requested: ${pendingPayload.quantity.toLocaleString()} rounds`;
            const created = document.createElement("p");
            created.textContent = `Lot record created: ${String(suggestion.created_at || "").slice(0, 10)}`;
            const add = document.createElement("button");
            add.type = "button";
            add.className = "button-secondary";
            add.dataset.lotId = suggestion.id;
            add.textContent = "Add to Existing Lot";
            details.append(title, quantity, created);
            item.append(details, add);
            list.append(item);
        }
        modal.hidden = false;
        document.getElementById("duplicate-modal-cancel").focus();
    }

    async function submitAcquisition(payload) {
        saveButton.disabled = true;
        saveButton.textContent = "Adding...";
        errorElement.textContent = "";
        try {
            const response = await fetch("/ammunition/", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            const data = await response.json();
            if (data?.duplicate_suggestions?.length) {
                pendingPayload = payload;
                showSuggestions(data.duplicate_suggestions);
                return;
            }
            if (!response.ok || !data?.success) {
                errorElement.textContent = data?.error || data?.detail || "Unable to add ammunition.";
                return;
            }
            window.location.href = "/ammunition/";
        } catch (error) {
            console.error(error);
            errorElement.textContent = "Unable to communicate with Armory Ledger.";
        } finally {
            saveButton.disabled = false;
            saveButton.textContent = "Add Ammunition";
        }
    }

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        errorElement.textContent = "";
        const selectedManufacturerId = manufacturerId.value;
        const caliberId = document.getElementById("caliber").value;
        const ammunitionType = ammunitionTypeInput?.value || "rifle_pistol";
        const grainText = ammunitionType === "rifle_pistol"
            ? document.getElementById("grain-weight").value.trim() : "";
        const shellLengthText = ammunitionType === "shotgun"
            ? document.getElementById("shell-length-inches").value.trim() : "";
        const quantityText = document.getElementById("quantity").value.trim();
        const quantity = Number(quantityText);
        if (!selectedManufacturerId || !caliberId || !quantityText || !dateInput.value) {
            errorElement.textContent = "Select a manufacturer and complete the required ammunition fields.";
            return;
        }
        if (!Number.isInteger(quantity) || quantity <= 0) {
            errorElement.textContent = "Quantity must be a whole number greater than zero.";
            return;
        }
        const grainWeight = grainText ? Number(grainText) : null;
        if (grainWeight !== null && (!Number.isFinite(grainWeight) || grainWeight <= 0)) {
            errorElement.textContent = "Grain weight must be greater than zero.";
            return;
        }
        const shellLength = shellLengthText ? Number(shellLengthText) : null;
        if (shellLength !== null && (!Number.isFinite(shellLength) || shellLength <= 0
                || shellLength > 99.99 || !/^\d+(\.\d{1,2})?$/.test(shellLengthText))) {
            errorElement.textContent = "Shell length must be a positive inch value with no more than two decimal places.";
            return;
        }
        submitAcquisition({
            manufacturer_id: selectedManufacturerId,
            caliber_id: caliberId,
            ammunition_type: ammunitionType,
            grain_weight: grainWeight,
            projectile_type: ammunitionType === "rifle_pistol" ? optionalValue("projectile-type") : null,
            shell_length_inches: shellLength,
            shot_size: ammunitionType === "shotgun" ? document.getElementById("shot-size").value.trim() || null : null,
            shot_type: ammunitionType === "shotgun" ? document.getElementById("shot-type").value.trim() || null : null,
            quantity,
            acquired_date: dateInput.value,
            product_name: optionalValue("product-name"),
            manufacturer_sku: optionalValue("manufacturer-sku"),
            lot_number: optionalValue("lot-number"),
            notes: optionalValue("notes"),
            price_mode: priceModeInput?.value || "total",
            price_value: priceValueInput?.value.trim() ? priceValueInput.value.trim() : null,
        });
    });

    list.addEventListener("click", (event) => {
        const button = event.target.closest("button[data-lot-id]");
        if (!button || !pendingPayload) return;
        try {
            sessionStorage.setItem("armoryAmmoActivityPrefill", JSON.stringify({
                lotId: button.dataset.lotId,
                quantity: pendingPayload.quantity,
                transactionType: "acquired",
                price_mode: pendingPayload.price_mode,
                price_value: pendingPayload.price_value,
                expiresAt: Date.now() + 5 * 60 * 1000,
            }));
            window.location.href = `/ammunition/${encodeURIComponent(button.dataset.lotId)}/activity/new`;
        } catch {
            errorElement.textContent = "Unable to prepare the existing-lot activity. Please allow session storage and try again.";
        }
    });

    document.getElementById("duplicate-create-new").addEventListener("click", () => {
        if (!pendingPayload) return;
        const payload = { ...pendingPayload, create_separate_lot: true };
        closeModal();
        submitAcquisition(payload);
    });
    document.getElementById("duplicate-modal-cancel").addEventListener("click", closeModal);
    document.getElementById("duplicate-modal-close").addEventListener("click", closeModal);
    modal.addEventListener("click", (event) => {
        if (event.target === modal) closeModal();
    });
    document.addEventListener("keydown", (event) => {
        if (event.key !== "Escape") return;
        if (!manufacturerModal.hidden) closeManufacturerModal();
        else if (!modal.hidden) closeModal();
    });
    saveButton.disabled = false;
});
