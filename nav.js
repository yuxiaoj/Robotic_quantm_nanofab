export const sections = {
  instruments: 'Standalone instruments',
  gen1: 'Lab rooms · Gen 1',
  gen2: 'Lab rooms · Gen 2',
  evaluations: 'Evaluations'
};
const compact = {instruments:'Instruments', gen1:'Gen 1', gen2:'Gen 2', evaluations:'Evaluations'};
const root = new URL('./', import.meta.url);

// The viewers have their own header and navigation styles.
class LabNavigation extends HTMLElement {
  static observedAttributes = ['section'];

  constructor() {
    super();
    const shadow = this.attachShadow({mode:'open'});
    shadow.innerHTML = `
      <style>
        :host {display:block; background:#fff; color:#203530; color-scheme:light;
               box-shadow:inset 0 -1px #d9e1dc; font:14px/1.3 "Instrument Sans",system-ui,sans-serif}
        :host([dark]) {background:#191f24; color:#eff3f6; box-shadow:inset 0 -1px #343c43}
        .bar {width:min(93%,1360px); height:54px; margin:auto; display:flex;
              justify-content:space-between; align-items:stretch}
        a {display:flex; align-items:center; text-decoration:none; white-space:nowrap; color:inherit}
        a:focus-visible {outline:2px solid #2c9c88; outline-offset:-3px}
        .bar>a {font-size:19px; font-weight:700; letter-spacing:-.04em}
        nav {display:flex; gap:clamp(18px,2.7vw,40px)}
        nav a {font-weight:560}
        nav a:hover,nav a[aria-current] {color:#075e4d; box-shadow:inset 0 -3px}
        :host([dark]) nav a:hover,:host([dark]) nav a[aria-current] {color:#9dedcf}
        .short {display:none}
        @media(max-width:850px) {
          nav {gap:16px; font-size:13px}
        }
        @media(max-width:750px) {
          .bar {height:84px; display:grid; grid-template-rows:42px 42px; justify-content:stretch}
          .bar>a {font-size:17px; justify-self:start}
          nav {justify-content:space-between; gap:6px}
        }
        @media(max-width:580px) {
          .full {display:none}
          .short {display:inline}
        }
        @media(max-width:365px) {nav {font-size:12px}}
      </style>
      <div class="bar">
        <a href="${root}">Quantum Lab</a>
        <nav aria-label="Quantum Lab">
          ${Object.entries(sections).map(([key, title]) => `
            <a href="${root}?tab=${key}" data-tab="${key}" aria-label="${title}">
              <span class="full">${title}</span><span class="short">${compact[key]}</span>
            </a>`).join('')}
        </nav>
      </div>`;
  }

  attributeChangedCallback(name, previous, section) {
    for (const link of this.shadowRoot.querySelectorAll('nav a')) {
      if (link.dataset.tab === section) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
  }
}
customElements.define('lab-nav', LabNavigation);
