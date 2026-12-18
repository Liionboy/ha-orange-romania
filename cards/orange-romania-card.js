/**
 * Orange România card — design glass / modern.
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
    return 7;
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

  _shortDate(value) {
    if (!value || ["-", "unknown", "unavailable"].includes(String(value))) return "-";
    const d = new Date(`${value}T00:00:00`);
    if (Number.isNaN(d.getTime())) return this._esc(value);
    return d.toLocaleDateString("ro-RO", { day: "numeric", month: "short" });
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
      .filter((v) => v && !["-", "unknown", "unavailable"].includes(v))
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
            <div class="svc-amount">${this._money(s.amount)}</div>
            <div class="svc-due"><i class="dot"></i><span>scadență ${this._shortDate(s.due)}</span></div>
          </div>`;
      })
      .join("");

    this.shadowRoot.innerHTML = `
      <ha-card>
        <div class="glass ${statusClass}">
          <div class="glow"></div>

          <div class="head">
            <div class="brand">
              <div class="logo"><span class="o"></span><span class="dot-logo"></span></div>
              <div class="head-text">
                <div class="title">${this._esc(this._config.title)}</div>
                <div class="meta">${this._esc(count)} servicii · ultima factură ${this._money(lastInvoice)}</div>
              </div>
            </div>
            <div class="pill ${statusClass}"><i class="pdot"></i>${badge}</div>
          </div>

          <div class="hero">
            <div class="hero-main">
              <span class="label">De plată</span>
              <strong class="big">${this._money(totalDue)}</strong>
              <span class="hint">Sold curent ${this._money(balance)}</span>
            </div>
            <div class="mini-grid">
              <div class="mini">
                <span class="label">Ultima factură</span>
                <strong>${this._money(lastInvoice)}</strong>
              </div>
              <div class="mini">
                <span class="label">Scadență</span>
                <strong>${this._shortDate(due)}</strong>
              </div>
              <div class="mini">
                <span class="label">Următoarea factură</span>
                <strong>${this._shortDate(nextDate)}</strong>
              </div>
            </div>
          </div>

          <div class="section-head">
            <span>Abonamente</span>
            <span class="count">${this._esc(count)}</span>
          </div>
          <div class="svc-grid">
            ${rows || '<div class="empty">Nu există date</div>'}
          </div>
        </div>
      </ha-card>
      <style>
        :host { display: block; }
        ha-card { background: transparent !important; box-shadow: none !important; border: none !important; }

        .glass {
          position: relative;
          overflow: hidden;
          padding: 16px;
          border-radius: 22px;
          color: var(--primary-text-color);
          background: rgba(24, 26, 32, 0.55);
          background:
            radial-gradient(120% 140% at 100% 0%, rgba(255, 122, 0, 0.26), transparent 48%),
            radial-gradient(100% 120% at 0% 100%, rgba(255, 176, 74, 0.14), transparent 55%),
            color-mix(in srgb, var(--ha-card-background, var(--card-background-color, #1b1b1f)) 58%, transparent);
          -webkit-backdrop-filter: blur(18px) saturate(140%);
          backdrop-filter: blur(18px) saturate(140%);
          border: 1px solid color-mix(in srgb, var(--primary-text-color) 16%, rgba(255, 255, 255, 0.35));
          box-shadow:
            0 18px 42px rgba(0, 0, 0, 0.28),
            inset 0 1px 0 rgba(255, 255, 255, 0.28);
        }
        .glow {
          position: absolute;
          inset: -45%;
          pointer-events: none;
          background:
            radial-gradient(circle at 78% 16%, rgba(255, 138, 0, 0.32), transparent 40%),
            radial-gradient(circle at 14% 88%, rgba(255, 190, 90, 0.16), transparent 44%);
          filter: blur(14px);
        }
        .glass > :not(.glow) { position: relative; z-index: 1; }

        .head { display: flex; justify-content: space-between; gap: 10px; align-items: center; }
        .brand { display: flex; align-items: center; gap: 10px; min-width: 0; }
        .logo {
          flex: 0 0 auto;
          width: 44px;
          height: 44px;
          border-radius: 14px;
          position: relative;
          display: grid;
          place-items: center;
          background: linear-gradient(145deg, #ff9a2e, #ff6a00);
          box-shadow: 0 6px 16px rgba(255, 122, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.45);
        }
        .logo .o { width: 20px; height: 20px; border: 5px solid #fff; border-radius: 50%; }
        .logo .dot-logo { position: absolute; top: 9px; right: 8px; width: 6px; height: 6px; border-radius: 50%; background: #fff; }
        .head-text { min-width: 0; }
        .title { font-size: 17px; font-weight: 750; letter-spacing: 0.2px; line-height: 1.2; }
        .meta { font-size: 12px; color: var(--secondary-text-color); margin-top: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

        .pill {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 5px 10px;
          border-radius: 999px;
          font-size: 12px;
          font-weight: 650;
          white-space: nowrap;
          border: 1px solid transparent;
        }
        .pill.ok { color: #43a047; background: rgba(67, 160, 71, 0.15); border-color: rgba(67, 160, 71, 0.35); }
        .pill.warn { color: #fb8c00; background: rgba(251, 140, 0, 0.16); border-color: rgba(251, 140, 0, 0.4); }
        .pdot { width: 7px; height: 7px; border-radius: 50%; background: currentColor; box-shadow: 0 0 8px currentColor; }

        .label { display: block; font-size: 10px; font-weight: 650; letter-spacing: 0.6px; text-transform: uppercase; color: var(--secondary-text-color); }

        .hero { display: grid; grid-template-columns: 1.05fr 1fr; gap: 10px; margin-top: 14px; }
        .hero-main {
          padding: 13px;
          border-radius: 16px;
          border: 1px solid color-mix(in srgb, var(--primary-text-color) 12%, rgba(255, 255, 255, 0.28));
          background: linear-gradient(140deg, rgba(255, 122, 0, 0.34), rgba(255, 122, 0, 0.07));
          box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.2);
        }
        .big { display: block; font-size: 28px; font-weight: 800; letter-spacing: -0.3px; margin-top: 3px; font-variant-numeric: tabular-nums; }
        .hint { display: block; font-size: 11px; color: var(--secondary-text-color); margin-top: 3px; }

        .mini-grid { display: grid; grid-template-columns: 1fr; gap: 8px; }
        .mini {
          display: flex;
          justify-content: space-between;
          align-items: center;
          gap: 8px;
          padding: 8px 10px;
          border-radius: 12px;
          background: color-mix(in srgb, var(--card-background-color, #1b1b1f) 38%, transparent);
          border: 1px solid color-mix(in srgb, var(--primary-text-color) 10%, rgba(255, 255, 255, 0.2));
        }
        .mini .label { font-size: 9px; }
        .mini strong { font-size: 13px; font-variant-numeric: tabular-nums; text-align: right; }

        .section-head { display: flex; justify-content: space-between; align-items: center; margin-top: 14px; font-size: 12px; font-weight: 700; letter-spacing: 0.3px; }
        .section-head .count { font-size: 11px; font-weight: 650; color: var(--secondary-text-color); background: rgba(255, 255, 255, 0.12); border-radius: 999px; padding: 1px 8px; }

        .svc-grid { margin-top: 7px; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
        .svc {
          padding: 9px 10px;
          border-radius: 14px;
          cursor: pointer;
          background: color-mix(in srgb, var(--card-background-color, #1b1b1f) 42%, transparent);
          border: 1px solid color-mix(in srgb, var(--primary-text-color) 11%, rgba(255, 255, 255, 0.2));
          box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12);
          transition: transform 0.16s ease, box-shadow 0.16s ease, background 0.16s ease;
        }
        .svc:hover {
          transform: translateY(-1px);
          background: color-mix(in srgb, var(--card-background-color, #1b1b1f) 55%, transparent);
          box-shadow: 0 8px 18px rgba(0, 0, 0, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.18);
        }
        .svc-top { display: flex; align-items: baseline; justify-content: space-between; gap: 6px; }
        .svc-name { font-size: 12px; font-weight: 650; line-height: 1.2; overflow: hidden; text-overflow: ellipsis; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
        .svc-id { font-size: 10px; color: var(--secondary-text-color); white-space: nowrap; }
        .svc-amount { font-size: 14px; font-weight: 750; margin-top: 4px; font-variant-numeric: tabular-nums; }
        .svc-due { display: flex; align-items: center; gap: 5px; font-size: 11px; color: var(--secondary-text-color); margin-top: 2px; }
        .svc .dot { width: 6px; height: 6px; border-radius: 50%; background: #43a047; box-shadow: 0 0 7px rgba(67, 160, 71, 0.8); }
        .svc.warn .dot { background: #fb8c00; box-shadow: 0 0 7px rgba(251, 140, 0, 0.8); }
        .empty { font-size: 12px; color: var(--secondary-text-color); }

        @media (max-width: 420px) {
          .hero { grid-template-columns: 1fr; }
          .svc-grid { grid-template-columns: 1fr; }
        }
        @media (prefers-reduced-motion: reduce) {
          .svc { transition: none; }
        }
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
  description: "Card Orange România cu design glass — solduri, facturi și abonamente",
});
