const panels = {
  radar: () => import('./panel-radar.js?v=20261224'),
  timeline: () => import('./panel-timeline.js?v=20261224'),
  music: () => import('./panel-music.js'),
  concerts: () => import('./panel-concerts.js'),
};
const radarKeys = ['oc', 'vs', 'mode', 'scale'];

export function readRoute(fragment) {
  const params = new URLSearchParams(fragment.replace(/^#/, ''));
  const candidate = params.get('view');
  const view = Object.hasOwn(panels, candidate) ? candidate : 'radar';
  const filters = new URLSearchParams();
  if (view === 'radar') {
    for (const key of radarKeys) {
      if (params.has(key)) filters.set(key, params.get(key));
    }
  }
  return { view, filters };
}

export function routeFragment(view, filters = new URLSearchParams()) {
  const params = new URLSearchParams({ view });
  for (const [key, value] of filters) params.set(key, value);
  return '#' + params;
}

export function mountApp(app) {
  const doc = app.ownerDocument;
  const win = doc.defaultView;
  const tabs = [...app.querySelectorAll('[role="tab"][data-view]')];
  const tablist = app.querySelector('[role="tablist"]');
  const modules = new Map();
  const mounted = new Map();
  const remembered = new Map();
  let active;
  let routeKey;
  let generation = 0;

  function mountPanel(view, asset, filters) {
    const host = app.querySelector(`[data-mount="${view}"]`);
    const shadow = host.shadowRoot ?? host.attachShadow({ mode: 'open' });
    const style = doc.createElement('style');
    style.textContent = asset.css;
    const content = doc.createElement('template');
    content.innerHTML = asset.html;
    shadow.replaceChildren(style, content.content);

    let state = filters;
    asset.initialize({
      document: {
        getElementById: id => shadow.getElementById(id),
        createElement: (...args) => doc.createElement(...args),
      },
      location: { hash: '#' + filters },
      history: {
        replaceState(_value, _unused, hash) {
          state = readRoute(hash).filters;
          remembered.set(view, state);
          mounted.set(view, state.toString());
          if (active === view) replaceRoute(view, state);
        },
      },
      window: win,
    });
    mounted.set(view, state.toString());
    remembered.set(view, state);
  }

  function replaceRoute(view, filters) {
    routeKey = routeFragment(view, filters);
    if (win.location.hash !== routeKey) win.history.replaceState(null, '', routeKey);
  }

  async function showRoute() {
    const { view, filters } = readRoute(win.location.hash);
    const key = routeFragment(view, filters);
    if (routeKey === key) return;
    routeKey = key;
    active = view;
    remembered.set(view, filters);
    const version = ++generation;
    for (const tab of tabs) {
      const selected = tab.dataset.view === view;
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
      app.querySelector(`#panel-${tab.dataset.view}`).hidden = !selected;
    }

    const status = app.querySelector(`[data-status="${view}"]`);
    const pane = app.querySelector(`#panel-${view}`);
    if (mounted.get(view) === filters.toString()) {
      status.hidden = true;
      pane.removeAttribute('aria-busy');
      replaceRoute(view, filters);
      return;
    }
    status.hidden = false;
    status.textContent = '正在加载研究数据…';
    pane.setAttribute('aria-busy', 'true');
    try {
      if (!modules.has(view)) modules.set(view, panels[view]());
      const asset = await modules.get(view);
      if (version !== generation) return;
      mountPanel(view, asset, filters);
      replaceRoute(view, remembered.get(view));
      status.hidden = true;
    } catch (error) {
      if (version !== generation) return;
      app.querySelector(`[data-mount="${view}"]`).shadowRoot?.replaceChildren();
      status.textContent = '研究数据加载失败。';
      const retry = doc.createElement('button');
      retry.type = 'button';
      retry.textContent = '重新加载';
      retry.addEventListener('click', () => win.location.reload());
      status.append(' ', retry);
      console.error(`Unable to mount ${view}`, error);
    } finally {
      if (version === generation || active !== view) pane.removeAttribute('aria-busy');
    }
  }

  function selectTab(view) {
    if (view === active || !Object.hasOwn(panels, view)) return;
    const anchor = app.querySelector('#workspace-nav');
    if (anchor && anchor.getBoundingClientRect().top < 0) anchor.scrollIntoView({ block: 'start' });
    win.history.pushState(null, '', routeFragment(view, remembered.get(view)));
    showRoute();
  }

  for (const tab of tabs) tab.addEventListener('click', () => selectTab(tab.dataset.view));
  tablist.addEventListener('keydown', event => {
    const index = tabs.indexOf(event.target);
    if (index < 0) return;
    let next;
    switch (event.key) {
      case 'ArrowLeft': next = (index + tabs.length - 1) % tabs.length; break;
      case 'ArrowRight': next = (index + 1) % tabs.length; break;
      case 'Home': next = 0; break;
      case 'End': next = tabs.length - 1; break;
      default: return;
    }
    event.preventDefault();
    tabs[index].tabIndex = -1;
    tabs[next].tabIndex = 0;
    tabs[next].focus();
  });
  tablist.addEventListener('focusout', event => {
    if (tablist.contains(event.relatedTarget)) return;
    for (const tab of tabs) tab.tabIndex = tab.dataset.view === active ? 0 : -1;
  });
  win.addEventListener('popstate', showRoute);
  win.addEventListener('hashchange', showRoute);
  showRoute();
}

if (typeof document !== 'undefined') {
  const app = document.querySelector('#research-app');
  if (app) mountApp(app);
}
