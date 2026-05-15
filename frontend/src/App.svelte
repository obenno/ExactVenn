<script lang="ts">
  import { onMount } from 'svelte';
  import { createPlot, downloadPlot, getLlmSettings, saveLlmKey, sendChat, type ChatMessage, type PlotPayload } from './api';

  type SourceRow = {
    id: string;
    name: string;
    items: string;
  };

  type PlotResult = {
    image_png: string;
    summary: {
      union_size: number;
      source_count: number;
      sets: Array<{ name: string; count: number; percent_of_union: number; label: string }>;
      regions: Array<{ label: string; count: number; degree: number; percent_of_union: number; value: string; items: string[] }>;
      pairwise: Array<{ left: string; right: string; count: number; jaccard: number; percent_of_left: number; percent_of_right: number }>;
      markdown: string;
    };
  };

  const id = () => (crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).slice(2));
  const sourceColors = ['#0072B2', '#D55E00', '#009E73', '#CC79A7', '#E69F00'];

  let sources: SourceRow[] = [
    {
      id: id(),
      name: 'Source A',
      items: 'alpha\nbeta\ngamma\nshared-1\nshared-2'
    },
    {
      id: id(),
      name: 'Source B',
      items: 'beta\ndelta\nshared-1\nshared-3'
    },
    {
      id: id(),
      name: 'Source C',
      items: 'gamma\nepsilon\nshared-1\nshared-3'
    }
  ];
  let labelMode: PlotPayload['label_mode'] = 'count_percent';
  let dpi = 300;
  let result: PlotResult | null = null;
  let plotLoading = false;
  let plotUpdatedAt = '';
  let plotError = '';
  let downloadError = '';

  let apiBaseUrl = 'https://api.openai.com/v1';
  let model = 'gpt-4o-mini';
  let apiKey = '';
  let hasStoredKey = false;
  let keyStorage = '';
  let keyMessage = '';
  let keyError = '';

  let chatInput = 'What is the most important overlap pattern in this result?';
  let chatMessages: ChatMessage[] = [];
  let chatLoading = false;
  let chatError = '';
  let includeRawContext = false;

  $: nonEmptyRegions = result ? result.summary.regions.filter((region) => region.count > 0) : [];
  $: topRegions = [...nonEmptyRegions].sort((a, b) => b.count - a.count || a.degree - b.degree || a.label.localeCompare(b.label));

  onMount(async () => {
    try {
      const settings = await getLlmSettings();
      apiBaseUrl = settings.api_base_url || apiBaseUrl;
      model = settings.model || model;
      hasStoredKey = Boolean(settings.has_key);
      keyStorage = settings.storage || '';
    } catch (error) {
      keyError = error instanceof Error ? error.message : 'Could not load analysis assistant settings';
    }
    await generatePlot();
  });

  function buildPayload(): PlotPayload {
    return {
      sources: sources.map((source) => ({ name: source.name, items: source.items })),
      label_mode: labelMode,
      dpi
    };
  }

  function addSource() {
    if (sources.length >= 5) return;
    const nextName = `Source ${String.fromCharCode(65 + sources.length)}`;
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

  async function generatePlot() {
    plotLoading = true;
    plotUpdatedAt = '';
    plotError = '';
    try {
      result = (await createPlot(buildPayload())) as PlotResult;
      plotUpdatedAt = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    } catch (error) {
      plotError = error instanceof Error ? error.message : 'Plot generation failed';
    } finally {
      plotLoading = false;
    }
  }

  async function saveKey() {
    keyMessage = '';
    keyError = '';
    try {
      const settings = await saveLlmKey({ api_key: apiKey, api_base_url: apiBaseUrl, model });
      hasStoredKey = Boolean(settings.has_key);
      keyStorage = settings.storage || '';
      apiKey = '';
      keyMessage = keyStorage === 'keyring' ? 'Key saved to the OS keyring.' : 'Key saved to a user-only local file because keyring is unavailable.';
    } catch (error) {
      keyError = error instanceof Error ? error.message : 'Could not save API key';
    }
  }

  async function downloadPng() {
    downloadError = '';
    try {
      const blob = await downloadPlot(buildPayload());
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'shinyvenn-result.png';
      link.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      downloadError = error instanceof Error ? error.message : 'Download failed';
    }
  }

  function buildChatContext() {
    if (!result) return 'No plot has been generated yet.';
    let context = result.summary.markdown;
    if (includeRawContext) {
      const samples = sources
        .map((source) => {
          const values = source.items
            .split(/[\n,;\t]+/)
            .map((value) => value.trim())
            .filter(Boolean)
            .slice(0, 80);
          return `## Raw sample for ${source.name}\n${values.join(', ')}`;
        })
        .join('\n\n');
      context += `\n\n${samples}`;
    }
    return context;
  }

  async function sendChatMessage() {
    const content = chatInput.trim();
    if (!content || chatLoading) return;
    chatError = '';
    chatInput = '';
    chatMessages = [...chatMessages, { role: 'user', content }];
    chatLoading = true;
    try {
      const response = await sendChat({
        messages: chatMessages.slice(-12),
        result_context: buildChatContext(),
        api_base_url: apiBaseUrl,
        model
      });
      chatMessages = [...chatMessages, { role: 'assistant', content: response.content }];
    } catch (error) {
      chatError = error instanceof Error ? error.message : 'Chat request failed';
    } finally {
      chatLoading = false;
    }
  }
</script>

<main class="shell">
  <section class="hero">
    <div>
      <p class="eyebrow">Publication figures for exact set intersections</p>
      <h1>ShinyVenn Lab</h1>
      <p class="lede">Prepare clean Venn diagrams and auditable intersection summaries from up to five lists. Counts are exact, percentages use the union as denominator, and exports are designed for manuscript drafting and review.</p>
    </div>
    <div class="hero-card">
      <span class="metric-label">Union size</span>
      <strong>{result?.summary.union_size ?? '—'}</strong>
      <span class="metric-label">unique items across all sources</span>
    </div>
  </section>

  <section class="workspace">
    <aside class="panel source-panel">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Data</p>
          <h2>Source Lists</h2>
          <p class="panel-copy">Paste identifiers from each experiment, cohort, pathway, or screen. Values are deduplicated within each source before intersections are computed.</p>
        </div>
        <button class="ghost" on:click={addSource} disabled={sources.length >= 5}>Add source</button>
      </div>

      {#each sources as source, index (source.id)}
        <article class="source-card" style={`--accent:${sourceColors[index]}`}>
          <div class="source-topline">
            <label>
              <span>Source label</span>
              <input bind:value={source.name} maxlength="80" />
            </label>
            <button class="icon-button" on:click={() => removeSource(source.id)} disabled={sources.length <= 1} aria-label="Remove source">×</button>
          </div>
          <label>
            <span>Identifiers</span>
            <textarea bind:value={source.items} placeholder="Paste IDs, genes, terms, or sample names. Separate values with line breaks, commas, semicolons, or tabs." />
          </label>
          <p class="source-count">{itemCount(source.items)} unique value(s)</p>
        </article>
      {/each}

      <div class="controls">
        <label>
          <span>Region labels</span>
          <select bind:value={labelMode}>
            <option value="count_percent">Counts and percentages</option>
            <option value="percent">Percentages only</option>
            <option value="count">Counts only</option>
          </select>
        </label>
        <label>
          <span>Export resolution</span>
          <input type="number" min="300" max="600" bind:value={dpi} />
        </label>
        <button class="primary" on:click={generatePlot} disabled={plotLoading}>{plotLoading ? 'Rendering…' : 'Render figure'}</button>
        <button class="secondary" on:click={downloadPng} disabled={!result}>Download publication PNG</button>
        {#if plotError}<p class="error">{plotError}</p>{/if}
        {#if downloadError}<p class="error">{downloadError}</p>{/if}
      </div>
    </aside>

    <section class="panel plot-panel">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Figure</p>
          <h2>Publication Preview</h2>
          <p class="panel-copy">The downloaded PNG contains the figure only. Use the table below for exact region auditing and reporting.</p>
        </div>
        <div class="plot-status">
          <span class="pill">{dpi} DPI PNG</span>
          {#if plotUpdatedAt && !plotLoading}<span class="updated-pill">Updated {plotUpdatedAt}</span>{/if}
        </div>
      </div>
      <div class:updating={plotLoading} class="plot-frame" aria-busy={plotLoading} aria-live="polite">
        {#if result}
          <img src={result.image_png} alt="Generated publication-style Venn plot" />
        {:else}
          <div class="empty-state">Render a figure to preview the export.</div>
        {/if}
        {#if plotLoading}
          <div class="plot-overlay">
            <span class="spinner" aria-hidden="true"></span>
            <strong>{result ? 'Updating figure' : 'Rendering figure'}</strong>
            <small>Refreshing preview.</small>
          </div>
        {/if}
      </div>

      {#if result}
        <div class="summary-grid">
          {#each result.summary.sets as set}
            <div class="stat-card">
              <span>{set.name}</span>
              <strong>{set.count}</strong>
              <small>{set.percent_of_union.toFixed(1)}% of union</small>
            </div>
          {/each}
        </div>

        <div class="table-wrap">
          <div class="table-heading">
            <h3>Intersection Table</h3>
            <span>{topRegions.length} region(s)</span>
          </div>
          <table>
            <thead>
              <tr><th>Non-empty region</th><th>Count</th><th>% of union</th></tr>
            </thead>
            <tbody>
              {#each topRegions as region}
                <tr>
                  <td>{region.label}</td>
                  <td>{region.count}</td>
                  <td>{region.percent_of_union.toFixed(1)}%</td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
      {/if}
    </section>

    <aside class="panel chat-panel">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Interpretation</p>
          <h2>Ask About the Result</h2>
          <p class="panel-copy">Optional analysis assistance can draft plain-language findings, caveats, or follow-up checks from the current summary.</p>
        </div>
        <span class:ready={hasStoredKey} class="key-state">{hasStoredKey ? 'API key saved' : 'No API key'}</span>
      </div>

      <div class="key-box">
        <label>
          <span>Analysis endpoint</span>
          <input bind:value={apiBaseUrl} />
        </label>
        <label>
          <span>Analysis model</span>
          <input bind:value={model} />
        </label>
        <label>
          <span>API key</span>
          <input type="password" bind:value={apiKey} placeholder={hasStoredKey ? 'Stored locally; paste to replace' : 'Paste key to save locally'} />
        </label>
        <button class="secondary" on:click={saveKey} disabled={!apiKey.trim()}>Save key</button>
        {#if keyMessage}<p class="success">{keyMessage}</p>{/if}
        {#if keyError}<p class="error">{keyError}</p>{/if}
        {#if keyStorage}<p class="hint">Storage: {keyStorage}. The key is never stored in browser localStorage.</p>{/if}
      </div>

      <label class="checkbox-row">
        <input type="checkbox" bind:checked={includeRawContext} />
        <span>Include source item samples in chat context</span>
      </label>

      <div class="chat-log" aria-live="polite">
        {#if chatMessages.length === 0}
          <p class="empty-chat">Ask for a concise interpretation of dominant overlaps, unique regions, or source-specific contributions.</p>
        {/if}
        {#each chatMessages as message}
          <article class:assistant={message.role === 'assistant'} class="chat-bubble">
            <span>{message.role}</span>
            <p>{message.content}</p>
          </article>
        {/each}
        {#if chatLoading}<p class="hint">Analyzing current result…</p>{/if}
      </div>

      <form class="chat-form" on:submit|preventDefault={sendChatMessage}>
        <textarea bind:value={chatInput} placeholder="Ask for an interpretation, caveat, or summary sentence" />
        <button class="primary" disabled={chatLoading || !chatInput.trim()}>{chatLoading ? 'Sending…' : 'Ask'}</button>
      </form>
      {#if chatError}<p class="error">{chatError}</p>{/if}
    </aside>
  </section>
</main>
