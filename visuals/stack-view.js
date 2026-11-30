(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.AtlasStackView = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  const SVG = 'http://www.w3.org/2000/svg';
  const COLORS = {
    governance: '#6f8cb8', agent: '#f0a634', eval: '#4dd07a',
    redteam: '#e57063', routing: '#5fb6f0', education: '#b478d4'
  };

  function plan(chain, entries, selections = {}) {
    if (!chain || !/^[a-z0-9-]+$/.test(chain.id) || !Array.isArray(chain.chain) || chain.chain.length < 2) {
      throw new Error('Invalid declared stack');
    }
    const byId = new Map(entries.map(node => [node.id, node]));
    const stages = chain.chain.map((step, index) => {
      const allowed = [step.id, ...(step.alternatives || [])];
      const projectId = selections[index] || step.id;
      if (!allowed.includes(projectId) || !byId.has(projectId)) {
        throw new Error('Unknown or undeclared stack choice: ' + projectId);
      }
      return {
        id: chain.id + ':stage:' + index, projectId, index,
        role: step.role, node: byId.get(projectId),
        alternatives: allowed.filter(id => byId.has(id))
      };
    });
    const links = stages.slice(1).map((target, index) => ({
      source: stages[index].id, target: target.id,
      sourceProject: stages[index].projectId, targetProject: target.projectId,
      relation: 'curated-composition', label: 'assembly order',
      verification: 'curator-declared; integration not prevalidated'
    }));
    return {stages, links};
  }

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function svgElement(tag, attributes, text) {
    const node = document.createElementNS(SVG, tag);
    for (const [name, value] of Object.entries(attributes || {})) node.setAttribute(name, String(value));
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function short(text, length) {
    const value = String(text || '');
    return value.length <= length ? value : value.slice(0, length - 3) + '...';
  }

  function serialize(svg) {
    const copy = svg.cloneNode(true);
    const originalNodes = [svg, ...svg.querySelectorAll('*')];
    const copiedNodes = [copy, ...copy.querySelectorAll('*')];
    for (let index = 0; index < originalNodes.length; index++) {
      const style = getComputedStyle(originalNodes[index]);
      for (const key of ['fill', 'stroke', 'stroke-width', 'font-family', 'font-size', 'font-weight']) {
        copiedNodes[index].style.setProperty(key, style.getPropertyValue(key));
      }
    }
    return new XMLSerializer().serializeToString(copy);
  }

  function download(svg, chain) {
    const blob = new Blob([serialize(svg)], {type: 'image/svg+xml'});
    const url = URL.createObjectURL(blob);
    const link = element('a');
    link.href = url; link.download = chain.id + '.svg';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 0);
  }

  function mount(host, chain, entries, options = {}) {
    const selections = {};
    let currentSvg = null;
    const onSelect = node => { if (options.onSelect) options.onSelect(node); };
    const isMatch = node => !options.isMatch || options.isMatch(node);

    function render() {
      const graph = plan(chain, entries, selections);
      host.replaceChildren();
      host.append(element('h2', chain.name, 'stack-title'));
      host.append(element('p',
        graph.stages.length + ' layers | ' + graph.links.length +
        ' directed curated connections. Build order, not verified dependency or runtime call order.',
        'stack-caption'));
      const toolbar = element('div', undefined, 'stack-toolbar');
      const clear = element('button', 'Return to catalog');
      clear.type = 'button';
      clear.onclick = () => { if (options.onClear) options.onClear(); };
      const exportButton = element('button', 'Export stack SVG');
      exportButton.type = 'button'; exportButton.onclick = () => download(currentSvg, chain);
      toolbar.append(clear, exportButton);
      host.append(toolbar);
      const svg = svgElement('svg', {
        viewBox: '0 0 1100 ' + (graph.stages.length * 68 + 28),
        class: 'stack-diagram', role: 'img',
        'aria-label': chain.name + ': complete labelled assembly path; not a prevalidated integration'
      });
      const definitions = svgElement('defs');
      const markerId = 'stack-arrow-' + chain.id;
      const marker = svgElement('marker', {
        id: markerId, viewBox: '0 0 10 10', refX: 9, refY: 5,
        markerWidth: 4, markerHeight: 4, orient: 'auto-start-reverse'
      });
      marker.append(svgElement('path', {d: 'M 0 0 L 10 5 L 0 10 Z', class: 'stack-arrow-head'}));
      definitions.append(marker); svg.append(definitions);
      graph.links.forEach((link, index) => {
        const y = 16 + index * 68 + 50;
        const group = svgElement('g', {
          class: 'stack-link', 'data-source': link.source, 'data-target': link.target,
          'data-relation': link.relation
        });
        group.append(svgElement('path', {
          d: 'M 430 ' + y + ' L 430 ' + (y + 18 - 4),
          'marker-end': 'url(#' + markerId + ')'
        }));
        group.append(svgElement('text', {x: 448, y: y + 13, class: 'stack-link-label'}, link.label));
        group.append(svgElement('title', {}, link.verification));
        svg.append(group);
      });
      const accessible = element('ol', undefined, 'stack-accessible-list');
      graph.stages.forEach(stage => {
        const y = 16 + stage.index * 68;
        const matches = isMatch(stage.node);
        const group = svgElement('g', {
          class: 'stack-node' + (matches ? '' : ' stack-filter-mismatch'),
          tabindex: 0, role: 'button', 'data-project-id': stage.projectId,
          'data-stage': stage.index,
          'aria-label': 'Layer ' + (stage.index + 1) + ': ' + stage.role + ', ' +
            stage.node.name + (matches ? '' : ', outside active catalog filters')
        });
        group.append(svgElement('rect', {x: 180, y, width: 500, height: 50, rx: 8, class: 'stack-card'}));
        group.append(svgElement('rect', {
          x: 180, y, width: 6, height: 50, rx: 3,
          fill: COLORS[stage.node.category] || COLORS.governance
        }));
        group.append(svgElement('text', {x: 146, y: y + 34, class: 'stack-number'}, stage.index + 1));
        group.append(svgElement('text', {x: 200, y: y + 23, class: 'stack-name'}, short(stage.node.name, 48)));
        group.append(svgElement('text', {x: 200, y: y + 46, class: 'stack-role'}, short(stage.role, 60)));
        const mas = Number.isInteger(stage.node.mas) ? stage.node.mas + '/5' : 'N/A (non-inference)';
        group.append(svgElement('text', {x: 704, y: y + 23, class: 'stack-meta'},
          (stage.node.license || 'License unrecorded') + ' | MAS ' + mas));
        group.append(svgElement('text', {x: 704, y: y + 46, class: 'stack-meta'},
          matches ? stage.node.deployment_posture : 'Outside active filters — retained to show the full stack'));
        group.append(svgElement('title', {},
          stage.node.name + ' - ' + stage.role + '. Candidate composition; validate interfaces and deployment.'));
        group.onclick = () => onSelect(stage.node);
        group.onkeydown = event => {
          if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onSelect(stage.node); }
        };
        svg.append(group);
        const item = element('li');
        const button = element('button', (stage.index + 1) + '. ' + stage.node.name + ' - ' + stage.role);
        button.type = 'button'; button.onclick = () => onSelect(stage.node);
        item.append(button, element('p',
          (matches ? '' : 'Outside active filters. ') + (stage.node.license || '') + ' | MAS ' + mas));
        accessible.append(item);
      });
      currentSvg = svg;
      const textView = element('details', undefined, 'stack-text-view');
      textView.append(element('summary', 'Text stack and project details'), accessible);
      textView.open = window.matchMedia('(max-width: 600px)').matches;
      host.append(svg, textView);
      const alternatives = element('details', undefined, 'stack-alternatives');
      alternatives.append(element('summary', 'Explore candidate alternatives - compatibility is not prevalidated'));
      const choices = element('div', undefined, 'stack-choices');
      graph.stages.forEach(stage => {
        const label = element('label', (stage.index + 1) + '. ' + stage.role);
        const select = element('select');
        select.setAttribute('aria-label', 'Candidate project for layer ' + (stage.index + 1));
        for (const id of stage.alternatives) {
          const node = entries.find(item => item.id === id);
          const option = element('option', node.name + (isMatch(node) ? '' : ' (outside active filters)'));
          option.value = id; select.append(option);
        }
        select.value = stage.projectId;
        select.onchange = () => { selections[stage.index] = select.value; render(); };
        label.append(select); choices.append(label);
      });
      alternatives.append(choices); host.append(alternatives);
      host.append(element('p',
        'Source: companion/supply_chains.yaml. Arrows show curator-selected assembly order. ' +
        'Verify APIs, licences, model/config choices, egress, state, and custodian authority in the actual deployment.',
        'stack-caption'));
    }
    const resize = () => {
      const textView = host.querySelector('.stack-text-view');
      if (textView && window.matchMedia('(max-width: 600px)').matches) textView.open = true;
    };
    window.addEventListener('resize', resize);
    render();
    return {refresh: render, serialize: () => serialize(currentSvg), destroy: () => {
      window.removeEventListener('resize', resize);
      host.replaceChildren();
    }};
  }

  return Object.freeze({plan, mount});
});
