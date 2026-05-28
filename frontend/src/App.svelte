<script lang="ts">
  import { onMount } from 'svelte';
  import { getFallbackProviders, loadLlmProviders, sendLlmRequest, type LlmProvider, type LlmProviderKind } from './llmClient';
  import { buildClientPlot, svgToPngBlob, type PlotPayload, type PlotResult, type PlotStyle, type RegionSummary } from './vennClient';

  type SourceRow = {
    id: string;
    name: string;
    items: string;
  };

  type PlotHotspot = {
    id: string;
    label: string;
    count: number;
    style: string;
  };

  type StylePreset = {
    id: string;
    name: string;
    note: string;
    style: PlotStyle;
  };

  const id = () => (crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).slice(2));
  const inspectedItemsPerPage = 10;
  const scientificPresets: StylePreset[] = [
    {
      id: 'okabe-ito',
      name: 'Okabe-Ito colorblind safe',
      note: 'Best default for journals and mixed audiences.',
      style: {
        fill_colors: ['#0072B2', '#D55E00', '#009E73', '#CC79A7', '#E69F00'],
        fill_alpha: 0.24,
        stroke_color: '#2F3A45',
        stroke_width: 2.1,
        show_set_labels: true,
        set_label_font_size: 9.9,
        show_region_labels: true,
        region_label_font_size: 10.2
      }
    },
    {
      id: 'datanovia-ggvenn',
      name: 'Datanovia ggvenn',
      note: 'Matches the four-set ggvenn reference palette from Datanovia.',
      style: {
        fill_colors: ['#0073C2', '#EFC000', '#868686', '#CD534C', '#7AA6DC'],
        fill_alpha: 0.34,
        stroke_color: '#000000',
        stroke_width: 1.6,
        show_set_labels: true,
        set_label_font_size: 10.3,
        show_region_labels: true,
        region_label_font_size: 10.0
      }
    },
    {
      id: 'nature-muted',
      name: 'Nature muted',
      note: 'Soft restrained colors for dense figures.',
      style: {
        fill_colors: ['#4E79A7', '#F28E2B', '#59A14F', '#B07AA1', '#EDC948'],
        fill_alpha: 0.22,
        stroke_color: '#3C4652',
        stroke_width: 1.8,
        show_set_labels: true,
        set_label_font_size: 9.5,
        show_region_labels: true,
        region_label_font_size: 9.8
      }
    },
    {
      id: 'nejm-crisp',
      name: 'Clinical crisp',
      note: 'Higher contrast outlines for reports and slides.',
      style: {
        fill_colors: ['#3366A6', '#C44E52', '#55A868', '#8172B3', '#CCB974'],
        fill_alpha: 0.2,
        stroke_color: '#1F2933',
        stroke_width: 2.6,
        show_set_labels: true,
        set_label_font_size: 10.2,
        show_region_labels: true,
        region_label_font_size: 10.5
      }
    },
    {
      id: 'grayscale-print',
      name: 'Grayscale print',
      note: 'Safe for black-and-white review copies.',
      style: {
        fill_colors: ['#2F2F2F', '#686868', '#9A9A9A', '#C2C2C2', '#E0E0E0'],
        fill_alpha: 0.24,
        stroke_color: '#111111',
        stroke_width: 2.0,
        show_set_labels: true,
        set_label_font_size: 9.9,
        show_region_labels: true,
        region_label_font_size: 10.2
      }
    }
  ];

  const maxSourceCount = 4;
  let sources: SourceRow[] = [
    {
      id: id(),
      name: 'List A',
      items: 'alpha\nbeta\ngamma\nshared-1\nshared-2'
    },
    {
      id: id(),
      name: 'List B',
      items: 'beta\ndelta\nshared-1\nshared-3'
    },
    {
      id: id(),
      name: 'List C',
      items: 'gamma\nepsilon\nshared-1\nshared-3'
    }
  ];
  let figureTitle = '';
  let labelMode: PlotPayload['label_mode'] = 'count_percent';
  let dpi = 300;
  let selectedPresetId = scientificPresets[0].id;
  let plotStyle: PlotStyle = cloneStyle(scientificPresets[0].style);
  let result: PlotResult | null = null;
  let plotLoading = false;
  let plotUpdatedAt = '';
  let plotError = '';
  let downloadError = '';
  let selectedRegionId = '';
  let lastSelectedRegionId = '';
  let selectedItemPage = 1;
  let selectedItemPageCount = 1;
  let selectedItemPageStart = 0;
  let selectedRegion: RegionSummary | null = null;
  let plotSvgElement: HTMLDivElement | null = null;
  let selectedItems: string[] = [];
  let visibleSelectedItems: string[] = [];
  let shouldPaginateSelectedItems = false;
  let plotHotspots: PlotHotspot[] = [];
  let llmProviders: LlmProvider[] = getFallbackProviders();
  let selectedProviderId = llmProviders[0].id;
  let selectedModelId = llmProviders[0].models[0]?.id ?? '';
  let customModelId = 'custom-model';
  let customProviderKind: LlmProviderKind = 'openai-compatible';
  let llmEndpoint = llmProviders[0].baseUrl;
  let llmApiKey = '';
  let llmQuestion = 'Summarize the dominant exact-overlap patterns and comment on whether this figure is publication-ready.';
  let llmLoading = false;
  let llmError = '';
  let llmAnswer = '';
  let llmContext: ReturnType<typeof buildLlmContext> = null;
  let promptPreview = '';

  $: exactRegions = result ? result.summary.regions : [];
  $: topRegions = [...exactRegions].sort((a, b) => b.count - a.count || a.degree - b.degree || a.label.localeCompare(b.label));
  $: if (topRegions.length && !topRegions.some((region) => regionId(region) === selectedRegionId)) selectedRegionId = regionId(topRegions[0]);
  $: if (!topRegions.length && selectedRegionId) selectedRegionId = '';
  $: selectedRegion = topRegions.find((region) => regionId(region) === selectedRegionId) ?? null;
  $: selectedItems = selectedRegion?.items ?? [];
  $: selectedItemPageCount = Math.max(1, Math.ceil(selectedItems.length / inspectedItemsPerPage));
  $: if (selectedRegionId !== lastSelectedRegionId) {
    lastSelectedRegionId = selectedRegionId;
    selectedItemPage = 1;
  }
  $: if (selectedItemPage > selectedItemPageCount) selectedItemPage = selectedItemPageCount;
  $: if (selectedItemPage < 1) selectedItemPage = 1;
  $: selectedItemPageStart = (selectedItemPage - 1) * inspectedItemsPerPage;
  $: visibleSelectedItems = selectedItems.slice(selectedItemPageStart, selectedItemPageStart + inspectedItemsPerPage);
  $: shouldPaginateSelectedItems = selectedItems.length > inspectedItemsPerPage;
  $: plotHotspots = result ? buildPlotHotspots(result) : [];
  $: if (result && plotSvgElement) bindSvgRegionLabels(plotSvgElement);
  $: selectedProvider = llmProviders.find((provider) => provider.id === selectedProviderId) ?? llmProviders[0];
  $: selectedModel = selectedProvider?.models.find((model) => model.id === selectedModelId) ?? selectedProvider?.models[0];
  $: isCustomProvider = selectedProvider?.id === 'custom-local';
  $: activeModelId = isCustomProvider ? customModelId.trim() : selectedModelId;
  $: activeProvider = isCustomProvider && selectedProvider ? { ...selectedProvider, kind: customProviderKind } : selectedProvider;
  $: selectedModelSupportsImage = Boolean(selectedModel?.supportsImage);
  $: shouldAttachFigureImage = selectedModelSupportsImage;
  $: llmContext = buildLlmContext(result, topRegions, shouldAttachFigureImage, labelMode, dpi, selectedPresetId, plotStyle);
  $: promptPreview = buildLlmPrompt(llmContext, llmQuestion);

  onMount(() => {
    void generatePlot();
  });

  function buildPayload(): PlotPayload {
    return {
      sources: sources.map((source) => ({ name: source.name, items: source.items })),
      label_mode: labelMode,
      dpi,
      title: figureTitle,
      style: plotStyle
    };
  }

  function cloneStyle(style: PlotStyle): PlotStyle {
    return { ...style, fill_colors: [...style.fill_colors] };
  }

  function applyStylePreset(presetId: string) {
    if (presetId === 'custom') {
      selectedPresetId = 'custom';
      return;
    }
    const preset = scientificPresets.find((candidate) => candidate.id === presetId) ?? scientificPresets[0];
    selectedPresetId = preset.id;
    plotStyle = cloneStyle(preset.style);
  }

  function updateFillColor(index: number, color: string) {
    plotStyle = {
      ...plotStyle,
      fill_colors: plotStyle.fill_colors.map((currentColor, colorIndex) => (colorIndex === index ? color : currentColor))
    };
    selectedPresetId = 'custom';
  }

  function updatePlotStyle<K extends keyof PlotStyle>(key: K, value: PlotStyle[K]) {
    plotStyle = { ...plotStyle, [key]: value };
    selectedPresetId = 'custom';
  }

  async function hydrateProviderCatalog() {
    try {
      const providers = await loadLlmProviders();
      llmProviders = providers;
      const preferred = providers.find((provider) => provider.id === selectedProviderId) ?? providers.find((provider) => provider.id === 'openai') ?? providers[0];
      selectedProviderId = preferred.id;
      selectedModelId = preferred.models.find((model) => model.supportsImage)?.id ?? preferred.models[0]?.id ?? '';
      llmEndpoint = preferred.baseUrl;
    } catch (error) {
      console.warn(error instanceof Error ? `Could not load models.dev metadata: ${error.message}` : 'Could not load models.dev metadata.');
    }
  }

  function selectProvider(providerId: string) {
    const provider = llmProviders.find((candidate) => candidate.id === providerId) ?? llmProviders[0];
    selectedProviderId = provider.id;
    selectedModelId = provider.models.find((model) => model.supportsImage)?.id ?? provider.models[0]?.id ?? '';
    llmEndpoint = provider.baseUrl;
  }

  function anonymizedName(index: number) {
    return `List ${String.fromCharCode(65 + index)}`;
  }

  function anonymizeRegionLabel(region: RegionSummary, sourceMap: Map<string, string>) {
    const included = region.source_names.map((name) => sourceMap.get(name) ?? name).join(' ∩ ');
    if (!region.excluded_source_names.length) return included;
    return `${included}, excluding ${region.excluded_source_names.map((name) => sourceMap.get(name) ?? name).join(' ∪ ')}`;
  }

  function buildLlmContext(
    plotResult: PlotResult | null,
    regions: RegionSummary[],
    includeFigureImage: boolean,
    activeLabelMode: PlotPayload['label_mode'],
    activeDpi: number,
    activePresetId: string,
    activeStyle: PlotStyle
  ) {
    if (!plotResult) return null;
    const sourceMap = new Map(plotResult.summary.sets.map((set, index) => [set.name, anonymizedName(index)]));
    return {
      privacy: {
        source_names_anonymized: true,
        raw_source_identifiers_included: false,
        selected_region_items_included: false,
        figure_image_included: includeFigureImage
      },
      source_count: plotResult.summary.source_count,
      union_size: plotResult.summary.union_size,
      label_mode: activeLabelMode,
      sets: plotResult.summary.sets.map((set, index) => ({
        name: anonymizedName(index),
        count: set.count,
        percent_of_union: Number(set.percent_of_union.toFixed(1))
      })),
      exact_regions: regions.map((region) => ({
        label: anonymizeRegionLabel(region, sourceMap),
        degree: region.degree,
        count: region.count,
        percent_of_union: Number(region.percent_of_union.toFixed(1))
      })),
      pairwise: plotResult.summary.pairwise.map((row) => ({
        left: sourceMap.get(row.left) ?? row.left,
        right: sourceMap.get(row.right) ?? row.right,
        count: row.count,
        jaccard: Number(row.jaccard.toFixed(1)),
        percent_of_left: Number(row.percent_of_left.toFixed(1)),
        percent_of_right: Number(row.percent_of_right.toFixed(1))
      })),
      figure_settings: {
        dpi: activeDpi,
        style_preset: activePresetId,
        fill_alpha: activeStyle.fill_alpha,
        stroke_width: activeStyle.stroke_width,
        show_set_labels: activeStyle.show_set_labels,
        show_region_labels: activeStyle.show_region_labels
      }
    };
  }

  function buildLlmPrompt(context: typeof llmContext, question: string) {
    if (!context) return 'Render a figure first to preview the prompt context.';
    return `You are reviewing a Venn diagram for scientific publication. Use the structured JSON as the source of truth for counts and percentages. If an image is attached, use it only for visual/layout assessment. Do not infer raw source identifiers; they are intentionally not included.\n\nUser request:\n${question.trim() || 'Summarize the result and assess publication readiness.'}\n\nStructured result JSON:\n${JSON.stringify(context, null, 2)}`;
  }

  async function pngDataUrlFromResult(plotResult: PlotResult) {
    const anonymizedPayload = buildPayload();
    anonymizedPayload.sources = anonymizedPayload.sources.map((source, index) => ({ ...source, name: anonymizedName(index) }));
    anonymizedPayload.title = '';
    const anonymizedPlot = buildClientPlot(anonymizedPayload);
    const blob = await svgToPngBlob(anonymizedPlot.image_svg);
    return await new Promise<string>((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result));
      reader.onerror = () => reject(new Error('Could not encode figure image for LLM request'));
      reader.readAsDataURL(blob);
    });
  }

  async function askLlm() {
      if (!activeProvider || !selectedModel) return;
    llmLoading = true;
    llmError = '';
    llmAnswer = '';
    try {
      const currentResult = result ?? buildClientPlot(buildPayload());
      result = currentResult;
      const imageDataUrl = shouldAttachFigureImage ? await pngDataUrlFromResult(currentResult) : undefined;
      llmAnswer = await sendLlmRequest({
        provider: activeProvider,
        model: activeModelId,
        endpoint: llmEndpoint,
        apiKey: llmApiKey,
        prompt: promptPreview,
        imageDataUrl
      });
    } catch (error) {
      llmError = error instanceof Error ? error.message : 'LLM request failed';
    } finally {
      llmLoading = false;
    }
  }

  function addSource() {
    if (sources.length >= maxSourceCount) return;
    const nextName = `List ${String.fromCharCode(65 + sources.length)}`;
    sources = [...sources, { id: id(), name: nextName, items: '' }];
  }

  function removeSource(sourceId: string) {
    if (sources.length <= 1) return;
    sources = sources.filter((source) => source.id !== sourceId);
  }

  function itemCount(items: string) {
    const values = items
      .split(/[\n,;\t]+/)
      .map((value) => value.trim())
      .filter(Boolean);
    return new Set(values).size;
  }

  function regionId(region: RegionSummary) {
    return region.source_names.join('\u001f');
  }

  function selectRegion(region: RegionSummary) {
    selectedRegionId = regionId(region);
  }

  function selectRegionById(regionId: string) {
    selectedRegionId = regionId;
  }

  function bindSvgRegionLabels(container: HTMLDivElement) {
    if (container.dataset.bound === 'true') return;
    container.dataset.bound = 'true';
    container.addEventListener('click', (event) => {
      const target = event.target instanceof Element ? event.target.closest<SVGGElement>('[data-region-id]') : null;
      const regionId = target?.dataset.regionId ? decodeURIComponent(target.dataset.regionId) : '';
      if (regionId) selectRegionById(regionId);
    });
  }

  function setSelectedItemPage(page: number) {
    selectedItemPage = Math.min(Math.max(page, 1), selectedItemPageCount);
  }

  function handleRegionRowKeydown(event: KeyboardEvent, region: RegionSummary) {
    if (event.key !== 'Enter' && event.key !== ' ') return;
    event.preventDefault();
    selectRegion(region);
  }

  function hotspotStyle(x: number, y: number, width = 15, height = 10) {
    const left = ((x + 3.35) / 6.7) * 100;
    const top = ((2.75 - y) / 5.4) * 100;
    return `left:${left}%;top:${top}%;width:${width}%;height:${height}%;`;
  }

  function hotspotSpecs(sourceCount: number) {
    if (sourceCount === 1) return [{ indexes: [0], x: 0, y: 0, width: 18, height: 12 }];
    if (sourceCount === 2) {
      return [
        { indexes: [0], x: -1.28, y: 0, width: 16, height: 13 },
        { indexes: [1], x: 1.28, y: 0, width: 16, height: 13 },
        { indexes: [0, 1], x: 0, y: 0, width: 15, height: 12 }
      ];
    }
    if (sourceCount === 3) {
      return [
        { indexes: [0], x: 0, y: 1.35, width: 16, height: 10 },
        { indexes: [1], x: -1.15, y: -0.86, width: 16, height: 10 },
        { indexes: [2], x: 1.15, y: -0.86, width: 16, height: 10 },
        { indexes: [0, 1], x: -0.72, y: 0.42, width: 14, height: 10 },
        { indexes: [0, 2], x: 0.72, y: 0.42, width: 14, height: 10 },
        { indexes: [1, 2], x: 0, y: -1.12, width: 14, height: 10 },
        { indexes: [0, 1, 2], x: 0, y: -0.18, width: 13, height: 9 }
      ];
    }
    return [{ indexes: Array.from({ length: sourceCount }, (_value, index) => index), x: 0, y: 0, width: 14, height: 10 }];
  }

  function buildPlotHotspots(plotResult: PlotResult): PlotHotspot[] {
    const setNames = plotResult.summary.sets.map((set) => set.name);
    return hotspotSpecs(plotResult.summary.source_count)
      .map((spec) => {
        const names = spec.indexes.map((index) => setNames[index]);
        const region = plotResult.summary.regions.find(
          (candidate) => candidate.source_names.length === names.length && candidate.source_names.every((name, index) => name === names[index])
        );
        if (!region) return null;
        return {
          id: regionId(region),
          label: region.label,
          count: region.count,
          style: hotspotStyle(spec.x, spec.y, spec.width, spec.height)
        };
      })
      .filter((hotspot): hotspot is PlotHotspot => Boolean(hotspot));
  }

  function filenameSafe(value: string) {
    return value.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'selected-region';
  }

  function downloadSelectedItemsTsv() {
    if (!selectedRegion || !selectedItems.length) return;
    const tsv = `${selectedItems.join('\n')}\n`;
    const blob = new Blob([tsv], { type: 'text/tab-separated-values;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `exactvenn-${filenameSafe(selectedRegion.label)}-items.tsv`;
    link.click();
    URL.revokeObjectURL(url);
  }

  async function generatePlot() {
    plotLoading = true;
    plotUpdatedAt = '';
    plotError = '';
    try {
      await Promise.resolve();
      result = buildClientPlot(buildPayload());
      selectedRegionId = '';
      selectedItemPage = 1;
      plotUpdatedAt = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    } catch (error) {
      plotError = error instanceof Error ? error.message : 'Plot generation failed';
    } finally {
      plotLoading = false;
    }
  }

  async function downloadPng() {
    downloadError = '';
    try {
      const currentResult = buildClientPlot(buildPayload());
      result = currentResult;
      plotError = '';
      plotUpdatedAt = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
      const blob = await svgToPngBlob(currentResult.image_svg);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'exactvenn-result.png';
      link.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      downloadError = error instanceof Error ? error.message : 'Download failed';
    }
  }
</script>

<a class="skip-link" href="#diagram-preview">Skip to diagram preview</a>

<main class="shell">
  <section class="hero" aria-labelledby="app-title">
    <div class="hero-copy">
      <div class="hero-brand">
        <img class="brand-logo" src="/icon.svg" alt="" aria-hidden="true" />
        <div>
          <p class="eyebrow">Exact overlaps from private lists</p>
          <h1 id="app-title">ExactVenn</h1>
        </div>
      </div>
      <p class="lede">Turn up to four lists into a clear Venn diagram, exact intersection table, and publication-ready PNG. Everything runs in your browser, so your identifiers stay local.</p>
      <div class="hero-trust" aria-label="Key product qualities">
        <span>Browser-local analysis</span>
        <span>Exact regions</span>
        <span>Publication PNG</span>
      </div>
    </div>
    <div class="hero-card" aria-live="polite">
      <span class="metric-label">Total unique items</span>
      <strong>{result?.summary.union_size ?? '—'}</strong>
      <span class="metric-label">across all lists</span>
    </div>
  </section>

  <ol class="workflow-steps" aria-label="Workflow">
    <li><strong>1</strong><span>Paste lists</span></li>
    <li><strong>2</strong><span>Update figure</span></li>
    <li><strong>3</strong><span>Inspect regions</span></li>
    <li><strong>4</strong><span>Export PNG or TSV</span></li>
  </ol>

  <section class="workspace" aria-label="List comparison workspace">
    <aside class="panel source-panel" aria-labelledby="input-heading">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Input</p>
          <h2 id="input-heading">Lists to compare</h2>
          <p class="panel-copy">Paste one list per card. Use genes, IDs, sample names, terms, or any text values; duplicates within a list are counted once.</p>
        </div>
        <div class="panel-actions">
          <span class="source-limit">{sources.length}/{maxSourceCount} lists</span>
          <button type="button" class="ghost" on:click={addSource} disabled={sources.length >= maxSourceCount}>Add list</button>
        </div>
      </div>

      {#each sources as source, index (source.id)}
        <article class="source-card" style={`--accent:${plotStyle.fill_colors[index % plotStyle.fill_colors.length]}`} aria-label={`${source.name} input`}>
          <div class="source-topline">
            <label>
              <span>List name</span>
              <input bind:value={source.name} maxlength="80" />
            </label>
            <button type="button" class="icon-button" on:click={() => removeSource(source.id)} disabled={sources.length <= 1} aria-label={`Remove ${source.name}`}>×</button>
          </div>
          <label>
            <span>Items</span>
            <textarea bind:value={source.items} aria-describedby={`source-count-${source.id}`} placeholder="Paste one item per line, or separate items with commas, semicolons, or tabs." />
          </label>
          <p class="source-count" id={`source-count-${source.id}`}>{itemCount(source.items)} unique item(s)</p>
        </article>
      {/each}

      <div class="controls" aria-label="Figure settings">
        <label>
          <span>Title (optional)</span>
          <input bind:value={figureTitle} maxlength="120" placeholder="Leave blank to export without a title" />
        </label>
        <div class="label-mode-control">
          <span>Overlap labels</span>
          <div class="label-mode-switch" aria-label="Overlap label display mode">
            <button type="button" class:active={labelMode === 'count'} aria-pressed={labelMode === 'count'} on:click={() => (labelMode = 'count')}>Count</button>
            <button type="button" class:active={labelMode === 'percent'} aria-pressed={labelMode === 'percent'} on:click={() => (labelMode = 'percent')}>Percentage</button>
            <button type="button" class:active={labelMode === 'count_percent'} aria-pressed={labelMode === 'count_percent'} on:click={() => (labelMode = 'count_percent')}>Both</button>
          </div>
        </div>
        <label>
          <span>PNG resolution</span>
          <input type="number" min="300" max="600" bind:value={dpi} />
        </label>

        <div class="style-controls">
          <div class="style-heading">
            <div>
              <span>Style</span>
              <p>{scientificPresets.find((preset) => preset.id === selectedPresetId)?.note ?? 'Custom publication style.'}</p>
            </div>
          </div>
          <label>
            <span>Preset</span>
            <select value={selectedPresetId} on:change={(event) => applyStylePreset(event.currentTarget.value)}>
              {#each scientificPresets as preset}
                <option value={preset.id}>{preset.name}</option>
              {/each}
              <option value="custom">Custom</option>
            </select>
          </label>

          <div class="color-grid" aria-label="List fill colors">
            {#each plotStyle.fill_colors.slice(0, maxSourceCount) as color, index}
              <label>
                <span>{String.fromCharCode(65 + index)}</span>
                <input type="color" value={color} on:input={(event) => updateFillColor(index, event.currentTarget.value)} />
              </label>
            {/each}
          </div>

          <div class="control-grid two-up">
            <label>
              <span>Fill opacity</span>
              <input type="range" min="0.05" max="0.85" step="0.01" value={plotStyle.fill_alpha} on:input={(event) => updatePlotStyle('fill_alpha', Number(event.currentTarget.value))} />
              <small>{Math.round(plotStyle.fill_alpha * 100)}% opacity</small>
            </label>
            <label>
              <span>Stroke width</span>
              <input type="range" min="0" max="8" step="0.1" value={plotStyle.stroke_width} on:input={(event) => updatePlotStyle('stroke_width', Number(event.currentTarget.value))} />
              <small>{plotStyle.stroke_width.toFixed(1)} pt</small>
            </label>
          </div>

          <div class="control-grid two-up">
            <label>
              <span>Stroke color</span>
              <input type="color" value={plotStyle.stroke_color} on:input={(event) => updatePlotStyle('stroke_color', event.currentTarget.value)} />
            </label>
            <label>
              <span>List label size</span>
              <input type="number" min="6" max="18" step="0.5" value={plotStyle.set_label_font_size} disabled={!plotStyle.show_set_labels} on:input={(event) => updatePlotStyle('set_label_font_size', Number(event.currentTarget.value))} />
            </label>
          </div>

          <label class="toggle-row">
            <input type="checkbox" checked={plotStyle.show_set_labels} on:change={(event) => updatePlotStyle('show_set_labels', event.currentTarget.checked)} />
            <span>Show list labels</span>
          </label>
          <label class="toggle-row">
            <input type="checkbox" checked={plotStyle.show_region_labels} on:change={(event) => updatePlotStyle('show_region_labels', event.currentTarget.checked)} />
            <span>Show overlap labels</span>
          </label>
          <label>
            <span>Overlap label size</span>
            <input type="number" min="6" max="20" step="0.5" value={plotStyle.region_label_font_size} disabled={!plotStyle.show_region_labels} on:input={(event) => updatePlotStyle('region_label_font_size', Number(event.currentTarget.value))} />
          </label>
        </div>

        <div class="action-row">
          <button type="button" class="primary" on:click={generatePlot} disabled={plotLoading}>{plotLoading ? 'Rendering...' : 'Update figure'}</button>
          <button type="button" class="secondary" on:click={downloadPng} disabled={!result}>Download PNG</button>
        </div>
        <p class="hint">Update the figure after changing lists or styling. Downloads use the current settings.</p>
        {#if plotError}<p class="error" role="alert">{plotError}</p>{/if}
        {#if downloadError}<p class="error" role="alert">{downloadError}</p>{/if}
      </div>
    </aside>

    <section class="panel plot-panel" aria-labelledby="diagram-preview">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Output</p>
          <h2 id="diagram-preview">Diagram preview</h2>
          <p class="panel-copy">Review the diagram, inspect exact regions, and download a clean PNG for reports, slides, or manuscripts.</p>
        </div>
        <div class="plot-status">
          <span class="pill">{dpi} DPI PNG</span>
          {#if plotUpdatedAt && !plotLoading}<span class="updated-pill">Updated {plotUpdatedAt}</span>{/if}
        </div>
      </div>
      <div class:updating={plotLoading} class="plot-frame" aria-busy={plotLoading} aria-live="polite">
        {#if result}
          <div class="plot-svg" role="group" aria-label="Generated Venn diagram" bind:this={plotSvgElement}>{@html result.image_svg}</div>
          <div class="plot-hotspots" aria-label="Inspectable overlap regions">
            {#each plotHotspots as hotspot}
                <button
                  type="button"
                  class:selected={selectedRegionId === hotspot.id}
                  class="plot-hotspot"
                style={hotspot.style}
                title={`Inspect ${hotspot.label}: ${hotspot.count} item(s)`}
                aria-label={`Inspect ${hotspot.label}, ${hotspot.count} item(s)`}
                on:click={() => selectRegionById(hotspot.id)}
              >
                <span>{hotspot.count}</span>
              </button>
            {/each}
          </div>
        {:else}
          <div class="empty-state">Add or edit your lists, then update the figure to preview the export.</div>
        {/if}
        {#if plotLoading}
          <div class="plot-overlay">
            <span class="spinner" aria-hidden="true"></span>
            <strong>{result ? 'Updating figure' : 'Building figure'}</strong>
            <small>Recomputing overlaps.</small>
          </div>
        {/if}
      </div>
      {#if result}
        <div class="interaction-hint" role="note">
          Click an overlap label or table row to inspect the exact items in that region.
        </div>
        <div class="figure-caption">
          <strong>{result.summary.source_count}-list Venn diagram.</strong>
          <span>Exact regions across {result.summary.union_size} unique item(s). Percentages use all unique items as the denominator. Ellipse sizes are schematic, not area-proportional.</span>
        </div>
      {/if}

      {#if result}
        <div class="summary-grid">
          {#each result.summary.sets as set}
            <div class="stat-card">
              <span>{set.name}</span>
              <strong>{set.count}</strong>
              <small>{set.percent_of_union.toFixed(1)}% of total</small>
            </div>
          {/each}
        </div>

        <div class="table-wrap" aria-label="Exact overlap regions">
          <div class="table-heading">
            <h3>Exact regions</h3>
            <span>{topRegions.length} region(s)</span>
          </div>
          <table>
            <thead>
              <tr><th>Region</th><th>Items</th><th>% of total</th></tr>
            </thead>
            <tbody>
              {#each topRegions as region}
                <tr
                  aria-pressed={selectedRegionId === regionId(region)}
                  class:selected={selectedRegionId === regionId(region)}
                  on:click={() => selectRegion(region)}
                  on:keydown={(event) => handleRegionRowKeydown(event, region)}
                  role="button"
                  tabindex="0"
                >
                  <td>{region.label}</td>
                  <td>{region.count}</td>
                  <td>{region.percent_of_union.toFixed(1)}%</td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>

        <div class="table-wrap inspector-wrap" aria-label="Selected region item inspector">
          <div class="table-heading inspector-heading">
            <div>
              <h3>Items in selected region</h3>
              <p>{selectedRegion ? selectedRegion.label : 'Select a diagram label or table row to inspect the matching items.'}</p>
            </div>
            <div class="inspector-actions">
              <span>{selectedRegion?.count ?? 0} item(s)</span>
              <button type="button" class="secondary compact" on:click={downloadSelectedItemsTsv} disabled={!selectedRegion || !selectedItems.length}>Download TSV</button>
            </div>
          </div>
          {#if selectedRegion}
            {#if selectedItems.length}
              <table>
                <thead>
                  <tr><th>#</th><th>Item</th></tr>
                </thead>
                <tbody>
                  {#each visibleSelectedItems as item, index}
                    <tr><td>{selectedItemPageStart + index + 1}</td><td>{item}</td></tr>
                  {/each}
                </tbody>
              </table>
              {#if shouldPaginateSelectedItems}
                <div class="pagination-row">
                  <p>Showing {selectedItemPageStart + 1}-{Math.min(selectedItemPageStart + inspectedItemsPerPage, selectedItems.length)} of {selectedItems.length}</p>
                  <div class="pagination-controls" aria-label="Selected region item pagination">
                    <button type="button" class="ghost compact" on:click={() => setSelectedItemPage(selectedItemPage - 1)} disabled={selectedItemPage === 1}>Previous</button>
                    <span>Page {selectedItemPage} of {selectedItemPageCount}</span>
                    <button type="button" class="ghost compact" on:click={() => setSelectedItemPage(selectedItemPage + 1)} disabled={selectedItemPage === selectedItemPageCount}>Next</button>
                  </div>
                </div>
              {/if}
            {:else}
              <p class="empty-state">This exact region has no items.</p>
            {/if}
          {:else}
            <p class="empty-state">Select a diagram label or table row to inspect the items in that exact region.</p>
          {/if}
        </div>
      {/if}
    </section>

  </section>
</main>
