(() => {
    'use strict';
    const form = document.getElementById('authentik-plugin-settings');
    const result = document.getElementById('authentik-plugin-result');
    const tokenState = document.getElementById('authentik-plugin-token-state');
    if (!form || !result || !tokenState) return;

    const showError = text => {
        result.classList.add('operation-message--error');
        result.textContent = text;
    };
    const load = async () => {
        const response = await fetch('/admin/plugins/authentik/settings');
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(data.detail || 'Unable to load plugin settings.');
        form.elements.api_url.value = data.api_url || '';
        form.elements.flow_uuid.value = data.flow_uuid || '';
        form.elements.api_token.value = '';
        form.elements.clear_api_token.checked = false;
        tokenState.textContent = data.token_usable ? 'API token saved.'
            : data.token_set ? 'A saved token needs review or replacement.' : 'No API token saved.';
    };

    form.addEventListener('submit', async event => {
        event.preventDefault();
        result.classList.remove('operation-message--error');
        result.textContent = '';
        const button = form.querySelector('button[type="submit"]');
        button.disabled = true;
        try {
            const response = await fetch('/admin/plugins/authentik/settings', {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRF-Token': form.dataset.csrfToken,
                },
                body: JSON.stringify({
                    api_url: form.elements.api_url.value,
                    flow_uuid: form.elements.flow_uuid.value,
                    api_token: form.elements.api_token.value,
                    clear_api_token: form.elements.clear_api_token.checked,
                }),
            });
            const data = await response.json().catch(() => ({}));
            if (!response.ok) throw new Error(data.detail || 'Unable to save plugin settings.');
            form.elements.api_token.value = '';
            form.elements.clear_api_token.checked = false;
            tokenState.textContent = data.token_usable ? 'API token saved.'
                : data.token_set ? 'A saved token needs review or replacement.' : 'No API token saved.';
            result.textContent = 'Plugin settings saved.';
        } catch (error) {
            showError(error.message);
        } finally {
            button.disabled = false;
        }
    });

    load().catch(error => showError(error.message));
})();
