"use client";

import { useEffect, useRef } from "react";
import { Chart, DoughnutController, ArcElement, Tooltip, type TooltipItem } from "chart.js";

Chart.register(DoughnutController, ArcElement, Tooltip);

export default function CompositionChart() {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    Chart.defaults.font.family = "Inter, system-ui, sans-serif";
    Chart.defaults.font.size = 12;
    Chart.defaults.color = "#52525B";
    const chart = new Chart(canvas, {
      type: "doughnut",
      data: {
        labels: ["Mass market", "Mass affluent", "HNW", "SME owners", "Corporate"],
        datasets: [
          {
            data: [49, 35, 18, 16, 10],
            backgroundColor: ["#7C8CF8", "#F25C7A", "#16B5C4", "#8B7CF0", "#F2B544"],
            borderColor: "#fff",
            borderWidth: 3,
            hoverOffset: 5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "72%",
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: "#18181B",
            padding: 12,
            cornerRadius: 10,
            callbacks: {
              label: (c: TooltipItem<"doughnut">) =>
                "  " + c.label + ": " + c.parsed + " (" + Math.round((c.parsed / 128) * 100) + "%)",
            },
          },
        },
      },
    });
    return () => chart.destroy();
  }, []);

  return <canvas ref={ref} />;
}
