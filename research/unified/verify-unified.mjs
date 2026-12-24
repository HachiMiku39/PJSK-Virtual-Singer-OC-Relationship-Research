#!/usr/bin/env node

import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import vm from 'node:vm';

const views = {
  radar: ['research-data', 'all-characters/dashboard.html'],
  timeline: ['timeline-data', 'timeline/index.html'],
  music: ['music-data', 'music/index.html'],
  concerts: ['concert-data', 'concerts/concerts.json'],
};
const site = process.argv[2]
  ? resolve(process.argv[2])
  : fileURLToPath(new URL('../site/', import.meta.url));
const repo = process.argv[3]
  ? resolve(process.argv[3])
  : fileURLToPath(new URL('../../repo/research/', import.meta.url));

const entities = { amp: '&', quot: '"', apos: "'", '#39': "'", lt: '<', gt: '>' };
const decode = text => text.replace(/&([\w#]+);/g, (full, key) => entities[key] ?? full);
const escape = text => text.replace(/[&"'<>]/g, char =>
  ({ '&': '&amp;', '"': '&quot;', "'": '&#39;', '<': '&lt;', '>': '&gt;' })[char]);
const attributes = raw => Object.fromEntries(
  [...raw.matchAll(/([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g)]
    .map(([, key, doubleQuoted, singleQuoted]) => [key, decode(doubleQuoted ?? singleQuoted)]),
);
const markup = (html, selector = 'button|option|tr|g') =>
  [...html.matchAll(new RegExp(`<(${selector})\\b([^>]*)>`, 'g'))];

// Models only the DOM operations used by the panel modules.
class Element {
  constructor(tag, attrs = {}) {
    this.tag = tag;
    this.attrs = attrs;
    this.dataset = Object.fromEntries(
      Object.entries(attrs).filter(([k]) => k.startsWith('data-')).map(([k, value]) => [k.slice(5), value]),
    );
    this.children = [];
    this.value = attrs.value ?? '';
    this.textContent = '';
    this.style = { setProperty() {} };
    this.classList = { toggle() {} };
    this.listeners = {};
    this.width = Number(attrs.width);
    this.height = Number(attrs.height);
  }

  set innerHTML(html) {
    this.contents = html;
    this.children = markup(html).map(([, tag, raw]) => new Element(tag, attributes(raw)));
    if (this.tag === 'select' && !this.value)
      this.value = this.children.find(child => child.tag === 'option')?.value ?? '';
  }
  get innerHTML() { return this.contents ?? ''; }
  get content() { return this.contents ?? ''; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  getContext() { return new Proxy({}, { get: () => () => {} }); }
  getBoundingClientRect() { return { top: 0 }; }
  setAttribute(key, value) { this.attrs[key] = value; }
  removeAttribute(key) { delete this.attrs[key]; }
  contains(node) { return this.children.includes(node); }
  focus() { this.focused = true; }
  scrollIntoView() {}
  addEventListener(event, handle) { (this.listeners[event] ??= []).push(handle); }
  fire(event, extra) {
    for (const handle of this.listeners[event] ?? [])
      handle({ target: this, preventDefault() {}, ...extra });
  }
  click() { this.fire('click'); }
  querySelectorAll(selector) { return this.children.filter(child => child.matches?.(selector)); }
  querySelector(selector) { return this.querySelectorAll(selector)[0]; }
  closest(selector) { return this.matches(selector) ? this : null; }
  attachShadow({ mode }) {
    assert.equal(mode, 'open');
    let children = {};
    this.shadowRoot = {
      replaceChildren(_style, html = '') { children = elementsFrom(html); },
      getElementById(id) { return children[id]; },
    };
    return this.shadowRoot;
  }
  matches(selector) {
    if (selector.startsWith('#')) return this.attrs.id === selector.slice(1);
    const conjunction = selector.match(/^(\[[^\]]+\])(\[[^\]]+\])$/);
    if (conjunction) return this.matches(conjunction[1]) && this.matches(conjunction[2]);
    const match = /^(\w+)?(?:\[([\w-]+)(?:="([^"]*)")?\])?$/.exec(selector);
    if (!match) return false;
    const [, tag, attr, value] = match;
    return (!tag || tag === this.tag) && (!attr || (attr in this.attrs && (value === undefined || this.attrs[attr] === value)));
  }
}

function payload(html, id) {
  const match = html.match(new RegExp(`<script id="${id}" type="application/json">([\\s\\S]+?)</script>`));
  assert(match, `Missing embedded payload ${id}`);
  return match[1];
}

function elementsFrom(html) {
  const nodes = {};
  const content = html.replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, '');
  for (const [, tag, raw] of markup(content, '[a-z][a-z0-9-]*')) {
    const attrs = attributes(raw);
    if (attrs.id) nodes[attrs.id] = new Element(tag, attrs);
  }
  for (const [, raw, options] of content.matchAll(/<select\b([^>]*)>([\s\S]*?)<\/select>/gi)) {
    const node = nodes[attributes(raw).id];
    if (node) node.innerHTML = options;
  }
  for (const [id] of Object.values(views)) {
    if (!html.includes('id="' + id + '"')) continue;
    nodes[id] = new Element('script');
    nodes[id].textContent = payload(html, id);
  }
  return nodes;
}

function mount(module, id, json, hash = '') {
  const nodes = elementsFrom(module.html);
  assert.equal(nodes[id].textContent, json);
  const location = { hash };
  const history = {
    replaceState(_state, _title, href) { location.hash = String(href); },
  };
  const document = {
    getElementById(id) {
      assert(nodes[id], `Missing scoped element #${id}`);
      return nodes[id];
    },
    createElement(tag) { return new Element(tag); },
  };
  module.initialize({ document, location, history, window: {} });
  return { nodes, location };
}

async function checkRadar(module, json) {
  const data = JSON.parse(json);
  assert.equal(data.records.length, 120);
  assert.equal(new Set(data.records.map(row => row.oc)).size, 20);
  assert.equal(data.exhaustive.coverage.sources_total, 4265);
  const { nodes, location } = mount(module, views.radar[0], json, '#oc=OC02&vs=Luka&mode=both&scale=full');
  assert.equal(nodes.vs.value, 'Luka');
  assert.equal(nodes.mode.value, 'both');
  assert.equal(nodes.scale.value, 'full');
  assert.equal(nodes.pairtitle.textContent, '天马咲希 → 巡音流歌');
  let checks = 0;
  for (const scale of ['full', 'fine', 'relative', 'raw']) {
    nodes.scale.value = scale;
    nodes.scale.fire('change');
    for (const row of data.records) {
      nodes.oc.value = row.oc;
      nodes.vs.value = row.vs_key;
      nodes.oc.fire('change');
      assert.equal(nodes.pairtitle.textContent, row.oc + ' → ' + row.vs);
      const reference = kind => scale === 'full' ? row.full.refined[kind + '_index']
        : scale === 'fine' ? row.refined[kind + '_index']
          : row[kind][scale === 'raw' ? 'index' : 'relative_index'];
      assert.equal(nodes.gi.textContent, reference('growth')?.toFixed(2) ?? '待查');
      assert.equal(nodes.ei.textContent, reference('emotion')?.toFixed(2) ?? '待查');
      if (scale === 'full') assert.equal(nodes.ci.textContent, row.full.refined.combined_index.toFixed(2));
      const dimensions = nodes.dims.querySelectorAll('button');
      assert.equal(dimensions.length, 9);
      dimensions.forEach((button, index) => {
        button.click();
        assert(!nodes.sources.innerHTML.includes('undefined'));
        if (scale === 'full') {
          for (const id of row.full.refs_by_dimension[index])
            assert(nodes.sources.innerHTML.includes(escape(data.exhaustive.refs[id].url)));
        }
        checks++;
      });
    }
  }
  assert.equal(new URLSearchParams(location.hash.slice(1)).get('scale'), 'raw');
  nodes.scale.value = 'full';
  nodes.scale.fire('change');
  assert.equal(nodes.highlights.querySelectorAll('button').length, 3);
  assert.equal(nodes['review-grid'].querySelectorAll('button').length, 31);
  for(const button of nodes['review-grid'].querySelectorAll('button')){
    button.click();
    const row = data.records.find(r=>r.pair_id===button.dataset.open);
    assert.equal(nodes.pairtitle.textContent,row.oc+' → '+row.vs);
    assert(nodes['delta-note'].innerHTML.includes(row.full.previous.combined_relative.toFixed(2)));
    for(const id of row.full.new_refs)assert(nodes['delta-note'].innerHTML.includes(escape(data.exhaustive.refs[id].url)));
  }
  nodes.highlights.querySelectorAll('button')[0].click();
  assert(nodes.dimtitle.textContent.includes('信任'));
  const marker = nodes.radar.querySelector('[data-pair]');
  assert(marker);
  marker.fire('keydown', { key: 'Enter' });
  const selected = data.records.find(row => row.pair_id === marker.dataset.pair);
  assert.equal(nodes.pairtitle.textContent, selected.oc + ' → ' + selected.vs);
  assert.equal(new URLSearchParams(location.hash.slice(1)).get('vs'), selected.vs_key);
  assert.equal(nodes.heatmap.querySelectorAll('button').length, 120);
  nodes.unit.value = data.records[0].unit;
  nodes.unit.fire('change');
  assert.equal(nodes.heatmap.querySelectorAll('button').length, 24);
  const originalCreate = URL.createObjectURL;
  const originalRevoke = URL.revokeObjectURL;
  let exported;
  try {
    URL.createObjectURL = blob => { exported = blob; return 'blob:qa'; };
    URL.revokeObjectURL = () => {};
    nodes.export.click();
  } finally {
    URL.createObjectURL = originalCreate;
    URL.revokeObjectURL = originalRevoke;
  }
  const csv = await exported.text();
  assert.equal([...csv.matchAll(/(?:^|\r\n)"OC\d+_[\w]+",/g)].length, 120);
  assert(csv.includes(data.exhaustive.refs[data.records[0].full.refs_by_dimension.flat()[0]].url));
  return checks;
}

function checkTimeline(module, json) {
  const data = JSON.parse(json);
  assert.equal(data.records.length, 120);
  assert.equal(data.checkpoints.length, 8);
  const { nodes } = mount(module, views.timeline[0], json);
  assert(nodes.coverage.textContent.includes('4,265'));
  let checks = 0;
  for (const record of data.records) {
    for (const [phase, row] of record.checkpoints.entries()) {
      nodes.oc.value = record.oc;
      nodes.phase.value = String(phase);
      nodes['pair-table'].fire('click', {
        target: new Element('button', { 'data-pair': record.vs }),
      });
      assert.equal(nodes['pair-heading'].textContent, record.oc + ' — ' + record.vs);
      assert.equal(nodes['pair-table'].querySelectorAll('tr').length, 6);
      assert.equal(nodes.series.querySelectorAll('tr').length, 8);
      assert(nodes.series.innerHTML.includes(row.combined_relative.toFixed(2)));
      for (const reference of row.eligible_refs)
        assert(nodes.details.innerHTML.includes(escape(data.refs[reference].url)));
      assert(!nodes.details.innerHTML.includes('undefined'));
      checks++;
    }
  }
  return checks;
}

function checkMusic(module, json) {
  const data = JSON.parse(json);
  const { nodes } = mount(module, views.music[0], json);
  const units = Object.keys(data.units);
  assert.equal(units.length, 5);
  assert.equal(Object.keys(data.singers).length, 6);
  let permutations = 0;
  for (const unit of units) {
    nodes.team.value = unit;
    for (const scope of ['all', 'commissioned', 'covers']) {
      nodes.scope.value = scope;
      for (const percentage of ['coverage', 'share']) {
        nodes.percentage.value = percentage;
        nodes.team.fire('change');
        const tracks = data.tracks.filter(track => track.unit === unit &&
          (scope === 'all' || track.commissioned === (scope === 'commissioned')));
        assert.equal(nodes['unit-heading'].textContent, data.units[unit]);
        assert.equal(nodes.bars.querySelectorAll('button').length, 6);
        assert.equal(nodes['compare-table'].querySelectorAll('button').length, 5);
        assert.equal(nodes.songs.querySelectorAll('tr').length, tracks.filter(track => track.singers.length).length);
        if (tracks.length) {
          const song = tracks[0];
          nodes.singer.value = 'all';
          nodes.query.value = String(song.id);
          nodes.query.fire('input');
          assert.equal(nodes.songs.querySelectorAll('tr').length, 1);
          assert(nodes.songs.innerHTML.includes(escape(song.title)));
          nodes.query.value = '';
          nodes.singer.value = 'any';
          nodes.singer.fire('change');
        }
        permutations++;
      }
    }
  }
  const teamButton = nodes['compare-table'].querySelector('button');
  nodes['compare-table'].fire('click', { target: teamButton });
  assert.equal(nodes.team.value, units[0]);
  const singerButton = nodes.bars.querySelector('button');
  nodes.bars.fire('click', { target: singerButton });
  assert.equal(nodes.singer.value, singerButton.dataset.singer);
  return { teams: units.length, permutations };
}

function checkAlias(html, key) {
  const js = html.match(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/i)?.[1];
  assert(js, `Missing navigation in legacy alias ${key}`);
  const hash = key === 'radar' ? '#oc=OC02&vs=Luka&mode=both&scale=full' : '';
  const current = new URL(`https://example.test/project/${key}/?compatibility=legacy${hash}`);
  let redirected;
  current.replace = destination => { redirected = new URL(destination, current); };
  vm.runInNewContext(js, { URL, URLSearchParams, location: current, window: { location: current } });
  assert(redirected, `Legacy ${key} did not forward`);
  assert.equal(redirected.pathname, '/project/');
  assert.equal(redirected.searchParams.get('compatibility'), 'legacy');
  const params = new URLSearchParams(redirected.hash.slice(1));
  assert.equal(params.get('view'), key);
  for (const [name, value] of new URLSearchParams(hash.slice(1))) assert.equal(params.get(name), value);
}

function checkConcerts(module, json) {
  const data = JSON.parse(json);
  const { nodes } = mount(module, views.concerts[0], json);
  const element = name => nodes['concert-' + name];
  const select = (name, value) => {
    element(name).value = value;
    element(name).fire('change');
  };
  const values = () => element('chart').children.map(item => item.children.at(-1).textContent);
  assert.deepEqual(values(), ['17 首 · 70.8%', ...Array(5).fill('2 首 · 8.3%')]);
  assert.equal(element('rows').children.length, 24);
  select('edition', 'live-5th');
  assert.deepEqual(values(), ['8 首 · 33.3%', '7 首 · 29.2%', '6 首 · 25.0%',
    '7 首 · 29.2%', '5 首 · 20.8%', '6 首 · 25.0%']);
  select('programme', 'oc');
  assert.equal(element('rows').children.length, 21);
  select('programme', 'day');
  assert.deepEqual(values(), Array(6).fill('待核'));
  assert.equal(element('rows').children.length, 24);
  select('series', data.series[1].id);
  select('edition', '2024');
  assert.deepEqual(values(), ['3 段 · 42.9%', '1 段 · 14.3%', '3 段 · 42.9%',
    '2 段 · 28.6%', '2 段 · 28.6%', '1 段 · 14.3%']);
  select('edition', '2026');
  assert.deepEqual(values(), ['≥1 首 · ≥5.2%', ...Array(5).fill('待核')]);
  select('programme', 'tokyo-day');
  assert.deepEqual(values(), Array(6).fill('0 首 · 0.0%'));
  assert.equal(element('rows').children.length, 17);
  select('edition', '2027');
  assert(element('results').hidden);
  let verified = 0;
  for (const series of data.series) {
    select('series', series.id);
    for (const edition of series.editions) {
      select('edition', edition.id);
      assert.equal(element('edition-title').textContent, edition.label);
      for (const programme of edition.programmes) {
        select('programme', programme.id);
        assert.equal(element('rows').children.length, programme.slots.length);
        assert.equal(element('basis').textContent, programme.basis);
        assert.equal(values().length, 6);
        assert(programme.total_slots === null || programme.total_slots === programme.slots.length);
        assert(programme.slots.every(slot => /^(https:\/\/)/.test(slot.source.url)));
        verified++;
      }
    }
  }
  return verified;
}

async function waitUntil(test, name) {
  const limit = performance.now() + 2000;
  while (!test()) {
    assert(performance.now() < limit, `Timed out: ${name}`);
    await new Promise(resolve => setTimeout(resolve, 1));
  }
}

async function checkApplication(shell) {
  const { mountApp, readRoute } = await import(pathToFileURL(resolve(site, 'assets/app.js')));
  const nodes = elementsFrom(shell);
  const app = nodes['research-app'];
  const list = new Element('div', { role: 'tablist' });
  const tabs = Object.keys(views).map(view => nodes['tab-' + view]);
  list.children = tabs;
  app.children = [...Object.values(nodes), list, ...markup(shell, 'div|p')
    .map(([, tag, raw]) => new Element(tag, attributes(raw)))
    .filter(child => child.attrs['data-mount'] || child.attrs['data-status'])];
  const win = new Element('window');
  const history = ['#view=radar&oc=OC02&vs=Luka&mode=both&scale=full'];
  let index = 0;
  win.location = { get hash() { return history[index]; } };
  win.history = {
    replaceState(_state, _title, href) { history[index] = String(href); },
    pushState(_state, _title, href) { history.splice(++index, Infinity, String(href)); },
    back() {
      assert(index > 0);
      index--;
      win.fire('popstate');
      win.fire('hashchange');
    },
  };
  app.ownerDocument = {
    defaultView: win,
    createElement: tag => new Element(tag),
  };
  mountApp(app);
  const host = key => app.querySelector(`[data-mount="${key}"]`);
  const status = key => app.querySelector(`[data-status="${key}"]`);
  const ready = async key =>
    waitUntil(() => host(key).shadowRoot?.getElementById(views[key][0]) && status(key).hidden, key);
  const active = key => {
    assert.equal(readRoute(win.location.hash).view, key);
    for (const view of Object.keys(views)) {
      assert.equal(nodes[`tab-${view}`].attrs['aria-selected'], String(key === view));
      assert.equal(nodes[`panel-${view}`].hidden, view !== key);
    }
  };
  tabs[2].click();
  tabs[0].click();
  await ready('radar');
  active('radar');
  assert.equal(readRoute(win.location.hash).filters.get('vs'), 'Luka', 'Rapid navigation lost the original deep link');
  history.splice(0, history.length, history[index]);
  index = 0;
  assert(['timeline', 'music', 'concerts'].every(key => !host(key).shadowRoot), 'Inactive panels loaded eagerly');
  const radar = host('radar').shadowRoot;
  assert.equal(radar.getElementById('mode').value, 'both');
  assert.equal(radar.getElementById('vs').value, 'Luka');
  radar.getElementById('vs').value = 'KAITO';
  radar.getElementById('vs').fire('change');
  assert.equal(readRoute(win.location.hash).filters.get('vs'), 'KAITO');

  list.fire('keydown', { target: tabs[0], key: 'ArrowRight' });
  assert(tabs[1].focused && tabs[1].tabIndex === 0 && tabs[0].tabIndex === -1);
  active('radar');
  tabs[1].click();
  await ready('timeline');
  active('timeline');
  const timeline = host('timeline').shadowRoot;
  timeline.getElementById('phase').value = '2';
  timeline.getElementById('phase').fire('change');

  list.fire('keydown', { target: tabs[1], key: 'End' });
  assert(tabs[3].focused && tabs[3].tabIndex === 0);
  tabs[2].click();
  await ready('music');
  active('music');
  tabs[3].click();
  await ready('concerts');
  active('concerts');
  list.fire('keydown', { target: tabs[3], key: 'Home' });
  assert(tabs[0].focused && tabs[0].tabIndex === 0);
  list.fire('focusout', { relatedTarget: app });
  assert.equal(tabs[3].tabIndex, 0);

  win.history.back();
  active('music');
  win.history.back();
  active('timeline');
  assert.equal(timeline.getElementById('phase').value, '2');
  win.history.back();
  active('radar');
  assert.equal(radar.getElementById('vs').value, 'KAITO');
  assert.equal(readRoute(win.location.hash).filters.get('vs'), 'KAITO');
  assert.equal(history.length, 4, 'Back navigation unexpectedly created entries');
}

const shell = await readFile(resolve(site, 'index.html'), 'utf8');
assert(/id=["']research-app["']/.test(shell), 'Missing unified application shell');
assert(!/<iframe\b/i.test(shell), 'Unified shell embeds an iframe');
assert(/role=["']tablist["']/.test(shell), 'Missing tab-list semantics');
const checks = {};
for (const [key, [id, source]] of Object.entries(views)) {
  assert(new RegExp(`data-view=["']${key}["']`).test(shell), `Missing ${key} tab`);
  assert(new RegExp(`id=["']panel-${key}["']`).test(shell), `Missing ${key} panel`);
  assert(new RegExp(`data-mount=["']${key}["']`).test(shell), `Missing ${key} mount`);
  const path = resolve(site, 'assets', `panel-${key}.js`);
  const module = await import(pathToFileURL(path));
  assert.equal(typeof module.initialize, 'function');
  assert(module.css.length && module.html.length);
  assert(!/<iframe\b/i.test(module.html), `${key} is not native to the document`);
  const json = payload(module.html, id);
  const published = await readFile(resolve(repo, source), 'utf8');
  if (key === 'concerts') {
    assert.deepEqual(JSON.parse(json), JSON.parse(published));
    checks.concertProgrammes = checkConcerts(module, json);
    continue;
  }
  assert.equal(json, payload(published, id), `${key} embedded data differs from its published research source`);
  const alias = await readFile(resolve(site, key, 'index.html'), 'utf8');
  checkAlias(alias, key);
  switch (key) {
    case 'radar': checks.radarDimensions = await checkRadar(module, json); break;
    case 'timeline': checks.timelineStates = checkTimeline(module, json); break;
    case 'music': Object.assign(checks, checkMusic(module, json)); break;
  }
}
await checkApplication(shell);
console.log(JSON.stringify({ ...checks, legacyRoutes: 3, tabNavigation: true }));
