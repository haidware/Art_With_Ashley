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

  const formatMoney = (amount) =>
    new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      maximumFractionDigits: 2,
    }).format(amount);

  const updateBidderGrid = (grid, participants, state, winner, root) => {
    if (!grid) return;
    const form = root.querySelector("[data-bid-form]");
    let selectedSlot = form ? Number(form.elements.slot_number.value) : 0;
    const bidderName = form ? form.elements.bidder_name.value.trim() : "";
    grid.replaceChildren();
    const participantsBySlot = new Map(
      participants.map((participant) => [participant.slot_number, participant]),
    );
    if (
      selectedSlot
      && participantsBySlot.has(selectedSlot)
      && participantsBySlot.get(selectedSlot).display_name !== bidderName
    ) {
      form.elements.slot_number.value = "";
      selectedSlot = 0;
    }
    let seatCount = Math.max(
      35,
      ...participants.map((participant) => participant.slot_number),
    );
    if (participants.length >= seatCount) seatCount += 1;
    for (let slotNumber = 1; slotNumber <= seatCount; slotNumber += 1) {
      const participant = participantsBySlot.get(slotNumber);
      const isWinner =
        participant && state === "ended" && winner === participant.display_name;
      const isLeading =
        participant && state === "live" && participant.is_leading;
      const slot = document.createElement("article");
      const top = document.createElement("div");
      const number = document.createElement("span");
      const status = document.createElement("span");
      const isSelected = selectedSlot === slotNumber;
      slot.className = `bidder-slot${participant ? "" : " is-vacant"}${isLeading ? " is-leading" : ""}${isWinner ? " is-winner" : ""}${isSelected ? " is-selected" : ""}`;
      slot.setAttribute(
        "aria-label",
        `Seat ${slotNumber}${participant ? `: ${participant.display_name}` : ": available"}`,
      );
      top.className = "bidder-slot-top";
      number.className = "slot-number";
      number.textContent = `#${String(slotNumber).padStart(2, "0")}`;
      status.className = "slot-status";
      status.textContent = isWinner
        ? "WINNER"
        : isLeading
          ? "LEADING"
          : participant
            ? "BIDDER"
            : "AVAILABLE";
      top.append(number, status);
      slot.append(top);

      const name = document.createElement("h3");
      if (participant) {
        const highBid = document.createElement("p");
        const highBidLabel = document.createTextNode("Highest bid ");
        const highBidAmount = document.createElement("strong");
        const bidCount = document.createElement("small");
        name.textContent = participant.display_name;
        highBidAmount.textContent = participant.highest_bid;
        highBid.append(highBidLabel, highBidAmount);
        bidCount.textContent = `${participant.bid_count} bid${participant.bid_count === 1 ? "" : "s"}`;
        slot.append(name, highBid, bidCount);
        if (isWinner) {
          const congratulations = document.createElement("p");
          congratulations.className = "winner-congratulations";
          congratulations.textContent = "Congratulations! You won this lot.";
          slot.append(congratulations);
        }
      } else {
        const waiting = document.createElement("p");
        waiting.className = "seat-vacant-label";
        name.textContent = "Open seat";
        waiting.textContent = "Waiting for a bidder";
        slot.append(name, waiting);
      }
      if (form) {
        const seatButton = document.createElement("button");
        seatButton.type = "button";
        seatButton.className = "seat-select";
        seatButton.dataset.seatNumber = String(slotNumber);
        seatButton.dataset.seatOwner = participant ? participant.display_name : "";
        seatButton.textContent = isSelected
          ? "Selected"
          : participant
            ? bidderName === participant.display_name
              ? "Select my seat"
              : "Occupied"
            : "Choose seat";
        seatButton.setAttribute(
          "aria-label",
          isSelected
              ? `Seat #${String(slotNumber).padStart(2, "0")} selected`
              : participant
                ? `Select if this is your seat #${String(slotNumber).padStart(2, "0")}`
                : `Choose seat #${String(slotNumber).padStart(2, "0")}`,
        );
        seatButton.disabled =
          state !== "live"
          || Boolean(participant && bidderName !== participant.display_name);
        slot.append(seatButton);
      }
      grid.append(slot);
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

  const updateSeatSelection = (root, isLive) => {
    const form = root.querySelector("[data-bid-form]");
    if (!form) return;
    const selectedSlot = Number(form.elements.slot_number.value);
    const bidderName = form.elements.bidder_name.value.trim();
    const message = form.querySelector("[data-selected-seat-message]");
    const submitButton = form.querySelector('button[type="submit"]');

    root.querySelectorAll("[data-seat-number]").forEach((button) => {
      const owner = button.dataset.seatOwner;
      const isSelected = selectedSlot === Number(button.dataset.seatNumber);
      const slot = button.closest(".bidder-slot");
      button.disabled = !isLive || Boolean(owner && owner !== bidderName);
      button.textContent = isSelected
        ? "Selected"
        : owner
          ? owner === bidderName
            ? "Select my seat"
            : "Occupied"
          : "Choose seat";
      const seatNumber = String(button.dataset.seatNumber).padStart(2, "0");
      button.setAttribute(
        "aria-label",
        isSelected
          ? `Seat #${seatNumber} selected`
          : owner
            ? `Select if this is your seat #${seatNumber}`
            : `Choose seat #${seatNumber}`,
      );
      if (slot) slot.classList.toggle("is-selected", isSelected);
    });

    if (message) {
      message.textContent = selectedSlot
        ? `Seat #${String(selectedSlot).padStart(2, "0")} selected. Enter your details and bid amount.`
        : "Choose an available seat on the bidder board to start.";
    }
    if (submitButton) {
      submitButton.disabled = !isLive || !selectedSlot;
    }
  };

  const updateBidChoices = (form, minimum, increment, isLive) => {
    const choices = form.querySelector("[data-bid-choices]");
    const amountInput = form.elements.amount;
    if (!choices || !amountInput) return;
    const minimumAmount = Number(minimum.replace(/[$,]/g, ""));
    const incrementAmount = Number(increment.replace(/[$,]/g, ""));
    const amounts = [
      minimumAmount,
      minimumAmount + incrementAmount,
      minimumAmount + incrementAmount * 2,
      minimumAmount + incrementAmount * 5,
    ];
    const existingChoices = [...choices.querySelectorAll("[data-bid-choice]")];
    const needsRebuild =
      existingChoices.length !== amounts.length
      || existingChoices.some(
        (button, index) => Number(button.value) !== amounts[index],
      );
    if (!needsRebuild) {
      existingChoices.forEach((button) => {
        const selected = Number(button.value) === Number(amountInput.value);
        button.classList.toggle("is-selected", selected);
        button.setAttribute("aria-pressed", String(selected));
        button.disabled = !isLive;
      });
      return;
    }

    choices.replaceChildren();
    amounts.forEach((amount, index) => {
      const button = document.createElement("button");
      const value = amount.toFixed(2);
      const isSelected = Number(amountInput.value) === amount;
      button.type = "button";
      button.className = `bid-choice${isSelected ? " is-selected" : ""}`;
      button.dataset.bidChoice = "";
      button.value = value;
      button.setAttribute("aria-pressed", String(isSelected));
      button.disabled = !isLive;
      button.textContent = index === 0
        ? `Minimum · ${formatMoney(amount)}`
        : formatMoney(amount);
      button.addEventListener("click", () => {
        amountInput.value = value;
        updateBidChoices(
          form,
          minimum,
          increment,
          !amountInput.disabled,
        );
      });
      choices.append(button);
    });
  };

  const refreshAuction = async (root) => {
    const response = await fetch(root.dataset.statusUrl, {
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    if (!response.ok) throw new Error("Unable to refresh auction status.");
    const status = await response.json();
    root.dataset.auctionState = status.state;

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
    document.querySelectorAll("[data-auction-label]").forEach((element) => {
      element.textContent = status.state === "scheduled"
        ? "UPCOMING AUCTION"
        : status.state === "ended"
          ? "AUCTION CLOSED"
          : "LIVE AUCTION";
    });
    document.querySelectorAll("[data-countdown]").forEach((element) => {
      element.dataset.countdown =
        status.state === "scheduled" ? status.starts_at : status.ends_at;
    });

    updateBidderGrid(
      document.querySelector("[data-bidder-grid]"),
      status.participants,
      status.state,
      status.winner,
      root,
    );
    const bidCount = document.querySelector("[data-bid-count]");
    if (bidCount) bidCount.textContent = status.bid_count;
    updateBidList(document.querySelector("[data-bid-list]"), status.recent_bids);

    const form = document.querySelector("[data-bid-form]");
    if (form) {
      const isLive = status.state === "live";
      const amount = form.elements.amount;
      amount.min = Number(status.next_minimum_bid.replace(/[$,]/g, "")).toFixed(2);
      if (
        !amount.matches(":focus")
        && Number(amount.value) < Number(amount.min)
      ) {
        amount.value = amount.min;
      }
      updateBidChoices(
        form,
        status.next_minimum_bid,
        status.minimum_increment,
        isLive,
      );
      form.querySelectorAll("input").forEach((control) => {
        control.disabled = !isLive;
      });
      updateSeatSelection(root, isLive);
    }
  };

  updateCountdowns();
  window.setInterval(updateCountdowns, 1000);

  auctionRoots.forEach((root) => {
    root.addEventListener("click", (event) => {
      const button = event.target.closest("[data-seat-number]");
      if (!button || button.disabled) return;
      const form = root.querySelector("[data-bid-form]");
      if (!form) return;
      form.elements.slot_number.value = button.dataset.seatNumber;
      updateSeatSelection(root, root.dataset.auctionState === "live");
    });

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
    form.elements.bidder_name.addEventListener("input", () => {
      updateSeatSelection(root, root.dataset.auctionState === "live");
    });
    form.elements.amount.addEventListener("input", () => {
      form.querySelectorAll("[data-bid-choice]").forEach((choice) => {
        const selected = Number(choice.value) === Number(form.elements.amount.value);
        choice.classList.toggle("is-selected", selected);
        choice.setAttribute("aria-pressed", String(selected));
      });
    });
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const message = form.querySelector("[data-bid-message]");
      const submitButton = form.querySelector('button[type="submit"]');
      submitButton.disabled = true;
      message.textContent = "Submitting your bid…";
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
        updateSeatSelection(root, !form.elements.amount.disabled);
      }
    });
  });
})();
