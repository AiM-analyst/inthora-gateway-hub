const exampleSwitcher = document.querySelector('.example-switcher');
if (exampleSwitcher) {
  exampleSwitcher.hidden = false;
  const buttons = [...exampleSwitcher.querySelectorAll('button')];
  const examples = document.querySelectorAll('[data-example]');
  const status = document.querySelector('[data-example-status]');
  for (const button of buttons) {
    button.addEventListener('click', () => {
      for (const option of buttons) option.setAttribute('aria-pressed', String(option === button));
      for (const example of examples) example.hidden = example.dataset.example !== button.dataset.exampleTarget;
      const answer = document.querySelector('[data-example]:not([hidden]) h2');
      status.textContent = answer.textContent;
    });
  }
}

const demoDialog = document.querySelector('.demo-dialog');
if (demoDialog && typeof demoDialog.showModal === 'function') {
  const heading = demoDialog.querySelector('h2');
  const playerArea = demoDialog.querySelector('.demo-player');
  const fallback = demoDialog.querySelector('.demo-fallback');
  let trigger;
  for (const link of document.querySelectorAll('[data-video-part]')) {
    link.setAttribute('aria-haspopup', 'dialog');
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      event.preventDefault();
      trigger = link;
      const videoId = new URL(link.href).pathname.slice(1);
      const title = `Inthora demo — Part ${link.dataset.videoPart}`;
      const player = document.createElement('iframe');
      player.title = title;
      player.src = `https://www.youtube-nocookie.com/embed/${videoId}?autoplay=1&playsinline=1`;
      player.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      player.allowFullscreen = true;
      player.referrerPolicy = 'strict-origin-when-cross-origin';
      heading.textContent = title;
      fallback.href = link.href;
      playerArea.replaceChildren(player);
      demoDialog.showModal();
    });
  }
  demoDialog.querySelector('.demo-close').addEventListener('click', () => demoDialog.close());
  demoDialog.addEventListener('click', event => {
    if (event.target === demoDialog) {
      const bounds = demoDialog.getBoundingClientRect();
      if (event.clientX < bounds.left || event.clientX > bounds.right ||
          event.clientY < bounds.top || event.clientY > bounds.bottom) demoDialog.close();
    }
  });
  demoDialog.addEventListener('close', () => {
    playerArea.replaceChildren();
    trigger?.focus();
  });
}

const followUp = document.querySelector('.chat-follow-up');
if (followUp) {
  followUp.hidden = false;
  const reply = document.getElementById(followUp.getAttribute('aria-controls'));
  followUp.addEventListener('click', () => {
    reply.hidden = !reply.hidden;
    followUp.setAttribute('aria-expanded', String(!reply.hidden));
    followUp.textContent = reply.hidden ? 'Show the follow-up' : 'Hide the follow-up';
  });
}

if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-in-view');
        observer.unobserve(entry.target);
      }
    }
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  for (const element of document.querySelectorAll('[data-motion]')) observer.observe(element);
}

const calculator = document.querySelector('#calculator');
if (calculator) {
  const amount = new Intl.NumberFormat(document.documentElement.lang, {
    style: 'currency', currency: calculator.dataset.currency, maximumFractionDigits: 0,
  });
  const requests = calculator.querySelector('#requests');
  const hours = calculator.querySelector('#hours');
  const rate = calculator.querySelector('#rate');
  const share = calculator.querySelector('#share');
  const estimate = calculator.querySelector('#estimate');
  const selfService = calculator.querySelector('#self-service');

  calculator.addEventListener('submit', event => event.preventDefault());
  calculator.addEventListener('input', () => {
    const annual = requests.valueAsNumber * hours.valueAsNumber * rate.valueAsNumber * 52;
    calculator.querySelector('output[for="requests"]').textContent = requests.value;
    calculator.querySelector('output[for="hours"]').textContent = hours.value;
    calculator.querySelector('output[for="rate"]').textContent = amount.format(rate.valueAsNumber);
    calculator.querySelector('output[for="share"]').textContent = share.value + '%';
    estimate.textContent = amount.format(annual);
    selfService.textContent = amount.format(annual * share.valueAsNumber / 100);
  });
}

const pricing = document.querySelector('[data-pricing]');
if (pricing) {
  const toolbar = pricing.querySelector('.pricing-toolbar');
  const analystRate = toolbar.querySelector('#analyst-rate');
  const comparison = [...pricing.querySelectorAll('.plan-hours')];
  const terms = pricing.querySelectorAll('[data-term-price], [data-term-note]');
  const hours = new Intl.NumberFormat(document.documentElement.lang, { maximumFractionDigits: 1 });

  const updatePricing = () => {
    const term = toolbar.querySelector('input[name="billing"]:checked').value;
    const validRate = analystRate.validity.valid && Number.isFinite(analystRate.valueAsNumber);
    for (const item of terms) {
      item.hidden = (item.dataset.termPrice || item.dataset.termNote) !== term;
    }
    for (const estimate of comparison) {
      const monthlyPrice = term === 'annual' ? Number(estimate.dataset.annual) / 12 : Number(estimate.dataset.monthly);
      estimate.hidden = !validRate;
      if (validRate) {
        estimate.textContent = `About ${hours.format(monthlyPrice / analystRate.valueAsNumber)} analyst hours per month at your rate.`;
      }
    }
  };

  toolbar.hidden = false;
  toolbar.addEventListener('input', updatePricing);
  updatePricing();
}
