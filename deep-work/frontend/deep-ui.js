/* Photo Locator — Deep investigation UI (plain JS, no build step).
 *
 * Matches static/index.html: same fonts, card look, .badge and .error
 * styles are reused from the main page, so this file adds only deep-
 * specific classes (prefixed "deep-").
 *
 * SECURITY: this file never displays a credential. It renders only a
 * whitelist of deep-result fields (see renderDeepResult). It never
 * calls JSON.stringify on a whole server response, and stripSecrets()
 * drops any key whose name looks like a credential before any
 * rendering, as a second line of defence.
 *
 * ASSUMED API CONTRACT (see the report for the full contract):
 *   POST /api/deep  { "job_id": "<fast job id>" }
 *     -> 200 { "deep_job_id": "<id>", "status": "processing" }
 *   GET /api/deep/<deep_job_id>  (polled every 3000 ms)
 *     -> { deep_job_id, status, confidence, can_pinpoint,
 *          location_name, country, city, area, latitude, longitude,
 *          maps: { openstreetmap, google_maps },
 *          conclusion, reasoning, error,
 *          steps: [{ name, status, detail }],
 *          hypotheses: [{ place, country, confidence, reason }],
 *          osm_candidates: [{ name, latitude, longitude, distance_m, note }] }
 *   Terminal statuses: "done", "failed", "rate_limited", "needs_model".
 *   Everything else is treated as still processing.
 *
 * USAGE (wired by the main page, not by this file on load):
 *   DeepUI.showDeepSectionIfNeeded(fastResult);
 *     // fastResult is the GET /api/job/<id> response. It shows the
 *     // deep section only when fastResult.can_identify === false.
 *   DeepUI.start(fastJobId, resultElement, buttonElement);
 *     // POSTs /api/deep, then polls until a terminal status.
 *   DeepUI.stop();  // stops polling (also called automatically).
 */
(function () {
  'use strict';

  var POLL_MS = 3000;
  var timer = null;
  var consecutiveFetchErrors = 0;

  /* ---------- helpers ---------- */

  function escapeHtml(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function escapeAttr(value) {
    return escapeHtml(value).replace(/'/g, '&#39;');
  }

  function isFiniteNumber(value) {
    return typeof value === 'number' && isFinite(value);
  }

  // Defence in depth: drop credential-like keys before anything is rendered.
  // Rendering below uses a whitelist anyway, so this should be a no-op.
  function stripSecrets(value) {
    if (Array.isArray(value)) {
      return value.map(stripSecrets);
    }
    if (value && typeof value === 'object') {
      var out = {};
      Object.keys(value).forEach(function (key) {
        if (/token|api_key|apikey|authorization|secret|password/i.test(key)) {
          return;
        }
        out[key] = stripSecrets(value[key]);
      });
      return out;
    }
    return value;
  }

  function confidenceClass(confidence) {
    if (confidence === 'high' || confidence === 'medium' || confidence === 'low') {
      return confidence;
    }
    return 'low';
  }

  function statusLabel(status) {
    var labels = {
      processing: 'Deep investigation running…',
      done: 'Deep investigation done',
      failed: 'Deep investigation failed',
      rate_limited: 'Rate limited — please wait',
      needs_model: 'No model configured'
    };
    return labels[status] || ('Status: ' + status);
  }

  function stepStatusLabel(status) {
    var labels = {
      pending: 'waiting',
      running: 'running…',
      done: 'done',
      failed: 'failed',
      skipped: 'skipped'
    };
    return labels[status] || (status || 'unknown');
  }

  /* ---------- rendering (whitelist only) ---------- */

  function renderSteps(steps) {
    if (!Array.isArray(steps) || steps.length === 0) {
      return '<p class="small">No steps reported yet.</p>';
    }
    var items = steps.map(function (step) {
      var name = step.name || step.step || 'Step';
      var status = step.status || 'unknown';
      var detail = step.detail || step.message || '';
      return '<li class="deep-step deep-step-' + escapeAttr(status) + '">'
        + '<span class="deep-step-name">' + escapeHtml(name) + '</span> '
        + '<span class="deep-step-status">' + escapeHtml(stepStatusLabel(status)) + '</span>'
        + (detail ? '<div class="deep-step-detail">' + escapeHtml(detail) + '</div>' : '')
        + '</li>';
    }).join('');
    return '<ol class="deep-log">' + items + '</ol>';
  }

  function renderHypotheses(hypotheses) {
    if (!Array.isArray(hypotheses) || hypotheses.length === 0) {
      return '<p class="small">No hypotheses yet.</p>';
    }
    var items = hypotheses.map(function (h) {
      if (typeof h === 'string') {
        return '<li>' + escapeHtml(h) + '</li>';
      }
      var place = h.place || h.name || [h.area, h.city, h.country].filter(Boolean).join(', ');
      var reason = h.reason || h.reasons || h.note || '';
      if (Array.isArray(reason)) reason = reason.join(' · ');
      return '<li><strong>' + escapeHtml(place || 'Unnamed hypothesis') + '</strong>'
        + (h.confidence ? ' <span class="badge ' + escapeAttr(confidenceClass(h.confidence)) + '">confidence: ' + escapeHtml(h.confidence) + '</span>' : '')
        + (reason ? '<div class="small">' + escapeHtml(reason) + '</div>' : '')
        + '</li>';
    }).join('');
    return '<ul class="deep-hypotheses">' + items + '</ul>';
  }

  function renderCandidates(candidates) {
    if (!Array.isArray(candidates) || candidates.length === 0) {
      return '<p class="small">No OpenStreetMap candidates yet. A candidate is not a confirmation — it is a place to check against the photo.</p>';
    }
    var items = candidates.map(function (c) {
      if (typeof c === 'string') {
        return '<li>' + escapeHtml(c) + '</li>';
      }
      var name = c.name || 'Unnamed candidate';
      var coords = (isFiniteNumber(c.latitude) && isFiniteNumber(c.longitude))
        ? (' (' + c.latitude + ', ' + c.longitude + ')') : '';
      var distance = isFiniteNumber(c.distance_m) ? (' · ' + c.distance_m + ' m away') : '';
      var note = c.note || c.source || '';
      return '<li><strong>' + escapeHtml(name) + '</strong>'
        + escapeHtml(coords + distance)
        + (note ? '<div class="small">' + escapeHtml(note) + '</div>' : '')
        + '</li>';
    }).join('');
    return '<ul class="deep-candidates">' + items + '</ul>';
  }

  function renderDeepResult(rawData, container) {
    if (!container) return;
    var data = stripSecrets(rawData || {});
    // Accept either naming for the step log and the candidate list.
    var steps = data.steps || data.log || [];
    var candidates = data.osm_candidates || data.candidates || [];
    var status = data.status || 'processing';
    var html = '';

    html += '<p><strong>' + escapeHtml(statusLabel(status)) + '</strong></p>';

    if (status === 'rate_limited') {
      html += '<p class="error">The AI provider is rate-limiting requests right now. '
        + 'Please wait a while and try the deep investigation again later — '
        + 'do not keep retrying immediately, it will not help and it may '
        + 'extend the limit.</p>';
      if (data.error) {
        html += '<p class="small">' + escapeHtml(data.error) + '</p>';
      }
    } else if (status === 'failed') {
      html += '<p class="error">Deep investigation failed: '
        + escapeHtml(data.error || 'unknown error') + '</p>';
    } else if (status === 'needs_model') {
      html += '<p class="error">No AI model is configured. Ask the admin to set a model in /admin, then try again.</p>';
    }

    // Only show a pin / map links when the deep step actually claims a
    // pinpoint. Hypotheses and candidates below are never presented as a pin.
    if (data.can_pinpoint && isFiniteNumber(data.latitude) && isFiniteNumber(data.longitude)) {
      var place = data.location_name
        || [data.area, data.city, data.country].filter(Boolean).join(', ')
        || 'Identified location';
      html += '<div class="big">📌 ' + escapeHtml(place) + '</div>';
      html += '<p>' + data.latitude + ', ' + data.longitude + '</p>';
      if (data.maps && (data.maps.openstreetmap || data.maps.google_maps)) {
        var links = [];
        if (data.maps.openstreetmap) {
          links.push('<a target="_blank" rel="noopener" href="' + escapeAttr(data.maps.openstreetmap) + '">Open in OpenStreetMap</a>');
        }
        if (data.maps.google_maps) {
          links.push('<a target="_blank" rel="noopener" href="' + escapeAttr(data.maps.google_maps) + '">Open in Google Maps</a>');
        }
        html += '<p>' + links.join(' · ') + '</p>';
      }
    } else if (status === 'done') {
      html += '<p><strong>Not pinpointed.</strong> The deep investigation could not '
        + 'confirm one exact location from the evidence below. Treat the '
        + 'hypotheses and candidates as leads to check, not as an answer.</p>';
    }

    html += '<p><span class="badge ' + escapeAttr(confidenceClass(data.confidence)) + '">confidence: '
      + escapeHtml(data.confidence || 'low') + '</span> '
      + '<span class="badge">source: deep</span></p>';

    html += '<h3>Steps</h3>' + renderSteps(steps);
    html += '<h3>Hypotheses</h3>' + renderHypotheses(data.hypotheses);
    html += '<h3>OpenStreetMap candidates</h3>' + renderCandidates(candidates);

    if (data.conclusion) {
      html += '<h3>Conclusion</h3><p>' + escapeHtml(data.conclusion) + '</p>';
    }
    if (data.reasoning) {
      html += '<p>' + escapeHtml(data.reasoning) + '</p>';
    }

    container.innerHTML = html;
    container.style.display = 'block';
  }

  /* ---------- polling ---------- */

  function isTerminal(status) {
    return status === 'done' || status === 'failed'
      || status === 'rate_limited' || status === 'needs_model';
  }

  function stop() {
    if (timer !== null) {
      clearInterval(timer);
      timer = null;
    }
  }

  function poll(deepJobId, container, button) {
    stop();
    consecutiveFetchErrors = 0;
    container.innerHTML = '<p>Deep investigation running…</p>';
    container.style.display = 'block';

    function tick() {
      fetch('/api/deep/' + encodeURIComponent(deepJobId))
        .then(function (res) { return res.json(); })
        .then(function (data) {
          consecutiveFetchErrors = 0;
          renderDeepResult(data, container);
          if (isTerminal(data.status)) {
            stop();
            if (button) button.disabled = false;
          }
        })
        .catch(function (err) {
          consecutiveFetchErrors += 1;
          // Do not hammer a free-tier provider on repeated failures.
          if (consecutiveFetchErrors >= 3) {
            stop();
            container.innerHTML = '<p class="error">Could not reach the deep job status. '
              + 'Please wait and refresh, or try again later.</p>';
            container.style.display = 'block';
            if (button) button.disabled = false;
            return;
          }
          container.innerHTML = '<p class="small">Still running… (status check failed, retrying)</p>';
          container.style.display = 'block';
        });
    }

    tick();
    timer = setInterval(tick, POLL_MS);
  }

  function start(fastJobId, container, button) {
    if (!fastJobId) {
      if (container) {
        container.innerHTML = '<p class="error">No fast job to run a deep investigation for.</p>';
        container.style.display = 'block';
      }
      return;
    }
    if (button) button.disabled = true;
    if (container) {
      container.innerHTML = '<p>Starting deep investigation…</p>';
      container.style.display = 'block';
    }
    fetch('/api/deep', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ job_id: fastJobId })
    })
      .then(function (res) { return res.json().then(function (data) { return { ok: res.ok, data: data }; }); })
      .then(function (wrapped) {
        var data = wrapped.data || {};
        if (!wrapped.ok) {
          if (container) {
            container.innerHTML = '<p class="error">' + escapeHtml(data.error || 'Could not start the deep investigation.') + '</p>';
            container.style.display = 'block';
          }
          if (button) button.disabled = false;
          return;
        }
        var deepJobId = data.deep_job_id || data.job_id || data.id;
        if (!deepJobId) {
          if (container) {
            container.innerHTML = '<p class="error">The server did not return a deep job id.</p>';
            container.style.display = 'block';
          }
          if (button) button.disabled = false;
          return;
        }
        poll(deepJobId, container, button);
      })
      .catch(function () {
        if (container) {
          container.innerHTML = '<p class="error">Could not start the deep investigation. Please try again later.</p>';
          container.style.display = 'block';
        }
        if (button) button.disabled = false;
      });
  }

  // Show the deep section only for a fast result that could not identify
  // the photo. Call this from the main page after a fast job finishes.
  // sectionElement defaults to #deep-section, button to #deep-start.
  function showDeepSectionIfNeeded(fastResult, sectionElement, buttonElement) {
    var section = sectionElement || document.getElementById('deep-section');
    if (!section) return false;
    var show = !!(fastResult && fastResult.can_identify === false);
    section.style.display = show ? 'block' : 'none';
    if (show && buttonElement) buttonElement.disabled = false;
    return show;
  }

  window.DeepUI = {
    start: start,
    poll: poll,
    stop: stop,
    render: renderDeepResult,
    showDeepSectionIfNeeded: showDeepSectionIfNeeded,
    POLL_MS: POLL_MS
  };
})();
