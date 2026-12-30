// Make wide tables, display equations and code examples accessible by keyboard.
document.addEventListener('DOMContentLoaded', function() {
    // Rich notes start inside inert templates. Mount them even when KaTeX is unavailable.
    if (typeof initializeInlinePopovers === 'function') initializeInlinePopovers();

    var language = document.documentElement.lang.toLowerCase();
    var tableLabel = 'Scrollable table';
    var equationLabel = 'Scrollable equation';
    var codeLabel = 'Scrollable code example';
    var instruction = '. Use the Left and Right Arrow keys to scroll.';
    if (language.indexOf('zh') === 0) {
        tableLabel = '可横向滚动的表格';
        equationLabel = '可横向滚动的公式';
        codeLabel = '可横向滚动的代码示例';
        instruction = '。使用左右方向键滚动。';
    } else if (language.indexOf('ja') === 0) {
        tableLabel = '横にスクロールできる表';
        equationLabel = '横にスクロールできる数式';
        codeLabel = '横にスクロールできるコード例';
        instruction = '。左右の矢印キーでスクロールします。';
    }

    var wrappers = [];

    // A quick key tap can be missed by native scrolling in WebKit. Move one step
    // only when the scroll area itself has focus. Leave controls and shortcuts alone.
    function scrollWithArrows(event) {
        var area = event.currentTarget;
        if (event.target !== area || area.tabIndex !== 0 || event.defaultPrevented ||
            event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
        if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
        event.preventDefault();
        area.scrollLeft += event.key === 'ArrowLeft' ? -40 : 40;
    }

    // Keep accessible names distinct and stable when a reader resizes or filters.
    function register(area, label, index, items, table) {
        if (items.length > 1) label += ' ' + (index + 1);
        area.addEventListener('keydown', scrollWithArrows);
        wrappers.push({ element: area, label: label + instruction, table: table });
    }

    document.querySelectorAll('#content table, .inline_expandable-content table').forEach(function(table, index, items) {
        // Keep native table markup and leave embedded Gists to manage their own tables.
        if (table.closest('.gist') || table.parentElement.classList.contains('table-scroll')) return;
        var wrapper = document.createElement('div');
        wrapper.className = 'table-scroll';
        var caption = table.caption ? table.caption.textContent.trim() : '';
        table.parentNode.insertBefore(wrapper, table);
        wrapper.appendChild(table);
        register(wrapper, caption ? caption + '. ' + tableLabel : tableLabel, index, items, table);
    });

    // KaTeX already supplies the scrolling box. Preserve its MathML and inline math.
    document.querySelectorAll('#content .katex-display, .inline_expandable-content .katex-display').forEach(function(display, index, items) {
        register(display, equationLabel, index, items);
    });

    // The existing pre element is the scrolling box. Leave custom controls alone.
    document.querySelectorAll('#content pre, .inline_expandable-content pre').forEach(function(pre, index, items) {
        if (pre.closest('.gist') || pre.matches('[tabindex], [role], [aria-label], [aria-labelledby]')) return;
        register(pre, codeLabel, index, items);
    });

    function updateScrollability() {
        wrappers.forEach(function(item) {
            var wrapper = item.element;
            // Native closed details can retain a measurable width even while hiding their contents.
            // Only visible, overflowing items need a tab stop.
            var overflowing = !wrapper.closest('details:not([open])') && wrapper.clientWidth > 0 &&
                wrapper.scrollWidth > wrapper.clientWidth + 1;
            if (overflowing) {
                wrapper.setAttribute('tabindex', '0');
                // Long tutorials can contain many examples. Avoid adding a landmark for each one.
                wrapper.setAttribute('role', wrapper.tagName === 'PRE' ? 'group' : 'region');
                wrapper.setAttribute('aria-label', item.label);
            } else {
                wrapper.removeAttribute('tabindex');
                wrapper.removeAttribute('role');
                wrapper.removeAttribute('aria-label');
            }
        });
    }

    if (!wrappers.length) return;
    updateScrollability();

    // Recheck when a column changes width or a hidden disclosure opens.
    if (typeof ResizeObserver !== 'undefined') {
        var observer = new ResizeObserver(updateScrollability);
        wrappers.forEach(function(item) {
            observer.observe(item.element);
            if (item.table) observer.observe(item.table);
        });
    } else {
        // Older browsers can still refresh after mouse/keyboard disclosure interactions.
        document.addEventListener('click', updateScrollability);
        document.addEventListener('keydown', function(event) {
            if (event.key === 'Enter' || event.key === ' ' || event.key === 'Escape') {
                requestAnimationFrame(updateScrollability);
            }
        });
    }
    // Native details may open/close without a size change reported by ResizeObserver.
    document.addEventListener('toggle', updateScrollability, true);
    // Publication filters hide/show content without a native disclosure toggle event.
    document.addEventListener('publicationfilterchange', updateScrollability);
    window.addEventListener('resize', updateScrollability);
    window.addEventListener('load', updateScrollability);
    // A newly opened equation can load a math font after the page is ready.
    if (document.fonts) {
        document.fonts.ready.then(updateScrollability);
        document.fonts.addEventListener('loadingdone', updateScrollability);
    }
});
