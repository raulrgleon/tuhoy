(function () {
    "use strict";
    var controls = document.querySelector("[data-language-controls]");
    if (!controls) return;
    var status = document.querySelector("[data-language-status]");
    var buttons = controls.querySelectorAll("[data-language]");
    var originals = [];
    var generation = 0;
    var active = "es";
    var changedLinks = new Map();
    var base = "/content/media/tuhoy-i18n/";
    var skipped = "script,style,noscript,code,pre,svg,textarea,iframe,[translate='no'],[data-today-date],[data-share-status]";

    function entries() {
        var result = [];
        var walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        var node;
        while ((node = walker.nextNode())) {
            if (node.parentElement.closest(skipped)) continue;
            if (node.textContent.trim()) result.push({node: node, attr: null, value: node.textContent});
        }
        document.body.querySelectorAll("[aria-label],[placeholder],[alt]").forEach(function (el) {
            if (el.closest(skipped)) return;
            ["aria-label", "placeholder", "alt"].forEach(function (attr) {
                var value = el.getAttribute(attr);
                if (value && value.trim()) result.push({node: el, attr: attr, value: value});
            });
        });
        if (document.title.trim()) result.push({node: document.querySelector("title"), attr: null, value: document.title});
        return result;
    }

    function write(entry, value) {
        if (entry.attr) entry.node.setAttribute(entry.attr, value);
        else entry.node.textContent = value;
    }

    function date(language) {
        var el = document.querySelector("[data-today-date]");
        if (el && window.Intl) el.textContent = new Intl.DateTimeFormat(language === "en" ? "en-US" : "es-ES", {
            weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "America/New_York"
        }).format(new Date());
    }

    function setLanguage(language) {
        active = language;
        document.documentElement.lang = language;
        buttons.forEach(function (button) {
            button.setAttribute("aria-pressed", String(button.dataset.language === language));
        });
        date(language);
        try { localStorage.setItem("tuhoy-language", language); } catch (_) {}
        // Preserve pagination and other query parameters, but never copy login fragments.
        var url = new URL(window.location.href);
        if (language === "en") url.searchParams.set("lang", "en");
        else url.searchParams.delete("lang");
        window.history.replaceState(null, "", url.pathname + url.search + url.hash);
    }

    function spanish() {
        generation += 1;
        originals.forEach(function (entry) { write(entry, entry.value); });
        originals = [];
        changedLinks.forEach(function (href, link) { link.setAttribute("href", href); });
        changedLinks.clear();
        setLanguage("es");
        status.textContent = "";
    }

    async function english() {
        if (active === "en") return;
        var request = ++generation;
        status.textContent = "Cargando traducción…";
        try {
            var response = await fetch(base + "index.json", {credentials: "omit", cache: "no-store"});
            if (!response.ok) throw new Error("index");
            var index = await response.json();
            var file = index.pages && index.pages[window.location.pathname];
            if (!/^[a-f0-9]{64}\.json$/.test(file || "")) throw new Error("missing");
            response = await fetch(base + file, {credentials: "omit"});
            if (!response.ok) throw new Error("translation");
            var data = await response.json();
            if (request !== generation) return;
            var source = entries();
            // A changed article or newly published headline must never mix languages.
            if (!data.strings || source.some(function (entry) {
                var key = entry.value.trim();
                return !Object.prototype.hasOwnProperty.call(data.strings, key) || typeof data.strings[key] !== "string";
            })) throw new Error("stale");
            originals = source;
            source.forEach(function (entry) {
                write(entry, entry.value.replace(entry.value.trim(), function () { return data.strings[entry.value.trim()]; }));
            });
            setLanguage("en");
            status.textContent = "Automatic translation · Español is the original.";
        } catch (_) {
            if (request !== generation) return;
            status.textContent = "Traducción aún no disponible. Puedes seguir leyendo en español. / English translation is not available yet.";
        }
    }

    buttons.forEach(function (button) {
        button.addEventListener("click", function () {
            if (button.dataset.language === "es") spanish();
            else english();
        });
    });
    // Keep language while following public links, without rewriting account or external links.
    document.addEventListener("click", function (event) {
        var link = event.target.closest && event.target.closest("a[href]");
        if (active !== "en" || !link || link.hasAttribute("data-portal") || link.hasAttribute("download")) return;
        var url = new URL(link.href, window.location.href);
        if (url.origin !== window.location.origin || url.hash || /^\/(ghost|members|content|rss|api)(\/|$)/.test(url.pathname)) return;
        if (!changedLinks.has(link)) changedLinks.set(link, link.getAttribute("href"));
        url.searchParams.set("lang", "en");
        link.href = url.href;
    });
    window.addEventListener("tuhoy:share-status", function (event) {
        if (active === "en" && event.detail) event.detail.textContent = "Link copied";
    });
    var requested = new URL(window.location.href).searchParams.get("lang");
    if (!requested) { try { requested = localStorage.getItem("tuhoy-language"); } catch (_) {} }
    if (requested === "en") english();
})();
