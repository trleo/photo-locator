/* Photo Locator — Deep investigation UI v6 (plain JS, no build step).
 * Keeps the v3 public API and endpoints exactly:
 *   window.DeepUI = {start, poll, stop, render, showDeepSectionIfNeeded, POLL_MS}
 *   POST /api/deep {job_id} -> {deep_job_id, status}
 *   GET /api/deep/<id> polled every 3s
 *   GET /api/deep/<id>/report (printable report)
 *   /api/satellite/<file> (satellite patch image)
 * v6 adds, rendered only when the backend supplies the field, and
 * otherwise shown as "not yet available" (never invented):
 *   scene_type + scene_classification, Mapillary reference images
 *   (data.mapillary_images or data.mapillary), GeoCLIP candidates
 *   (data.geoclip_candidates), geometric verification
 *   (data.geometric_verification), cost per job (data.cost).
 * Security: renders only a whitelist of fields, never a credential,
 * and only shows a pin when can_pinpoint is true with finite coords.
 */
(function () {
  'use strict';
  var POLL_MS = 3000, timer = null, consecutiveFetchErrors = 0, currentDeepId = null;
  function esc(v){ return String(v==null?'':v).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
  function escA(v){ return esc(v).replace(/'/g,'&#39;'); }
  function isNum(v){ return typeof v==='number' && isFinite(v); }
  function stripSecrets(v){
    if(Array.isArray(v)) return v.map(stripSecrets);
    if(v && typeof v==='object'){ var o={}; Object.keys(v).forEach(function(k){ if(/token|api_key|apikey|authorization|secret|password/i.test(k)) return; o[k]=stripSecrets(v[k]); }); return o; }
    return v;
  }
  function confPct(c){ return c==='high'?85 : c==='medium'?55 : 25; }
  function mapsLinks(lat, lon){
    if(!isNum(lat) || !isNum(lon)) return '';
    return '<a target="_blank" rel="noopener" href="https://www.openstreetmap.org/?mlat='+lat+'&mlon='+lon+'#map=16/'+lat+'/'+lon+'">OpenStreetMap</a> · <a target="_blank" rel="noopener" href="https://www.google.com/maps?q='+lat+','+lon+'">Google Maps</a>';
  }
  function stepIcon(s){ return s==='ok'?'✅' : s==='failed'?'❌' : s==='skipped'?'⊘' : s==='rate_limited'?'⏳' : '…'; }
  function fmtDate(ms){
    if(!isNum(ms)) return 'unknown date';
    var d = new Date(ms);
    return isNaN(d.getTime()) ? 'unknown date' : d.toISOString().slice(0,10);
  }
  function haversineKm(lat1, lon1, lat2, lon2){
    if(!isNum(lat1)||!isNum(lon1)||!isNum(lat2)||!isNum(lon2)) return null;
    var R=6371, dLat=(lat2-lat1)*Math.PI/180, dLon=(lon2-lon1)*Math.PI/180;
    var a=Math.sin(dLat/2)*Math.sin(dLat/2)+Math.cos(lat1*Math.PI/180)*Math.cos(lat2*Math.PI/180)*Math.sin(dLon/2)*Math.sin(dLon/2);
    return 2*R*Math.asin(Math.sqrt(a));
  }
  function sceneBadge(t){
    if(!t || t==='unknown') return '';
    var label = {market:'Market', coast:'Coast / cliff', street:'Street', building:'Building', desert:'Desert', forest:'Forest'}[t] || t;
    return ' <span class="badge scene">scene: ' + esc(label) + '</span>';
  }
  function renderMapillary(data){
    var imgs = data.mapillary_images || data.mapillary || data.mapillary_frames || null;
    var html = '<div class="panel"><h4>📷 Mapillary — primary street-level source</h4>';
    if(!imgs || !imgs.length){
      html += '<p class="empty">No Mapillary reference images for this job yet. Mapillary is the primary street-level source; Google Street View is fallback only. A frame with no images here means no Mapillary coverage at that point, not an error.</p></div>';
      return html;
    }
    html += '<div class="mapillary-grid">' + imgs.map(function(im){
      if(typeof im==='string') return '<figure><figcaption>'+esc(im)+'</figcaption></figure>';
      var src = im.thumb_1024_url || im.thumb_url || im.url || '';
      var cap = 'Captured ' + fmtDate(im.captured_at || im.captured_at_ms) + (im.creator && im.creator.username ? ' · by ' + esc(im.creator.username) : '');
      var coords = (isNum(im.lat) && isNum(im.lng)) ? im.lat + ', ' + im.lng : (im.geometry && im.geometry.coordinates ? im.geometry.coordinates[1] + ', ' + im.geometry.coordinates[0] : '');
      var img = src ? '<img src="'+escA(src)+'" alt="Mapillary reference frame" loading="lazy">' : '';
      return '<figure>'+img+'<figcaption>'+esc(cap)+(coords ? '<br>'+esc(coords) : '')+'</figcaption></figure>';
    }).join('') + '</div></div>';
    return html;
  }
  function renderGeoclip(data){
    var cands = data.geoclip_candidates || data.geoclip || null;
    var html = '<div class="panel"><h4>🌍 GeoCLIP — candidate generation only</h4>';
    if(!cands || !cands.length){
      html += '<p class="empty">No GeoCLIP candidates for this job yet. GeoCLIP proposes places from the photo; a probability is never proof, and it never passes the pinpoint gate on its own.</p></div>';
      return html;
    }
    html += cands.map(function(c, i){
      var lat = c.latitude ?? c.lat, lon = c.longitude ?? c.lon;
      var prob = isNum(c.probability) ? (c.probability*100).toFixed(1)+'%' : (isNum(c.prob) ? (c.prob*100).toFixed(1)+'%' : '—');
      var dist = '';
      if(isNum(lat) && isNum(lon) && isNum(data.latitude) && isNum(data.longitude)){
        var km = haversineKm(data.latitude, data.longitude, lat, lon);
        if(km!=null) dist = ' · ' + (km<1 ? Math.round(km*1000)+' m' : km.toFixed(1)+' km') + ' from the fast answer';
      }
      return '<div class="geo-row"><span>#' + (i+1) + ' ' + esc(c.place || c.name || (isNum(lat) ? lat.toFixed(4)+', '+lon.toFixed(4) : 'Unnamed')) + dist + '</span><span class="prob">' + prob + '</span></div>';
    }).join('') + '<p class="small">Top-1 can be wrong by hundreds of kilometres (the market photo: Kolkata, 245 km off). Treat these as leads, not locations.</p></div>';
    return html;
  }
  function renderVerification(data){
    var v = data.geometric_verification || data.verification || null;
    var html = '<div class="panel"><h4>🔬 Geometric verification — LightGlue + PoseLib</h4>';
    if(!v){
      html += '<p class="empty">No geometric verification for this job yet. When present it shows LightGlue matches against a Mapillary reference frame, verified by PoseLib. It needs at least 12 inliers and a ratio of 0.25 to pass, and a pass alone is one evidence type, never a pinpoint.</p></div>';
      return html;
    }
    var matches = v.matches ?? v.num_matches ?? null, inliers = v.inliers ?? null;
    var ratio = isNum(v.inlier_ratio) ? v.inlier_ratio : (isNum(matches)&&isNum(inliers)&&matches ? inliers/matches : null);
    var pass = v.pass === true || v.verified === true;
    html += '<div class="verify-grid">'
      + '<div class="stat"><b>'+(matches==null?'—':matches)+'</b><span>matches</span></div>'
      + '<div class="stat"><b>'+(inliers==null?'—':inliers)+'</b><span>inliers</span></div>'
      + '<div class="stat"><b>'+(ratio==null?'—':(ratio*100).toFixed(0)+'%')+'</b><span>inlier ratio</span></div>'
      + '<div class="stat"><b>'+(isNum(v.reproj_px)?v.reproj_px.toFixed(2)+' px':'—')+'</b><span>reprojection</span></div>'
      + '</div>';
    html += '<p><span class="badge '+(pass?'verified':'failed')+'">'+(pass?'PASS':'FAIL')+'</span> ' + esc(v.method || 'LightGlue + PoseLib homography') + (v.valid_model===false ? ' · degenerate model — do not trust the score' : '') + '</p>';
    if(v.note) html += '<p class="small">'+esc(v.note)+'</p>';
    html += '</div>';
    return html;
  }
  function renderCost(data){
    var c = data.cost;
    if(c==null) return '';
    var text = typeof c==='object' ? Object.keys(c).map(function(k){ return esc(k)+': '+esc(String(c[k])); }).join(' · ') : esc(String(c));
    return '<p class="small">Cost of this deep job: ' + text + '</p>';
  }
  function render(data, container){
    if(!container) return;
    data = stripSecrets(data||{});
    var status = data.status || 'processing';
    var steps = data.steps || data.log || [];
    var cands = data.ranked_candidates || data.candidates || data.osm_candidates || [];
    var vers = {}; (data.verifications||[]).forEach(function(v){ if(v && v.candidate) vers[v.candidate]=v; });
    var html = '';
    html += '<div class="deep-hero"><div><strong>' + (status==='done'?'Deep investigation done' : status==='failed'?'Deep investigation failed' : status==='rate_limited'?'Rate limited — please wait' : status==='needs_model'?'No model configured' : 'Deep investigation running…') + '</strong></div>';
    html += '<div class="deep-meter"><div class="deep-meter-fill" style="width:'+confPct(data.confidence)+'%;"></div></div>';
    html += '<p class="small">Confidence: '+(data.confidence||'low')+' · Source: deep · Pinpointed: '+(data.can_pinpoint?'yes':'no — see leads below')+sceneBadge(data.scene_type)+'</p></div>';
    if(status==='rate_limited') html += '<p class="error">The AI provider is rate-limiting requests right now. Please wait and try again later — do not keep retrying immediately.</p>';
    if(status==='failed' && data.error) html += '<p class="error">Failed: '+esc(data.error)+'</p>';
    if(data.can_pinpoint && isNum(data.latitude) && isNum(data.longitude)){
      html += '<div class="deep-ok"><div class="big">📌 '+(esc(data.location_name||[data.area,data.city,data.country].filter(Boolean).join(', ')))+'</div><p>'+data.latitude+', '+data.longitude+'</p><p>'+mapsLinks(data.latitude,data.longitude)+'</p></div>';
    } else if(status==='done'){
      html += '<div class="deep-warn"><b>Not pinpointed.</b> Nothing below is a confirmed location. Hypotheses and candidates are leads to check, ranked by evidence — not an answer.</div>';
    }
    if(data.leading_candidate){
      var lc = data.leading_candidate;
      html += '<p><b>Leading candidate (satellite only, not a confirmation):</b> '+esc(lc.candidate)+' — '+esc(lc.score)+'/10</p>';
    }
    html += '<h3>Evidence timeline</h3><ol class="deep-log">' + steps.map(function(s){
      return '<li class="deep-step"><span>'+stepIcon(s.status)+'</span> <span class="deep-step-name">'+esc(s.name||s.step||'Step')+'</span> — <span class="deep-step-status">'+esc(s.status||'unknown')+'</span>'+(s.detail?'<div class="deep-step-detail">'+esc(s.detail)+'</div>':'')+'</li>';
    }).join('') + '</ol>';
    if(data.forensic_checklist && data.forensic_checklist.length) html += '<h3>Forensic checklist — every point must be explained</h3><ul class="checklist">'+data.forensic_checklist.map(function(c){ return '<li><b>'+esc(c.point)+'</b> — '+esc(c.evidence)+'</li>'; }).join('')+'</ul>';
    if(data.forensic_rejections && data.forensic_rejections.length) html += '<h3>Forensic rejections</h3><ul class="checklist">'+data.forensic_rejections.map(function(r){ return '<li class="rejected">'+esc(r)+'</li>'; }).join('')+'</ul>';
    if(data.pinpoint_gate && data.pinpoint_gate.marker!==undefined) html += '<h3>Pinpoint gate (v5, deterministic)</h3><p class="small">Result: <b>'+(data.pinpoint_gate.pass?'PASS':'FAIL')+'</b> · Marker: '+esc(data.pinpoint_gate.marker||'none')+' · Evidence types: '+esc((data.pinpoint_gate.evidence_types||[]).join(', ')||'none')+'</p>';
    html += renderMapillary(data);
    html += renderGeoclip(data);
    html += renderVerification(data);
    if(data.missing_evidence && data.missing_evidence.length) html += '<h3>Missing evidence to pinpoint</h3><ul class="missing">'+data.missing_evidence.map(function(m){ return '<li>'+esc(m)+'</li>'; }).join('')+'</ul>';
    if(data.falsification_table && data.falsification_table.length){
      html += '<h3>Falsification table</h3><table class="falsify"><tr><th>Place</th><th>Status</th><th>Atlas trade</th><th>OSM candidates</th></tr>' + data.falsification_table.map(function(r){
        return '<tr><td>'+esc(r.place)+'</td><td>'+esc(r.status)+'</td><td>'+esc(r.atlas_trade||'—')+'</td><td>'+esc(String(r.candidates==null?'—':r.candidates))+'</td></tr>';
      }).join('') + '</table>';
    }
    if(data.evidence_layers && (data.evidence_layers.scene||data.evidence_layers.ui)) html += '<p class="small">Evidence layers — scene lines: '+(data.evidence_layers.scene||[]).length+', post lines: '+(data.evidence_layers.post||[]).length+', UI lines excluded: '+(data.evidence_layers.ui||[]).length+'.</p>';
    html += '<h3>Hypotheses — unconfirmed</h3>';
    if(!data.hypotheses || !data.hypotheses.length) html += '<p class="small">No hypotheses yet.</p>';
    else html += data.hypotheses.map(function(h){
      if(typeof h==='string') return '<div class="deep-card"><p>'+esc(h)+'</p></div>';
      var res = h.resolved||{}, lat=res.latitude, lon=res.longitude, reason=h.reason||h.reasons||h.note||''; if(Array.isArray(reason)) reason=reason.join(' · ');
      return '<div class="deep-card"><h4>'+esc(h.place||'Unnamed')+' — '+esc(h.country||'')+'</h4><p><span class="badge '+(h.confidence||'low')+'">confidence: '+esc(h.confidence||'low')+'</span> unconfirmed</p><p>'+esc(reason)+'</p><p class="small">'+(isNum(lat)?mapsLinks(lat,lon):'No coordinates — this is a region, not a pin.')+'</p></div>';
    }).join('');
    html += '<h3>Candidates — ranked by satellite score</h3>';
    if(!cands.length) html += '<p class="small">No OpenStreetMap candidates yet. A candidate is not a confirmation — it is a place to check against the photo.</p>';
    else html += cands.map(function(c){
      if(typeof c==='string') return '<div class="deep-card"><p>'+esc(c)+'</p></div>';
      var v = vers[c.name]||{}, score = (isNum(c.satellite_score)?c.satellite_score:v.score);
      var bar = isNum(score)?'<div class="deep-meter"><div class="deep-meter-fill" style="width:'+(score*10)+'%;"></div></div><p class="small">Satellite score: '+score+'/10 (satellite only — cannot confirm facade or balconies)</p>':'<p class="small">Not satellite-scored.</p>';
      var sat = v.satellite_url?'<img src="'+escA(v.satellite_url)+'" alt="Satellite view of candidate" class="deep-sat">':'';
      var matches = v.matches?esc(v.matches.join(' · ')):'', mism = v.mismatches?esc(v.mismatches.join(' · ')):'';
      return '<div class="deep-card"><h4>'+esc(c.name||'Unnamed')+'</h4><p class="small">'+esc(c.area||'')+' · '+c.latitude+', '+c.longitude+'</p><p>'+mapsLinks(c.latitude,c.longitude)+'</p>'+bar+sat+(matches?'<p class="small">Matches: '+matches+'</p>':'')+(mism?'<p class="small">Mismatches: '+mism+'</p>':'')+'</div>';
    }).join('');
    if(data.conclusion) html += '<h3>Conclusion</h3><p>'+esc(data.conclusion)+'</p>';
    if(data.evidence && data.evidence.length) html += '<h3>Evidence notes</h3><ul>'+data.evidence.map(function(e){ return '<li class="small">'+esc(e)+'</li>'; }).join('')+'</ul>';
    html += '<h3>What would confirm a candidate</h3><p class="small">A Mapillary composition match of the same place, a readable sign, or a satellite footprint match for lawn, building, and shoreline together.</p>';
    html += renderCost(data);
    if(currentDeepId) html += '<p><a target="_blank" rel="noopener" href="/api/deep/'+encodeURIComponent(currentDeepId)+'/report">📄 Open printable evidence report →</a></p>';
    container.innerHTML = html; container.style.display='block';
    var rb = document.getElementById('deep-report-btn');
    if(rb && currentDeepId){ rb.style.display='inline-block'; rb.onclick = function(){ window.open('/api/deep/'+encodeURIComponent(currentDeepId)+'/report','_blank'); }; }
  }
  function isTerminal(s){ return s==='done'||s==='failed'||s==='rate_limited'||s==='needs_model'; }
  function stop(){ if(timer!==null){ clearInterval(timer); timer=null; } }
  function poll(deepJobId, container, button){
    stop(); consecutiveFetchErrors=0; currentDeepId=deepJobId;
    container.innerHTML='<p>Deep investigation running…</p>'; container.style.display='block';
    function tick(){
      fetch('/api/deep/'+encodeURIComponent(deepJobId)).then(function(r){ return r.json(); }).then(function(data){
        consecutiveFetchErrors=0; render(data, container);
        if(isTerminal(data.status)){ stop(); if(button) button.disabled=false; }
      }).catch(function(){
        consecutiveFetchErrors+=1;
        if(consecutiveFetchErrors>=3){ stop(); container.innerHTML='<p class="error">Could not reach the deep job status. Please wait and refresh, or try again later.</p>'; container.style.display='block'; if(button) button.disabled=false; return; }
        container.innerHTML='<p class="small">Still running… (status check failed, retrying)</p>'; container.style.display='block';
      });
    }
    tick(); timer=setInterval(tick, POLL_MS);
  }
  function start(fastJobId, container, button){
    if(!fastJobId){ if(container){ container.innerHTML='<p class="error">No fast job to run a deep investigation for.</p>'; container.style.display='block'; } return; }
    if(button) button.disabled=true;
    if(container){ container.innerHTML='<p>Starting deep investigation…</p>'; container.style.display='block'; }
    fetch('/api/deep',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({job_id:fastJobId})})
      .then(function(res){ return res.json().then(function(d){ return {ok:res.ok,data:d}; }); })
      .then(function(w){
        var d=w.data||{};
        if(!w.ok){ if(container){ container.innerHTML='<p class="error">'+esc(d.error||'Could not start the deep investigation.')+'</p>'; container.style.display='block'; } if(button) button.disabled=false; return; }
        var id=d.deep_job_id||d.job_id||d.id;
        if(!id){ if(container){ container.innerHTML='<p class="error">The server did not return a deep job id.</p>'; container.style.display='block'; } if(button) button.disabled=false; return; }
        poll(id, container, button);
      }).catch(function(){ if(container){ container.innerHTML='<p class="error">Could not start the deep investigation. Please try again later.</p>'; container.style.display='block'; } if(button) button.disabled=false; });
  }
  function showDeepSectionIfNeeded(fastResult, sectionElement, buttonElement){
    var section=sectionElement||document.getElementById('deep-section'); if(!section) return false;
    var show=!!(fastResult && fastResult.can_identify===false); section.style.display=show?'block':'none'; if(show && buttonElement) buttonElement.disabled=false; return show;
  }
  window.DeepUI={start:start,poll:poll,stop:stop,render:render,showDeepSectionIfNeeded:showDeepSectionIfNeeded,POLL_MS:POLL_MS};
})();
