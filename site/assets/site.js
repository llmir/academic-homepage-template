(() => {
  const publicationView = document.querySelector('[data-publication-view]');
  const themeBar = document.querySelector('[data-publication-themes]');
  if (publicationView || themeBar) {
    const buttons = publicationView ? [...publicationView.querySelectorAll('[data-publication-mode]')] : [];
    const themeButtons = themeBar ? [...themeBar.querySelectorAll('[data-theme-mode]')] : [];
    const groups = [...document.querySelectorAll('.publications .pub-group')];
    let showAll = !publicationView || new URLSearchParams(location.search).get('pubs') === 'all';
    let activeTheme = 'all';

    function updatePublications() {
      for (const group of groups) {
        let visible = false;
        for (const row of group.querySelectorAll('.pub-row')) {
          const modeMatch = showAll || row.hasAttribute('data-representative');
          const themes = (row.dataset.themes || '').split(/\s+/).filter(Boolean);
          const themeMatch = activeTheme === 'all' || themes.includes(activeTheme);
          row.hidden = !(modeMatch && themeMatch);
          visible ||= !row.hidden;
        }
        group.hidden = !visible;
      }
      for (const button of buttons) {
        button.setAttribute('aria-pressed', String((button.dataset.publicationMode === 'all') === showAll));
      }
      for (const button of themeButtons) {
        button.setAttribute('aria-pressed', String(button.dataset.themeMode === activeTheme));
      }
      if (!publicationView || location.protocol === 'file:') return;
      const url = new URL(location.href);
      if (showAll) url.searchParams.set('pubs', 'all');
      else {
        url.searchParams.delete('pubs');
        if (document.getElementById(url.hash.slice(1))?.hidden) url.hash = 'Publications';
      }
      if (url.href !== location.href) history.replaceState(null, '', url);
    }

    function revealLinkedPublication() {
      const paper = document.getElementById(location.hash.slice(1));
      if (paper?.matches('.publications .pub-row')) {
        const themes = (paper.dataset.themes || '').split(/\s+/).filter(Boolean);
        const reveal = (!paper.hasAttribute('data-representative') && !showAll)
          || (activeTheme !== 'all' && !themes.includes(activeTheme));
        if (!paper.hasAttribute('data-representative') && !showAll) showAll = true;
        if (activeTheme !== 'all' && !themes.includes(activeTheme)) activeTheme = 'all';
        updatePublications();
        if (reveal) paper.scrollIntoView({ behavior: 'instant' });
      } else {
        updatePublications();
      }
    }

    for (const button of buttons) {
      button.addEventListener('click', () => {
        showAll = button.dataset.publicationMode === 'all';
        updatePublications();
      });
    }
    for (const button of themeButtons) {
      button.addEventListener('click', () => {
        activeTheme = button.dataset.themeMode;
        updatePublications();
      });
    }
    if (publicationView) publicationView.hidden = false;
    if (themeBar) themeBar.hidden = false;
    window.addEventListener('hashchange', revealLinkedPublication);
    revealLinkedPublication();
  }
  const languageSwitcher = document.querySelector('.language-switcher');
  if (languageSwitcher) {
    const languageOptions = [...languageSwitcher.querySelectorAll('[data-language-option]')];
    const updateLanguageLinks = () => {
      const section = document.getElementById(location.hash.slice(1));
      for (const option of languageOptions) {
        const url = new URL(option.href);
        url.hash = section?.id || '';
        if (publicationView) {
          if (new URLSearchParams(location.search).get('pubs') === 'all') url.searchParams.set('pubs', 'all');
          else url.searchParams.delete('pubs');
        }
        option.href = url.href;
      }
    };
    languageSwitcher.addEventListener('toggle', () => {
      if (languageSwitcher.open) updateLanguageLinks();
    });
    window.addEventListener('hashchange', updateLanguageLinks);
    document.addEventListener('click', event => {
      if (languageSwitcher.open && !languageSwitcher.contains(event.target)) languageSwitcher.open = false;
    });
    languageSwitcher.addEventListener('keydown', event => {
      if (event.key === 'Escape' && languageSwitcher.open) {
        languageSwitcher.open = false;
        languageSwitcher.querySelector('summary').focus();
      }
    });
  }
  const dialog = document.querySelector('#figure');
  if (dialog?.showModal) {
    const image = dialog.querySelector('img');
    const caption = dialog.querySelector('h2');
    const desc = dialog.querySelector('[data-fig-desc]');
    const source = dialog.querySelector('[data-fig-source]');
    const meta = dialog.querySelector('.dialog-meta');
    let opener;
    for (const link of document.querySelectorAll('[data-figure]')) {
      link.addEventListener('click', e => {
        if (e.metaKey || e.altKey || e.shiftKey || e.ctrlKey) return;
        e.preventDefault();
        opener = link;
        const portrait = link.hasAttribute('data-portrait');
        image.src = portrait ? link.querySelector('img').src : link.href;
        image.alt = caption.textContent = link.dataset.caption;
        dialog.classList.toggle('portrait-dialog', portrait);
        desc.textContent = link.dataset.desc || '';
        meta.hidden = portrait;
        if (!portrait) source.href = link.dataset.source;
        dialog.showModal();
        document.documentElement.classList.add('figure-open');
        if (portrait) {
          const largePortrait = new Image();
          largePortrait.src = link.href;
          largePortrait.decode().then(() => {
            if (dialog.open && opener === link) image.src = largePortrait.src;
          }).catch(() => {});
        }
      });
    }
    dialog.querySelector('[data-close]').addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', e => {
      if (e.target !== dialog) return;
      const b = dialog.getBoundingClientRect();
      if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom) dialog.close();
    });
    dialog.addEventListener('close', () => {
      document.documentElement.classList.remove('figure-open');
      opener?.focus({preventScroll: true});
    });
  }
  const wechat = document.querySelector('#wechat-dialog');
  if (wechat?.showModal) {
    let opener;
    for (const link of document.querySelectorAll('[data-wechat]')) {
      link.addEventListener('click', event => {
        if (event.metaKey || event.altKey || event.shiftKey || event.ctrlKey) return;
        event.preventDefault();
        opener = link;
        wechat.showModal();
      });
    }
    wechat.addEventListener('close', () => opener?.focus({preventScroll: true}));
  }
  const widget = document.querySelector('[data-visitor-widget]');
  if (widget) {
    const map = widget.querySelector('img');
    const fallback = document.querySelector('[data-visitor-fallback]');
    const unavailable = document.querySelector('[data-visitor-unavailable]');
    const showBasemap = () => {
      widget.hidden = true;
      fallback.hidden = false;
      unavailable.hidden = false;
    };
    map.addEventListener('error', showBasemap, {once: true});
    if (map.complete && !map.naturalWidth) showBasemap();
  }
  function refreshPublishedStats(path, update) {
    const refresh = async () => {
      if (document.hidden) return;
      try {
        const minute = Math.floor(Date.now() / 60000);
        const response = await fetch(`${path}?minute=${minute}`, {cache: 'no-store'});
        if (response.ok) update(await response.json());
      } catch {
        // Keep displaying the latest available snapshot.
      }
    };
    refresh();
    document.addEventListener('visibilitychange', refresh);
    window.setInterval(refresh, 5 * 60 * 1000);
  }
  const visitorStats = document.querySelector('[data-visitor-stats]');
  if (visitorStats) {
    const fields = [...visitorStats.querySelectorAll('[data-visitor-value]')];
    const format = new Intl.NumberFormat(document.documentElement.lang);
    let latest = Date.parse(visitorStats.dataset.visitorAsOf) || 0;
    refreshPublishedStats('visitor-stats.json', snapshot => {
      const collected = Date.parse(snapshot.asOf);
      if (snapshot.statsId !== visitorStats.dataset.visitorStats || !Number.isFinite(collected) || collected <= latest) return;
      const values = fields.map(field => snapshot[field.dataset.visitorValue]);
      if (values.some(value => !Number.isSafeInteger(value) || value < 0)) return;
      fields.forEach((field, index) => { field.textContent = format.format(values[index]); });
      visitorStats.title = `${visitorStats.dataset.visitorUpdatedLabel} · ${snapshot.asOf}`;
      visitorStats.dataset.visitorAsOf = snapshot.asOf;
      latest = collected;
    });
  }
  const scholarCard = document.querySelector('[data-scholar-profile]');
  if (scholarCard) {
    const stampEl = scholarCard.querySelector('.scholar-top time');
    const fields = [...scholarCard.querySelectorAll('[data-scholar-value]')];
    const chart = scholarCard.querySelector('.chart-bars');
    const format = new Intl.NumberFormat(document.documentElement.lang);
    const stamp = scholarCard.dataset.scholarCollectedAt ?? stampEl?.dateTime ?? '';
    const initial = stamp.length === 10 ? `${stamp}T00:00:00Z` : stamp;
    let latest = Date.parse(initial) || 0;
    refreshPublishedStats('scholar.json', snapshot => {
      const collected = Date.parse(snapshot.collectedAt || `${snapshot.asOf}T00:00:00Z`);
      if (snapshot.profileId !== scholarCard.dataset.scholarProfile || !Number.isFinite(collected) || collected <= latest) return;
      const values = fields.map(field => snapshot[field.dataset.scholarValue]);
      const entries = snapshot.yearly;
      if (values.some(value => !Number.isSafeInteger(value) || value < 0) || !Array.isArray(entries) || !entries.length) return;
      if (entries.some(([year, count]) => !Number.isSafeInteger(year) || !Number.isSafeInteger(count) || count < 0)) return;
      fields.forEach((field, index) => { field.textContent = format.format(values[index]); });
      if (chart) {
        const recent = entries.slice(-6);
        const bound = Math.max(1, ...recent.map(([, count]) => count));
        chart.replaceChildren(...recent.map(([year, count]) => {
          const bar = document.createElement('div');
          const countLabel = document.createElement('span');
          const yearLabel = document.createElement('span');
          const well = document.createElement('div');
          const fill = document.createElement('i');
          countLabel.textContent = count;
          yearLabel.textContent = year;
          well.className = 'chart-well';
          fill.style.height = `${(100 * count / bound).toFixed(1)}%`;
          well.append(fill);
          bar.append(countLabel, well, yearLabel);
          return bar;
        }));
      }
      if (stampEl && snapshot.collectedAt) {
        stampEl.dateTime = snapshot.collectedAt;
        stampEl.textContent = snapshot.collectedAt.slice(0, 16).replace('T', ' ');
      }
      scholarCard.dataset.scholarCollectedAt = snapshot.collectedAt || snapshot.asOf;
      latest = collected;
    });
  }
  const bibtexDialog = document.querySelector('#bibtex-dialog');
  const citeButtons = [...document.querySelectorAll('[data-cite]')];
  if (bibtexDialog?.showModal && citeButtons.length) {
    const codeBox = bibtexDialog.querySelector('[data-bibtex-code]');
    const copyBtn = bibtexDialog.querySelector('[data-bibtex-copy]');
    const downloadBtn = bibtexDialog.querySelector('[data-bibtex-download]');
    const defaultCopyLabel = copyBtn.textContent;
    let cache = null;
    let activeId = '';
    let opener = null;
    const loadBibtex = async () => {
      if (cache) return cache;
      const res = await fetch('assets/bibtex.json', { cache: 'no-store' });
      if (res.ok) cache = await res.json();
      return cache || {};
    };
    for (const btn of citeButtons) {
      btn.hidden = false;
      btn.addEventListener('click', async () => {
        opener = btn;
        activeId = btn.dataset.cite;
        copyBtn.textContent = defaultCopyLabel;
        const data = await loadBibtex();
        codeBox.textContent = data[activeId] || '';
        bibtexDialog.showModal();
      });
    }
    copyBtn.addEventListener('click', async () => {
      const text = codeBox.textContent;
      if (!text) return;
      try {
        await navigator.clipboard.writeText(text);
      } catch {
        const range = document.createRange();
        range.selectNodeContents(codeBox);
        const sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
        document.execCommand('copy');
        sel.removeAllRanges();
      }
      copyBtn.textContent = copyBtn.dataset.copiedLabel || 'Copied';
      window.setTimeout(() => { copyBtn.textContent = defaultCopyLabel; }, 1800);
    });
    downloadBtn.addEventListener('click', () => {
      const text = codeBox.textContent;
      if (!text) return;
      const blob = new Blob([text + '\n'], { type: 'application/x-bibtex;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${activeId || 'citation'}.bib`;
      link.click();
      URL.revokeObjectURL(url);
    });
    bibtexDialog.querySelector('[data-close]').addEventListener('click', () => bibtexDialog.close());
    bibtexDialog.addEventListener('click', e => {
      if (e.target !== bibtexDialog) return;
      const b = bibtexDialog.getBoundingClientRect();
      if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom) bibtexDialog.close();
    });
    bibtexDialog.addEventListener('close', () => opener?.focus({ preventScroll: true }));
  }
  const cvNavLinks = [...document.querySelectorAll('.cv-nav a[href^="#"]')];
  if (cvNavLinks.length && 'IntersectionObserver' in window) {
    const byId = new Map(cvNavLinks.map(link => [link.getAttribute('href').slice(1), link]));
    const setCurrent = id => {
      for (const link of cvNavLinks) link.classList.toggle('is-active', link.getAttribute('href') === `#${id}`);
    };
    const observer = new IntersectionObserver(entries => {
      const visible = entries.filter(e => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
      if (visible.length) setCurrent(visible[0].target.getAttribute('aria-labelledby'));
    }, { rootMargin: '-88px 0px -60% 0px', threshold: 0 });
    for (const id of byId.keys()) {
      const sec = document.querySelector(`section[aria-labelledby="${id}"]`);
      if (sec) observer.observe(sec);
    }
    setCurrent(cvNavLinks[0].getAttribute('href').slice(1));
  }
  const printCv = document.querySelector('[data-print-cv]');
  if (printCv) {
    const publications = document.querySelectorAll('.academic-cv .cv-bib');
    const openedForPrint = new Set();
    window.addEventListener('beforeprint', () => {
      for (const group of publications) {
        if (group.open) continue;
        openedForPrint.add(group);
        group.open = true;
      }
    });
    window.addEventListener('afterprint', () => {
      for (const group of openedForPrint) group.open = false;
      openedForPrint.clear();
    });
    printCv.addEventListener('click', () => window.print());
    printCv.hidden = false;
  }
  const filters = document.querySelector('#filters');
  if (!filters) return;
  const name = document.querySelector('#find');
  const year = document.querySelector('#year');
  const count = document.querySelector('#count');
  const empty = document.querySelector('#empty');
  const groups = [...document.querySelectorAll('#pub-index .pub-group')];
  const normalize = (s) => s.normalize('NFKC').toLocaleLowerCase();
  const sections = groups.map(el => ({el, rows:[...el.querySelectorAll('.pub-row')].map(row=>({
    row, text: normalize(`${row.textContent} ${row.dataset.originalTitle || ''}`)
  }))}));
  function filter(){
    const query = normalize(name.value).trim().split(/\s+/u).filter(Boolean);
    let total = 0;
    for (const {el,rows} of sections) {
      let matches = 0;
      for (const {row,text} of rows) {
        const ok = (!year.value || row.dataset.year === year.value) && query.every(w => text.includes(w));
        row.hidden = !ok;
        if(ok) matches += 1;
      }
      el.hidden = matches === 0;
      total += matches;
    }
    count.textContent = count.dataset.template.replace('{n}', total);
    empty.hidden = total > 0;
  }
  name.addEventListener('input',filter);
  year.addEventListener('change',filter);
  filters.hidden = false;
})();
