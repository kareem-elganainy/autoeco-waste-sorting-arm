/* ReBot dashboard - polls /api/stats and paints the page. No dependencies. */
(function () {
  'use strict';

  var CLASSES = ['plastic', 'metal', 'paper'];
  var COLORS = { plastic: '#38bdf8', metal: '#a78bfa', paper: '#fbbf24' };
  var BAR_COUNT = 30;          // one bar per 2 seconds over the last minute
  var BAR_WINDOW = 60000;

  var el = {
    feed: document.getElementById('feed'),
    frameEmpty: document.getElementById('frameEmpty'),
    pill: document.getElementById('pill'),
    pillText: document.getElementById('pillText'),
    uptime: document.getElementById('uptime'),
    fps: document.getElementById('fps'),
    total: document.getElementById('total'),
    classes: document.getElementById('classes'),
    bars: document.getElementById('bars'),
    rate: document.getElementById('rate'),
    rows: document.getElementById('rows'),
    logCount: document.getElementById('logCount'),
    banner: document.getElementById('banner'),
    conn: document.getElementById('conn'),
    reset: document.getElementById('reset'),
    model: document.getElementById('sysModel'),
    fpsSys: document.getElementById('sysFps'),
    upSys: document.getElementById('sysUp')
  };

  /* build the class rows and the bar strip once */
  CLASSES.forEach(function (c) {
    var row = document.createElement('div');
    row.className = 'cls';
    row.innerHTML =
      '<span class="name"><i class="swatch" style="background:' + COLORS[c] + '"></i>' + c + '</span>' +
      '<span class="n" data-n="' + c + '">0</span>' +
      '<span class="track"><span class="fill" data-fill="' + c + '" style="background:' + COLORS[c] + '"></span></span>';
    el.classes.appendChild(row);
  });
  for (var i = 0; i < BAR_COUNT; i++) el.bars.appendChild(document.createElement('i'));

  var shown = { total: 0 };
  var lastOk = 0;
  var started = Date.now();

  function fmtUptime(s) {
    var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
    return (h ? h + 'h ' : '') + m + 'm ' + (sec < 10 ? '0' + sec : sec) + 's';
  }

  function timeAgo(t) {
    var d = Math.max(0, Math.round(Date.now() / 1000 - t));
    if (d < 60) return d + 's';
    if (d < 3600) return Math.floor(d / 60) + 'm';
    return Math.floor(d / 3600) + 'h';
  }

  function animateNumber(node, to) {
    var from = parseInt(node.textContent, 10) || 0;
    if (from === to) return;
    var start = performance.now(), dur = 420;
    function step(now) {
      var p = (now - start) / dur; p = p < 0 ? 0 : (p > 1 ? 1 : p);
      var eased = 1 - Math.pow(1 - p, 3);
      node.textContent = Math.round(from + (to - from) * eased);
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  function paint(d) {
    /* status */
    var live = d.camera;
    el.pill.className = 'pill ' + (live ? 'live' : 'down');
    el.pillText.textContent = live ? 'live' : 'offline';
    el.uptime.textContent = 'up ' + fmtUptime(d.uptime);
    el.fps.textContent = d.fps ? d.fps.toFixed(1) + ' fps' : '— fps';
    el.frameEmpty.hidden = live;

    if (d.error) {
      el.banner.hidden = false;
      el.banner.textContent = d.error;
    } else {
      el.banner.hidden = true;
    }

    /* totals */
    animateNumber(el.total, d.total);
    var max = Math.max(1, d.counts.plastic, d.counts.metal, d.counts.paper);
    CLASSES.forEach(function (c) {
      var n = d.counts[c] || 0;
      var node = el.classes.querySelector('[data-n="' + c + '"]');
      var fill = el.classes.querySelector('[data-fill="' + c + '"]');
      if (node.textContent !== String(n)) node.textContent = n;
      fill.style.width = (n / max) * 100 + '%';
    });

    /* activity strip: items per 2s bucket over the last minute */
    var now = Date.now();
    var buckets = new Array(BAR_COUNT).fill(0);
    (d.events || []).forEach(function (e) {
      var age = now - e.t * 1000;
      if (age < 0 || age > BAR_WINDOW) return;
      var idx = BAR_COUNT - 1 - Math.floor(age / (BAR_WINDOW / BAR_COUNT));
      if (idx >= 0 && idx < BAR_COUNT) buckets[idx]++;
    });
    var bmax = Math.max(1, Math.max.apply(null, buckets));
    Array.prototype.forEach.call(el.bars.children, function (node, idx) {
      var v = buckets[idx];
      node.style.height = v ? Math.max(6, (v / bmax) * 44) + 'px' : '2px';
      node.className = v ? 'on' : '';
    });
    var inLast = (d.events || []).filter(function (e) { return now - e.t * 1000 < BAR_WINDOW; }).length;
    el.rate.textContent = inLast + ' in the last minute';
    if (el.model) el.model.textContent = d.model ? 'loaded' : 'not loaded';
    if (el.fpsSys) el.fpsSys.textContent = d.fps ? d.fps.toFixed(1) + ' fps' : '—';
    if (el.upSys) el.upSys.textContent = fmtUptime(d.uptime);

    /* log */
    var rows = d.events || [];
    el.logCount.textContent = rows.length ? rows.length + ' shown' : '—';
    if (!rows.length) {
      el.rows.innerHTML = '<tr class="empty"><td colspan="4">Nothing sorted yet</td></tr>';
      return;
    }
    el.rows.innerHTML = rows.map(function (e) {
      var pos = (e.x === null || e.y === null) ? '—' : e.x + ', ' + e.y + ' cm';
      return '<tr>' +
        '<td>' + timeAgo(e.t) + ' ago</td>' +
        '<td><span class="chip"><i style="background:' + (COLORS[e.cls] || '#4ade80') + '"></i>' + e.cls + '</span></td>' +
        '<td>' + Math.round(e.conf * 100) + '%</td>' +
        '<td>' + pos + '</td>' +
        '</tr>';
    }).join('');
  }

  function poll() {
    fetch('/api/stats', { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.json(); })
      .then(function (d) {
        lastOk = Date.now();
        el.conn.textContent = 'connected';
        paint(d);
      })
      .catch(function () {
        el.conn.textContent = 'no connection to the arm';
        if (Date.now() - lastOk > 4000) {
          el.pill.className = 'pill down';
          el.pillText.textContent = 'offline';
        }
      });
  }

  el.reset.addEventListener('click', function () {
    fetch('/api/reset', { method: 'POST' }).then(poll).catch(poll);
  });

  /* the MJPEG stream handles its own reconnects; restart it if it stalls */
  var feedRetry = null;
  el.feed.addEventListener('error', function () {
    clearTimeout(feedRetry);
    feedRetry = setTimeout(function () {
      el.feed.src = '/stream.mjpg?t=' + Date.now();
    }, 1500);
  });
  el.feed.src = '/stream.mjpg';

  poll();
  setInterval(poll, 1000);
  setInterval(function () {
    /* keep the "x ago" column honest even when nothing new arrives */
    if (Date.now() - lastOk < 5000) poll();
  }, 5000);
})();
