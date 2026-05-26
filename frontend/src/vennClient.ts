export type SourceInput = {
  name: string;
  items: string;
};

export type LabelMode = 'count' | 'percent' | 'count_percent';

export type PlotStyle = {
  fill_colors: string[];
  fill_alpha: number;
  stroke_color: string;
  stroke_width: number;
  show_set_labels: boolean;
  set_label_font_size: number;
  show_region_labels: boolean;
  region_label_font_size: number;
};

export type PlotPayload = {
  sources: SourceInput[];
  label_mode: LabelMode;
  dpi: number;
  title?: string;
  style: PlotStyle;
};

export type RegionSummary = {
  key: string;
  source_names: string[];
  excluded_source_names: string[];
  label: string;
  count: number;
  degree: number;
  percent_of_union: number;
  value: string;
  items: string[];
};

export type PlotSummary = {
  union_size: number;
  source_count: number;
  sets: Array<{ name: string; count: number; percent_of_union: number; label: string }>;
  regions: RegionSummary[];
  pairwise: Array<{ left: string; right: string; count: number; jaccard: number; percent_of_left: number; percent_of_right: number }>;
  markdown: string;
};

export type PlotResult = {
  image_src: string;
  image_svg: string;
  summary: PlotSummary;
};

type NormalizedSource = {
  name: string;
  items: Set<string>;
};

type EllipseSpec = [number, number, number, number, number, number, number];
type ViewBox = { minX: number; maxX: number; minY: number; maxY: number };

const splitPattern = /[\n,;\t]+/;
const textColor = '#17212b';
const labelBorderColor = '#000000';
const labelFontFamily = 'system-ui, -apple-system, BlinkMacSystemFont, &quot;Segoe UI&quot;, sans-serif';
const defaultView: ViewBox = { minX: -3.35, maxX: 3.35, minY: -2.65, maxY: 2.75 };
const highSetView: ViewBox = { minX: -4.05, maxX: 4.05, minY: -3.25, maxY: 3.28 };
const fiveSetView: ViewBox = { minX: -5.45, maxX: 5.45, minY: -4.4, maxY: 4.4 };
const figureWidthInches = 7.2;
const figureHeightInches = 5.8;

function parseItems(rawItems: string): Set<string> {
  return new Set(rawItems.split(splitPattern).map((value) => value.trim()).filter(Boolean));
}

function normalizeSources(payload: PlotPayload): NormalizedSource[] {
  const sources = payload.sources.map((source) => ({
    name: source.name.trim().replace(/\s+/g, ' '),
    items: parseItems(source.items)
  }));
  if (sources.length > 4) throw new Error('Five-set Venn diagrams are temporarily disabled. Use up to four sources.');
  if (sources.some((source) => !source.name)) throw new Error('Source labels cannot be empty');
  const names = sources.map((source) => source.name.toLocaleLowerCase());
  if (new Set(names).size !== names.length) throw new Error('Source labels must be unique');
  if (!sources.some((source) => source.items.size > 0)) throw new Error('At least one source must contain items');
  return sources;
}

function formatValue(count: number, denominator: number, labelMode: LabelMode) {
  const percent = denominator ? (count / denominator) * 100 : 0;
  if (labelMode === 'count') return String(count);
  if (labelMode === 'percent') return `${percent.toFixed(1)}%`;
  return `${count}\n(${percent.toFixed(1)}%)`;
}

function unionOf(sets: Array<Set<string>>): Set<string> {
  const result = new Set<string>();
  sets.forEach((set) => set.forEach((item) => result.add(item)));
  return result;
}

function intersectionOf(sets: Array<Set<string>>): Set<string> {
  const [first, ...rest] = sets;
  if (!first) return new Set();
  return new Set([...first].filter((item) => rest.every((set) => set.has(item))));
}

function combinations(values: number[], size: number): number[][] {
  if (size === 0) return [[]];
  if (values.length < size) return [];
  const [first, ...rest] = values;
  return [
    ...combinations(rest, size - 1).map((combo) => [first, ...combo]),
    ...combinations(rest, size)
  ];
}

function exactRegionLabel(sourceNames: string[], excludedNames: string[]) {
  const included = sourceNames.join(' ∩ ');
  if (!excludedNames.length) return included;
  return `${included}, excluding ${excludedNames.join(' ∪ ')}`;
}

function summaryToMarkdown(summary: PlotSummary): string {
  const lines = [
    '# Venn analysis result',
    `Total sources: ${summary.source_count}`,
    `Union size: ${summary.union_size}`,
    '',
    '## Set sizes'
  ];
  summary.sets.forEach((row) => lines.push(`- ${row.name}: ${row.count} (${row.percent_of_union.toFixed(1)}% of union)`));
  const exactRegions = [...summary.regions].sort((a, b) => b.count - a.count || a.degree - b.degree || a.label.localeCompare(b.label));
  lines.push('', '## Exact regions');
  exactRegions.slice(0, 30).forEach((row) => lines.push(`- ${row.label}: ${row.count} (${row.percent_of_union.toFixed(1)}% of union)`));
  if (exactRegions.length > 30) lines.push(`- ${exactRegions.length - 30} additional exact regions omitted from chat context`);
  if (summary.pairwise.length) {
    lines.push('', '## Pairwise overlap');
    summary.pairwise.forEach((row) => lines.push(`- ${row.left} vs ${row.right}: ${row.count} shared; Jaccard ${row.jaccard.toFixed(1)}%`));
  }
  return lines.join('\n');
}

function computeSummary(sources: NormalizedSource[], labelMode: LabelMode): PlotSummary {
  const sourceSets = sources.map((source) => source.items);
  const unionItems = unionOf(sourceSets);
  const unionSize = unionItems.size;
  const sets = sources.map((source) => ({
    name: source.name,
    count: source.items.size,
    percent_of_union: unionSize ? (source.items.size / unionSize) * 100 : 0,
    label: formatValue(source.items.size, unionSize, labelMode)
  }));
  const regions: RegionSummary[] = [];
  const indexes = sources.map((_source, index) => index);
  for (let size = 1; size <= sources.length; size += 1) {
    for (const combo of combinations(indexes, size)) {
      const included = intersectionOf(combo.map((index) => sourceSets[index]));
      const excludedIndexes = indexes.filter((index) => !combo.includes(index));
      const excluded = unionOf(excludedIndexes.map((index) => sourceSets[index]));
      const exactItems = [...included].filter((item) => !excluded.has(item)).sort();
      const sourceNames = combo.map((index) => sources[index].name);
      const excludedSourceNames = excludedIndexes.map((index) => sources[index].name);
      regions.push({
        key: sourceNames.join('&'),
        source_names: sourceNames,
        excluded_source_names: excludedSourceNames,
        degree: size,
        count: exactItems.length,
        percent_of_union: unionSize ? (exactItems.length / unionSize) * 100 : 0,
        label: exactRegionLabel(sourceNames, excludedSourceNames),
        value: formatValue(exactItems.length, unionSize, labelMode),
        items: exactItems
      });
    }
  }
  const pairwise = combinations(indexes, 2).map(([leftIndex, rightIndex]) => {
    const left = sources[leftIndex];
    const right = sources[rightIndex];
    const overlap = intersectionOf([left.items, right.items]);
    const either = unionOf([left.items, right.items]);
    return {
      left: left.name,
      right: right.name,
      count: overlap.size,
      jaccard: either.size ? (overlap.size / either.size) * 100 : 0,
      percent_of_left: left.items.size ? (overlap.size / left.items.size) * 100 : 0,
      percent_of_right: right.items.size ? (overlap.size / right.items.size) * 100 : 0
    };
  });
  const summary: PlotSummary = { source_count: sources.length, union_size: unionSize, sets, regions, pairwise, markdown: '' };
  summary.markdown = summaryToMarkdown(summary);
  return summary;
}

function ellipseSpecs(sourceCount: number): EllipseSpec[] {
  if (sourceCount === 1) return [[0, 0, 3.2, 3.2, 0, 0, 2.35]];
  if (sourceCount === 2) return [[-0.65, 0, 2.85, 2.85, 0, -1.52, 1.58], [0.65, 0, 2.85, 2.85, 0, 1.52, 1.58]];
  if (sourceCount === 3) return [[0, 0.72, 2.65, 2.65, 0, 0, 2.3], [-0.68, -0.45, 2.65, 2.65, 0, -2.08, -1.9], [0.68, -0.45, 2.65, 2.65, 0, 2.08, -1.9]];
  if (sourceCount === 4) return [[-1.3, -0.93, 2.78, 5.55, 45, -2.78, -2.4], [-0.1, -0.31, 2.78, 5.55, 45, -1.48, 2.22], [0.1, -0.31, 2.78, 5.55, -45, 1.48, 2.22], [1.3, -0.93, 2.78, 5.55, -45, 2.78, -2.4]];
  const fiveWidth = 3.9;
  const fiveHeight = 6.0;
  return [[0, 1.05, fiveWidth, fiveHeight, 0, 0, 3.25], [-2.05, 0.15, fiveWidth, fiveHeight, 90, -4.05, 0.55], [2.05, 0.15, fiveWidth, fiveHeight, 90, 4.05, 0.55], [-1.0, -1.5, fiveWidth, fiveHeight, -35, -3.55, -3.0], [1.0, -1.5, fiveWidth, fiveHeight, 35, 3.55, -3.0]];
}

function viewForSourceCount(sourceCount: number): ViewBox {
  if (sourceCount === 5) return fiveSetView;
  return sourceCount >= 4 ? highSetView : defaultView;
}

function regionLabelPositions(sourceCount: number): Record<string, [number, number]> {
  if (sourceCount === 1) return { '0': [0, 0] };
  if (sourceCount === 2) return { '0': [-1.28, 0], '1': [1.28, 0], '0,1': [0, 0] };
  if (sourceCount === 3) {
    return {
      '0': [0, 1.52],
      '1': [-1.28, -0.98],
      '2': [1.28, -0.98],
      '0,1': [-0.72, 0.42],
      '0,2': [0.72, 0.42],
      '1,2': [0, -1.12],
      '0,1,2': [0, -0.2]
    };
  }
  if (sourceCount === 4) {
    return {
      '0': [-2.78, 0],
      '1': [-1.11, 1.3],
      '2': [1.11, 1.3],
      '3': [2.78, 0],
      '0,1': [-1.67, 0.56],
      '0,2': [-1.48, -1.67],
      '0,3': [0, -2.59],
      '1,2': [0, 0.74],
      '1,3': [1.48, -1.67],
      '2,3': [1.67, 0.56],
      '0,1,2': [-0.93, -0.37],
      '0,1,3': [0.56, -2.04],
      '0,2,3': [-0.56, -2.04],
      '1,2,3': [0.93, -0.37],
      '0,1,2,3': [0, -1.3]
    };
  }
  if (sourceCount === 5) {
    return {
      '0': [0, 4.22],
      '1': [5.08, 0.8],
      '2': [1.95, -4.22],
      '3': [-1.95, -4.22],
      '4': [-5.08, 0.8],
      '0,1': [1.86, 0.92],
      '0,2': [0.98, -2.08],
      '0,3': [0.72, 1.62],
      '0,4': [-1.28, 1.5],
      '1,2': [2.34, -1.35],
      '1,3': [-1.88, -1.62],
      '1,4': [2.56, -0.48],
      '2,3': [-0.28, -2.62],
      '2,4': [-2.12, 0.72],
      '3,4': [-2.54, -0.86],
      '0,1,2': [1.16, -1.86],
      '0,1,3': [1.42, 1.24],
      '0,1,4': [1.62, 0.24],
      '0,2,3': [-0.08, -2.28],
      '0,2,4': [-1.32, 1.08],
      '0,3,4': [0, 1.18],
      '1,2,3': [-1.04, -1.78],
      '1,2,4': [1.92, -1.04],
      '1,3,4': [-2.05, -1.28],
      '2,3,4': [-1.84, 0.08],
      '0,1,2,3': [0, -1.76],
      '0,1,2,4': [1.48, -0.78],
      '0,1,3,4': [1.12, 0.64],
      '0,2,3,4': [-0.82, 0.78],
      '1,2,3,4': [-1.24, -1.44],
      '0,1,2,3,4': [0, -0.34]
    };
  }
  return { [Array.from({ length: sourceCount }, (_value, index) => index).join(',')]: [0, 0] };
}

function truncateLabel(label: string, maxChars: number) {
  return label.length <= maxChars ? label : `${label.slice(0, maxChars - 3)}...`;
}

function xmlEscape(value: string) {
  return value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function svgY(y: number) {
  return -y;
}

function pointToUnit(points: number) {
  return points * 0.014;
}

function plainText(x: number, y: number, lines: string[], fontSizePoints: number, weight = 800, className = 'venn-label', hoverBorder = false, regionId = '') {
  const fontSize = pointToUnit(fontSizePoints);
  const lineHeight = fontSize * 1.28;
  const escapedLines = lines.map(xmlEscape);
  const width = Math.max(...escapedLines.map((line) => line.length), 1) * fontSize * 0.6 + fontSize * 1.5;
  const height = escapedLines.length * lineHeight + fontSize * 1.0;
  const centerY = svgY(y);
  const firstLineBaseline = centerY - ((escapedLines.length - 1) * lineHeight) / 2 + fontSize * 0.34;
  const tspans = escapedLines.map((line, index) => `<tspan x="${x}" y="${firstLineBaseline + index * lineHeight}">${line}</tspan>`).join('');
  const border = hoverBorder ? `<rect class="venn-label-border" x="${x - width / 2}" y="${centerY - height / 2}" width="${width}" height="${height}" rx="${fontSize * 0.34}" fill="none" stroke="${labelBorderColor}" stroke-width="${pointToUnit(1.1)}" opacity="0"/>` : '';
  const regionAttributes = regionId ? ` data-region-id="${encodeURIComponent(regionId)}"` : '';
  return `<g class="${className}"${regionAttributes}><rect class="venn-label-hit" x="${x - width / 2}" y="${centerY - height / 2}" width="${width}" height="${height}" rx="${fontSize * 0.34}" fill="transparent" stroke="none"/>${border}<text text-anchor="middle" font-family="${labelFontFamily}" font-size="${fontSize}" font-weight="${weight}" fill="${textColor}">${tspans}</text></g>`;
}

function renderSvg(payload: PlotPayload, summary: PlotSummary) {
  const width = Math.round(figureWidthInches * payload.dpi);
  const height = Math.round(figureHeightInches * payload.dpi);
  const view = viewForSourceCount(summary.source_count);
  const title = payload.title?.trim() ?? '';
  const titleGutter = title ? 0.72 : 0;
  const renderView: ViewBox = { ...view, maxY: view.maxY + titleGutter };
  const viewWidth = renderView.maxX - renderView.minX;
  const viewHeight = renderView.maxY - renderView.minY;
  const specs = ellipseSpecs(summary.source_count);
  const style = payload.style;
  const ellipses = specs.map(([x, y, ellipseWidth, ellipseHeight, angle], index) => {
    const fillColor = style.fill_colors[index % style.fill_colors.length];
    const strokeWidth = pointToUnit(style.stroke_width);
    return `<ellipse cx="${x}" cy="${svgY(y)}" rx="${ellipseWidth / 2}" ry="${ellipseHeight / 2}" transform="rotate(${-angle} ${x} ${svgY(y)})" fill="${fillColor}" fill-opacity="${style.fill_alpha}" stroke="${style.stroke_color}" stroke-width="${strokeWidth}"/>`;
  });
  const setLabels = style.show_set_labels
    ? specs.map(([_x, _y, _width, _height, _angle, labelX, labelY], index) => {
        const setRow = summary.sets[index];
        return plainText(labelX, labelY, [truncateLabel(setRow.name, 28), setRow.label], style.set_label_font_size, 800, 'venn-label source-label');
      })
    : [];
  const regionValues = new Map(summary.regions.map((region) => [region.source_names.join('\u001f'), region]));
  const positions = regionLabelPositions(summary.source_count);
  const regionLabels = style.show_region_labels
    ? Object.entries(positions).flatMap(([comboKey, [x, y]]) => {
        const indexes = comboKey.split(',').filter(Boolean).map(Number);
        const names = indexes.map((index) => summary.sets[index].name);
        const region = regionValues.get(names.join('\u001f'));
        if (!region) return [];
        const fontSize = summary.source_count === 5 ? style.region_label_font_size * 0.58 : summary.source_count === 4 ? style.region_label_font_size * 0.78 : summary.source_count <= 3 ? style.region_label_font_size * 0.88 : style.region_label_font_size + 1.2;
        return plainText(x, y, region.value.split('\n'), fontSize, 850, 'venn-label region-label', true, region.source_names.join('\u001f'));
      })
    : [];
  const titleLabel = title ? plainText(0, view.maxY + titleGutter * 0.55, [truncateLabel(title, 92)], 13.8, 850, 'venn-label plot-title') : '';
  const setLabelFontSize = summary.source_count === 5 ? style.set_label_font_size * 1.08 : style.set_label_font_size;
  const setLabelsToRender = summary.source_count === 5
    ? specs.map(([_x, _y, _width, _height, _angle, labelX, labelY], index) => {
        const setRow = summary.sets[index];
        return plainText(labelX, labelY, [truncateLabel(setRow.name, 28), setRow.label], setLabelFontSize, 800, 'venn-label source-label');
      })
    : setLabels;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="${renderView.minX} ${-renderView.maxY} ${viewWidth} ${viewHeight}" role="img" aria-label="Generated exact-region Venn diagram"><style>.venn-label-hit{pointer-events:all}.venn-label-border{pointer-events:none}.region-label{cursor:pointer;outline:none}.region-label:hover .venn-label-border{opacity:1}.venn-label text{pointer-events:none}</style><rect x="${renderView.minX}" y="${-renderView.maxY}" width="${viewWidth}" height="${viewHeight}" fill="#ffffff"/>${titleLabel}${ellipses.join('')}${setLabelsToRender.join('')}${regionLabels.join('')}</svg>`;
}

function svgDataUri(svg: string) {
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}

export function buildClientPlot(payload: PlotPayload): PlotResult {
  const sources = normalizeSources(payload);
  const summary = computeSummary(sources, payload.label_mode);
  const imageSvg = renderSvg(payload, summary);
  return { image_src: svgDataUri(imageSvg), image_svg: imageSvg, summary };
}

export async function svgToPngBlob(svg: string): Promise<Blob> {
  const width = Number(svg.match(/width="(\d+)"/)?.[1] ?? 2160);
  const height = Number(svg.match(/height="(\d+)"/)?.[1] ?? 1740);
  const url = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml;charset=utf-8' }));
  try {
    const image = new Image();
    const loaded = new Promise<void>((resolve, reject) => {
      image.onload = () => resolve();
      image.onerror = () => reject(new Error('Could not render SVG for PNG export'));
    });
    image.src = url;
    await loaded;
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const context = canvas.getContext('2d');
    if (!context) throw new Error('Canvas export is unavailable in this browser');
    context.fillStyle = '#ffffff';
    context.fillRect(0, 0, width, height);
    context.drawImage(image, 0, 0, width, height);
    return await new Promise<Blob>((resolve, reject) => {
      canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('Could not export PNG'))), 'image/png');
    });
  } finally {
    URL.revokeObjectURL(url);
  }
}
