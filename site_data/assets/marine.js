(function () {
  // Mobile menu toggle
  const toggleBtn = document.getElementById('menuToggleBtn');
  const drawer = document.getElementById('mobileDrawer');
  if (toggleBtn && drawer) {
    toggleBtn.addEventListener('click', () => {
      const open = drawer.classList.toggle('open');
      toggleBtn.setAttribute('aria-expanded', String(open));
    });
    drawer.querySelectorAll('a').forEach((a) => a.addEventListener('click', () => {
      drawer.classList.remove('open');
      toggleBtn.setAttribute('aria-expanded', 'false');
    }));
  }

  // Live Itemized Quote Console (Marine Construction, Docks, Seawalls & Boat Lifts)
  const calc = document.getElementById('marineCalc');
  if (calc) {
    const state = { service: 'dock_pier_construction', area: 'std', cond: 'routine' };
    const labels = { service: '', area: '', cond: '' };
    const priceTable = {
      dock_pier_construction:   { small: [12000, 22000], std: [22000, 42000], large: [42000, 78000], comm: [75000, 160000] },
      seawall_bulkhead:         { small: [16000, 28000], std: [28000, 52000], large: [52000, 95000], comm: [90000, 190000] },
      boat_lifts_canopies:      { small: [4500, 8500],   std: [8500, 16500],  large: [16500, 28000], comm: [26000, 55000] },
      floating_docks:           { small: [6500, 12500],  std: [12500, 24000], large: [24000, 45000], comm: [42000, 90000] },
      boathouses_decks:         { small: [18000, 32000], std: [32000, 62000], large: [62000, 115000], comm: [110000, 220000] },
      dock_seawall_repair:      { small: [2200, 4800],   std: [4800, 10500],  large: [10500, 22000], comm: [20000, 48000] },
      seasonal_install_removal: { small: [650, 1250],    std: [1200, 2400],   large: [2400, 4800],   comm: [4500, 11000] },
      rip_rap_erosion:          { small: [6800, 12500],  std: [12500, 24000], large: [24000, 46000], comm: [44000, 95000] },
      permitting_dredging:      { small: [5500, 11000],  std: [11000, 24000], large: [24000, 48000], comm: [45000, 110000] },
    };
    const condMult = { routine: 1.0, heavy: 1.18, rebuild: 1.38 };

    const syncLabels = () => {
      ['service', 'area', 'cond'].forEach((g) => {
        const activeBtn = calc.querySelector('.calc-btn.active[data-group="' + g + '"]');
        if (activeBtn) {
          state[g] = activeBtn.dataset.val;
          labels[g] = activeBtn.textContent.trim();
        }
      });
    };

    const update = () => {
      const base = (priceTable[state.service] && priceTable[state.service][state.area]) || [12000, 24000];
      const mult = condMult[state.cond] || 1.0;
      const lo = Math.round((base[0] * mult) / 50) * 50;
      const hi = Math.round((base[1] * mult) / 50) * 50;
      const out = document.getElementById('calcRangeVal');
      if (out) out.textContent = '$' + lo.toLocaleString('en-US') + ' – $' + hi.toLocaleString('en-US');
      const rSvc = document.getElementById('rcptSvc');
      const rArea = document.getElementById('rcptArea');
      const rCond = document.getElementById('rcptCond');
      if (rSvc) rSvc.textContent = labels.service;
      if (rArea) rArea.textContent = labels.area;
      if (rCond) rCond.textContent = labels.cond;
    };

    calc.querySelectorAll('.calc-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const g = btn.dataset.group;
        calc.querySelectorAll('.calc-btn[data-group="' + g + '"]').forEach((b) => b.classList.toggle('active', b === btn));
        syncLabels();
        update();
      });
    });
    syncLabels();
    update();
  }

  // Native <dialog closedby="any"> Lightbox + Safari fallback
  const dialog = document.getElementById('photoLightbox');
  const lbImg = document.getElementById('lightboxImg');
  const lbTitle = document.getElementById('lightboxTitle');
  const lbCaption = document.getElementById('lightboxCaption');

  if (dialog && lbImg) {
    document.querySelectorAll('[data-lightbox-src]').forEach((btn) => {
      btn.addEventListener('click', () => {
        lbImg.src = btn.getAttribute('data-lightbox-src') || '';
        lbImg.alt = btn.getAttribute('data-lightbox-title') || 'Customer review photo';
        if (lbTitle) lbTitle.textContent = btn.getAttribute('data-lightbox-title') || '';
        if (lbCaption) lbCaption.textContent = btn.getAttribute('data-lightbox-caption') || '';
        dialog.showModal();
      });
    });
    if (!('closedBy' in HTMLDialogElement.prototype)) {
      const outside = (e) => {
        const r = dialog.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      let pressedOutside = false;
      dialog.addEventListener('pointerdown', (e) => { pressedOutside = outside(e); });
      dialog.addEventListener('pointerup', (e) => { if (pressedOutside && outside(e)) dialog.close(); });
    }
  }

  // Interactive Topic Chips (highlight matching reviews & auto-open extra reviews if matched there)
  const topicPills = Array.from(document.querySelectorAll('.topic-pill[data-topic]'));
  if (topicPills.length > 0) {
    const revCards = Array.from(document.querySelectorAll('#reviews .rev-spotlight, #reviews .rev-card'));
    const moreDisc = document.querySelector('#reviews details.gm1-disclosure');
    let activeTopic = '';
    topicPills.forEach((pill) => {
      pill.addEventListener('click', () => {
        const topic = (pill.getAttribute('data-topic') || '').toLowerCase();
        activeTopic = activeTopic === topic ? '' : topic;
        topicPills.forEach((p) => {
          const isAct = activeTopic !== '' && (p.getAttribute('data-topic') || '').toLowerCase() === activeTopic;
          p.classList.toggle('active', isAct);
          p.setAttribute('aria-pressed', String(isAct));
        });
        let matchedInMore = false;
        const words = activeTopic ? activeTopic.split(/\s+/).filter((w) => w.length >= 3) : [];
        revCards.forEach((card) => {
          if (!activeTopic) {
            card.classList.remove('topic-match');
            return;
          }
          const txt = (card.textContent || '').toLowerCase();
          const hit = txt.includes(activeTopic) || (words.length > 0 && words.every((w) => txt.includes(w)));
          card.classList.toggle('topic-match', hit);
          if (hit && moreDisc && moreDisc.contains(card)) matchedInMore = true;
        });
        if (matchedInMore && moreDisc && !moreDisc.open) moreDisc.open = true;
      });
    });
  }

  // Silent Visitor Radar (English showcase pages only)
  const slug = document.body.getAttribute('data-radar-slug');
  const lang = document.body.getAttribute('data-page-lang');
  if (slug && lang === 'en') {
    try {
      fetch('/api/radar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug,
          referrer: document.referrer || '',
          screen: window.innerWidth + 'x' + window.innerHeight,
        }),
        keepalive: true,
      }).catch(() => {});
    } catch (_) {}
  }
})();