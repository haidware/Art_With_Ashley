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
      item.textContent = "Opening bid. Be the first to bid.";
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

  const updateBidderGrid = (grid, participants, state, winner) => {
    if (!grid) return;
    grid.replaceChildren();
    if (participants.length === 0) {
      const empty = document.createElement("p");
      empty.className = "empty-bidder-grid";
      empty.textContent =
        state === "ended"
          ? "No bids were placed in this auction."
          : "No bidders yet. Place the first bid to claim slot #1.";
      grid.append(empty);
    } else {
      participants.forEach((participant) => {
        const isWinner = state === "ended" && winner === participant.display_name;
        const isLeading = state === "live" && participant.is_leading;
        const slot = document.createElement("article");
        const top = document.createElement("div");
        const number = document.createElement("span");
        const status = document.createElement("span");
        const name = document.createElement("h3");
        const highBid = document.createElement("p");
        const bidCount = document.createElement("small");
        slot.className = `bidder-slot${isLeading ? " is-leading" : ""}${isWinner ? " is-winner" : ""}`;
        top.className = "bidder-slot-top";
        number.className = "slot-number";
        number.textContent = `#${String(participant.slot_number).padStart(2, "0")}`;
        status.className = "slot-status";
        status.textContent = isWinner ? "WINNER" : isLeading ? "HIGHEST BID" : "BIDDER";
        name.textContent = participant.display_name;
        highBid.textContent = `Highest bid ${participant.highest_bid}`;
        bidCount.textContent = `${participant.bid_count} bid${participant.bid_count === 1 ? "" : "s"}`;
        top.append(number, status);
        slot.append(top, name, highBid, bidCount);
        if (isWinner) {
          const congratulations = document.createElement("p");
          congratulations.className = "winner-congratulations";
          congratulations.textContent = "Congratulations! You won this lot.";
          slot.append(congratulations);
        }
        grid.append(slot);
      });
    }

    const count = document.querySelector("[data-participant-count]");
    if (count) count.textContent = participants.length;
    const winnerMessage = document.querySelector("[data-winner-announcement]");
    const noWinnerMessage = document.querySelector("[data-no-winner-announcement]");
    if (winnerMessage) winnerMessage.hidden = state !== "ended" || !winner;
    if (noWinnerMessage) noWinnerMessage.hidden = state !== "ended" || Boolean(winner);
    const winnerName = document.querySelector("[data-winner-name]");
    if (winnerName) winnerName.textContent = winner || "";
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
      element.textContent = status.current_bidder || "No bids yet";
    });
    document.querySelectorAll("[data-auction-state]").forEach((element) => {
      element.textContent = status.state.charAt(0).toUpperCase() + status.state.slice(1);
    });

    updateBidderGrid(
      document.querySelector("[data-bidder-grid]"),
      status.participants,
      status.state,
      status.winner,
    );
    const bidCount = document.querySelector("[data-bid-count]");
    if (bidCount) bidCount.textContent = status.bid_count;
    updateBidList(document.querySelector("[data-bid-list]"), status.recent_bids);

    const form = document.querySelector("[data-bid-form]");
    if (form) {
      const isLive = status.state === "live";
      const amount = form.elements.amount;
      amount.min = Number(status.next_minimum_bid.replace(/[$,]/g, "")).toFixed(2);
      if (!amount.matches(":focus")) amount.value = amount.min;
      form.querySelectorAll("input, button").forEach((control) => {
        control.disabled = !isLive;
      });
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
        if (!button.closest("[data-bid-form]").elements.amount.disabled) {
          button.disabled = false;
        }
      }
    });
  });
})();
