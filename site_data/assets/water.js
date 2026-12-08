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

  // Live Itemized Quote Console
  const calc = document.getElementById('waterCalc');
  if (calc) {
    const state = { service: 'water_softener', area: 'std', cond: 'city' };
    const labels = { service: '', area: '', cond: '' };
    const priceTable = {
      water_softener:         { small: [1450, 2200], std: [1950, 2950], large: [2650, 3950], comm: [4200, 7800] },
      whole_house_filtration: { small: [1350, 2100], std: [1850, 2850], large: [2500, 3800], comm: [3900, 7200] },
      combo_softener_filter:  { small: [2400, 3500], std: [3200, 4800], large: [4300, 6400], comm: [6800, 12500] },
      reverse_osmosis:        { small: [550, 900],   std: [750, 1250],  large: [950, 1550],  comm: [1800, 3600] },
      iron_sulfur:            { small: [1850, 2900], std: [2450, 3850], large: [3200, 4950], comm: [5200, 9500] },
      uv_sterilization:       { small: [950, 1550],  std: [1250, 1950], large: [1650, 2600], comm: [2800, 5200] },
      salt_delivery:          { small: [120, 240],   std: [180, 340],   large: [260, 480],   comm: [480, 950] },
      water_testing:          { small: [95, 195],    std: [125, 245],   large: [175, 320],   comm: [290, 550] },
      well_pumps:             { small: [850, 1650],  std: [1250, 2400], large: [1850, 3400], comm: [3200, 6200] },
      arsenic_pfas:           { small: [1950, 3100], std: [2650, 4200], large: [3500, 5400], comm: [5600, 10200] },
      water_refill_store:     { small: [35, 75],     std: [65, 130],    large: [110, 220],   comm: [240, 520] },
      water_heater_plumbing:  { small: [1100, 1850], std: [1550, 2550], large: [2200, 3600], comm: [3800, 6900] },
    };
    const condMult = { city: 1.0, well_std: 1.15, well_iron: 1.28 };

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
      const base = (priceTable[state.service] && priceTable[state.service][state.area]) || [450, 780];
      const mult = condMult[state.cond] || 1.0;
      const lo = Math.round((base[0] * mult) / 10) * 10;
      const hi = Math.round((base[1] * mult) / 10) * 10;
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