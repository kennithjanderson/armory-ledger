(() => {
    'use strict';
    const section = document.getElementById('dashboard-quote');
    if (!section || section.dataset.preference !== 'automatic') return;
    const quoteNode = document.getElementById('dashboard-quote-copy');
    const attributionNode = document.getElementById('dashboard-quote-attribution');
    let quotes = [];
    let timer = null;
    let transitionTimer = null;

    function show(quote, animate = true) {
        if (!quoteNode || !attributionNode) return;
        const apply = () => {
            quoteNode.textContent = quote.quote;
            attributionNode.textContent = `— ${quote.author || 'Unknown'}, ${quote.date || 'Unknown'}`;
            section.dataset.currentQuote = quote.id;
            section.classList.remove('is-fading');
            transitionTimer = null;
        };
        if (!animate || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            apply();
            return;
        }
        section.classList.add('is-fading');
        transitionTimer = window.setTimeout(apply, 180);
    }

    function rotate() {
        const alternatives = quotes.filter(item => item.id !== section.dataset.currentQuote);
        if (alternatives.length) {
            show(alternatives[Math.floor(Math.random() * alternatives.length)]);
        }
    }

    function stop() {
        if (timer !== null) window.clearInterval(timer);
        timer = null;
    }

    function start() {
        stop();
        if (!document.hidden && quotes.length > 1) timer = window.setInterval(rotate, 60000);
    }

    function visibilityChanged() {
        if (document.hidden) stop();
        else start();
    }

    const initialData = document.getElementById('dashboard-quotes-data');
    try {
        if (initialData) quotes = JSON.parse(initialData.textContent || '[]');
    } catch (_) {
        quotes = [];
    }

    fetch('/api/dashboard/quotes', {headers: {'Accept': 'application/json'}})
        .then(response => response.ok ? response.json() : Promise.reject(new Error('Quote feed unavailable')))
        .then(data => {
            if (Array.isArray(data.quotes)) quotes = data.quotes;
            if (!quotes.length) {
                section.remove();
                return;
            }
            start();
        })
        .catch(() => {
            /* The server-rendered initial quote remains visible if retrieval fails. */
            start();
        });

    document.addEventListener('visibilitychange', visibilityChanged);
    window.addEventListener('pagehide', () => {
        stop();
        if (transitionTimer !== null) window.clearTimeout(transitionTimer);
        document.removeEventListener('visibilitychange', visibilityChanged);
    }, {once: true});
})();
