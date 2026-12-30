/* Sense-to-Silicon Global Quick-Jump Command Palette (Zero-Dependency) */
(function () {
  "use strict";
  if (window.__S2S_JUMP_INIT__) return;
  window.__S2S_JUMP_INIT__ = true;

  var HUB = "https://mehtama1234.github.io/frontier-signal-atlas/";
  var GH = "https://mehtama1234.github.io/";

  var ITEMS = [
    /* Current Site Shortcuts */
    { group: "This Site", title: "Overview", desc: "Home page, key takeaways, and chapter map", url: "index.html", keys: "home start overview chapters" },
    { group: "This Site", title: "Whitepaper", desc: "Full plain-English technical guide", url: "whitepaper.html", keys: "paper read guide chapters text" },
    { group: "This Site", title: "Keynote Deck", desc: "Slide-by-slide visual walkthrough", url: "deck.html", keys: "slides deck presentation talk" },
    { group: "This Site", title: "Interactive Lab", desc: "Hands-on live simulator and controls", url: "playground.html", keys: "lab simulator demo playground" },
    { group: "This Site", title: "Mastery Check", desc: "Self-test questions with instant answers", url: "quiz.html", keys: "quiz test questions check" },
    { group: "This Site", title: "Sources & Evidence", desc: "Primary papers, datasets, and links", url: "sources.html", keys: "sources papers citations evidence" },
    { group: "This Site", title: "5-Min Audio Brief", desc: "Spoken summary and listening guide", url: "briefing.html", keys: "audio brief listen voice summary" },

    /* Hub Tools */
    { group: "Hub Tools", title: "143-Chapter Explorer", desc: "Browse all 143 chapters across all 13 sites", url: HUB + "constellation.html", keys: "explorer 143 chapters constellation browse" },
    { group: "Hub Tools", title: "Cross-Domain Wall Map", desc: "Shared bottlenecks across chips, software, and science", url: HUB + "wall-map.html", keys: "wall map bottlenecks cross domain limits" },
    { group: "Hub Tools", title: "5 Guided Learning Tracks", desc: "Step-by-step reading orders by role and goal", url: HUB + "paths.html", keys: "tracks paths learning guide reading order" },
    { group: "Hub Tools", title: "40 Science AI Startups", desc: "Plain-English directory of 40 science AI companies", url: GH + "ai-for-rd-40-startups/directory.html", keys: "startups companies directory 40 science market" },
    { group: "Hub Tools", title: "24 Patent Challenger Drafts", desc: "Open invention drafts and prior-art breakdowns", url: HUB + "patents-explorer.html", keys: "patents drafts inventions prior art 24" },
    { group: "Hub Tools", title: "27-PDF Print Kit", desc: "Printable whitepapers and keynote handouts", url: HUB + "conference-kit.html", keys: "pdf print kit conference handouts download" },
    { group: "Hub Tools", title: "Human Review Gate", desc: "Editorial checks, claim boundaries, and audit status", url: HUB + "review-gate.html", keys: "review gate human editorial audit" },
    { group: "Hub Tools", title: "System Health Status", desc: "Live build checks and page availability", url: HUB + "status.html", keys: "status health uptime checks" },
    { group: "Hub Tools", title: "Master Whitepaper", desc: "Unified cross-site synthesis in one document", url: HUB + "master-whitepaper.html", keys: "master whitepaper unified synthesis" },
    { group: "Hub Tools", title: "Plain-English Glossary (78 Terms)", desc: "Everyday definitions for 78 key terms across all 13 guides", url: HUB + "glossary.html", keys: "glossary terms definitions plain english dictionary 78" },
    { group: "Hub Tools", title: "2-Page Executive Handout", desc: "Two-page printable summary of key findings and takeaways", url: HUB + "handout.html", keys: "handout executive summary 2-page two page print brief" },
    { group: "Hub Tools", title: "143-Card Flashcards", desc: "Quick study cards covering all 143 chapters across all 13 guides", url: HUB + "flashcards.html", keys: "flashcards cards study review practice 143" },
    { group: "Hub Tools", title: "Domain Comparator", desc: "Side-by-side comparison of limits, trade-offs, and ideas across guides", url: HUB + "compare.html", keys: "compare comparator side by side domain differences" },

    /* All 13 Live Sites */
    { group: "All 13 Live Sites", title: "AI for Systems Unified", desc: "Computer systems, memory walls, and hardware co-design", url: GH + "ai-for-systems-unified-concepts-research/", keys: "systems hardware chips memory co-design" },
    { group: "All 13 Live Sites", title: "Oxford AI, Cognition and Society", desc: "Human minds, social impact, and AI governance", url: GH + "oxford-aics-ai-cognition-society-concepts-research/", keys: "oxford cognition society minds ethics governance" },
    { group: "All 13 Live Sites", title: "Reinforcement Learning from First Principles", desc: "Learning from delayed wins, credit assignment, and grading", url: GH + "rl-first-principles/", keys: "rl reinforcement learning reward credit policy" },
    { group: "All 13 Live Sites", title: "Language Model Architecture and Verifiable Reasoning", desc: "How language models think, check work, and scale", url: GH + "llm-architecture-and-reasoning-concepts-research/", keys: "llm language models architecture reasoning attention" },
    { group: "All 13 Live Sites", title: "Efficient AI Computing from First Principles", desc: "Cutting memory traffic, power use, and compute cost", url: GH + "mit-65940-efficient-ai-concepts-research/", keys: "mit 65940 efficient computing pruning power" },
    { group: "All 13 Live Sites", title: "Agentic Engineering and Harness Verification", desc: "Testing, sandboxing, and checking AI software agents", url: GH + "agentic-engineering-and-harness-verification-concepts-research/", keys: "agents harness verification testing sandbox" },
    { group: "All 13 Live Sites", title: "AI for Biology, Virtual Cells and Drug Discovery", desc: "Protein folding, cell models, and medicine design", url: GH + "ai-for-biology-virtual-cells-and-drug-discovery-concepts-research/", keys: "biology virtual cells drugs proteins medicine" },
    { group: "All 13 Live Sites", title: "World Models and Physical AI from First Principles", desc: "3D physics, video prediction, and robot control", url: GH + "upenn-cis6280-world-models-concepts-research/", keys: "world models physical ai robotics 3d video upenn" },
    { group: "All 13 Live Sites", title: "40 AI-for-Science Startups", desc: "Plain-English market guide to 40 science AI companies", url: GH + "ai-for-rd-40-startups/", keys: "startups market guide funding companies science" },
    { group: "All 13 Live Sites", title: "Robotics & Sim-to-Real", desc: "Joint geometry, contact physics, action chunks, and hardware safety", url: GH + "robotics-manipulation-and-sim2real-concepts-research/", keys: "robotics manipulation sim2real mujoco diffusion policy openvla safety" },
    { group: "All 13 Live Sites", title: "AI Energy, Cooling & Grid", desc: "High-voltage rack power, liquid cold-plate cooling, grid swing buffers, and water accounting", url: GH + "ai-energy-cooling-and-grid-physics-concepts-research/", keys: "energy power cooling grid liquid cold plate 800v transformer water data center" },
    { group: "All 13 Live Sites", title: "Silicon Photonics & Chiplets", desc: "Chiplet bridges, copper reach walls, co-packaged optics, and optical switches", url: GH + "silicon-photonics-chiplets-and-ai-interconnects-concepts-research/", keys: "photonics chiplets interconnects optics cpo ucie cowos laser fiber" },
    { group: "All 13 Live Sites", title: "Signal-Desk Research Atlas", desc: "Central hub linking all 13 research sites and tools", url: HUB, keys: "atlas hub home signal desk constellation" }
  ];

  var CSS = [
    ".s2s-jump-btn{display:inline-flex;align-items:center;gap:6px;padding:5px 10px;border-radius:6px;border:1px solid #dccfba;background:#fbf8f2;color:#3a2e26;font-family:'JetBrains Mono',ui-monospace,monospace;font-size:11.5px;font-weight:500;line-height:1.2;cursor:pointer;white-space:nowrap;max-width:100%;box-sizing:border-box;transition:border-color .15s ease,background .15s ease,color .15s ease;margin-left:12px;vertical-align:middle;}",
    ".s2s-jump-btn:hover,.s2s-jump-btn:focus-visible{border-color:#9b4019;background:#ece4d5;color:#9b4019;outline:none;}",
    ".s2s-jump-btn kbd{font-family:inherit;font-size:10.5px;padding:1px 5px;border-radius:4px;background:#ece4d5;border:1px solid #dccfba;color:#3a2e26;}",
    ".s2s-jump-btn-float{position:fixed;right:16px;bottom:16px;z-index:9998;margin-left:0;box-shadow:0 4px 14px rgba(33,26,22,.16);padding:8px 13px;}",
    "@media (max-width:640px){.s2s-jump-btn:not(.s2s-jump-btn-float){margin-left:8px;padding:4px 8px;font-size:11px;}}",
    ".s2s-jump-backdrop{position:fixed;inset:0;z-index:99999;background:rgba(33,26,22,.56);display:none;align-items:flex-start;justify-content:center;padding:min(10vh,72px) 14px 20px;box-sizing:border-box;}",
    ".s2s-jump-backdrop[data-open='true']{display:flex;}",
    ".s2s-jump-dialog{width:100%;max-width:620px;max-height:min(78vh,620px);background:#fbf8f2;color:#211a16;border:1.5px solid #dccfba;border-radius:12px;box-shadow:0 18px 48px rgba(33,26,22,.30);display:flex;flex-direction:column;overflow:hidden;box-sizing:border-box;font-family:'Inter Tight',system-ui,-apple-system,sans-serif;}",
    ".s2s-jump-head{display:flex;align-items:center;gap:10px;padding:12px 14px;background:#f4ede1;border-bottom:1px solid #dccfba;}",
    ".s2s-jump-input{flex:1 1 auto;min-width:0;border:1.5px solid #dccfba;border-radius:8px;background:#fbf8f2;color:#211a16;font-family:inherit;font-size:15px;padding:9px 12px;outline:none;box-sizing:border-box;}",
    ".s2s-jump-input::placeholder{color:#54493f;}",
    ".s2s-jump-input:focus{border-color:#9b4019;box-shadow:0 0 0 2px rgba(155,64,25,.15);}",
    ".s2s-jump-close{flex:0 0 auto;border:1px solid #dccfba;background:#ece4d5;color:#3a2e26;border-radius:6px;padding:6px 10px;font-family:'JetBrains Mono',ui-monospace,monospace;font-size:11px;cursor:pointer;}",
    ".s2s-jump-close:hover{border-color:#9b4019;color:#9b4019;}",
    ".s2s-jump-list{flex:1 1 auto;overflow-y:auto;padding:8px 10px 12px;background:#fbf8f2;}",
    ".s2s-jump-group{font-family:'JetBrains Mono',ui-monospace,monospace;font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:#9b4019;padding:10px 8px 4px;font-weight:600;}",
    ".s2s-jump-item{display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;text-align:left;text-decoration:none;color:#211a16;background:transparent;border:1px solid transparent;border-radius:8px;padding:9px 10px;box-sizing:border-box;cursor:pointer;}",
    ".s2s-jump-item[aria-selected='true'],.s2s-jump-item:hover{background:#ece4d5;border-color:#dccfba;}",
    ".s2s-jump-item[aria-selected='true']{border-left:3px solid #9b4019;padding-left:8px;}",
    ".s2s-jump-item-main{min-width:0;flex:1 1 auto;}",
    ".s2s-jump-item-title{font-family:'Fraunces',Georgia,serif;font-size:15.5px;font-weight:500;color:#3a2e26;line-height:1.25;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}",
    ".s2s-jump-item-desc{font-size:12.5px;color:#54493f;line-height:1.35;margin-top:2px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}",
    ".s2s-jump-item-tag{flex:0 0 auto;font-family:'JetBrains Mono',ui-monospace,monospace;font-size:10.5px;color:#3a2e26;background:#f4ede1;border:1px solid #dccfba;border-radius:4px;padding:2px 6px;white-space:nowrap;}",
    ".s2s-jump-item[aria-selected='true'] .s2s-jump-item-tag{background:#3a2e26;color:#e3b98f;border-color:#3a2e26;}",
    ".s2s-jump-empty{padding:24px 12px;text-align:center;color:#54493f;font-size:14px;}",
    ".s2s-jump-foot{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;padding:8px 14px;background:#f4ede1;border-top:1px solid #dccfba;font-family:'JetBrains Mono',ui-monospace,monospace;font-size:11px;color:#54493f;}",
    ".s2s-jump-foot strong{color:#3a2e26;font-weight:600;}"
  ].join("\n");

  function injectStyle() {
    if (document.getElementById("s2s-jump-style")) return;
    var style = document.createElement("style");
    style.id = "s2s-jump-style";
    style.textContent = CSS;
    document.head.appendChild(style);
  }

  function createTrigger(openFn) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "s2s-jump-btn";
    btn.setAttribute("aria-label", "Quick Jump (Ctrl+K)");
    btn.setAttribute("aria-haspopup", "dialog");
    btn.innerHTML = '<span>Jump</span><kbd>Ctrl+K</kbd>';
    btn.addEventListener("click", function (e) {
      e.preventDefault();
      openFn();
    });

    var nav = document.querySelector("nav.s2s-nav, nav.s2s-topbar");
    if (nav) {
      var linkContainer = nav.querySelector(".s2s-nav-links, div");
      if (linkContainer) {
        linkContainer.appendChild(btn);
      } else {
        nav.appendChild(btn);
      }
    } else {
      btn.classList.add("s2s-jump-btn-float");
      document.body.appendChild(btn);
    }
    return btn;
  }

  function init() {
    injectStyle();

    var backdrop = document.createElement("div");
    backdrop.className = "s2s-jump-backdrop";
    backdrop.id = "s2s-jump-modal";
    backdrop.setAttribute("role", "dialog");
    backdrop.setAttribute("aria-modal", "true");
    backdrop.setAttribute("aria-label", "Quick Jump");
    backdrop.setAttribute("data-open", "false");

    backdrop.innerHTML = [
      '<div class="s2s-jump-dialog">',
      '  <div class="s2s-jump-head">',
      '    <input type="search" class="s2s-jump-input" id="s2s-jump-input" placeholder="Jump to any site, tool, or page..." autocomplete="off" spellcheck="false" aria-label="Search destinations" />',
      '    <button type="button" class="s2s-jump-close" id="s2s-jump-close" aria-label="Close">Esc</button>',
      '  </div>',
      '  <div class="s2s-jump-list" id="s2s-jump-list" role="listbox" aria-label="Destinations"></div>',
      '  <div class="s2s-jump-foot">',
      '    <span><strong>Up/Down</strong> Move · <strong>Enter</strong> Open · <strong>Esc</strong> Close</span>',
      '    <span id="s2s-jump-count"></span>',
      '  </div>',
      '</div>'
    ].join("\n");

    document.body.appendChild(backdrop);

    var input = document.getElementById("s2s-jump-input");
    var listEl = document.getElementById("s2s-jump-list");
    var countEl = document.getElementById("s2s-jump-count");
    var closeBtn = document.getElementById("s2s-jump-close");

    var filtered = ITEMS.slice();
    var activeIndex = 0;
    var lastFocus = null;

    function isOpen() {
      return backdrop.getAttribute("data-open") === "true";
    }

    function escapeHtml(str) {
      return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function renderList() {
      var q = (input.value || "").trim().toLowerCase();
      if (!q) {
        filtered = ITEMS.slice();
      } else {
        var terms = q.split(/\s+/);
        filtered = ITEMS.filter(function (item) {
          var hay = (item.title + " " + item.desc + " " + item.group + " " + item.keys).toLowerCase();
          for (var i = 0; i < terms.length; i++) {
            if (hay.indexOf(terms[i]) === -1) return false;
          }
          return true;
        });
      }

      if (activeIndex >= filtered.length) activeIndex = 0;
      if (activeIndex < 0) activeIndex = 0;

      countEl.textContent = filtered.length + " of " + ITEMS.length + " destinations";

      if (filtered.length === 0) {
        listEl.innerHTML = '<div class="s2s-jump-empty">No matching destinations. Try another keyword.</div>';
        return;
      }

      var html = [];
      var lastGroup = "";
      for (var i = 0; i < filtered.length; i++) {
        var it = filtered[i];
        if (it.group !== lastGroup) {
          lastGroup = it.group;
          html.push('<div class="s2s-jump-group">' + escapeHtml(lastGroup) + '</div>');
        }
        var sel = i === activeIndex ? "true" : "false";
        var tag = it.group === "This Site" ? "Page" : (it.group === "Hub Tools" ? "Tool" : "Site");
        html.push(
          '<a class="s2s-jump-item" role="option" data-idx="' + i + '" aria-selected="' + sel + '" href="' + escapeHtml(it.url) + '">' +
            '<span class="s2s-jump-item-main">' +
              '<span class="s2s-jump-item-title">' + escapeHtml(it.title) + '</span>' +
              '<span class="s2s-jump-item-desc">' + escapeHtml(it.desc) + '</span>' +
            '</span>' +
            '<span class="s2s-jump-item-tag">' + tag + '</span>' +
          '</a>'
        );
      }
      listEl.innerHTML = html.join("");
    }

    function updateSelection(newIdx) {
      if (filtered.length === 0) return;
      activeIndex = (newIdx + filtered.length) % filtered.length;
      var nodes = listEl.querySelectorAll(".s2s-jump-item");
      for (var i = 0; i < nodes.length; i++) {
        var isSel = i === activeIndex;
        nodes[i].setAttribute("aria-selected", isSel ? "true" : "false");
        if (isSel && nodes[i].scrollIntoView) {
          nodes[i].scrollIntoView({ block: "nearest" });
        }
      }
    }

    function openModal() {
      lastFocus = document.activeElement;
      backdrop.setAttribute("data-open", "true");
      input.value = "";
      activeIndex = 0;
      renderList();
      setTimeout(function () { input.focus(); }, 0);
    }

    function closeModal() {
      backdrop.setAttribute("data-open", "false");
      if (lastFocus && typeof lastFocus.focus === "function") {
        lastFocus.focus();
      }
    }

    createTrigger(openModal);

    input.addEventListener("input", function () {
      activeIndex = 0;
      renderList();
    });

    listEl.addEventListener("mousemove", function (e) {
      var item = e.target.closest ? e.target.closest(".s2s-jump-item") : null;
      if (!item) return;
      var idx = parseInt(item.getAttribute("data-idx"), 10);
      if (!isNaN(idx) && idx !== activeIndex) {
        updateSelection(idx);
      }
    });

    closeBtn.addEventListener("click", closeModal);
    backdrop.addEventListener("click", function (e) {
      if (e.target === backdrop) closeModal();
    });

    document.addEventListener("keydown", function (e) {
      var key = e.key || "";
      if ((e.ctrlKey || e.metaKey) && key.toLowerCase() === "k") {
        e.preventDefault();
        if (isOpen()) {
          closeModal();
        } else {
          openModal();
        }
        return;
      }

      if (!isOpen()) return;

      if (key === "Escape") {
        e.preventDefault();
        closeModal();
      } else if (key === "ArrowDown") {
        e.preventDefault();
        updateSelection(activeIndex + 1);
      } else if (key === "ArrowUp") {
        e.preventDefault();
        updateSelection(activeIndex - 1);
      } else if (key === "Enter") {
        if (filtered.length > 0 && filtered[activeIndex]) {
          e.preventDefault();
          window.location.href = filtered[activeIndex].url;
        }
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
