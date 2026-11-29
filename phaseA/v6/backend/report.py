"""Printable evidence report for a v6 deep job.

Built from the stored public deep dict, so it works after a
restart — the v5 report was built from an in-memory dict and died
with the server. Content matches v5 (conclusion, checklist,
gate, falsification, steps, hypotheses, candidates, evidence)
plus v6 sections: cost summary, verification chain, Mapillary
images, GeoCLIP candidates. No tokens, no server paths.
"""


def _esc(s):
    return str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _maps(lat, lon):
    if lat is None or lon is None:
        return ""
    return (f'<a href="https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}" target="_blank" rel="noopener">OpenStreetMap</a> · '
            f'<a href="https://www.google.com/maps?q={lat},{lon}" target="_blank" rel="noopener">Google Maps</a>')


def deep_report_html(deep_id, deep):
    """Standalone, printable HTML report for one stored deep job."""
    steps = deep.get("steps") or []
    hyps = deep.get("hypotheses") or []
    cands = deep.get("ranked_candidates") or deep.get("candidates") or []
    vers = {v.get("candidate"): v for v in (deep.get("verifications") or []) if isinstance(v, dict)}
    gate = deep.get("pinpoint_gate") or {}
    verification = deep.get("verification") or {}
    cost = deep.get("cost") or {}
    step_rows = "".join(
        f'<tr><td>{_esc(s.get("name"))}</td><td>{_esc(s.get("status"))}</td><td>{_esc(s.get("detail"))}</td></tr>'
        for s in steps if isinstance(s, dict))
    hyp_cards = ""
    for h in hyps:
        if not isinstance(h, dict):
            hyp_cards += f'<div class="card"><p>{_esc(h)}</p></div>'
            continue
        res = h.get("resolved") or {}
        lat, lon = res.get("latitude"), res.get("longitude")
        reasons = h.get("reasons") or ([h.get("reason")] if h.get("reason") else [])
        hyp_cards += (f'<div class="card"><h3>{_esc(h.get("place"))} — {_esc(h.get("country"))}</h3>'
                      f'<p><span class="badge">{_esc(h.get("confidence") or "low")}</span> unconfirmed hypothesis</p>'
                      f'<p>{_esc(" · ".join(reasons))}</p>'
                      f'<p class="small">{_maps(lat, lon) if lat is not None else "No coordinates — this is a region, not a pin."}</p></div>')
    cand_cards = ""
    for c in cands:
        if not isinstance(c, dict):
            cand_cards += f'<div class="card"><p>{_esc(c)}</p></div>'
            continue
        v = vers.get(c.get("name")) or {}
        score = v.get("score")
        bar = f'<div class="meter"><div style="width:{int(score) * 10}%"></div></div><p>Score: {score}/10 (model score — not verification)</p>' if isinstance(score, (int, float)) else '<p class="small">Not scored.</p>'
        sat = f'<img src="{_esc(v.get("satellite_url"))}" alt="Satellite view">' if v.get("satellite_url") else ''
        cand_cards += (f'<div class="card"><h3>{_esc(c.get("name"))}</h3>'
                       f'<p class="small">{_esc(c.get("area") or "")} · {c.get("latitude")}, {c.get("longitude")}</p>'
                       f'<p>{_maps(c.get("latitude"), c.get("longitude"))}</p>{bar}{sat}'
                       f'<p class="small">Matches: {_esc(", ".join(v.get("matches") or []))} | Mismatches: {_esc(", ".join(v.get("mismatches") or []))}</p></div>')
    geoclip_rows = ""
    for cand in deep.get("geoclip_candidates") or []:
        geoclip_rows += (f'<li>rank {cand.get("rank")}: {cand.get("lat")}, {cand.get("lon")} '
                         f'(probability {cand.get("probability")}) — candidate only, not proof</li>')
    mapillary_rows = ""
    for img in deep.get("mapillary_images") or []:
        mapillary_rows += (f'<li>{_esc(str(img.get("id")))} — {img.get("lat")}, {img.get("lng")} '
                           f'captured {_esc(str(img.get("captured_at_ms")))}</li>')
    cost_rows = ""
    if cost:
        cost_rows = (f'<p>Model calls: {cost.get("calls")} · prompt tokens: {cost.get("prompt_tokens")} · '
                     f'completion tokens: {cost.get("completion_tokens")} · '
                     f'allowance charge: ${cost.get("allowance_charge_usd")} '
                     f'(list cost ${cost.get("list_cost_usd")})</p>'
                     f'<p class="small">Token counts are shown only when the provider reported them; '
                     f'when a count is unknown it is shown as unknown, never invented.</p>')
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Deep investigation report</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:0 auto;padding:24px;color:#111}} .card{{border:1px solid #ddd;border-radius:12px;padding:16px;margin:12px 0}} .badge{{background:#ffe9a8;padding:4px 10px;border-radius:999px;font-size:13px}} .meter{{background:#eee;height:10px;border-radius:999px;overflow:hidden}} .meter div{{background:#1a56db;height:10px}} img{{max-width:100%;border-radius:8px}} table{{border-collapse:collapse;width:100%}} td,th{{border:1px solid #ddd;padding:8px;text-align:left}} .warn{{background:#fff7e6;border:1px solid #f0d9a8;border-radius:12px;padding:16px}} .small{{color:#555;font-size:13px}}</style></head><body>
<h1>Deep investigation report (v6)</h1>
<p>Status: <b>{_esc(deep.get("status"))}</b> · Confidence: <b>{_esc(deep.get("confidence"))}</b> · Pinpointed: <b>{'yes' if deep.get("can_pinpoint") else 'no'}</b> · Scene type: <b>{_esc(deep.get("scene_type") or "unknown")}</b></p>
<div class="warn"><b>Read this first:</b> hypotheses and candidates below are leads to check, not a confirmed location. A model score ranks a candidate; it cannot confirm a place. No location is claimed unless this report says pinpointed.</div>
<h2>Conclusion</h2><p>{_esc(deep.get("conclusion"))}</p>
<h2>Verification chain (v6)</h2><p>Mode: <b>{_esc(verification.get("mode") or "not run")}</b> · Wired into the gate: <b>{verification.get("wired")}</b></p>
<p>{_esc(verification.get("reason") or "")}</p>
<p>Evidence types: {_esc(", ".join(verification.get("evidence_types") or []) or "none")}</p>
<h2>Cost</h2>{cost_rows or '<p class="small">No model calls recorded for this job.</p>'}
<h2>GeoCLIP candidates</h2><ul>{geoclip_rows or '<li>None — GeoCLIP is a candidate generator only and is not wired into this run.</li>'}</ul>
<h2>Mapillary reference frames</h2><ul>{mapillary_rows or '<li>None — Mapillary is the primary street-level source; no frames were fetched for this run.</li>'}</ul>
<h2>Forensic checklist — every point must be explained</h2><ul>{''.join(f'<li><b>{_esc(c.get("point"))}</b> — {_esc(c.get("evidence"))}</li>' for c in (deep.get("forensic_checklist") or []) if isinstance(c, dict))}</ul>
{('<h3>Forensic rejections</h3><ul>' + ''.join(f'<li>{_esc(r)}</li>' for r in (deep.get("forensic_rejections") or [])) + '</ul>') if deep.get("forensic_rejections") else ''}
{('<h3>Pinpoint gate (deterministic)</h3><p>Result: <b>' + ('PASS' if gate.get("pass") else 'FAIL') + '</b> · Marker: ' + _esc(gate.get("marker") or 'none') + ' · Evidence types: ' + _esc(', '.join(gate.get("evidence_types") or []) or 'none') + '</p>') if gate else ''}
{('<h3>Missing evidence to pinpoint</h3><ul>' + ''.join(f'<li>{_esc(m)}</li>' for m in (deep.get("missing_evidence") or [])) + '</ul>') if deep.get("missing_evidence") else ''}
{('<h3>Falsification table</h3><ul>' + ''.join(f'<li>{_esc(r.get("place"))} — {_esc(r.get("status"))}' + (f' · Atlas trade: {_esc(r.get("atlas_trade"))}' if r.get("atlas_trade") else '') + f' · OSM candidates: {r.get("candidates")}</li>' for r in (deep.get("falsification_table") or []) if isinstance(r, dict)) + '</ul>') if deep.get("falsification_table") else ''}
<h2>Evidence steps</h2><table><tr><th>Step</th><th>Status</th><th>Detail</th></tr>{step_rows}</table>
<h2>Hypotheses (unconfirmed)</h2>{hyp_cards or '<p>None.</p>'}
<h2>Candidates, ranked</h2>{cand_cards or '<p>None.</p>'}
<h2>Evidence notes</h2><ul>{''.join(f'<li>{_esc(e)}</li>' for e in (deep.get("evidence") or []))}</ul>
<p class="small">What would confirm a candidate: a Mapillary composition match of the same place, a readable sign, or a geometric match (LightGlue + PoseLib) against a reference frame — plus a second independent evidence type.</p>
</body></html>"""
