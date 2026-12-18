/* Sri Anandha Jewelers — Interactive Exhibition, Loupe, AJAX Commerce & Bridal Studio */

(function () {
  "use strict";

  const csrfMeta = document.querySelector('meta[name="csrf-token"]');
  const csrfToken = csrfMeta ? csrfMeta.getAttribute("content") : "";

  function showToast(message) {
    const box = document.getElementById("sajToast");
    if (!box) return;
    box.textContent = message;
    box.classList.add("show");
    clearTimeout(window.__sajToastTimer);
    window.__sajToastTimer = setTimeout(() => box.classList.remove("show"), 3200);
  }

  // Mobile navigation drawer
  const navToggle = document.getElementById("navToggle");
  const navLinks = document.getElementById("navLinks");
  if (navToggle && navLinks) {
    navToggle.addEventListener("click", () => navLinks.classList.toggle("open"));
  }

  // Interactive Loupe Zoom on Jewelry Detail page
  const loupeStage = document.getElementById("loupeStage");
  const loupeImg = document.getElementById("loupeImg");
  if (loupeStage && loupeImg) {
    loupeStage.addEventListener("mousemove", (e) => {
      const rect = loupeStage.getBoundingClientRect();
      const x = ((e.clientX - rect.left) / rect.width) * 100;
      const y = ((e.clientY - rect.top) / rect.height) * 100;
      loupeImg.style.transformOrigin = `${x}% ${y}%`;
      loupeImg.style.transform = "scale(1.85)";
    });
    loupeStage.addEventListener("mouseleave", () => {
      loupeImg.style.transformOrigin = "center center";
      loupeImg.style.transform = "scale(1)";
    });
  }

  // AJAX Wishlist Toggle
  document.querySelectorAll("[data-wishlist-toggle]").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.preventDefault();
      const itemId = btn.getAttribute("data-wishlist-toggle");
      try {
        const res = await fetch(`/wishlist/toggle/${encodeURIComponent(itemId)}`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
          },
          body: JSON.stringify({ csrf_token: csrfToken }),
        });
        if (res.status === 401) {
          window.location.href = `/auth/login?next=${encodeURIComponent(window.location.pathname)}`;
          return;
        }
        const data = await res.json();
        if (data.ok) {
          btn.classList.toggle("active", data.in_wishlist);
          btn.setAttribute("aria-pressed", data.in_wishlist ? "true" : "false");
          const wlBadge = document.getElementById("navWishlistCount");
          if (wlBadge) wlBadge.textContent = data.wishlist_count;
          showToast(data.in_wishlist ? "Saved to your Bridal Wishlist." : "Removed from Wishlist.");
        }
      } catch (err) {
        showToast("Could not update wishlist right now.");
      }
    });
  });

  // AJAX Quick Add to Bag
  document.querySelectorAll("[data-cart-add]").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.preventDefault();
      const itemId = btn.getAttribute("data-cart-add");
      try {
        const res = await fetch(`/cart/add/${encodeURIComponent(itemId)}`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
          },
          body: JSON.stringify({ quantity: 1, csrf_token: csrfToken }),
        });
        if (res.status === 401) {
          window.location.href = `/auth/login?next=${encodeURIComponent(window.location.pathname)}`;
          return;
        }
        const data = await res.json();
        if (data.ok) {
          const cartBadge = document.getElementById("navCartCount");
          if (cartBadge) cartBadge.textContent = data.cart_count;
          showToast("Added to your Bridal Shopping Bag.");
        } else {
          showToast(data.error || "Unable to add piece.");
        }
      } catch (err) {
        showToast("Network error updating bag.");
      }
    });
  });

  // Exhibition Curator Modal
  const modal = document.getElementById("exhibitionModal");
  if (modal) {
    const closeBtn = document.getElementById("closeModalBtn");
    const mImg = document.getElementById("modalImg");
    const mTitle = document.getElementById("modalTitle");
    const mMeta = document.getElementById("modalMeta");
    const mStory = document.getElementById("modalStory");
    const mSpecs = document.getElementById("modalSpecs");
    const mLink = document.getElementById("modalDetailLink");

    document.querySelectorAll("[data-exhibit-inspect]").forEach((btn) => {
      btn.addEventListener("click", () => {
        mImg.src = btn.dataset.image || "";
        mTitle.textContent = btn.dataset.name || "";
        mMeta.textContent = `${btn.dataset.craft} • ${btn.dataset.origin}`;
        mStory.textContent = btn.dataset.story || "";
        mSpecs.textContent = `${btn.dataset.weight}g • ${btn.dataset.purity} • ${btn.dataset.price}`;
        mLink.href = `/jewelry/${encodeURIComponent(btn.dataset.id)}`;
        modal.classList.add("open");
      });
    });

    const closeModal = () => modal.classList.remove("open");
    if (closeBtn) closeBtn.addEventListener("click", closeModal);
    modal.addEventListener("click", (e) => {
      if (e.target === modal) closeModal();
    });
  }

  // Interactive Bridal Trousseau Studio
  const studioContainer = document.getElementById("bridalStudioApp");
  if (studioContainer) {
    const slotSelects = studioContainer.querySelectorAll("[data-studio-slot]");
    const totalPriceEl = document.getElementById("studioTotalPrice");
    const totalWeightEl = document.getElementById("studioTotalWeight");
    const previewList = document.getElementById("studioPreviewList");
    const addSetBtn = document.getElementById("studioAddSetBtn");

    function formatINR(num) {
      return "₹" + Math.round(num).toLocaleString("en-IN");
    }

    function refreshStudio() {
      let totalPrice = 0;
      let totalWeight = 0;
      const chosen = [];
      previewList.innerHTML = "";

      slotSelects.forEach((sel) => {
        const opt = sel.options[sel.selectedIndex];
        if (opt && opt.value) {
          const price = Number(opt.dataset.price || 0);
          const weight = Number(opt.dataset.weight || 0);
          totalPrice += price;
          totalWeight += weight;
          chosen.push(opt.value);

          const row = document.createElement("div");
          row.className = "summary-row";
          row.innerHTML = `<span>${opt.dataset.name} <small>(${weight}g)</small></span><strong>${formatINR(price)}</strong>`;
          previewList.appendChild(row);
        }
      });

      if (!chosen.length) {
        previewList.innerHTML = '<p style="color:#6a5a53;margin:0;">Select ornaments from each bridal slot to preview your ensemble.</p>';
      }
      totalPriceEl.textContent = formatINR(totalPrice);
      totalWeightEl.textContent = `${totalWeight.toFixed(1)} g`;
      addSetBtn.dataset.selectedIds = JSON.stringify(chosen);
    }

    slotSelects.forEach((sel) => sel.addEventListener("change", refreshStudio));
    refreshStudio();

    if (addSetBtn) {
      addSetBtn.addEventListener("click", async () => {
        const ids = JSON.parse(addSetBtn.dataset.selectedIds || "[]");
        if (!ids.length) {
          showToast("Please choose at least one piece in your bridal set.");
          return;
        }
        const res = await fetch("/api/bridal-studio/add-set", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
          },
          body: JSON.stringify({ item_ids: ids, csrf_token: csrfToken }),
        });
        if (res.status === 401) {
          window.location.href = "/auth/login?next=/bridal-studio";
          return;
        }
        const data = await res.json();
        if (data.ok) {
          const cartBadge = document.getElementById("navCartCount");
          if (cartBadge) cartBadge.textContent = data.cart_count;
          showToast(`Added ${data.added} bridal ensemble piece(s) to your bag.`);
        } else {
          showToast(data.error || "Could not add bridal set.");
        }
      });
    }
  }
})();
