// Chart building blocks for the admin dashboard and reports (Recharts library).
// Colours are neutral stone/brass tones that read well in light and dark mode.
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { formatCompactCurrency, formatCurrency, formatMonth } from "../utils/format";

export const CHART_COLORS = ["#a8895a", "#6b625a", "#6f8f74", "#b07a5a", "#7a8594", "#c9ae80"];

const tooltipStyle = {
  background: "var(--surface)",
  border: "1px solid var(--border)",
  borderRadius: 8,
  color: "var(--text)",
  fontSize: 13,
};

export function RevenueChart({ monthly, height = 260 }) {
  const data = monthly.map((m) => ({ month: formatMonth(m.month), amount: m.amount }));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="revenueFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#a8895a" stopOpacity={0.45} />
            <stop offset="100%" stopColor="#a8895a" stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" vertical={false} />
        <XAxis dataKey="month" tickLine={false} axisLine={false} />
        <YAxis tickFormatter={formatCompactCurrency} tickLine={false} axisLine={false} width={64} />
        <Tooltip contentStyle={tooltipStyle} formatter={(v) => [formatCurrency(v), "Revenue"]} />
        <Area isAnimationActive={false} type="monotone" dataKey="amount" stroke="#a8895a" strokeWidth={2.5} fill="url(#revenueFill)" />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function MonthlyBarChart({ monthly, dataKey = "count", label = "Claims", height = 260 }) {
  const data = monthly.map((m) => ({ ...m, month: formatMonth(m.month) }));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" vertical={false} />
        <XAxis dataKey="month" tickLine={false} axisLine={false} />
        <YAxis allowDecimals={false} tickLine={false} axisLine={false} />
        <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(168,137,90,0.08)" }} formatter={(v) => [v, label]} />
        <Bar isAnimationActive={false} dataKey={dataKey} fill="#6b625a" radius={[6, 6, 0, 0]} maxBarSize={42} />
      </BarChart>
    </ResponsiveContainer>
  );
}

// items = [{ name, value }]
export function DonutChart({ items, height = 260, money = false }) {
  const data = items.filter((i) => i.value > 0);
  if (data.length === 0) return <div className="empty">No data yet.</div>;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <PieChart>
        <Pie isAnimationActive={false} data={data} dataKey="value" nameKey="name" innerRadius="55%" outerRadius="80%" paddingAngle={2} stroke="none">
          {data.map((entry, i) => (
            <Cell key={entry.name} fill={CHART_COLORS[i % CHART_COLORS.length]} />
          ))}
        </Pie>
        <Tooltip contentStyle={tooltipStyle} formatter={(v, name) => [money ? formatCurrency(v) : v, name]} />
        <Legend iconType="circle" iconSize={9} />
      </PieChart>
    </ResponsiveContainer>
  );
}

// items = [{ name, value }] — horizontal bars, e.g. revenue by payment method
export function HorizontalBars({ items, height = 220, money = true }) {
  if (items.length === 0) return <div className="empty">No data yet.</div>;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={items} layout="vertical" margin={{ top: 0, right: 20, left: 10, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" horizontal={false} />
        <XAxis type="number" tickFormatter={money ? formatCompactCurrency : undefined} tickLine={false} axisLine={false} />
        <YAxis type="category" dataKey="name" tickLine={false} axisLine={false} width={100} />
        <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(168,137,90,0.08)" }}
          formatter={(v) => [money ? formatCurrency(v) : v, "Amount"]} />
        <Bar isAnimationActive={false} dataKey="value" radius={[0, 6, 6, 0]} maxBarSize={28}>
          {items.map((entry, i) => (
            <Cell key={entry.name} fill={CHART_COLORS[i % CHART_COLORS.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
