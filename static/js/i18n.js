(function () {
    function translate(root, lang) {
        var scope = root || document;
        scope.querySelectorAll("[data-id]").forEach(function (el) {
            var value = el.getAttribute("data-" + lang);
            if (value === null) {
                value = el.getAttribute("data-id");
            }
            if (el.hasAttribute("data-i18n-html")) {
                el.innerHTML = value;
            } else {
                el.textContent = value;
            }
        });
    }

    window.GC_I18N = {
        translate: translate
    };
})();
