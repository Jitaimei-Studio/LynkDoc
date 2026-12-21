/**
 * LynkDoc client runtime.
 * Written in ES5 on purpose: no build step, no polyfills, works on old browsers.
 */
(function () {
  'use strict';

  var doc = document;
  var html = doc.documentElement;
  var CFG = window.LYNK || {};
  var APPEARANCE_KEY = 'lynkdoc-appearance';
  var NAV_OFFSET = 72;

  /* ------------------------------------------------------------------ */
  /* Helpers                                                             */
  /* ------------------------------------------------------------------ */
  function qs(selector, root) {
    return (root || doc).querySelector(selector);
  }

  function qsa(selector, root) {
    var nodes = (root || doc).querySelectorAll(selector);
    return Array.prototype.slice.call(nodes);
  }

  function on(element, type, handler) {
    if (!element) {
      return;
    }
    if (element.addEventListener) {
      element.addEventListener(type, handler, false);
    } else if (element.attachEvent) {
      element.attachEvent('on' + type, handler);
    }
  }

  function hasClass(element, name) {
    return (' ' + element.className + ' ').indexOf(' ' + name + ' ') > -1;
  }

  function addClass(element, name) {
    if (!hasClass(element, name)) {
      element.className = (element.className + ' ' + name).replace(/^\s+/, '');
    }
  }

  function removeClass(element, name) {
    element.className = (' ' + element.className + ' ')
      .replace(' ' + name + ' ', ' ')
      .replace(/^\s+|\s+$/g, '');
  }

  function toggleClass(element, name, force) {
    var shouldAdd = typeof force === 'boolean' ? force : !hasClass(element, name);
    if (shouldAdd) {
      addClass(element, name);
    } else {
      removeClass(element, name);
    }
  }

  function attr(node, name) {
    return node.getAttribute ? node.getAttribute(name) : null;
  }

  function closestWithAttr(node, name) {
    while (node && node !== doc) {
      if (node.getAttribute && node.getAttribute(name) !== null) {
        return node;
      }
      node = node.parentNode;
    }
    return null;
  }

  function closestWithClass(node, name) {
    while (node && node !== doc) {
      if (node.className && hasClass(node, name)) {
        return node;
      }
      node = node.parentNode;
    }
    return null;
  }

  function scrollTop() {
    return window.pageYOffset || doc.documentElement.scrollTop || doc.body.scrollTop || 0;
  }

  function ready(fn) {
    if (doc.readyState === 'loading') {
      on(doc, 'DOMContentLoaded', fn);
    } else {
      fn();
    }
  }

  function setText(element, text) {
    while (element.firstChild) {
      element.removeChild(element.firstChild);
    }
    element.appendChild(doc.createTextNode(text));
  }

  /* ------------------------------------------------------------------ */
  /* Appearance: auto / light / dark                                     */
  /* ------------------------------------------------------------------ */
  function systemPrefersDark() {
    return !!(window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches);
  }

  function currentAppearance() {
    var mode = attr(html, 'data-appearance');
    return mode === 'light' || mode === 'dark' ? mode : 'auto';
  }

  function paint(mode) {
    var dark = mode === 'dark' || (mode === 'auto' && systemPrefersDark());
    html.className = dark ? 'dark' : 'light';
    html.style.colorScheme = dark ? 'dark' : 'light';
  }

  function applyAppearance(mode) {
    if (mode !== 'auto' && mode !== 'light' && mode !== 'dark') {
      mode = 'auto';
    }
    html.setAttribute('data-appearance', mode);
    paint(mode);
    // Diagrams carry their own colours, so redraw them for the new theme.
    renderMermaid(true);
    try {
      localStorage.setItem(APPEARANCE_KEY, mode);
    } catch (error) {
      /* private mode: ignore */
    }
  }

  function initAppearance() {
    qsa('[data-appearance-set]').forEach(function (button) {
      on(button, 'click', function () {
        applyAppearance(attr(button, 'data-appearance-set'));
        closeDropdowns();
      });
    });

    // Keep "auto" in sync when the operating system switches at runtime.
    if (window.matchMedia) {
      var query = window.matchMedia('(prefers-color-scheme: dark)');
      var listener = function () {
        if (currentAppearance() === 'auto') {
          paint('auto');
          renderMermaid(true);
        }
      };
      if (query.addEventListener) {
        query.addEventListener('change', listener);
      } else if (query.addListener) {
        query.addListener(listener);
      }
    }
  }

  /* ------------------------------------------------------------------ */
  /* Math: the KaTeX runtime is bundled locally                          */
  /* ------------------------------------------------------------------ */
  function initMath() {
    var nodes = qsa('.vp-math');
    var katex = window.katex;
    if (!nodes.length || !katex || typeof katex.render !== 'function') {
      return;
    }
    nodes.forEach(function (node) {
      var tex = attr(node, 'data-tex');
      if (!tex) {
        return;
      }
      var display = hasClass(node, 'vp-math-display');
      try {
        katex.render(tex, node, {
          displayMode: display,
          throwOnError: false,
          strict: 'ignore',
          trust: false
        });
        addClass(node, 'is-rendered');
      } catch (error) {
        addClass(node, 'is-error');
      }
    });
  }

  /* ------------------------------------------------------------------ */
  /* Mermaid diagrams: bundled runtime, redrawn when the theme changes   */
  /* ------------------------------------------------------------------ */
  var mermaidCounter = 0;

  function mermaidTheme() {
    return hasClass(html, 'dark') ? 'dark' : 'default';
  }

  function mermaidErrorText() {
    var ui = (CFG && CFG.ui) || {};
    return ui.mermaidError || 'Diagram could not be rendered';
  }

  function showMermaidError(node, error) {
    var message = mermaidErrorText();
    if (error && error.message) {
      message = message + ': ' + error.message;
    }
    var existing = qs('.vp-mermaid-error', node);
    if (existing && existing.parentNode) {
      existing.parentNode.removeChild(existing);
    }
    var box = doc.createElement('div');
    box.className = 'vp-mermaid-error';
    box.appendChild(doc.createTextNode(message));
    node.appendChild(box);
    addClass(node, 'is-error');
  }

  function renderMermaid(force) {
    var nodes = qsa('.vp-mermaid');
    var mermaid = window.mermaid;
    if (!nodes.length || !mermaid || typeof mermaid.render !== 'function') {
      return;
    }
    var theme = mermaidTheme();
    try {
      mermaid.initialize({
        startOnLoad: false,
        theme: theme,
        securityLevel: 'strict',
        suppressErrorRendering: true
      });
    } catch (error) {
      /* older Mermaid builds may not know every option */
    }
    nodes.forEach(function (node) {
      var source = attr(node, 'data-mermaid-src');
      if (!source) {
        return;
      }
      if (!force && hasClass(node, 'is-rendered') &&
          attr(node, 'data-mermaid-theme') === theme) {
        return;
      }
      node.setAttribute('data-mermaid-theme', theme);
      mermaidCounter += 1;
      var result;
      try {
        result = mermaid.render('lynk-mermaid-' + mermaidCounter, source);
      } catch (error) {
        showMermaidError(node, error);
        return;
      }

      function done(svg) {
        // A newer theme may have been requested while this one rendered.
        if (mermaidTheme() !== theme) {
          return;
        }
        var oldError = qs('.vp-mermaid-error', node);
        if (oldError && oldError.parentNode) {
          oldError.parentNode.removeChild(oldError);
        }
        removeClass(node, 'is-error');
        node.innerHTML = svg;
        addClass(node, 'is-rendered');
      }

      function fail(error) {
        showMermaidError(node, error);
      }

      if (result && typeof result.then === 'function') {
        result.then(function (output) {
          done(output && output.svg ? output.svg : String(output));
        })['catch'](fail);
      } else if (result && result.svg) {
        done(result.svg);
      } else if (typeof result === 'string') {
        done(result);
      }
    });
  }

  function initMermaid() {
    if (qsa('.vp-mermaid').length) {
      renderMermaid(true);
    }
  }

  /* ------------------------------------------------------------------ */
  /* Header offset (row one + row two)                                   */
  /* ------------------------------------------------------------------ */
  function headerOffset() {
    var height = 0;
    var header = qs('.vp-header');
    var local = qs('.vp-local-nav');
    if (header) {
      height += header.offsetHeight;
    }
    if (local) {
      // Hidden on wide screens (display: none) this reports 0.
      height += local.offsetHeight;
    }
    return height ? height + 8 : NAV_OFFSET;
  }

  /* ------------------------------------------------------------------ */
  /* Visible viewport height                                             */
  /* Mobile browser toolbars make 100vh taller than what the reader sees; */
  /* the real height is published as --vp-vh for the outline popup.      */
  /* ------------------------------------------------------------------ */
  function updateViewportHeight() {
    var height = window.innerHeight || doc.documentElement.clientHeight;
    if (height && html.style && html.style.setProperty) {
      html.style.setProperty('--vp-vh', height + 'px');
    }
  }

  function initViewportHeight() {
    updateViewportHeight();
    on(window, 'resize', updateViewportHeight);
    on(window, 'orientationchange', function () {
      setTimeout(updateViewportHeight, 150);
    });
    if (window.visualViewport && window.visualViewport.addEventListener) {
      window.visualViewport.addEventListener('resize', updateViewportHeight);
    }
  }

  /* ------------------------------------------------------------------ */
  /* Dropdown menus                                                      */
  /* ------------------------------------------------------------------ */
  function closeDropdowns(except) {
    qsa('[data-dropdown].is-open').forEach(function (wrapper) {
      if (wrapper === except) {
        return;
      }
      removeClass(wrapper, 'is-open');
      var trigger = qs('button', wrapper);
      if (trigger) {
        trigger.setAttribute('aria-expanded', 'false');
      }
    });
  }

  function initDropdowns() {
    qsa('[data-dropdown]').forEach(function (wrapper) {
      var trigger = qs('button', wrapper);
      if (!trigger) {
        return;
      }
      on(trigger, 'click', function (event) {
        event.preventDefault();
        event.stopPropagation();
        var willOpen = !hasClass(wrapper, 'is-open');
        closeDropdowns();
        if (willOpen) {
          addClass(wrapper, 'is-open');
          trigger.setAttribute('aria-expanded', 'true');
        }
      });
    });

    // A click anywhere outside a dropdown closes every open menu.
    on(doc, 'click', function (event) {
      if (!closestWithAttr(event.target, 'data-dropdown')) {
        closeDropdowns();
      }
    });

    on(doc, 'keydown', function (event) {
      if (event.keyCode === 27) {
        closeDropdowns();
      }
    });
  }

  /* ------------------------------------------------------------------ */
  /* Mobile drawers (navigation + sidebar)                               */
  /* ------------------------------------------------------------------ */
  function initDrawers() {
    var openName = null;

    function close() {
      qsa('.vp-drawer.is-open').forEach(function (drawer) {
        removeClass(drawer, 'is-open');
        drawer.setAttribute('aria-hidden', 'true');
      });
      qsa('[data-drawer]').forEach(function (button) {
        button.setAttribute('aria-expanded', 'false');
      });
      removeClass(doc.body, 'drawer-open');
      openName = null;
    }

    function open(name) {
      var drawer = doc.getElementById('vp-drawer-' + name);
      if (!drawer) {
        return;
      }
      close();
      addClass(drawer, 'is-open');
      drawer.setAttribute('aria-hidden', 'false');
      addClass(doc.body, 'drawer-open');
      qsa('[data-drawer="' + name + '"]').forEach(function (button) {
        button.setAttribute('aria-expanded', 'true');
      });
      var panel = qs('.vp-drawer-panel', drawer);
      if (panel) {
        panel.scrollTop = 0;
      }
      openName = name;
    }

    qsa('[data-drawer]').forEach(function (button) {
      on(button, 'click', function (event) {
        event.preventDefault();
        event.stopPropagation();
        var name = attr(button, 'data-drawer');
        if (openName === name) {
          close();
        } else {
          open(name);
        }
      });
    });

    // Backdrop and the empty area next to the panel both close the drawer.
    qsa('[data-drawer-close]').forEach(function (node) {
      on(node, 'click', close);
    });
    qsa('.vp-drawer').forEach(function (drawer) {
      on(drawer, 'click', function (event) {
        // Clicking the dimmed area, the panel background or the empty space
        // below the menu items all close the drawer.
        var target = event.target;
        if (target === drawer ||
            hasClass(target, 'vp-drawer-panel') ||
            hasClass(target, 'vp-drawer-content') ||
            hasClass(target, 'vp-nav-drawer')) {
          close();
        }
      });
      qsa('a', drawer).forEach(function (link) {
        on(link, 'click', function () {
          setTimeout(close, 0);
        });
      });
    });

    // Accordions animate their real height so both directions are smooth.
    qsa('[data-accordion] > .vp-nav-drawer-toggle').forEach(function (button) {
      on(button, 'click', function () {
        var body = button.nextElementSibling;
        if (!body) {
          return;
        }
        var expanded = attr(button, 'aria-expanded') === 'true';
        var target = body.scrollHeight;
        if (expanded) {
          body.style.height = target + 'px';
          if (body.offsetHeight) {
            body.style.height = '0px';
          }
          button.setAttribute('aria-expanded', 'false');
          setTimeout(function () {
            if (attr(button, 'aria-expanded') === 'false') {
              body.style.height = '0px';
            }
          }, 320);
        } else {
          body.style.height = target + 'px';
          button.setAttribute('aria-expanded', 'true');
          setTimeout(function () {
            if (attr(button, 'aria-expanded') === 'true') {
              body.style.height = 'auto';
            }
          }, 320);
        }
      });
    });

    on(doc, 'keydown', function (event) {
      if (event.keyCode === 27) {
        close();
      }
    });

    on(window, 'pageshow', close);

    // A drawer makes no sense once the desktop layout is back.
    on(window, 'resize', function () {
      if (window.innerWidth >= 960 && openName) {
        close();
      }
    });
  }

  /* ------------------------------------------------------------------ */
  /* Outline popup (row two)                                             */
  /* ------------------------------------------------------------------ */
  function initOutlinePanel() {
    var toggle = qs('[data-outline-toggle]');
    var panel = qs('#vp-outline-panel');
    if (!toggle || !panel) {
      return;
    }

    function setOpen(open) {
      if (open) {
        // Re-measure: the mobile browser toolbar may have moved since load.
        updateViewportHeight();
      }
      toggleClass(doc.body, 'outline-open', open);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      panel.setAttribute('aria-hidden', open ? 'false' : 'true');
    }

    on(toggle, 'click', function (event) {
      event.preventDefault();
      event.stopPropagation();
      setOpen(!hasClass(doc.body, 'outline-open'));
    });

    // Clicking outside the panel closes it.
    on(doc, 'click', function (event) {
      if (!hasClass(doc.body, 'outline-open')) {
        return;
      }
      if (closestWithClass(event.target, 'vp-outline-panel') ||
          closestWithClass(event.target, 'vp-local-outline')) {
        return;
      }
      setOpen(false);
    });

    // A click on a link navigates, a click on any empty part closes the panel.
    on(panel, 'click', function (event) {
      var link = closestWithClass(event.target, 'vp-outline-link');
      if (link) {
        setOpen(false);
      } else if (!closestWithClass(event.target, 'vp-outline-actions')) {
        setOpen(false);
      }
    });

    on(doc, 'keydown', function (event) {
      if (event.keyCode === 27) {
        setOpen(false);
      }
    });
  }

  /* ------------------------------------------------------------------ */
  /* Collapsible sidebar groups                                          */
  /* ------------------------------------------------------------------ */
  function initCollapse() {
    qsa('[data-collapse]').forEach(function (button) {
      on(button, 'click', function () {
        var expanded = attr(button, 'aria-expanded') === 'true';
        button.setAttribute('aria-expanded', expanded ? 'false' : 'true');
      });
    });
  }

  /* ------------------------------------------------------------------ */
  /* Code blocks: copy + tabbed code groups                              */
  /* ------------------------------------------------------------------ */
  function legacyCopy(text) {
    var area = doc.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.top = '-1000px';
    area.style.opacity = '0';
    doc.body.appendChild(area);
    area.select();
    try {
      doc.execCommand('copy');
    } catch (error) {
      /* nothing else we can do */
    }
    doc.body.removeChild(area);
  }

  function copyText(text, done) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, function () {
        legacyCopy(text);
        done();
      });
      return;
    }
    legacyCopy(text);
    done();
  }

  function initCode() {
    on(doc, 'click', function (event) {
      var button = closestWithClass(event.target, 'vp-code-copy');
      if (!button) {
        return;
      }
      var block = closestWithClass(button, 'vp-code');
      var code = block ? qs('pre code', block) : null;
      if (!code) {
        return;
      }
      var lines = code.querySelectorAll('.line');
      var text = '';
      if (lines.length) {
        for (var index = 0; index < lines.length; index += 1) {
          text += (index ? '\n' : '') + (lines[index].textContent || '');
        }
      } else {
        text = code.textContent || code.innerText || '';
      }
      copyText(text, function () {
        addClass(button, 'is-copied');
        setTimeout(function () {
          removeClass(button, 'is-copied');
        }, 1600);
      });
    });

    on(doc, 'click', function (event) {
      var tab = closestWithClass(event.target, 'vp-code-tab');
      if (!tab) {
        return;
      }
      var group = closestWithClass(tab, 'vp-code-group');
      if (!group) {
        return;
      }
      var index = attr(tab, 'data-index');
      qsa('.vp-code-tab', group).forEach(function (node) {
        var active = node === tab;
        toggleClass(node, 'active', active);
        node.setAttribute('aria-selected', active ? 'true' : 'false');
      });
      qsa('.vp-code-panel', group).forEach(function (node) {
        toggleClass(node, 'active', attr(node, 'data-index') === index);
      });
    });
  }

  /* ------------------------------------------------------------------ */
  /* Outline scroll spy                                                  */
  /* ------------------------------------------------------------------ */
  function initOutline() {
    var links = qsa('.vp-outline-link');
    if (!links.length) {
      return;
    }

    // Collect the heading ids once (the outline lists share the same ids).
    var ids = [];
    var seen = {};
    links.forEach(function (link) {
      var hash = attr(link, 'href') || '';
      if (hash.charAt(0) !== '#') {
        return;
      }
      var id = hash.slice(1);
      if (seen[id]) {
        return;
      }
      seen[id] = true;
      ids.push(id);
    });

    var targets = [];
    ids.forEach(function (id) {
      var element = null;
      try {
        element = doc.getElementById(decodeURIComponent(id));
      } catch (error) {
        element = doc.getElementById(id);
      }
      if (element) {
        targets.push({ id: id, element: element });
      }
    });
    if (!targets.length) {
      return;
    }

    var currentId = null;
    var scheduled = false;

    function setActive(id) {
      if (id === currentId) {
        return;
      }
      currentId = id;
      qsa('.vp-outline-link.is-active').forEach(function (link) {
        removeClass(link, 'is-active');
      });
      // Highlight every copy of the outline (the right aside and the popup).
      qsa('.vp-outline-link').forEach(function (link) {
        if (attr(link, 'href') === '#' + id) {
          addClass(link, 'is-active');
        }
      });
    }

    function update() {
      scheduled = false;
      var position = scrollTop() + headerOffset() + 16;
      var active = targets[0];
      for (var index = 0; index < targets.length; index += 1) {
        var top = targets[index].element.getBoundingClientRect().top + scrollTop();
        if (top <= position) {
          active = targets[index];
        } else {
          break;
        }
      }
      // At the very bottom the last heading may never reach the top line.
      if (window.innerHeight + scrollTop() >= document.documentElement.scrollHeight - 2) {
        active = targets[targets.length - 1];
      }
      setActive(active.id);
    }

    function schedule() {
      if (scheduled) {
        return;
      }
      scheduled = true;
      if (window.requestAnimationFrame) {
        window.requestAnimationFrame(update);
      } else {
        setTimeout(update, 60);
      }
    }

    on(window, 'scroll', schedule);
    on(window, 'resize', schedule);
    update();
  }

  /* ------------------------------------------------------------------ */
  /* Anchors                                                             */
  /* ------------------------------------------------------------------ */
  function scrollToElement(element) {
    var top = element.getBoundingClientRect().top + scrollTop() - headerOffset();
    if (top < 0) {
      top = 0;
    }
    if ('scrollBehavior' in html.style) {
      window.scrollTo({ top: top, behavior: 'smooth' });
    } else {
      window.scrollTo(0, top);
    }
  }

  function initAnchors() {
    on(doc, 'click', function (event) {
      var link = closestWithClass(event.target, 'header-anchor');
      if (!link) {
        link = event.target;
        while (link && link.tagName !== 'A') {
          link = link.parentNode;
        }
      }
      if (!link || !link.getAttribute) {
        return;
      }
      var href = attr(link, 'href') || '';
      if (href.charAt(0) !== '#' || href.length < 2) {
        return;
      }
      var element = doc.getElementById(href.slice(1));
      if (!element) {
        return;
      }
      event.preventDefault();
      scrollToElement(element);
      if (history.replaceState) {
        history.replaceState(null, '', href);
      }
    });

    // Deep links need to be re-aligned after fonts/images settle.
    if (location.hash.length > 1) {
      var target = doc.getElementById(location.hash.slice(1));
      if (target) {
        setTimeout(function () {
          scrollToElement(target);
        }, 60);
      }
    }
  }

  /* ------------------------------------------------------------------ */
  /* Local search                                                        */
  /* ------------------------------------------------------------------ */
  function initSearch() {
    var modal = qs('#vp-search');
    if (!modal || !CFG.search) {
      return;
    }

    var input = qs('.vp-search-input', modal);
    var list = qs('.vp-search-results', modal);
    var empty = qs('.vp-search-empty', modal);
    var entries = null;
    var loading = false;
    var activeIndex = -1;
    var nodes = [];

    function open() {
      addClass(modal, 'is-open');
      modal.setAttribute('aria-hidden', 'false');
      if (input) {
        input.value = '';
        // The dialog is still fading in, so focus has to wait one tick.
        setTimeout(function () {
          try {
            input.focus();
          } catch (error) {
            /* ignore */
          }
        }, 30);
      }
      render('');
      load();
    }

    function close() {
      removeClass(modal, 'is-open');
      modal.setAttribute('aria-hidden', 'true');
    }

    function load() {
      if (entries !== null || loading) {
        return;
      }
      loading = true;
      var request = new XMLHttpRequest();
      request.open('GET', CFG.indexUrl, true);
      request.onreadystatechange = function () {
        if (request.readyState !== 4) {
          return;
        }
        loading = false;
        if (request.status >= 200 && request.status < 300) {
          try {
            entries = JSON.parse(request.responseText) || [];
          } catch (error) {
            entries = [];
          }
        } else {
          entries = [];
        }
        render(input ? input.value : '');
      };
      try {
        request.send(null);
      } catch (error) {
        loading = false;
        entries = [];
      }
    }

    function highlight(text, query) {
      var fragment = doc.createDocumentFragment();
      if (!query) {
        fragment.appendChild(doc.createTextNode(text));
        return fragment;
      }
      var lower = text.toLowerCase();
      var index = lower.indexOf(query);
      if (index < 0) {
        fragment.appendChild(doc.createTextNode(text));
        return fragment;
      }
      fragment.appendChild(doc.createTextNode(text.slice(0, index)));
      var mark = doc.createElement('mark');
      mark.appendChild(doc.createTextNode(text.slice(index, index + query.length)));
      fragment.appendChild(mark);
      fragment.appendChild(doc.createTextNode(text.slice(index + query.length)));
      return fragment;
    }

    function snippet(text, query) {
      if (!text) {
        return '';
      }
      var lower = text.toLowerCase();
      var index = query ? lower.indexOf(query) : -1;
      if (index < 0) {
        return text.slice(0, 120);
      }
      var start = Math.max(0, index - 40);
      return (start > 0 ? '…' : '') + text.slice(start, start + 120);
    }

    function render(query) {
      if (!list) {
        return;
      }
      while (list.firstChild) {
        list.removeChild(list.firstChild);
      }
      nodes = [];
      activeIndex = -1;

      var tokens = query.toLowerCase().split(/\s+/);
      var matched = [];
      var source = entries || [];

      for (var index = 0; index < source.length && matched.length < 40; index += 1) {
        var entry = source[index];
        var haystack = ((entry.t || '') + ' ' + (entry.h || '') + ' ' + (entry.x || '')).toLowerCase();
        var score = 0;
        var all = true;
        for (var tokenIndex = 0; tokenIndex < tokens.length; tokenIndex += 1) {
          var token = tokens[tokenIndex];
          if (!token) {
            continue;
          }
          var position = haystack.indexOf(token);
          if (position < 0) {
            all = false;
            break;
          }
          if ((entry.t || '').toLowerCase().indexOf(token) > -1) {
            score += 4;
          } else if ((entry.h || '').toLowerCase().indexOf(token) > -1) {
            score += 2;
          }
          score += 1;
        }
        if (!all) {
          continue;
        }
        entry._score = score;
        matched.push(entry);
      }

      matched.sort(function (a, b) {
        return b._score - a._score;
      });
      matched = matched.slice(0, 12);

      if (!query && !matched.length) {
        if (empty) {
          setText(empty, CFG.ui.searchHint || '');
          addClass(empty, 'is-visible');
        }
        return;
      }

      if (!matched.length) {
        if (empty) {
          setText(empty, CFG.ui.searchEmpty || 'No results');
          addClass(empty, 'is-visible');
        }
        return;
      }
      if (empty) {
        removeClass(empty, 'is-visible');
      }

      var primary = query.toLowerCase().split(/\s+/)[0] || '';

      matched.forEach(function (entry, position) {
        var item = doc.createElement('li');
        var link = doc.createElement('a');
        link.className = 'vp-search-result';
        link.setAttribute('href', CFG.base + entry.u);
        if (entry.h) {
          link.setAttribute('title', entry.h);
        }

        var title = doc.createElement('span');
        title.className = 'vp-search-result-title';
        title.appendChild(highlight(entry.t || '', primary));
        if (entry.h) {
          var separator = doc.createTextNode(' › ');
          title.appendChild(separator);
          var heading = doc.createElement('span');
          heading.appendChild(highlight(entry.h, primary));
          title.appendChild(heading);
        }
        link.appendChild(title);

        var path = doc.createElement('span');
        path.className = 'vp-search-result-path';
        path.appendChild(doc.createTextNode(entry.u.replace(/\.html$/, '').replace(/\/index$/, '/') || '/'));
        link.appendChild(path);

        var text = snippet(entry.x || '', primary);
        if (text) {
          var preview = doc.createElement('span');
          preview.className = 'vp-search-result-text';
          preview.appendChild(doc.createTextNode(text));
          link.appendChild(preview);
        }

        item.appendChild(link);
        list.appendChild(item);
        nodes.push(link);

        on(link, 'mouseenter', function () {
          setActive(position);
        });
      });
    }

    function setActive(index) {
      if (activeIndex > -1 && nodes[activeIndex]) {
        removeClass(nodes[activeIndex], 'is-active');
      }
      activeIndex = index;
      if (index > -1 && nodes[index]) {
        addClass(nodes[index], 'is-active');
        if (nodes[index].scrollIntoView) {
          nodes[index].scrollIntoView({ block: 'nearest' });
        }
      }
    }

    qsa('[data-search-open]').forEach(function (button) {
      on(button, 'click', function (event) {
        event.preventDefault();
        open();
      });
    });

    qsa('[data-search-close]', modal).forEach(function (node) {
      on(node, 'click', close);
    });

    if (input) {
      on(input, 'input', function () {
        render(input.value);
      });
      on(input, 'keydown', function (event) {
        if (event.keyCode === 40) {
          event.preventDefault();
          setActive(Math.min(activeIndex + 1, nodes.length - 1));
        } else if (event.keyCode === 38) {
          event.preventDefault();
          setActive(Math.max(activeIndex - 1, 0));
        } else if (event.keyCode === 13) {
          if (activeIndex > -1 && nodes[activeIndex]) {
            event.preventDefault();
            window.location.href = nodes[activeIndex].getAttribute('href');
          }
        } else if (event.keyCode === 27) {
          close();
        }
      });
    }

    on(doc, 'keydown', function (event) {
      if (event.keyCode === 27 && hasClass(modal, 'is-open')) {
        close();
        return;
      }
      var key = event.key || '';
      var isShortcut = (event.ctrlKey || event.metaKey) && (key === 'k' || key === 'K' || event.keyCode === 75);
      var isSlash = key === '/' && !event.ctrlKey && !event.metaKey;
      if (isShortcut) {
        event.preventDefault();
        open();
        return;
      }
      if (isSlash) {
        var tag = (event.target && event.target.tagName) || '';
        if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') {
          return;
        }
        if (event.target && event.target.isContentEditable) {
          return;
        }
        event.preventDefault();
        open();
      }
    });

    on(modal, 'click', function (event) {
      if (event.target === modal || hasClass(event.target, 'vp-search-backdrop')) {
        close();
      }
    });
  }

  /* ------------------------------------------------------------------ */
  ready(function () {
    initViewportHeight();
    initAppearance();
    initMath();
    initMermaid();
    initDropdowns();
    initDrawers();
    initOutlinePanel();
    initCollapse();
    initCode();
    initOutline();
    initAnchors();
    initSearch();
  });
})();
