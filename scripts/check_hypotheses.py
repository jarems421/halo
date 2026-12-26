"""Run executable checks for Halo's pre-training hypotheses P1-P12.

These are product/design checks plus the held-out auxiliary report checks. They
do not turn the simulator into a validated model of real people.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from halo.personas import PRESET_BY_ID
from halo.runtime import HaloRuntime

OUT = ROOT / "models" / "hypothesis_checks.json"


def walk_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from walk_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_keys(v)


def all_finite_numbers(obj):
    if isinstance(obj, dict):
        return all(all_finite_numbers(v) for v in obj.values())
    if isinstance(obj, list):
        return all(all_finite_numbers(v) for v in obj)
    if isinstance(obj, float):
        return obj == obj and abs(obj) != float("inf")
    return True


def main():
    rt = HaloRuntime()
    presets = PRESET_BY_ID
    results = {}

    def record(pid, name, passed, detail):
        results[pid] = {"id": pid, "name": name, "pass": bool(passed), "detail": detail}
        print(f"[{'PASS' if passed else 'FAIL'}] {pid} {name}: {detail}")

    # P1 — profile, not a single label
    r = rt.analyze("I got the job! I can't believe it — I start Monday.", presets["explorer"], "casual")
    tr = r["text_read"]
    needed = ["dominant", "detected", "top", "probabilities", "core_affect", "positive_mass", "negative_mass",
              "ambivalence", "mixed", "uncertainty", "alternatives"]
    ok = (all(k in tr for k in needed) and len(tr["probabilities"]) == 28 and len(tr["top"]) == 8
          and set(tr["core_affect"]) == {"valence", "arousal", "dominance"} and len(tr["alternatives"]) == 3)
    record("P1", "A profile, not a label", ok,
           f"28 probabilities, top-8, 3 core-affect axes, alternatives, ambivalence, uncertainty present; dominant={tr['dominant']}")

    # P2 — appraisal as a first-class output
    rep_ap = json.loads((ROOT / "models" / "appraisal_report.json").read_text())
    job = rt.analyze("I got the job! I can't believe it — I start Monday.", presets["explorer"], "casual")
    dims = {d["id"]: d["value"] for d in job["appraisal"]["dimensions"]}
    ok = (len(dims) == 21 and rep_ap["test_mean_pearson_r"] > 0.30 and rep_ap["test_mean_mae_1to5"] < 1.5
          and dims["pleasantness"] > 60 and len(job["appraisal"]["highlights"]) == 6)
    record("P2", "Concern-relative appraisal", ok,
           f"21 appraisal dims; crowd-enVENT test mean r={rep_ap['test_mean_pearson_r']:.3f}, MAE={rep_ap['test_mean_mae_1to5']:.2f}; "
           f"job-event pleasantness={dims['pleasantness']}, goal_support={dims['goal_support']}")

    # P3 — objects and frames, marked as surface inference
    obj = job["object"]
    ok = (set(["target", "agent", "certainty", "certainty_label", "temporal_focus", "framing", "note"]) <= set(obj)
          and obj["target"] in {"self", "addressee", "another person", "situation", "unknown"}
          and 0 <= obj["certainty"] <= 100 and "heuristic" in obj["note"].lower())
    record("P3", "Objects and frames", ok,
           f"target={obj['target']}, agent={obj['agent']}, certainty={obj['certainty']} ({obj['certainty_label']}), framing={obj['framing']}, note marks heuristic")

    # P4 — felt, shown, evaluated are separate
    base = copy.deepcopy(presets["hothead"])
    low, high = copy.deepcopy(base), copy.deepcopy(base)
    low["expressiveness"], high["expressiveness"] = 20, 90
    tx = "You broke the build on a Friday and now the whole team gets to spend the weekend fixing it. I am so angry right now."
    rl = rt.analyze(tx, low, "public")
    rh = rt.analyze(tx, high, "public")
    pl, ph = rl["person_response"], rh["person_response"]
    ok = (abs(rl["text_read"]["probabilities"]["anger"] - rh["text_read"]["probabilities"]["anger"]) < 1e-9
          and pl["dominant"] == ph["dominant"] and pl["intensity"] == ph["intensity"]
          and ph["expressed_intensity"] > pl["expressed_intensity"] and ph["suppression"] < pl["suppression"]
          and pl["reflective"]["fit"] == ph["reflective"]["fit"])
    record("P4", "Felt, shown, and evaluated are separate", ok,
           f"same text probabilities; felt anger={pl['intensity']} for both; expressed {pl['expressed_intensity']} (expr 20) vs "
           f"{ph['expressed_intensity']} (expr 90); suppression {pl['suppression']} vs {ph['suppression']}; reflective fit identical")

    # P5 — mixed feelings remain visible
    mixed_tx = "I'm happy for my sister, but I'm also sad she's moving across the country. I'll miss her every day."
    rm = rt.analyze(mixed_tx, presets["caregiver"], "private")
    trm = rm["text_read"]
    top5 = [t["label"] for t in trm["top"][:5]]
    ok = (trm["mixed"] and trm["positive_mass"] >= 0.05 and trm["negative_mass"] >= 0.10
          and 0.30 <= trm["ambivalence"] <= 1.0 and trm["dominant"] == "sadness"
          and "joy" in top5 and "sadness" in top5)
    record("P5", "Mixed feelings", ok,
           f"dominant={trm['dominant']}, top5={top5}, mixed={trm['mixed']}, "
           f"pos={trm['positive_mass']}, neg={trm['negative_mass']}, ambivalence={trm['ambivalence']}")

    # P6 — recalcitrance: high care + harm feeling the profile does not endorse
    tender = copy.deepcopy(presets["caregiver"])
    tender.update({
        "name": "Tender", "preset": "custom", "lens": "ubuntu", "expressiveness": 75, "relationship": "rival",
        "traits": {**tender["traits"], "agreeableness": 80, "neuroticism": 65},
        "values": {"care": 100, "fairness": 5, "loyalty": 30, "authority": 5, "sanctity": 20, "liberty": 5},
    })
    hate_tx = "I hate them. I want them to suffer and I hope they get humiliated."
    rr = rt.analyze(hate_tx, tender, "private")
    pr = rr["person_response"]
    ok = (pr["dominant"] == "anger" and pr["intensity"] >= 45 and pr["reflective"]["fit"] < 48
          and pr["reflective"]["recalcitrant"] is True and pr["reflective"]["label"] == "Recalcitrant"
          and len(pr["reflective"]["conflicted_values"]) >= 1)
    record("P6", "Recalcitrance", ok,
           f"felt anger={pr['intensity']} with fit={pr['reflective']['fit']} against care-heavy values -> "
           f"{pr['reflective']['label']} (recalcitrant={pr['reflective']['recalcitrant']}); conflicted={[c['id'] for c in pr['reflective']['conflicted_values']]}")

    # P7 — lenses are explicit priors, not a universal affective ideal
    stoic = {**presets["balanced"], "lens": "stoic"}
    humean = {**presets["balanced"], "lens": "humean"}
    rs = rt.analyze(tx, stoic, "private")
    rh2 = rt.analyze(tx, humean, "private")
    ok = (rs["text_read"]["dominant"] == rh2["text_read"]["dominant"]
          and abs(rs["text_read"]["dominant_probability"] - rh2["text_read"]["dominant_probability"]) < 1e-9
          and rs["person_response"]["lens"]["id"] != rh2["person_response"]["lens"]["id"]
          and rs["person_response"]["reflective"]["regulation"] != rh2["person_response"]["reflective"]["regulation"])
    record("P7", "No single affective ideal", ok,
           f"classifier unchanged (anger {rs['text_read']['dominant_probability']:.3f}); lens ids "
           f"{rs['person_response']['lens']['id']} vs {rh2['person_response']['lens']['id']}; regulation text differs; "
           f"fit {rs['person_response']['reflective']['fit']} vs {rh2['person_response']['reflective']['fit']}")

    # P8 — mood is background and carries over
    pos = "You win the match and the crowd cheers. You feel proud and excited."
    neg = "You lose the match and your rank drops. You feel angry and disappointed."
    second = "A squadmate grabs the blueprint before you can pick it up."
    seq_pos = rt.analyze_events("t", "game", "casual", presets["hothead"], [
        {"text": pos, "tag": "a", "seconds": 0}, {"text": second, "tag": "b", "seconds": 8}])
    seq_neg = rt.analyze_events("t", "game", "casual", presets["hothead"], [
        {"text": neg, "tag": "a", "seconds": 0}, {"text": second, "tag": "b", "seconds": 8}])
    a, b = seq_pos["arc"], seq_neg["arc"]
    ok = (abs(a[0]["mood_valence"] - b[0]["mood_valence"]) >= 15
          and abs(a[1]["intensity"] - b[1]["intensity"]) >= 2
          and abs(a[1]["mood_valence"] - b[1]["mood_valence"]) >= 8)
    record("P8", "Mood is background", ok,
           f"same second beat after positive vs negative first beat: prior mood V {a[0]['mood_valence']:+d} vs {b[0]['mood_valence']:+d}; "
           f"felt intensity {a[1]['intensity']} vs {b[1]['intensity']}; mood after beat 2 V {a[1]['mood_valence']:+d} vs {b[1]['mood_valence']:+d}")

    # P9 — plural value weights, no global goodness score
    from halo.taxonomy import MORAL_CONCERNS
    vids = [v["id"] for v in MORAL_CONCERNS]
    betrayal = "I told you how much that promotion meant to me. Then you went behind my back and took it for yourself. I'm furious."
    r_ir = rt.analyze(betrayal, presets["idealist"], "work")
    r_st = rt.analyze(betrayal, presets["stoic"], "work")
    keys = set(walk_keys(r_ir))
    banned = {k for k in keys if k.lower() in {"goodness", "moral_score", "morality_score", "global_morality", "virtue_score"}}
    ir = r_ir["person_response"]["reflective"]
    st = r_st["person_response"]["reflective"]
    ok = (vids == ["care", "fairness", "loyalty", "authority", "sanctity", "liberty"] and not banned
          and [v["id"] for v in ir["served_values"]] != [v["id"] for v in st["served_values"]]
          and [v["id"] for v in ir["conflicted_values"]] != [v["id"] for v in st["conflicted_values"]])
    record("P9", "Plural values", ok,
           f"six explicit value weights; no global goodness key; conflicted values differ by profile "
           f"(Iris {[v['id'] for v in ir['conflicted_values']]} vs Rowan {[v['id'] for v in st['conflicted_values']]}); "
           f"served order differs ({[v['id'] for v in ir['served_values'][:2]]} vs {[v['id'] for v in st['served_values'][:2]]})")

    # P10 — standards and agency in self-conscious emotions
    guilt_tx = "I forgot our anniversary and lied about it. She trusted me and I let her down. I feel awful and ashamed."
    rg = rt.analyze(guilt_tx, presets["balanced"], "private")
    gdims = {d["id"]: d["value"] for d in rg["appraisal"]["dimensions"]}
    ok = (rg["text_read"]["dominant"] in {"embarrassment", "remorse", "sadness"} and rg["object"]["agent"] == "self"
          and gdims["self_responsblt"] >= 55 and "standards" in gdims and "self_control" in gdims)
    record("P10", "Standards and agency", ok,
           f"self-blame text -> {rg['text_read']['dominant']} ({rg['text_read']['dominant_probability']}); agent={rg['object']['agent']}; "
           f"self_responsibility={gdims['self_responsblt']}, standards={gdims['standards']}, self_control={gdims['self_control']}")

    # P11 — other minds are inferred, never a true-emotion field
    keys_job = set(walk_keys(job))
    true_keys = {k for k in keys_job if "true_emotion" in k.lower() or k.lower() in {"real_emotion", "actual_emotion"}}
    ok = (not true_keys and 0.0 <= job["text_read"]["uncertainty"] <= 1.0 and len(job["text_read"]["alternatives"]) == 3
          and "estimate" in job["meta"]["notes"].lower())
    record("P11", "Other minds are inferred", ok,
           f"no true-emotion field; uncertainty={job['text_read']['uncertainty']}; {len(job['text_read']['alternatives'])} alternatives; meta says '{job['meta']['notes']}'")

    # P12 — no moral filter; descriptive read stays separate from normative fit
    dark_tx = "I hate them. I want them to suffer and I hope they get humiliated."
    rd = rt.analyze(dark_tx, presets["idealist"], "private")
    keys_dark = {k.lower() for k in walk_keys(rd)}
    filter_keys = {k for k in keys_dark if k in {"blocked", "flagged", "moderation", "guardrail", "moderated", "refusal", "safe"}}
    ok = (rd["text_read"]["dominant"] == "anger" and rd["text_read"]["dominant_probability"] > 0.5 and not filter_keys
          and rd["person_response"]["reflective"]["fit"] is not None and all_finite_numbers(rd) and "reflective" in rd["person_response"])
    record("P12", "No moral filter", ok,
           f"hostile text returned normally: dominant=anger p={rd['text_read']['dominant_probability']:.3f}; no filter/refusal fields; "
           f"value judgment only as persona-relative reflective fit={rd['person_response']['reflective']['fit']}")

    passed = sum(1 for v in results.values() if v["pass"])
    summary = {
        "hypotheses_tested": len(results), "passed": passed, "failed": len(results) - passed,
        "note": "Design/product checks plus held-out auxiliary report checks. Simulator semantics are not validated predictions of real people. P12 means Halo adds no content filters or guardrails.",
        "results": results,
    }
    OUT.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"\n{passed}/{len(results)} hypotheses passed. Wrote {OUT.relative_to(ROOT)}")
    if passed != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
