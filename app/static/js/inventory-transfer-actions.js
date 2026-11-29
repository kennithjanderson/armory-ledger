document.addEventListener("DOMContentLoaded", () => {
    const controls = document.querySelector("[data-transfer-actions]");
    if (!controls) return;
    const error = document.getElementById("transfer-action-error");
    controls.addEventListener("click", async (event) => {
        const button = event.target.closest("button[data-action]");
        if (!button) return;
        button.disabled = true;
        error.hidden = true;
        error.textContent = "";
        try {
            const response = await fetch(`/api/transfers/${controls.dataset.transferId}/${button.dataset.action}`, {
                method: "POST",
                headers: { "X-CSRF-Token": controls.dataset.csrf, "Accept": "application/json" },
            });
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.detail || "Unable to update transfer request.");
            window.location.assign(data.redirect_url);
        } catch (exception) {
            error.textContent = exception.message;
            error.hidden = false;
            button.disabled = false;
        }
    });
});
