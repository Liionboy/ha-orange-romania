/**
 * Orange România card — solduri, ultima factură, scadențe și abonamente.
 * Card pentru integrarea custom `orange_romania` (Liionboy/ha-orange-romania).
 */
class OrangeRomaniaCard extends HTMLElement {
  setConfig(config) {
    this._config = {
      title: "Orange România",
      ...config,
    };
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 6;
  }

  _state(entityId) {
    const st = this._hass?.states?.[entityId];
    return st ? st.state : "-";
  }

  _attrs(entityId) {
    return this._hass?.states?.[entityId]?.attributes ?? {};
  }

  _toNumber(value) {
    const n = Number(String(value ?? "").replace(",", "."));
    return Number.isFinite(n) ? n : null;
  }

  _money(value) {
    const n = this._toNumber(value);
    if (n === null) return this._esc(value ?? "-");
    return new Intl.NumberFormat("ro-RO", { style: "currency", currency: "RON" }).format(n);
  }

  _esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[ch]));
  }

  _last4(id) {
    const s = String(id ?? "");
    return s.length > 4 ? "···" + s.slice(-4) : s;
  }

  _services() {
    const states = this._hass?.states || {};
    const bases = Object.keys(states)
      .filter(
        (id) =>
          id.startsWith("sensor.orange_") &&
          id.endsWith("_de_plata") &&
          !id.startsWith("sensor.orange_romania_")
      )
      .map((id) => id.slice(0, -"_de_plata".length))
      .sort();

    return bases.map((base) => {
      const attrs = this._attrs(`${base}_de_plata`);
      return {
        base,
        name: this._state(`${base}_nume_abonament`),
        amount: this._state(`${base}_de_plata`),
        sold: this._state(`${base}_sold_curent`),
        due: this._state(`${base}_urmatoarea_scadenta`),
        upcoming: this._state(`${base}_data_urmatoarei_facturi`),
        overdue: this._state(`${base}_factura_restanta`),
        idCont: attrs.id_cont || "",
      };
    });
  }

  _nextDate(services) {
    const dates = services
      .map((s) => s.upcoming)
      .filter((v) => v && v !== "-" && v !== "unknown" && v !== "unavailable")
      .sort();
    return dates.length ? dates[0] : "-";
  }

  _render() {
    if (!this._hass || !this._config) return;

    const services = this._services();
    const totalDue = this._state("sensor.orange_romania_de_plata");
    const dueNum = this._toNumber(totalDue) ?? 0;
    const statusClass = dueNum > 0 ? "warn" : "ok";
    const badge = dueNum > 0 ? "Restanțe" : "La zi";
    const count = this._state("sensor.orange_romania_numar_servicii");
    const lastInvoice = this._state("sensor.orange_romania_valoare_ultima_factura");
    const balance = this._state("sensor.orange_romania_sold_curent");
    const due = this._state("sensor.orange_romania_urmatoarea_scadenta");
    const nextDate = this._nextDate(services);

    const rows = services
      .map((s) => {
        const amount = this._toNumber(s.amount) ?? 0;
        const cls = amount > 0 ? "warn" : "ok";
        return `
          <div class="svc ${cls}" data-entity="${this._esc(s.base)}_de_plata" title="Deschide detaliile">
            <div class="svc-top">
              <span class="svc-name">${this._esc(s.name)}</span>
              <span class="svc-id">${this._esc(this._last4(s.idCont))}</span>
            </div>
            <div class="svc-amt">${this._money(s.amount)}</div>
            <div class="svc-due">scadență ${this._esc(s.due)}</div>
          </div>`;
      })
      .join("");

    this.shadowRoot.innerHTML = `
      <ha-card>
        <div class="wrap ${statusClass}">
          <div class="head">
            <div>
              <div class="title">${this._esc(this._config.title)}</div>
              <div class="meta">${this._esc(count)} servicii · ultima factură ${this._money(lastInvoice)}</div>
            </div>
            <div class="badge ${statusClass}">${badge}</div>
          </div>

          <div class="kpi">
            <div><span>De plată</span><strong>${this._money(totalDue)}</strong></div>
            <div><span>Sold curent</span><strong>${this._money(balance)}</strong></div>
            <div><span>Ultima factură</span><strong>${this._money(lastInvoice)}</strong></div>
            <div><span>Scadență</span><strong>${this._esc(due)}</strong></div>
          </div>

          <div class="next">
            <span>Următoarea factură</span>
            <strong>${this._esc(nextDate)}</strong>
          </div>

          <div class="subtitle">Abonamente</div>
          <div class="svc-grid">
            ${rows || '<div class="empty">Nu există date</div>'}
          </div>
        </div>
      </ha-card>
      <style>
        .wrap { padding: 14px; border-left: 4px solid transparent; }
        .wrap.ok { border-left-color: #2e7d32; }
        .wrap.warn { border-left-color: #ef6c00; }
        .head { display: flex; justify-content: space-between; gap: 8px; align-items: flex-start; }
        .title { font-size: 16px; font-weight: 700; }
        .meta { font-size: 12px; color: var(--secondary-text-color); margin-top: 2px; }
        .badge { font-size: 12px; border-radius: 999px; padding: 3px 8px; background: var(--secondary-background-color); white-space: nowrap; }
        .badge.ok { color: #2e7d32; }
        .badge.warn { color: #ef6c00; }
        .kpi { margin-top: 10px; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
        .kpi div { background: var(--secondary-background-color); border-radius: 10px; padding: 8px; }
        .kpi span { display: block; font-size: 12px; color: var(--secondary-text-color); }
        .kpi strong { font-size: 14px; }
        .next { margin-top: 8px; display: flex; justify-content: space-between; gap: 8px; font-size: 12px; color: var(--secondary-text-color); padding: 6px 2px 0; }
        .next strong { color: var(--primary-text-color); }
        .subtitle { margin-top: 12px; font-size: 13px; font-weight: 600; }
        .svc-grid { margin-top: 6px; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
        .svc { background: var(--secondary-background-color); border-radius: 10px; padding: 8px; cursor: pointer; border-left: 3px solid transparent; }
        .svc.ok { border-left-color: #2e7d32; }
        .svc.warn { border-left-color: #ef6c00; }
        .svc:hover { filter: brightness(1.05); }
        .svc-top { display: flex; justify-content: space-between; gap: 6px; align-items: baseline; }
        .svc-name { font-size: 12px; font-weight: 600; line-height: 1.2; }
        .svc-id { font-size: 10px; color: var(--secondary-text-color); white-space: nowrap; }
        .svc-amt { font-size: 14px; font-weight: 700; margin-top: 4px; }
        .svc-due { font-size: 11px; color: var(--secondary-text-color); margin-top: 2px; }
        .empty { font-size: 12px; color: var(--secondary-text-color); }
      </style>
    `;

    this.shadowRoot.querySelectorAll(".svc").forEach((el) => {
      el.addEventListener("click", () => {
        this.dispatchEvent(
          new CustomEvent("hass-more-info", {
            bubbles: true,
            composed: true,
            detail: { entityId: el.dataset.entity },
          })
        );
      });
    });
  }
}

customElements.define("orange-romania-card", OrangeRomaniaCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "orange-romania-card",
  name: "Orange România Card",
  description: "Card Orange România cu solduri, facturi și abonamente",
});
