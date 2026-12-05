/* AGA Engineering Frontend Interactive Runtime */
(function () {
  "use strict";

  const QUOTE_KEY = "aga_quote_draft_v1";
  const COMPARE_KEY = "aga_compare_v1";
  const MAX_QUOTE_ITEMS = 30;
  const MAX_WA_URL = 1900;

  function loadDraft() {
    try {
      const raw = localStorage.getItem(QUOTE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && Array.isArray(parsed.items)) return parsed;
      }
    } catch (_) {}
    return {
      items: [],
      project: { application: "", neededBy: "", deliveryLocation: "", fileNames: [] },
      contact: { name: "", company: "", email: "", phone: "" },
    };
  }

  function saveDraft(draft) {
    try {
      localStorage.setItem(QUOTE_KEY, JSON.stringify(draft));
    } catch (_) {}
    updateQuoteBadges(draft);
  }

  function updateQuoteBadges(draft) {
    const count = draft.items.reduce((acc, it) => acc + (parseInt(it.quantity, 10) || 1), 0);
    const itemKinds = draft.items.length;
    document.querySelectorAll("[data-quote-count]").forEach(function (el) {
      el.textContent = String(itemKinds);
      el.setAttribute("aria-label", itemKinds + " products in quote (" + count + " total units)");
    });
  }

  function showToast(message) {
    const region = document.getElementById("toast-region");
    if (!region) return;
    const toast = document.createElement("div");
    toast.className = "toast";
    toast.setAttribute("role", "status");
    const span = document.createElement("span");
    span.textContent = message;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn btn-sm btn-outline-light";
    btn.textContent = "Dismiss";
    btn.addEventListener("click", function () { toast.remove(); });
    toast.appendChild(span);
    toast.appendChild(btn);
    region.appendChild(toast);
    setTimeout(function () { if (toast.parentNode) toast.remove(); }, 5000);
  }

  function addItemToQuote(item) {
    const draft = loadDraft();
    const existing = draft.items.find(function (x) {
      return x.slug === item.slug && (x.options || "") === (item.options || "");
    });
    if (existing) {
      existing.quantity = Math.min(999999, (parseInt(existing.quantity, 10) || 1) + (parseInt(item.quantity, 10) || 1));
    } else {
      if (draft.items.length >= MAX_QUOTE_ITEMS) {
        showToast("Quote limit reached (maximum " + MAX_QUOTE_ITEMS + " distinct items).");
        return false;
      }
      draft.items.push({
        id: item.id || "",
        slug: item.slug || "",
        categorySlug: item.categorySlug || "",
        name: item.name || "Product",
        sku: item.sku || "",
        quantity: Math.max(1, parseInt(item.quantity, 10) || 1),
        options: item.options || "",
        specs: item.specs || "",
        notes: item.notes || "",
      });
    }
    saveDraft(draft);
    renderQuoteDrawer();
    showToast("Added to your quote (" + draft.items.length + " item" + (draft.items.length === 1 ? "" : "s") + ").");
    return true;
  }

  /* Mini Quote Drawer */
  function renderQuoteDrawer() {
    const body = document.getElementById("quote-drawer-body");
    if (!body) return;
    const draft = loadDraft();
    body.innerHTML = "";
    if (!draft.items.length) {
      const empty = document.createElement("div");
      empty.className = "alert alert-info";
      empty.innerHTML = '<strong>Your quote is empty.</strong><br>Browse products and select <em>Add to Quote</em> to build a multi-item enquiry.';
      body.appendChild(empty);
      return;
    }
    draft.items.forEach(function (it, idx) {
      const card = document.createElement("div");
      card.className = "card";
      card.style.marginBottom = "12px";
      const cb = document.createElement("div");
      cb.className = "card-body";
      const title = document.createElement("div");
      title.innerHTML = "<strong></strong> <span class='mono muted'></span>";
      title.querySelector("strong").textContent = it.name;
      title.querySelector("span").textContent = it.sku ? "(" + it.sku + ")" : "";
      cb.appendChild(title);

      if (it.options) {
        const opt = document.createElement("div");
        opt.className = "muted";
        opt.style.fontSize = "0.85rem";
        opt.textContent = "Options: " + it.options;
        cb.appendChild(opt);
      }

      const row = document.createElement("div");
      row.style.display = "flex";
      row.style.alignItems = "center";
      row.style.gap = "8px";
      row.style.marginTop = "6px";

      const minus = document.createElement("button");
      minus.type = "button";
      minus.className = "btn btn-sm btn-outline";
      minus.textContent = "−";
      minus.setAttribute("aria-label", "Decrease quantity for " + it.name);
      minus.addEventListener("click", function () {
        draft.items[idx].quantity = Math.max(1, (parseInt(draft.items[idx].quantity, 10) || 1) - 1);
        saveDraft(draft);
        renderQuoteDrawer();
      });

      const qtyInput = document.createElement("input");
      qtyInput.type = "number";
      qtyInput.min = "1";
      qtyInput.max = "999999";
      qtyInput.value = String(it.quantity || 1);
      qtyInput.style.width = "84px";
      qtyInput.setAttribute("aria-label", "Quantity for " + it.name);
      qtyInput.addEventListener("change", function () {
        const v = Math.max(1, Math.min(999999, parseInt(qtyInput.value, 10) || 1));
        draft.items[idx].quantity = v;
        saveDraft(draft);
      });

      const plus = document.createElement("button");
      plus.type = "button";
      plus.className = "btn btn-sm btn-outline";
      plus.textContent = "+";
      plus.setAttribute("aria-label", "Increase quantity for " + it.name);
      plus.addEventListener("click", function () {
        draft.items[idx].quantity = Math.min(999999, (parseInt(draft.items[idx].quantity, 10) || 1) + 1);
        saveDraft(draft);
        renderQuoteDrawer();
      });

      const rem = document.createElement("button");
      rem.type = "button";
      rem.className = "btn btn-sm btn-outline";
      rem.style.marginLeft = "auto";
      rem.textContent = "Remove";
      rem.addEventListener("click", function () {
        draft.items.splice(idx, 1);
        saveDraft(draft);
        renderQuoteDrawer();
      });

      row.append(minus, qtyInput, plus, rem);
      cb.appendChild(row);
      card.appendChild(cb);
      body.appendChild(card);
    });
  }

  /* Drawers & Mobile Menu */
  function setupDrawers() {
    let lastFocus = null;
    function openBackdrop(id) {
      const el = document.getElementById(id);
      if (!el) return;
      lastFocus = document.activeElement;
      el.classList.add("open");
      el.setAttribute("aria-hidden", "false");
      const closeBtn = el.querySelector("[data-close-drawer]");
      if (closeBtn) closeBtn.focus();
    }
    function closeBackdrop(el) {
      el.classList.remove("open");
      el.setAttribute("aria-hidden", "true");
      if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
    }

    document.querySelectorAll("[data-open-quote-drawer]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        renderQuoteDrawer();
        openBackdrop("quote-drawer");
      });
    });
    document.querySelectorAll("[data-open-mobile-menu]").forEach(function (btn) {
      btn.addEventListener("click", function () { openBackdrop("mobile-menu-drawer"); });
    });
    document.querySelectorAll(".drawer-backdrop").forEach(function (bd) {
      bd.addEventListener("click", function (e) {
        if (e.target === bd) closeBackdrop(bd);
      });
      bd.querySelectorAll("[data-close-drawer]").forEach(function (btn) {
        btn.addEventListener("click", function () { closeBackdrop(bd); });
      });
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        document.querySelectorAll(".drawer-backdrop.open").forEach(closeBackdrop);
      }
    });
  }

  /* Add-to-quote buttons across cards & PDP */
  function setupAddToQuoteButtons() {
    document.querySelectorAll("[data-add-quote]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const pdpForm = btn.closest("[data-pdp-quote-box]");
        let qty = 1;
        let optionsText = "";
        if (pdpForm) {
          const qtyEl = pdpForm.querySelector("[data-pdp-qty]");
          qty = qtyEl ? Math.max(1, parseInt(qtyEl.value, 10) || 1) : 1;
          const selectedOpts = [];
          pdpForm.querySelectorAll("[data-pdp-option]").forEach(function (sel) {
            if (sel.value) selectedOpts.push(sel.dataset.optionLabel + ": " + sel.value);
          });
          optionsText = selectedOpts.join(", ");
        }
        const ok = addItemToQuote({
          id: btn.dataset.productId || "",
          slug: btn.dataset.productSlug || "",
          categorySlug: btn.dataset.categorySlug || "",
          name: btn.dataset.productName || "",
          sku: btn.dataset.productSku || "",
          quantity: qty,
          options: optionsText,
        });
        if (ok) {
          if (pdpForm) {
            const confirmBox = pdpForm.querySelector("[data-pdp-added-panel]");
            if (confirmBox) confirmBox.hidden = false;
          } else {
            btn.textContent = "Added ✓";
          }
        }
      });
    });
  }

  /* Header Live Search Combobox */
  function setupHeaderSearch() {
    const input = document.getElementById("header-search-input");
    const panel = document.getElementById("header-search-suggestions");
    if (!input || !panel) return;
    let timer = null;

    document.addEventListener("keydown", function (e) {
      if (e.key === "/" && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) {
        e.preventDefault();
        input.focus();
      } else if (e.key === "Escape") {
        panel.classList.remove("open");
      }
    });

    input.addEventListener("input", function () {
      const q = input.value.trim();
      clearTimeout(timer);
      if (q.length < 2) {
        panel.classList.remove("open");
        panel.innerHTML = "";
        return;
      }
      timer = setTimeout(async function () {
        try {
          const resp = await fetch("/api/products/lookup?q=" + encodeURIComponent(q));
          if (!resp.ok) return;
          const data = await resp.json();
          panel.innerHTML = "";
          if ((!data.products || !data.products.length) && (!data.categories || !data.categories.length)) {
            panel.innerHTML = '<div style="padding:12px;font-size:0.88rem;">No matches. <a href="/products">Browse categories</a> or <a href="/contact">ask our team</a>.</div>';
            panel.classList.add("open");
            return;
          }
          if (data.categories && data.categories.length) {
            const hdr = document.createElement("div");
            hdr.className = "search-group-title";
            hdr.textContent = "Categories";
            panel.appendChild(hdr);
            data.categories.forEach(function (c) {
              const a = document.createElement("a");
              a.className = "search-sugg-item";
              a.href = "/products/" + encodeURIComponent(c.slug);
              a.textContent = c.name;
              panel.appendChild(a);
            });
          }
          if (data.products && data.products.length) {
            const hdr = document.createElement("div");
            hdr.className = "search-group-title";
            hdr.textContent = "Products & Part Codes";
            panel.appendChild(hdr);
            data.products.forEach(function (p) {
              const a = document.createElement("a");
              a.className = "search-sugg-item";
              a.href = "/products/" + encodeURIComponent(p.category_slug) + "/" + encodeURIComponent(p.slug);
              const left = document.createElement("span");
              left.textContent = p.name;
              const right = document.createElement("span");
              right.className = "mono muted";
              right.textContent = p.sku || "";
              a.append(left, right);
              panel.appendChild(a);
            });
          }
          panel.classList.add("open");
        } catch (_) {}
      }, 200);
    });

    document.addEventListener("click", function (e) {
      if (!panel.contains(e.target) && e.target !== input) panel.classList.remove("open");
    });
  }

  /* Pressure Unit Toggle (bar <-> psi) */
  function setupPressureUnitToggle() {
    document.querySelectorAll("[data-unit-toggle]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const mode = btn.dataset.unitToggle;
        const unitLabel = mode === "psi" ? "psi" : "bar";
        document.querySelectorAll("[data-pressure-bar]").forEach(function (el) {
          const barVal = parseFloat(el.dataset.pressureBar);
          if (isNaN(barVal)) return;
          el.textContent = mode === "psi"
            ? Math.round(barVal * 14.5038).toLocaleString() + " psi"
            : barVal + " bar";
        });
        document.querySelectorAll("[data-unit-toggle]").forEach(function (b) {
          b.setAttribute("aria-pressed", String(b.dataset.unitToggle === unitLabel));
        });
      });
    });
  }

  /* Product Compare Tray (Senior Feature) */
  function setupCompareTray() {
    function loadCompare() {
      try {
        return JSON.parse(localStorage.getItem(COMPARE_KEY) || "[]");
      } catch (_) { return []; }
    }
    function saveCompare(list) {
      localStorage.setItem(COMPARE_KEY, JSON.stringify(list));
      renderCompareBar(list);
    }
    function renderCompareBar(list) {
      const bar = document.getElementById("compare-bar");
      if (!bar) return;
      if (!list.length) { bar.classList.remove("open"); return; }
      bar.classList.add("open");
      const label = bar.querySelector("[data-compare-names]");
      if (label) label.textContent = "Compare (" + list.length + "/3): " + list.map((x) => x.name).join(" · ");
      const link = bar.querySelector("[data-compare-link]");
      if (link) link.href = "/compare?slugs=" + encodeURIComponent(list.map((x) => x.slug).join(","));
    }

    const current = loadCompare();
    renderCompareBar(current);
    document.querySelectorAll("[data-compare-btn]").forEach(function (btn) {
      const slug = btn.dataset.compareSlug;
      if (current.some((x) => x.slug === slug)) btn.textContent = "Comparing ✓";
      btn.addEventListener("click", function () {
        let list = loadCompare();
        const idx = list.findIndex((x) => x.slug === slug);
        if (idx >= 0) {
          list.splice(idx, 1);
          btn.textContent = "Compare";
        } else {
          if (list.length >= 3) {
            showToast("You can compare up to 3 products side by side.");
            return;
          }
          list.push({ slug: slug, name: btn.dataset.compareName });
          btn.textContent = "Comparing ✓";
        }
        saveCompare(list);
      });
    });
    const clearBtn = document.querySelector("[data-compare-clear]");
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        saveCompare([]);
        document.querySelectorAll("[data-compare-btn]").forEach((b) => { b.textContent = "Compare"; });
      });
    }
  }

  /* Product Detail Media Switcher (3D <-> Gallery) + Smooth Slide Carousel + Lightbox */
  function setupPdpMedia() {
    const viewerEl = document.querySelector("[data-3d-viewer]");
    if (viewerEl && typeof window.initProduct3DViewer === "function") {
      window.initProduct3DViewer(viewerEl);
    }
    const tab3d = document.querySelector("[data-tab-3d]");
    const tabGallery = document.querySelector("[data-tab-gallery]");
    const panel3d = document.querySelector("[data-3d-panel]");
    const panelGallery = document.querySelector("[data-gallery-panel]");
    if (tab3d && tabGallery && panel3d && panelGallery) {
      tab3d.addEventListener("click", function () {
        panel3d.hidden = false; panelGallery.hidden = true;
        panel3d.classList.add("step-panel-active");
        tab3d.classList.add("active"); tabGallery.classList.remove("active");
      });
      tabGallery.addEventListener("click", function () {
        panel3d.hidden = true; panelGallery.hidden = false;
        panelGallery.classList.add("step-panel-active");
        tabGallery.classList.add("active"); tab3d.classList.remove("active");
      });
    }

    // Smooth Gallery Slider
    document.querySelectorAll("[data-gallery-slider]").forEach(function (slider) {
      const track = slider.querySelector("[data-slider-track]");
      const slides = slider.querySelectorAll(".gallery-slide");
      const dots = slider.querySelectorAll("[data-slide-dot]");
      const prev = slider.querySelector("[data-slide-prev]");
      const next = slider.querySelector("[data-slide-next]");
      let idx = 0;

      function go(n) {
        if (!slides.length || !track) return;
        idx = (n + slides.length) % slides.length;
        track.style.transform = "translateX(-" + (idx * 100) + "%)";
        slides.forEach(function (s, i) {
          s.classList.toggle("active", i === idx);
          s.setAttribute("aria-hidden", String(i !== idx));
        });
        dots.forEach(function (d, i) { d.classList.toggle("active", i === idx); });
      }
      go(0);
      if (prev) prev.addEventListener("click", function () { go(idx - 1); });
      if (next) next.addEventListener("click", function () { go(idx + 1); });
      dots.forEach(function (d) {
        d.addEventListener("click", function () { go(parseInt(d.dataset.slideDot, 10) || 0); });
      });
    });

    // Lightbox modal
    const lb = document.getElementById("gallery-lightbox");
    const lbImg = document.getElementById("lightbox-img");
    const lbClose = document.getElementById("lightbox-close");
    if (lb && lbImg) {
      document.querySelectorAll("[data-lightbox-img]").forEach(function (img) {
        img.addEventListener("click", function () {
          lbImg.src = img.dataset.lightboxImg;
          lbImg.alt = img.dataset.lightboxAlt || "";
          lb.hidden = false;
          if (lbClose) lbClose.focus();
        });
      });
      if (lbClose) lbClose.addEventListener("click", function () { lb.hidden = true; });
      lb.addEventListener("click", function (e) { if (e.target === lb) lb.hidden = true; });
      document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !lb.hidden) lb.hidden = true; });
    }

    // Copy SKU
    document.querySelectorAll("[data-copy-sku]").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        try {
          await navigator.clipboard.writeText(btn.dataset.copySku);
          showToast("Copied SKU: " + btn.dataset.copySku);
        } catch (_) {}
      });
    });

    // Recently Viewed tracker
    const tracker = document.querySelector("[data-track-recent]");
    const recentSec = document.getElementById("recently-viewed-section");
    const recentGrid = document.getElementById("recently-viewed-grid");
    try {
      let recent = JSON.parse(localStorage.getItem("aga_recent_v1") || "[]");
      if (tracker) {
        const cur = {
          slug: tracker.dataset.recentSlug,
          cat: tracker.dataset.recentCat,
          name: tracker.dataset.recentName,
          img: tracker.dataset.recentImg,
        };
        recent = [cur].concat(recent.filter((x) => x.slug !== cur.slug)).slice(0, 5);
        localStorage.setItem("aga_recent_v1", JSON.stringify(recent));
      }
      const others = tracker ? recent.filter((x) => x.slug !== tracker.dataset.recentSlug).slice(0, 4) : recent.slice(0, 4);
      if (recentSec && recentGrid && others.length) {
        recentSec.hidden = false;
        others.forEach(function (item) {
          const card = document.createElement("a");
          card.className = "card";
          card.href = "/products/" + encodeURIComponent(item.cat) + "/" + encodeURIComponent(item.slug);
          card.innerHTML = '<div class="card-thumb"><img src="' + item.img + '" alt="" width="400" height="300"></div><div class="card-body"><strong style="color:var(--navy-900);font-size:0.92rem;"></strong></div>';
          card.querySelector("strong").textContent = item.name;
          recentGrid.appendChild(card);
        });
      }
    } catch (_) {}
  }

  /* 4-Step WhatsApp Quote Builder (/quote) */
  function setupQuoteBuilder() {
    const root = document.getElementById("quote-builder-root");
    if (!root) return;

    const waNumber = (root.dataset.whatsappNumber || "").replace(/\D/g, "");
    const companyName = root.dataset.companyName || "AGA Engineering";
    let currentStep = 1;
    let draft = loadDraft();

    function genRef() {
      const d = new Date();
      const ymd = d.getFullYear() + String(d.getMonth() + 1).padStart(2, "0") + String(d.getDate()).padStart(2, "0");
      const rnd = String(Math.floor(1000 + Math.random() * 9000));
      return "Q-" + ymd + "-" + rnd;
    }
    const quoteRef = genRef();

    function formatMessage(itemsSubset, omittedCount) {
      const lines = [
        "Hello " + companyName + " team, I would like a quotation for the following items.",
        "Quote ref: " + quoteRef,
        "",
      ];
      itemsSubset.forEach(function (it, i) {
        lines.push((i + 1) + ". " + it.name + " (" + (it.sku || "part code not listed") + ")");
        lines.push("   Qty: " + (it.quantity || 1));
        if (it.options) lines.push("   Options: " + it.options);
        if (it.specs) lines.push("   Preferred specs: " + it.specs);
        if (it.notes) lines.push("   Notes: " + it.notes);
      });
      lines.push("");
      if (draft.project.application) lines.push("Application / industry: " + draft.project.application);
      if (draft.project.neededBy) lines.push("Needed by: " + draft.project.neededBy);
      if (draft.project.deliveryLocation) lines.push("Delivery location: " + draft.project.deliveryLocation);
      if (draft.project.application || draft.project.neededBy || draft.project.deliveryLocation) lines.push("");
      if (draft.contact.name) lines.push("Name: " + draft.contact.name);
      if (draft.contact.company) lines.push("Company: " + draft.contact.company);
      if (draft.contact.email) lines.push("Email: " + draft.contact.email);
      if (draft.contact.phone) lines.push("Phone: " + draft.contact.phone);
      if (draft.project.fileNames && draft.project.fileNames.length) {
        lines.push("Files to attach manually: " + draft.project.fileNames.join(", "));
      }
      if (omittedCount > 0) {
        lines.push("");
        lines.push("+" + omittedCount + " more items (full list via form or on request)");
      }
      return lines.join("\n").trim();
    }

    function buildWhatsAppLink() {
      if (!waNumber || waNumber.length < 8) return { url: null, preview: formatMessage(draft.items, 0), truncated: false, omitted: 0 };
      const fullPreview = formatMessage(draft.items, 0);
      let subset = draft.items.slice();
      let omitted = 0;
      while (subset.length > 1) {
        const msg = formatMessage(subset, omitted);
        const url = "https://wa.me/" + waNumber + "?text=" + encodeURIComponent(msg);
        if (url.length <= MAX_WA_URL) {
          return { url: url, preview: fullPreview, sentMsg: msg, truncated: omitted > 0, omitted: omitted };
        }
        subset.pop();
        omitted++;
      }
      const msg = formatMessage(subset, omitted);
      return {
        url: "https://wa.me/" + waNumber + "?text=" + encodeURIComponent(msg),
        preview: fullPreview,
        sentMsg: msg,
        truncated: omitted > 0,
        omitted: omitted,
      };
    }

    function render() {
      draft = loadDraft();
      root.querySelectorAll("[data-step-btn]").forEach(function (b) {
        const s = parseInt(b.dataset.stepBtn, 10);
        b.classList.toggle("active", s === currentStep);
        b.classList.toggle("done", s < currentStep);
      });
      root.querySelectorAll("[data-step-panel]").forEach(function (p) {
        const active = parseInt(p.dataset.stepPanel, 10) === currentStep;
        p.hidden = !active;
        p.classList.toggle("step-panel-active", active);
      });
      const mobileLbl = document.getElementById("quote-mobile-step-label");
      const titles = { 1: "Items", 2: "Project details", 3: "Your details", 4: "Review & Send" };
      if (mobileLbl) mobileLbl.textContent = "Step " + currentStep + " of 4: " + titles[currentStep];

      // Step 1 items list
      const itemsContainer = document.getElementById("quote-step1-items");
      if (itemsContainer) {
        itemsContainer.innerHTML = "";
        if (!draft.items.length) {
          itemsContainer.innerHTML = '<div class="alert alert-info"><strong>Your quote is empty.</strong> <a href="/products">Browse products</a> and select <em>Add to Quote</em>, or continue directly to the <button type="button" class="btn btn-sm btn-outline" data-jump-fallback>Web Enquiry Form</button>.</div>';
          const jb = itemsContainer.querySelector("[data-jump-fallback]");
          if (jb) jb.addEventListener("click", function () {
            document.getElementById("fallback-form-card").scrollIntoView({ behavior: "smooth" });
          });
        } else {
          draft.items.forEach(function (it, idx) {
            const box = document.createElement("div");
            box.className = "card";
            box.style.marginBottom = "14px";
            box.innerHTML = `
              <div class="card-body">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
                  <div>
                    <strong class="item-title"></strong>
                    <span class="mono muted item-sku"></span>
                  </div>
                  <button type="button" class="btn btn-sm btn-outline" data-remove-idx="${idx}">Remove</button>
                </div>
                <div class="grid-2" style="margin-top:8px;">
                  <div class="field-group">
                    <label class="field-label">Quantity</label>
                    <input type="number" min="1" max="999999" value="${it.quantity || 1}" data-qty-idx="${idx}">
                  </div>
                  <div class="field-group">
                    <label class="field-label">Selected Options</label>
                    <input type="text" maxlength="200" placeholder="e.g., SS 316, 1/4&quot; NPT" data-opt-idx="${idx}">
                  </div>
                </div>
                <div class="field-group">
                  <label class="field-label">Preferred Specifications</label>
                  <span class="field-help">Pressure, temperature, standards (e.g., NACE MR01-75) or anything else we should match.</span>
                  <textarea maxlength="500" data-specs-idx="${idx}"></textarea>
                </div>
                <div class="field-group">
                  <label class="field-label">Item Notes (optional)</label>
                  <input type="text" maxlength="300" data-notes-idx="${idx}">
                </div>
              </div>
            `;
            box.querySelector(".item-title").textContent = it.name;
            box.querySelector(".item-sku").textContent = it.sku ? " (" + it.sku + ")" : "";
            box.querySelector("[data-opt-idx]").value = it.options || "";
            box.querySelector("[data-specs-idx]").value = it.specs || "";
            box.querySelector("[data-notes-idx]").value = it.notes || "";

            box.querySelector("[data-remove-idx]").addEventListener("click", function () {
              draft.items.splice(idx, 1); saveDraft(draft); render();
            });
            box.querySelector("[data-qty-idx]").addEventListener("change", function (e) {
              draft.items[idx].quantity = Math.max(1, Math.min(999999, parseInt(e.target.value, 10) || 1));
              saveDraft(draft);
            });
            box.querySelector("[data-opt-idx]").addEventListener("input", function (e) {
              draft.items[idx].options = e.target.value; saveDraft(draft);
            });
            box.querySelector("[data-specs-idx]").addEventListener("input", function (e) {
              draft.items[idx].specs = e.target.value; saveDraft(draft);
            });
            box.querySelector("[data-notes-idx]").addEventListener("input", function (e) {
              draft.items[idx].notes = e.target.value; saveDraft(draft);
            });
            itemsContainer.appendChild(box);
          });
        }
      }

      // Sync Step 4 Review & Fallback Form JSON
      if (currentStep === 4) {
        const reviewList = document.getElementById("quote-review-summary");
        const previewEl = document.getElementById("quote-wa-preview");
        const waBtn = document.getElementById("btn-send-whatsapp");
        const attachWarn = document.getElementById("quote-attach-warning");
        const truncWarn = document.getElementById("quote-truncated-warning");
        const waInfo = buildWhatsAppLink();

        if (reviewList) {
          reviewList.innerHTML = "";
          const ul = document.createElement("ul");
          ul.style.paddingLeft = "18px";
          draft.items.forEach(function (it) {
            const li = document.createElement("li");
            li.textContent = it.name + (it.sku ? " (" + it.sku + ")" : "") + " — Qty: " + it.quantity + (it.options ? " [" + it.options + "]" : "");
            ul.appendChild(li);
          });
          reviewList.appendChild(ul);
        }
        if (previewEl) previewEl.textContent = waInfo.preview;
        if (attachWarn) attachWarn.hidden = !(draft.project.fileNames && draft.project.fileNames.length);
        if (truncWarn) {
          truncWarn.hidden = !waInfo.truncated;
          if (waInfo.truncated) {
            truncWarn.textContent = "Your list is long, so the WhatsApp link omits the last " + waInfo.omitted + " item(s) to fit link limits. Copy the full message or use the web form below.";
          }
        }
        if (waBtn) {
          if (waInfo.url) {
            waBtn.href = waInfo.url;
            waBtn.hidden = false;
          } else {
            waBtn.hidden = true;
          }
        }
      }

      const fallbackItemsInput = document.getElementById("fallback-items-json");
      if (fallbackItemsInput) fallbackItemsInput.value = JSON.stringify(draft.items);
      const fbName = document.getElementById("fb-name");
      const fbCompany = document.getElementById("fb-company");
      const fbEmail = document.getElementById("fb-email");
      const fbPhone = document.getElementById("fb-phone");
      const fbApp = document.getElementById("fb-application");
      if (fbName && !fbName.value && draft.contact.name) fbName.value = draft.contact.name;
      if (fbCompany && !fbCompany.value && draft.contact.company) fbCompany.value = draft.contact.company;
      if (fbEmail && !fbEmail.value && draft.contact.email) fbEmail.value = draft.contact.email;
      if (fbPhone && !fbPhone.value && draft.contact.phone) fbPhone.value = draft.contact.phone;
      if (fbApp && !fbApp.value && draft.project.application) fbApp.value = draft.project.application;
    }

    // Bind Step 2 & 3 inputs
    const bindField = function (id, section, prop) {
      const el = document.getElementById(id);
      if (!el) return;
      el.value = draft[section][prop] || "";
      el.addEventListener("input", function () {
        draft[section][prop] = el.value;
        saveDraft(draft);
      });
    };
    bindField("q-application", "project", "application");
    bindField("q-needed-by", "project", "neededBy");
    bindField("q-delivery", "project", "deliveryLocation");
    bindField("q-name", "contact", "name");
    bindField("q-company", "contact", "company");
    bindField("q-email", "contact", "email");
    bindField("q-phone", "contact", "phone");

    const filePicker = document.getElementById("q-manual-files");
    if (filePicker) {
      filePicker.addEventListener("change", function () {
        draft.project.fileNames = Array.from(filePicker.files || []).map((f) => f.name);
        saveDraft(draft);
      });
    }

    root.querySelectorAll("[data-step-btn]").forEach(function (b) {
      b.addEventListener("click", function () {
        const target = parseInt(b.dataset.stepBtn, 10);
        if (target === 4 && !validateStep3()) return;
        currentStep = target;
        render();
      });
    });
    root.querySelectorAll("[data-next-step]").forEach(function (b) {
      b.addEventListener("click", function () {
        if (currentStep === 3 && !validateStep3()) return;
        currentStep = Math.min(4, currentStep + 1);
        render();
      });
    });
    root.querySelectorAll("[data-prev-step]").forEach(function (b) {
      b.addEventListener("click", function () {
        currentStep = Math.max(1, currentStep - 1);
        render();
      });
    });
    root.querySelectorAll("[data-edit-step]").forEach(function (b) {
      b.addEventListener("click", function () {
        currentStep = parseInt(b.dataset.editStep, 10);
        render();
      });
    });

    function validateStep3() {
      const nameEl = document.getElementById("q-name");
      const errEl = document.getElementById("q-name-error");
      if (nameEl && nameEl.value.trim().length < 2) {
        if (errEl) errEl.textContent = "Enter your name so we know who to reply to.";
        nameEl.focus();
        return false;
      }
      if (errEl) errEl.textContent = "";
      return true;
    }

    const waBtn = document.getElementById("btn-send-whatsapp");
    const postPanel = document.getElementById("wa-post-click-panel");
    const waAgain = document.getElementById("btn-wa-again");
    if (waBtn) {
      waBtn.addEventListener("click", function () {
        if (!validateStep3()) return;
        if (waAgain) waAgain.href = waBtn.href;
        if (postPanel) postPanel.hidden = false;
      });
    }

    const copyBtn = document.getElementById("btn-copy-wa-message");
    if (copyBtn) {
      copyBtn.addEventListener("click", async function () {
        const preview = document.getElementById("quote-wa-preview");
        if (!preview) return;
        try {
          await navigator.clipboard.writeText(preview.textContent);
          showToast("Quote message copied to clipboard.");
        } catch (_) {
          showToast("Select and copy the message text manually.");
        }
      });
    }

    const clearBtn = document.getElementById("btn-clear-quote");
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        if (!confirm("Clear all items and details from your current quote draft?")) return;
        draft = { items: [], project: { application: "", neededBy: "", deliveryLocation: "", fileNames: [] }, contact: { name: "", company: "", email: "", phone: "" } };
        saveDraft(draft);
        currentStep = 1;
        render();
      });
    }

    render();
  }

  /* Filter Drawer on Mobile */
  function setupMobileFilterDrawer() {
    const openBtn = document.getElementById("btn-open-filters");
    const closeBtn = document.getElementById("btn-close-filters");
    const sidebar = document.getElementById("directory-filter-sidebar");
    if (!openBtn || !sidebar) return;
    openBtn.addEventListener("click", function () { sidebar.classList.add("mobile-open"); });
    if (closeBtn) closeBtn.addEventListener("click", function () { sidebar.classList.remove("mobile-open"); });
  }

  /* Click-to-load Map on Contact page */
  function setupMapLoader() {
    const btn = document.getElementById("btn-load-map");
    const slot = document.getElementById("map-embed-slot");
    if (!btn || !slot) return;
    btn.addEventListener("click", function () {
      const url = btn.dataset.mapUrl;
      if (!url) return;
      const iframe = document.createElement("iframe");
      iframe.src = url;
      iframe.width = "100%";
      iframe.height = "340";
      iframe.style.border = "0";
      iframe.loading = "lazy";
      iframe.title = "AGA Engineering office and factory location map";
      slot.innerHTML = "";
      slot.appendChild(iframe);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    const draft = loadDraft();
    updateQuoteBadges(draft);
    setupDrawers();
    setupAddToQuoteButtons();
    setupHeaderSearch();
    setupPressureUnitToggle();
    setupCompareTray();
    setupPdpMedia();
    setupQuoteBuilder();
    setupMobileFilterDrawer();
    setupMapLoader();
  });
})();
