document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("inventory-transfer-form");
    if (!form) return;
    const totalNode = document.getElementById("transfer-total");
    const errorNode = document.getElementById("transfer-form-error");
    const submitButton = document.getElementById("transfer-submit");
    const cards = [...form.querySelectorAll("[data-transfer-item]")];

    const centsFromInput = (value) => {
        const match = String(value || "").match(/^(\d{1,10})(?:\.(\d{1,2}))?$/);
        if (!match) return null;
        return BigInt(match[1]) * 100n + BigInt((match[2] || "").padEnd(2, "0"));
    };
    const money = (cents) => {
        const absolute = cents < 0n ? -cents : cents;
        const whole = (absolute / 100n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",");
        return `${cents < 0n ? "-" : ""}$${whole}.${String(absolute % 100n).padStart(2, "0")}`;
    };

    function summarize() {
        let bundleCents = 0n;
        for (const card of cards) {
            const selected = card.querySelector(".transfer-select").checked;
            const priceInput = card.querySelector(".transfer-price");
            const quantityInput = card.querySelector(".transfer-quantity");
            const mode = card.querySelector(".transfer-price-mode")?.value || "total";
            const entered = centsFromInput(priceInput.value);
            const quantity = Number(quantityInput?.value || card.dataset.quantity || "1");
            const balance = Number(card.dataset.balance || "0");
            const line = card.querySelector(".transfer-line-calculation");
            if (!selected || entered === null || !Number.isInteger(quantity) || quantity < 1 || (balance && quantity > balance)) {
                if (line) line.textContent = "";
                continue;
            }
            const total = mode === "per_round" ? entered * BigInt(quantity) : entered;
            bundleCents += total;
            if (line) {
                if (card.dataset.itemType === "ammunition") {
                    const rate = mode === "per_round"
                        ? Number(priceInput.value)
                        : Number(priceInput.value) / quantity;
                    line.textContent = mode === "per_round"
                        ? `Total for ${quantity.toLocaleString()} rounds: ${money(total)}.`
                        : `Effective price: $${rate.toFixed(4).replace(/0+$/, "").replace(/\.$/, "")} per round.`;
                } else {
                    line.textContent = "A $0.00 price is given; any positive amount is sold.";
                }
            }
        }
        totalNode.textContent = money(bundleCents);
    }

    for (const card of cards) {
        card.querySelector(".transfer-select").addEventListener("change", summarize);
        card.querySelector(".transfer-price").addEventListener("input", summarize);
        card.querySelector(".transfer-price-mode")?.addEventListener("change", summarize);
        card.querySelector(".transfer-quantity")?.addEventListener("input", summarize);
        if (card.dataset.prefill === "true") {
            card.querySelector(".transfer-select").checked = true;
            card.scrollIntoView({ block: "center", behavior: "smooth" });
        }
    }
    summarize();

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        errorNode.hidden = true;
        errorNode.textContent = "";
        const selected = [];
        for (const card of cards) {
            if (!card.querySelector(".transfer-select").checked) continue;
            const priceInput = card.querySelector(".transfer-price");
            if (centsFromInput(priceInput.value) === null) {
                errorNode.textContent = "Enter a valid price for each selected item. Use 0.00 for a free transfer.";
                errorNode.hidden = false;
                priceInput.focus();
                return;
            }
            const quantity = Number(card.querySelector(".transfer-quantity")?.value || card.dataset.quantity || "1");
            const balance = Number(card.dataset.balance || "0");
            if (!Number.isInteger(quantity) || quantity < 1 || (balance && quantity > balance)) {
                errorNode.textContent = "Enter a valid quantity that is currently available.";
                errorNode.hidden = false;
                return;
            }
            selected.push({
                item_type: card.dataset.itemType,
                record_id: card.dataset.recordId,
                quantity,
                price_mode: card.querySelector(".transfer-price-mode")?.value || "total",
                price_value: priceInput.value,
                include_notes: Boolean(card.querySelector(".transfer-include-notes")?.checked),
            });
        }
        if (!selected.length) {
            errorNode.textContent = "Select at least one inventory record.";
            errorNode.hidden = false;
            return;
        }
        const recipient = document.getElementById("transfer-recipient").value.trim();
        if (!recipient) {
            errorNode.textContent = "Enter the recipient's email address or display name.";
            errorNode.hidden = false;
            return;
        }
        submitButton.disabled = true;
        submitButton.textContent = "Sending...";
        try {
            const response = await fetch("/api/transfers", {
                method: "POST",
                headers: { "Content-Type": "application/json", "X-CSRF-Token": form.dataset.csrf },
                body: JSON.stringify({
                    recipient,
                    message: document.getElementById("transfer-message").value.trim() || null,
                    items: selected,
                }),
            });
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.detail || "Unable to create transfer request.");
            window.location.assign(data.redirect_url);
        } catch (error) {
            errorNode.textContent = error.message;
            errorNode.hidden = false;
        } finally {
            submitButton.disabled = false;
            submitButton.textContent = "Send Transfer Request";
        }
    });
});
