(() => {
  const auctionRoots = document.querySelectorAll("[data-live-auction]");
  const countdowns = document.querySelectorAll("[data-countdown]");

  const updateCountdowns = () => {
    countdowns.forEach((countdown) => {
      const remaining = Math.max(
        0,
        Math.floor((new Date(countdown.dataset.countdown).getTime() - Date.now()) / 1000),
      );
      const values = {
        hours: String(Math.floor(remaining / 3600)).padStart(2, "0"),
        minutes: String(Math.floor((remaining % 3600) / 60)).padStart(2, "0"),
        seconds: String(remaining % 60).padStart(2, "0"),
      };
      Object.entries(values).forEach(([unit, value]) => {
        const element = countdown.querySelector(`[data-${unit}]`);
        if (element) element.textContent = value;
      });
    });
  };

  const updateBidList = (list, bids) => {
    if (!list) return;
    list.replaceChildren();
    if (bids.length === 0) {
      const item = document.createElement("li");
      item.className = "no-bids";
      item.textContent = "Opening bid placed. Be the first to raise it.";
      list.append(item);
      return;
    }
    bids.forEach((bid) => {
      const item = document.createElement("li");
      const details = document.createElement("span");
      const name = document.createElement("strong");
      const time = document.createElement("small");
      const amount = document.createElement("b");
      name.textContent = bid.bidder_name;
      time.textContent = bid.created_at;
      amount.textContent = bid.amount;
      details.append(name, time);
      item.append(details, amount);
      list.append(item);
    });
  };

  const refreshAuction = async (root) => {
    const response = await fetch(root.dataset.statusUrl, {
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    if (!response.ok) throw new Error("Unable to refresh auction status.");
    const status = await response.json();

    document.querySelectorAll("[data-current-bid]").forEach((element) => {
      element.textContent = status.current_bid;
    });
    document.querySelectorAll("[data-next-minimum]").forEach((element) => {
      element.textContent = status.next_minimum_bid;
    });
    document.querySelectorAll("[data-current-bidder]").forEach((element) => {
      element.textContent = status.current_bidder;
    });
    document.querySelectorAll("[data-auction-state]").forEach((element) => {
      element.textContent = status.state.charAt(0).toUpperCase() + status.state.slice(1);
    });

    const bidCount = document.querySelector("[data-bid-count]");
    if (bidCount) bidCount.textContent = status.bid_count;
    updateBidList(document.querySelector("[data-bid-list]"), status.recent_bids);

    const form = document.querySelector("[data-bid-form]");
    if (form) {
      const amount = form.elements.amount;
      amount.min = Number(status.next_minimum_bid.replace(/[$,]/g, "")).toFixed(2);
      if (!amount.matches(":focus")) amount.value = amount.min;
      form.querySelector("button").disabled = status.state !== "live";
    }
  };

  updateCountdowns();
  window.setInterval(updateCountdowns, 1000);

  auctionRoots.forEach((root) => {
    refreshAuction(root).catch((error) => {
      const message = document.querySelector("[data-bid-message]");
      if (message) message.textContent = error.message;
    });
    window.setInterval(() => {
      refreshAuction(root).catch((error) => {
        const message = document.querySelector("[data-bid-message]");
        if (message) message.textContent = error.message;
      });
    }, 2000);

    const form = document.querySelector("[data-bid-form]");
    if (!form) return;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const message = form.querySelector("[data-bid-message]");
      const button = form.querySelector("button");
      button.disabled = true;
      message.textContent = "Submitting your demo bid…";
      try {
        const response = await fetch(root.dataset.bidUrl, {
          method: "POST",
          headers: {
            Accept: "application/json",
            "X-CSRFToken": form.elements.csrfmiddlewaretoken.value,
          },
          body: new FormData(form),
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Your bid could not be accepted.");
        message.textContent = result.message;
        form.elements.amount.value = Number(
          result.next_minimum_bid.replace(/[$,]/g, ""),
        ).toFixed(2);
        await refreshAuction(root);
      } catch (error) {
        message.textContent = error.message;
      } finally {
        button.disabled = false;
      }
    });
  });
})();
