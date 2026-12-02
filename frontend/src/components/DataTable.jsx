import { useMemo, useState } from "react";
import Icon from "./Icon";
import { downloadCsv } from "../utils/csv";

/*
  Reusable table with search, filters, sorting, pagination and CSV export (all optional).

  columns     [{ key, label, render?(row), sortValue?(row), csv?(row), sortable? }]
  rows        array of objects with an "id"
  searchKeys  [(row) => text, ...] — enables the search box
  filters     [{ key, label, options: [{ value, label }], match?(row, value) }]
  exportName  "payments" — enables the "Export CSV" button
  pageSize    rows per page (default 10)
*/
export default function DataTable({
  columns, rows, emptyText = "No records found.", searchKeys, filters = [], exportName, pageSize = 10, toolbar,
}) {
  const [search, setSearch] = useState("");
  const [filterValues, setFilterValues] = useState({});
  const [sort, setSort] = useState({ key: null, dir: "asc" });
  const [page, setPage] = useState(1);

  const processed = useMemo(() => {
    let list = rows || [];
    const term = search.trim().toLowerCase();
    if (term && searchKeys) {
      list = list.filter((row) => searchKeys.some((get) => String(get(row) ?? "").toLowerCase().includes(term)));
    }
    filters.forEach((f) => {
      const value = filterValues[f.key];
      if (value) list = list.filter((row) => (f.match ? f.match(row, value) : String(row[f.key]) === value));
    });
    if (sort.key) {
      const col = columns.find((c) => c.key === sort.key);
      const get = col?.sortValue || ((row) => row[sort.key]);
      list = [...list].sort((a, b) => {
        const x = get(a);
        const y = get(b);
        const result = typeof x === "number" && typeof y === "number" ? x - y : String(x ?? "").localeCompare(String(y ?? ""));
        return sort.dir === "asc" ? result : -result;
      });
    }
    return list;
  }, [rows, search, searchKeys, filters, filterValues, sort, columns]);

  const pageCount = Math.max(1, Math.ceil(processed.length / pageSize));
  const currentPage = Math.min(page, pageCount);
  const visible = processed.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  const toggleSort = (col) => {
    if (col.sortable === false || col.key === "action") return;
    setSort((s) => ({ key: col.key, dir: s.key === col.key && s.dir === "asc" ? "desc" : "asc" }));
  };

  const exportCsv = () => {
    const exportable = columns
      .filter((c) => c.key !== "action" && c.csv !== false)
      .map((c) => ({ label: c.label, csv: c.csv || ((row) => row[c.key]) }));
    downloadCsv(exportName, exportable, processed);
  };

  const hasToolbar = searchKeys || filters.length > 0 || exportName || toolbar;

  return (
    <div className="data-table">
      {hasToolbar && (
        <div className="table-toolbar">
          {searchKeys && (
            <label className="search-box">
              <Icon name="search" size={16} />
              <input
                placeholder="Search..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
              />
            </label>
          )}
          {filters.map((f) => (
            <select
              key={f.key}
              aria-label={f.label}
              value={filterValues[f.key] || ""}
              onChange={(e) => {
                setFilterValues({ ...filterValues, [f.key]: e.target.value });
                setPage(1);
              }}
            >
              <option value="">{f.label}: All</option>
              {f.options.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          ))}
          <div className="toolbar-right">
            {toolbar}
            {exportName && (
              <button type="button" className="btn btn-ghost btn-sm" onClick={exportCsv} disabled={processed.length === 0}>
                <Icon name="download" size={15} /> Export CSV
              </button>
            )}
          </div>
        </div>
      )}

      {processed.length === 0 ? (
        <div className="empty">{emptyText}</div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {columns.map((col) => {
                  const sortable = col.sortable !== false && col.key !== "action";
                  const active = sort.key === col.key;
                  return (
                    <th key={col.key} className={sortable ? "sortable" : ""} onClick={() => toggleSort(col)}
                      aria-sort={active ? (sort.dir === "asc" ? "ascending" : "descending") : undefined}>
                      {col.label}
                      {sortable && <span className={`sort-mark ${active ? "on" : ""}`}>{active && sort.dir === "desc" ? "▼" : "▲"}</span>}
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody>
              {visible.map((row) => (
                <tr key={row.id}>
                  {columns.map((col) => (
                    <td key={col.key}>{col.render ? col.render(row) : row[col.key]}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {processed.length > pageSize && (
        <div className="pagination">
          <span className="muted small">
            Showing {(currentPage - 1) * pageSize + 1}–{Math.min(currentPage * pageSize, processed.length)} of {processed.length}
          </span>
          <div className="pager">
            <button type="button" className="btn btn-ghost btn-sm" disabled={currentPage === 1} onClick={() => setPage(currentPage - 1)}>
              Previous
            </button>
            {Array.from({ length: pageCount }, (_, i) => i + 1).map((n) => (
              <button type="button" key={n} className={`page-num ${n === currentPage ? "active" : ""}`} onClick={() => setPage(n)}>
                {n}
              </button>
            ))}
            <button type="button" className="btn btn-ghost btn-sm" disabled={currentPage === pageCount} onClick={() => setPage(currentPage + 1)}>
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
