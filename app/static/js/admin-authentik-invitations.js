(() => {
    'use strict';
    const form = document.getElementById('authentik-invitation-form');
    const result = document.getElementById('authentik-invitation-result');
    if (!form || !result) return;

    form.addEventListener('submit', async event => {
        event.preventDefault();
        const button = form.querySelector('button[type="submit"]');
        button.disabled = true;
        result.classList.remove('operation-message--error');
        result.textContent = 'Sending invitation request to Authentik…';
        try {
            const response = await fetch('/admin/invitations', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRF-Token': form.dataset.csrfToken,
                },
                body: JSON.stringify({email: form.elements.email.value}),
            });
            const body = await response.json().catch(() => ({}));
            if (!response.ok) throw new Error(body.detail || 'Unable to send the invitation.');
            result.textContent = body.message || 'Authentik accepted the invitation email request.';
            form.reset();
        } catch (error) {
            result.classList.add('operation-message--error');
            result.textContent = error.message;
        } finally {
            button.disabled = false;
        }
    });
})();
