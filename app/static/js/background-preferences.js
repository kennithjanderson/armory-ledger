(() => {
    'use strict';
    const allowed = new Set(['standard', 'powder_stained', 'freedom']);
    const prompt = document.getElementById('background-prompt');
    let nativeDialog = false;
    if (prompt) {
        prompt.addEventListener('cancel', event => event.preventDefault());
        try {
            if (typeof prompt.showModal === 'function') {
                prompt.showModal();
                nativeDialog = true;
            } else {
                prompt.setAttribute('open', '');
            }
        } catch (_) {
            prompt.setAttribute('open', '');
        }
        if (!nativeDialog) {
            prompt.classList.add('background-dialog-fallback');
            document.body.classList.add('background-prompt-fallback-open');
            document.body.style.overflow = 'hidden';
        }
    }
    for (const form of document.querySelectorAll('[data-background-form]')) {
        const result = form.querySelector('[role="status"]');
        const selected = () => form.querySelector('input[name="theme"]:checked')?.value || 'standard';
        const applyPreview = () => {
            const theme = selected();
            if (allowed.has(theme)) document.body.dataset.backgroundTheme = theme;
        };
        form.addEventListener('change', () => {
            applyPreview();
            if (result) result.textContent = '';
        });
        form.addEventListener('submit', async event => {
            event.preventDefault();
            const theme = selected();
            if (!allowed.has(theme)) return;
            if (result) result.textContent = 'Saving…';
            try {
                const response = await fetch('/api/settings/background', {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRF-Token': form.dataset.csrfToken
                    },
                    body: JSON.stringify({theme})
                });
                if (!response.ok) throw new Error('Unable to save background preference.');
                form.dataset.savedTheme = theme;
                if (form.hasAttribute('data-prompt-form')) {
                    if (nativeDialog) prompt.close();
                    else {
                        prompt.removeAttribute('open');
                        prompt.classList.remove('background-dialog-fallback');
                        document.body.classList.remove('background-prompt-fallback-open');
                        document.body.style.overflow = '';
                    }
                }
                else if (result) result.textContent = 'Background saved.';
            } catch (error) {
                const previous = form.dataset.savedTheme;
                const input = form.querySelector(`input[name="theme"][value="${previous}"]`);
                if (input) input.checked = true;
                applyPreview();
                if (result) result.textContent = error.message;
            }
        });
    }
})();
