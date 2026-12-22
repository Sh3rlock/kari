(function () {
  const book = document.getElementById("book");
  const slot = document.getElementById("slot");
  const leaves = Array.from(book.querySelectorAll(".leaf"));
  const prevButton = document.getElementById("prev");
  const nextButton = document.getElementById("next");
  const status = document.getElementById("status");
  const foreEdge = document.getElementById("fore-edge");
  const total = leaves.length;
  const MEDIA_WINDOW = 2;

  let current = 0;
  let busy = false;
  let drag = null;

  function leafIsNear(index) {
    if (Math.abs(index - current) <= MEDIA_WINDOW) return true;
    if (drag && drag.index === index) return true;
    return false;
  }

  function setImageLoaded(img, loaded) {
    const url = img.getAttribute("data-src");
    if (!url) return;
    if (loaded) {
      if (img.getAttribute("src") !== url) img.setAttribute("src", url);
    } else if (img.hasAttribute("src")) {
      img.removeAttribute("src");
    }
  }

  function setVideoLoaded(video, loaded) {
    const url = video.getAttribute("data-src");
    const poster = video.getAttribute("data-poster");
    if (loaded) {
      if (poster && video.getAttribute("poster") !== poster) {
        video.setAttribute("poster", poster);
      }
      if (url && video.getAttribute("src") !== url) {
        video.setAttribute("src", url);
      }
      return;
    }
    video.pause();
    if (video.hasAttribute("src")) {
      video.removeAttribute("src");
      video.load();
    }
    if (video.hasAttribute("poster")) video.removeAttribute("poster");
  }

  function syncImages() {
    leaves.forEach(function (leaf, index) {
      const near = leafIsNear(index);
      leaf.querySelectorAll("img[data-src]").forEach(function (img) {
        setImageLoaded(img, near);
      });
      leaf.querySelectorAll("video[data-src]").forEach(function (video) {
        setVideoLoaded(video, near);
      });
    });
  }

  function paint() {
    book.classList.toggle("is-open", current > 0);
    book.classList.toggle("can-turn", current < total - 1);
    leaves.forEach(function (leaf, index) {
      const turned = index < current;
      leaf.classList.toggle("is-turned", turned);
      leaf.classList.toggle("is-current", index === current);
      if (!drag || drag.leaf !== leaf) {
        leaf.style.zIndex = turned ? String(index + 1) : String(100 - index);
      }
      leaf.toggleAttribute("aria-hidden", index !== current);
    });
    const underneath = Math.max(total - current - 1, 0);
    foreEdge.style.setProperty("--sheets", String(underneath));
    prevButton.disabled = busy || current === 0;
    nextButton.disabled = busy || current >= total - 1;
    prevButton.textContent = current === 1 ? "Zárd be a könyvet" : "Előző oldal";
    nextButton.textContent = current === 0 ? "Nyisd ki a könyvet" : "Következő oldal";
    writeStatus();
    syncImages();
    syncMedia();
  }

  function concealVideo(video) {
    video.pause();
    video.style.opacity = "0";
    video.style.display = "none";
  }

  function revealVideo(video) {
    video.style.opacity = "";
    video.style.display = "";
  }

  function setLeafVideosHidden(leaf, hidden) {
    const scope = leaf || book;
    scope.querySelectorAll("video").forEach(function (video) {
      if (hidden) concealVideo(video);
      else revealVideo(video);
    });
  }

  function syncMedia() {
    const turning = busy || book.classList.contains("is-turning") || book.classList.contains("is-dragging");
    book.querySelectorAll("video").forEach(function (video) {
      const leaf = video.closest(".leaf");
      const face = video.closest(".face");
      const dragging = turning || (leaf && leaf.classList.contains("is-dragging"));
      const active =
        leaf &&
        !dragging &&
        leaf.classList.contains("is-current") &&
        face &&
        face.classList.contains("front");
      if (active) {
        revealVideo(video);
        video.muted = true;
        video.setAttribute("playsinline", "");
        var playPromise = video.play();
        if (playPromise && playPromise.catch) {
          playPromise.catch(function () {});
        }
      } else {
        concealVideo(video);
      }
    });
  }

  function writeStatus() {
    status.textContent = current === 0
      ? "Borító · 1 / " + total + ". oldal"
      : (current + 1) + " / " + total + ". oldal";
  }

  function directionAt(event) {
    const slotRect = slot.getBoundingClientRect();
    const bookRect = book.getBoundingClientRect();
    if (!book.classList.contains("is-open")) {
      if (event.clientX < bookRect.left || event.clientX > bookRect.right) return 0;
      return 1;
    }
    return event.clientX < slotRect.left + slotRect.width / 2 ? -1 : 1;
  }

  function canTurn(direction) {
    if (direction > 0) return current < total - 1;
    if (direction < 0) return current > 0;
    return false;
  }

  function applyDrag() {
    const progress = drag.progress;
    const angle = drag.direction > 0 ? -180 * progress : -180 * (1 - progress);
    drag.leaf.style.transform = "rotateY(" + angle + "deg)";
    drag.leaf.style.setProperty("--shade", String(Math.sin(progress * Math.PI)));
    if (drag.index === 0) {
      book.classList.toggle("is-open", progress > 0.04);
    }
  }

  function settle(state, shouldTurn) {
    const leaf = state.leaf;
    const endProgress = shouldTurn ? 1 : 0;
    leaf.classList.remove("is-dragging");
    book.classList.remove("is-dragging");

    function finish() {
      if (shouldTurn) current += state.direction;
      leaf.style.transition = "";
      leaf.style.transform = "";
      leaf.style.removeProperty("--shade");
      book.classList.remove("is-turning");
      busy = false;
      drag = null;
      paint();
    }

    if (Math.abs(state.progress - endProgress) < 0.015) {
      finish();
      return;
    }

    const endAngle = state.direction > 0
      ? -180 * endProgress
      : -180 * (1 - endProgress);
    leaf.style.transition = "transform 0.48s cubic-bezier(0.2, 0.7, 0.2, 1)";
    void leaf.offsetWidth;
    leaf.style.transform = "rotateY(" + endAngle + "deg)";

    let settled = false;
    function complete() {
      if (settled) return;
      settled = true;
      leaf.removeEventListener("transitionend", onEnd);
      window.clearTimeout(fallback);
      finish();
    }
    function onEnd(event) {
      if (event.target !== leaf || event.propertyName !== "transform") return;
      complete();
    }
    const fallback = window.setTimeout(complete, 620);
    leaf.addEventListener("transitionend", onEnd);
  }

  function isCompact() {
    return window.matchMedia("(max-width: 720px)").matches;
  }

  slot.addEventListener("pointerdown", function (event) {
    if (busy || drag) return;
    if (event.pointerType === "mouse" && event.button !== 0) return;
    if (event.target.closest("button")) return;

    const direction = directionAt(event);
    if (!canTurn(direction)) return;

    const index = direction > 0 ? current : current - 1;
    const leaf = leaves[index];
    drag = {
      pointerId: event.pointerId,
      startX: event.clientX,
      lastX: event.clientX,
      lastTime: performance.now(),
      velocity: 0,
      direction: direction,
      index: index,
      leaf: leaf,
      progress: 0,
      moved: false,
    };
    beginTurn(leaf, direction);
    leaf.classList.add("is-dragging");
    book.classList.add("is-dragging");
    slot.setPointerCapture(event.pointerId);
    event.preventDefault();
  });

  slot.addEventListener("pointermove", function (event) {
    if (!drag || event.pointerId !== drag.pointerId) return;
    const now = performance.now();
    const dx = event.clientX - drag.lastX;
    const dt = Math.max(now - drag.lastTime, 16);
    const instant = drag.direction > 0 ? -dx / dt : dx / dt;
    drag.velocity = drag.velocity * 0.65 + instant * 0.35;
    drag.lastX = event.clientX;
    drag.lastTime = now;

    const width = Math.max(book.getBoundingClientRect().width, 1);
    const travel = event.clientX - drag.startX;
    if (Math.abs(travel) > (isCompact() ? 3 : 5)) drag.moved = true;
    const raw = drag.direction > 0 ? -travel / width : travel / width;
    drag.progress = Math.max(0, Math.min(1, raw));
    applyDrag();
  });

  function endDrag(event) {
    if (!drag || event.pointerId !== drag.pointerId) return;
    const state = drag;
    drag = null;
    if (slot.hasPointerCapture(event.pointerId)) {
      slot.releasePointerCapture(event.pointerId);
    }
    const flicked = state.velocity > (isCompact() ? 0.4 : 0.55);
    const threshold = isCompact() ? 0.24 : 0.32;
    const shouldTurn = !state.moved || state.progress > threshold || flicked;
    settle(state, shouldTurn);
  }

  slot.addEventListener("pointerup", endDrag);
  slot.addEventListener("pointercancel", endDrag);

  function beginTurn(leaf, direction) {
    busy = true;
    prevButton.disabled = true;
    nextButton.disabled = true;
    book.classList.add("is-turning");
    syncImages();
    setLeafVideosHidden(null, true);
    leaf.style.transition = "none";
    leaf.style.zIndex = "300";
    leaf.style.transform = direction > 0 ? "rotateY(0deg)" : "rotateY(-180deg)";
  }

  function turn(direction) {
    if (busy || drag || !canTurn(direction)) return;
    const index = direction > 0 ? current : current - 1;
    const leaf = leaves[index];
    beginTurn(leaf, direction);
    const state = {
      direction: direction,
      index: index,
      leaf: leaf,
      progress: 0,
    };
    requestAnimationFrame(function () {
      settle(state, true);
    });
  }

  prevButton.addEventListener("click", function () {
    turn(-1);
  });
  nextButton.addEventListener("click", function () {
    turn(1);
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "ArrowRight") turn(1);
    if (event.key === "ArrowLeft") turn(-1);
  });

  paint();
})();
