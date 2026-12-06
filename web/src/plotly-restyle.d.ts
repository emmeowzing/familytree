import 'plotly.js';

declare module 'plotly.js' {
  /** Plotly restyle wraps an array-valued attribute once per selected trace. */
  export function restyle(root: Root, update: { text: string[][] }, traces: number[]): Promise<PlotlyHTMLElement>;
}
