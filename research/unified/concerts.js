const singers = __CONCERT_SINGERS__;
const singerNames = new Map(singers.map(([id, name]) => [id, name]));

export function initialize({ document }) {
  const element = name => document.getElementById(`concert-${name}`);
  const data = JSON.parse(element('data').textContent);
  const series = data.series ?? [];
  const seriesSelect = element('series');
  const editionSelect = element('edition');
  const programmeSelect = element('programme');

  function create(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function showText(name, text) {
    const node = element(name);
    node.textContent = text ?? '';
    node.hidden = !text;
  }

  function replaceOptions(select, entries, label, emptyMessage) {
    select.replaceChildren();
    select.disabled = entries.length === 0;
    if (select.disabled) {
      select.append(create('option', emptyMessage));
      return;
    }
    for (const item of entries) {
      const option = create('option', item[label]);
      option.value = item.id;
      select.append(option);
    }
    select.value = entries[0].id;
  }

  function selectedSeries() {
    return series.find(item => item.id === seriesSelect.value);
  }

  function selectedEdition() {
    return selectedSeries()?.editions?.find(item => item.id === editionSelect.value);
  }

  function sourceLink(source, shortText) {
    if (!source?.url) return null;
    let url;
    try {
      url = new URL(source.url);
    } catch {
      return null;
    }
    if (!['https:', 'http:'].includes(url.protocol)) return null;
    const title = source.title || url.hostname;
    const anchor = create('a', shortText || title, 'concert-source-link');
    anchor.href = url.href;
    if (shortText) {
      anchor.title = title;
      anchor.setAttribute('aria-label', `${shortText} · ${title}`);
    }
    return anchor;
  }

  function renderSources(edition) {
    const sourceList = element('sources');
    sourceList.replaceChildren();
    const seen = new Set();
    for (const source of edition?.sources ?? []) {
      const anchor = sourceLink(source);
      if (!anchor || seen.has(anchor.href)) continue;
      seen.add(anchor.href);
      const item = create('li');
      item.append(anchor);
      sourceList.append(item);
    }
    element('provenance').hidden = seen.size === 0;
  }

  function renderChart(slots, total, unit) {
    const credited = slots.filter(slot => Array.isArray(slot.vs));
    const listedUnknown = slots.length - credited.length;
    const complete = total !== null && credited.length === total;
    const subject = unit === '段' ? '节目段' : '曲目';
    const coverage = total === null
      ? `已列 ${slots.length} ${unit} · 署名状态已核验 ${credited.length} ${unit} · 已列${subject}中待核 ${listedUnknown} ${unit} · ${subject}总数待核`
      : `共 ${total} ${unit} · 署名状态已核验 ${credited.length} ${unit} · 待核或未列 ${total - credited.length} ${unit}`;
    showText('count-heading', `六位虚拟歌手的${subject}数`);
    showText('coverage', coverage);
    showText('footnote', `同一${subject}可同时计入多位歌手。百分比以当前口径的${subject}总数为分母。`);

    const chart = element('chart');
    chart.replaceChildren();
    for (const [id, name, color] of singers) {
      const count = credited.filter(slot => slot.vs.includes(id)).length;
      const pending = !complete && count === 0;
      const share = !pending && total > 0 ? count / total * 100 : null;
      const countText = pending ? '待核' : `${complete ? '' : '≥'}${count} ${unit}`;
      let shareText = '';
      if (share !== null) {
        const shownShare = complete ? share : Math.floor(count * 1000 / total) / 10;
        shareText = ` · ${complete ? '' : '≥'}${shownShare.toFixed(1)}%`;
      }
      const item = create('li');
      item.style.setProperty('--concert-color', color);
      item.append(create('span', name, 'concert-chart-name'));
      if (share !== null) {
        const track = create('span', undefined, 'concert-chart-track');
        track.setAttribute('aria-hidden', 'true');
        const bar = create('span', undefined, 'concert-chart-bar');
        bar.style.setProperty('--concert-share', `${share}%`);
        track.append(bar);
        item.append(track);
      }
      const valueClass = pending ? 'concert-chart-value concert-chart-pending' : 'concert-chart-value';
      item.append(create('span', countText + shareText, valueClass));
      chart.append(item);
    }
  }

  function renderTracks(slots, unit) {
    const rows = element('rows');
    rows.replaceChildren();
    const links = slots.map(slot => sourceLink(slot.source, '出处'));
    const hasSources = links.some(Boolean);
    const subject = unit === '段' ? '节目段' : '曲目';
    showText('tracks-heading', `已列${subject}与署名`);
    showText('track-heading', `${subject} / 分组`);
    element('track-source-heading').hidden = !hasSources;
    element('track-list').hidden = slots.length === 0;

    slots.forEach((slot, index) => {
      const row = create('tr');
      const title = create('th', slot.title ?? `${subject}名待核`);
      title.setAttribute('scope', 'row');
      if (slot.group) title.append(create('span', slot.group, 'concert-track-group'));

      let credit = '待核';
      if (Array.isArray(slot.vs)) {
        credit = slot.vs.length ? slot.vs.map(id => singerNames.get(id) ?? id).join('、') : '无署名';
      }
      row.append(title, create('td', credit));
      if (hasSources) {
        const reference = create('td');
        if (links[index]) reference.append(links[index]);
        row.append(reference);
      }
      rows.append(row);
    });
  }

  function renderProgramme() {
    const programme = selectedEdition()?.programmes?.find(item => item.id === programmeSelect.value);
    element('results').hidden = !programme;
    showText('basis', programme?.basis);
    showText('empty', programme ? '' : '这场演出的可核验曲目统计待补。');
    if (!programme) return;

    const slots = programme.slots ?? [];
    const unit = programme.unit || '首';
    const total = Number.isSafeInteger(programme.total_slots) && programme.total_slots >= slots.length
      ? programme.total_slots : null;
    renderChart(slots, total, unit);
    renderTracks(slots, unit);
  }

  function renderEdition() {
    const edition = selectedEdition();
    showText('edition-title', edition?.label);
    showText('edition-meta', [edition?.dates, edition?.format].filter(Boolean).join(' · '));
    showText('edition-summary', edition?.summary);
    replaceOptions(programmeSelect, edition?.programmes ?? [], 'label', '待补');
    renderSources(edition);
    renderProgramme();
  }

  function renderSeries() {
    const current = selectedSeries();
    showText('series-description', current?.description);
    replaceOptions(editionSelect, current?.editions ?? [], 'label', '待补');
    renderEdition();
  }

  showText('as-of', data.as_of ? `资料核验至 ${data.as_of}` : '');
  const notes = data.notes ?? [];
  element('method').hidden = notes.length === 0;
  element('notes').replaceChildren(...notes.map(note => create('li', note)));

  replaceOptions(seriesSelect, series, 'title', '待补');
  seriesSelect.addEventListener('change', renderSeries);
  editionSelect.addEventListener('change', renderEdition);
  programmeSelect.addEventListener('change', renderProgramme);
  renderSeries();
}
