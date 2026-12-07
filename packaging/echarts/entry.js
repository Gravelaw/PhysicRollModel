// The vendored ECharts build of the band app (SPEC28 package 10.2).
// Line, bar, scatter, heatmap and custom series; grid, tooltip, legend,
// dataZoom, markLine, markArea, aria, visualMap and title components;
// the SVG renderer only. Remade by build.py; never edited by hand.
import * as echarts from 'echarts/core';
import {
  LineChart, BarChart, ScatterChart, HeatmapChart, CustomChart
} from 'echarts/charts';
import {
  GridComponent, TooltipComponent, LegendComponent, DataZoomComponent,
  MarkLineComponent, MarkAreaComponent, AriaComponent, VisualMapComponent,
  TitleComponent
} from 'echarts/components';
import { SVGRenderer } from 'echarts/renderers';

echarts.use([
  LineChart, BarChart, ScatterChart, HeatmapChart, CustomChart,
  GridComponent, TooltipComponent, LegendComponent, DataZoomComponent,
  MarkLineComponent, MarkAreaComponent, AriaComponent, VisualMapComponent,
  TitleComponent,
  SVGRenderer
]);

window.echarts = echarts;
