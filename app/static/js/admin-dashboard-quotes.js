(() => {
    'use strict';
    const list = document.getElementById('dashboard-quotes-list');
    const result = document.getElementById('dashboard-quotes-result');
    if (list) {
        const sort = document.getElementById('dashboard-quotes-sort');
        const tbody = list.querySelector('tbody');
        const originalRows = tbody ? Array.from(tbody.querySelectorAll('tr:not(.admin-table-empty)')) : [];
        const collator = new Intl.Collator(undefined, {numeric: true, sensitivity: 'base'});

        if (sort && tbody) {
            sort.addEventListener('change', () => {
                const [key, direction] = sort.value.split('-');
                const rows = sort.value === 'recent' ? [...originalRows] : [...originalRows].sort((left, right) => {
                    const leftValue = (left.dataset[`sort${key[0].toUpperCase()}${key.slice(1)}`] || '').trim();
                    const rightValue = (right.dataset[`sort${key[0].toUpperCase()}${key.slice(1)}`] || '').trim();
                    if (!leftValue || !rightValue) return leftValue ? -1 : (rightValue ? 1 : 0);
                    const compared = collator.compare(leftValue, rightValue);
                    return direction === 'desc' ? -compared : compared;
                });
                rows.forEach(row => tbody.append(row));
            });
        }

        list.addEventListener('click', async event => {
            const button = event.target.closest('[data-delete-quote]');
            if (!button || !window.confirm('Permanently delete this dashboard quote?')) return;
            result.textContent = '';
            try {
                const response = await fetch(`/admin/quotes/${button.dataset.deleteQuote}`, {
                    method: 'DELETE',
                    headers: {'Content-Type': 'application/json', 'X-CSRF-Token': list.dataset.csrfToken},
                    body: JSON.stringify({confirmation: 'DELETE QUOTE'}),
                });
                if (!response.ok) throw new Error('Unable to delete this quote.');
                button.closest('tr').remove();
                result.textContent = 'Quote deleted.';
            } catch (error) {
                result.textContent = error.message;
            }
        });
    }

    const form = document.getElementById('dashboard-quote-form');
    if (!form) return;
    const quote = document.getElementById('quote-text');
    const author = document.getElementById('quote-author');
    const date = document.getElementById('quote-date');
    const active = document.getElementById('quote-active');
    const preview = document.getElementById('quote-preview-text');
    const attribution = document.getElementById('quote-preview-attribution');
    const errorNode = document.getElementById('dashboard-quote-form-error');
    const refresh = () => {
        preview.textContent = quote.value.trim() || 'Your quotation preview will appear here.';
        attribution.textContent = `— ${author.value.trim() || 'Unknown'}, ${date.value.trim() || 'Unknown'}`;
    };
    [quote, author, date].forEach(input => input.addEventListener('input', refresh));
    refresh();

    form.addEventListener('submit', async event => {
        event.preventDefault();
        errorNode.textContent = '';
        const editing = Boolean(form.dataset.id);
        try {
            const response = await fetch(editing ? `/admin/quotes/${form.dataset.id}` : '/admin/quotes', {
                method: editing ? 'PUT' : 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRF-Token': form.dataset.csrfToken,
                },
                body: JSON.stringify({
                    quote: quote.value,
                    author: author.value,
                    date: date.value,
                    is_active: active.checked,
                }),
            });
            if (!response.ok) {
                const body = await response.json().catch(() => ({}));
                throw new Error(body.detail || 'Unable to save this quote.');
            }
            window.location.assign('/admin/quotes');
        } catch (error) {
            errorNode.textContent = error.message;
        }
    });
})();
