(() => {
    'use strict';
    const form = document.getElementById('dashboard-quote-preferences');
    if (!form) return;
    const result = document.getElementById('dashboard-quote-preference-result');
    form.addEventListener('submit', async event => {
        event.preventDefault();
        result.textContent = '';
        try {
            const response = await fetch(form.dataset.endpoint, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRF-Token': form.dataset.csrfToken,
                },
                body: JSON.stringify({preference: form.elements.preference.value}),
            });
            if (!response.ok) throw new Error('Unable to save dashboard quote preference.');
            result.textContent = 'Preference saved.';
        } catch (error) {
            result.textContent = error.message;
        }
    });
})();
