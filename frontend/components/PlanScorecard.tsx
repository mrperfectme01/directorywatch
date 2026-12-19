"use client";
import Highcharts from "highcharts";
import HighchartsReact from "highcharts-react-official";
import type { PlanRow } from "@/lib/api";

const REASONS: [string, string, string][] = [
  ["NOT_IN_NPPES", "Not in NPPES", "#b4462b"],
  ["NPI_DEACTIVATED", "NPI deactivated", "#7a1f1f"],
  ["ADDRESS_MOVED", "Address moved", "#e0a03a"],
  ["NPI_CHECK_DIGIT_FAIL", "Check digit fails", "#6c5ba7"],
  ["NO_CLAIMS_12M", "No claims 12m", "#2f7d8c"],
  ["NOT_MEDICARE_ENROLLED", "Not Medicare-enrolled", "#8aa1b8"],
];

export default function PlanScorecard({ rows }: { rows: PlanRow[] }) {
  const options: Highcharts.Options = {
    chart: { type: "bar", height: 300, backgroundColor: "transparent", style: { fontFamily: "inherit" } },
    title: { text: undefined },
    credits: { enabled: false },
    xAxis: { categories: rows.map((r) => r.plan), title: { text: undefined } },
    yAxis: { title: { text: "Listings with signal" }, allowDecimals: false },
    legend: { itemStyle: { fontWeight: "500", fontSize: "11px" } },
    plotOptions: { series: { stacking: "normal", borderWidth: 0 } },
    tooltip: { shared: true },
    series: REASONS.map(([key, name, color]) => ({
      type: "bar" as const,
      name,
      color,
      data: rows.map((r) => Number(r[key] ?? 0)),
    })),
  };
  return <HighchartsReact highcharts={Highcharts} options={options} />;
}
