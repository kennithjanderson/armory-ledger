document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("ammunition-activity-form");

    if (!form) {
        return;
    }

    const lotId = form.dataset.lotId;
    const saveButton = document.getElementById(
        "ammunition-activity-save"
    );
    const errorElement = document.getElementById(
        "ammunition-activity-error"
    );
    const dateInput = document.getElementById("occurred_date");
    const typeInput = document.getElementById("transaction_type");
    const priceFields = document.getElementById("activity-price-fields");
    const priceModeInput = document.getElementById("activity-price-mode");
    const priceValueInput = document.getElementById("activity-price-value");
    const priceLabel = document.getElementById("activity-price-label");
    const priceCalculation = document.getElementById("activity-price-calculation");

    const updatePriceFields = () => {
        const enabled = ["acquired", "sold"].includes(typeInput.value);
        priceFields.hidden = !enabled;
        priceValueInput.required = false;
        priceLabel.textContent = typeInput.value === "sold" ? "Total sale price (USD)" : "Total purchase price (USD)";
        priceCalculation.textContent = "";
        const amount = Number(priceValueInput.value);
        const quantity = Number(document.getElementById("quantity").value);
        if (!enabled || !priceValueInput.value || !Number.isFinite(amount) || amount < 0 || quantity <= 0) return;
        const money = (value) => `$${value.toFixed(2)}`;
        const rate = (value) => `$${value.toFixed(4).replace(/0+$/, "").replace(/\.$/, "")}`;
        priceCalculation.textContent = priceModeInput.value === "per_round"
            ? `Total for ${quantity.toLocaleString()} rounds: ${money(amount * quantity)}.`
            : `Effective price: ${rate(amount / quantity)} per round.`;
    };
    typeInput.addEventListener("change", updatePriceFields);
    priceModeInput.addEventListener("change", updatePriceFields);
    priceValueInput.addEventListener("input", updatePriceFields);
    document.getElementById("quantity").addEventListener("input", updatePriceFields);
    updatePriceFields();

    try {
        const rawPrefill = sessionStorage.getItem("armoryAmmoActivityPrefill");
        if (rawPrefill) {
            sessionStorage.removeItem("armoryAmmoActivityPrefill");
            const prefill = JSON.parse(rawPrefill);
            if (
                prefill.lotId === lotId &&
                prefill.expiresAt > Date.now() &&
                Number.isInteger(prefill.quantity) && prefill.quantity > 0 &&
                prefill.transactionType === "acquired"
            ) {
                document.getElementById("transaction_type").value = "acquired";
                document.getElementById("quantity").value = String(prefill.quantity);
                if (prefill.price_mode) priceModeInput.value = prefill.price_mode;
                if (prefill.price_value !== undefined && prefill.price_value !== null) {
                    priceValueInput.value = String(prefill.price_value);
                }
                updatePriceFields();
            }
        }
    } catch {
        // Session storage may be disabled; the standard activity form remains usable.
    }

    if (!dateInput.value) {
        const now = new Date();

        const year = now.getFullYear();
        const month = String(now.getMonth() + 1).padStart(2, "0");
        const day = String(now.getDate()).padStart(2, "0");

        dateInput.value = `${year}-${month}-${day}`;
    }

    saveButton.disabled = false;

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        errorElement.hidden = true;
        errorElement.textContent = "";

        const transactionType =
            document.getElementById("transaction_type").value;

        const quantity = Number(
            document.getElementById("quantity").value
        );

        const occurredDate = dateInput.value;

        const notesValue =
            document.getElementById("notes").value.trim();

        if (!transactionType) {
            errorElement.textContent = "Select an activity.";
            errorElement.hidden = false;
            return;
        }

        if (!Number.isInteger(quantity) || quantity <= 0) {
            errorElement.textContent =
                "Quantity must be a positive whole number.";
            errorElement.hidden = false;
            return;
        }

        if (!occurredDate) {
            errorElement.textContent = "Select a date.";
            errorElement.hidden = false;
            return;
        }

        saveButton.disabled = true;
        saveButton.textContent = "Recording...";

        try {
            const response = await fetch(
                `/ammunition/${lotId}/activity`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        transaction_type: transactionType,
                        quantity: quantity,
                        occurred_date: occurredDate,
                        notes: notesValue || null,
                        price_mode: priceModeInput.value,
                        price_value: ["acquired", "sold"].includes(transactionType) && priceValueInput.value.trim()
                            ? Number(priceValueInput.value) : null,
                    }),
                }
            );

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(
                    data.error ||
                    data.detail ||
                    "Unable to record ammunition activity."
                );
            }

            window.location.href = `/ammunition/${lotId}`;
        } catch (error) {
            errorElement.textContent = error.message;
            errorElement.hidden = false;
        } finally {
            saveButton.disabled = false;
            saveButton.textContent = "Record Activity";
        }
    });
});
