# -*- coding: utf-8 -*-
"""D1 Steps 5-8: wait guard completion -> POSTCHECK -> final result -> evidence sealing.

Runs in the elevated admin session after ps_d1_register.ps1 started the SYSTEM task.
"""
import os, sys, json, time, hashlib, subprocess, zipfile, datetime

ROOT = r"D:/desk-top/NVIDIA DGX Spark黑客松"
RUN_ID = "stageb-d1-20261229-1500"
TASK_NAME = "BenchPilot-D1-Guard-stageb-d1-20261229-1500"
GROUP = TASK_NAME
EV = os.path.join(ROOT, "ic27-tmp", "g1a-20261229", "evidence-stageb", "d1", RUN_ID)
PROTECTED_DIR = r"C:\ProgramData\bench-pilot-guard\stageb-d1-20261229-1500"
GUARD_OUT = os.path.join(PROTECTED_DIR, "out")
ZIP_PATH = os.path.join(os.path.dirname(EV), RUN_ID + ".zip")
DELIVERY_RECORD = os.path.join(PROTECTED_DIR, "delivery_record.json")
SEAL_RESULT = os.path.join(os.path.dirname(EV), "seal_result-" + RUN_ID + ".json")
BASELINE_FULL = "daf3b4ac178c8cb11012aa96798ae9f82fcaa87a3fec63c7cb9f5e373ce6ab89"
BASELINE_BASE = "557d1dbc0de3d716c241041373defb3a40c89a19ed8253ada2cd1a5312b79ce9"
BASELINE_FILTER = "e8943f6ebe204aa756f48a545cd26d1766abe4ce3b686a9ea455a823197edccc"
PHASEA_SCRIPTS = os.path.join(ROOT, "ic27-tmp", "g1a-20261228", "phasea", "scripts")

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def ps_json(cmd, out_file, timeout=180):
    ps = "$ErrorActionPreference='Continue'\n" + cmd + "\n$o | ConvertTo-Json -Depth 6 | Set-Content -Path '" + out_file.replace("/", "\\") + "' -Encoding UTF8\n"
    ps_path = out_file + ".ps1"
    with open(ps_path, "w", encoding="utf-8-sig") as f:
        f.write(ps)
    r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", ps_path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if os.path.exists(out_file):
        return json.load(open(out_file, encoding="utf-8-sig"))
    return {"_error": "no output", "_rc": r.returncode, "_stderr": (r.stderr or "")[:300]}

def main():
    os.makedirs(os.path.join(EV, "guard"), exist_ok=True)
    os.makedirs(os.path.join(EV, "post"), exist_ok=True)
    os.makedirs(os.path.join(EV, "final"), exist_ok=True)
    os.makedirs(os.path.join(EV, "reports"), exist_ok=True)

    # ---- Step 5: wait for guard completion + self-unregister (poll up to 180s)
    wait = {"waited_seconds": 0, "guard_result_found": False, "task_gone": False}
    t0 = time.time()
    guard_result_path = os.path.join(GUARD_OUT, "guard_result.json")
    guard_log_path = os.path.join(GUARD_OUT, "guard_log.txt")
    while time.time() - t0 < 180:
        if os.path.exists(guard_result_path):
            wait["guard_result_found"] = True
        chk = ps_json("$t = Get-ScheduledTask -TaskName '" + TASK_NAME + "' -ErrorAction SilentlyContinue; $o = @{ task_exists = [bool]$t; state = $(if($t){[string]$t.State}else{$null}) }", os.path.join(EV, "post", "_wait_task.json"), timeout=60)
        if chk.get("task_exists") is False:
            wait["task_gone"] = True
        if wait["guard_result_found"] and wait["task_gone"]:
            break
        time.sleep(3)
    wait["waited_seconds"] = round(time.time() - t0, 1)
    try:
        os.remove(os.path.join(EV, "post", "_wait_task.json"))
        os.remove(os.path.join(EV, "post", "_wait_task.json.ps1"))
    except OSError:
        pass
    for src, dst in [(guard_result_path, "guard_result.json"), (guard_log_path, "guard_log.txt")]:
        if os.path.exists(src):
            data = open(src, "rb").read()
            open(os.path.join(EV, "guard", dst), "wb").write(data)
    guard_result = json.load(open(os.path.join(EV, "guard", "guard_result.json"), encoding="utf-8-sig")) if os.path.exists(os.path.join(EV, "guard", "guard_result.json")) else None
    guard_log = open(os.path.join(EV, "guard", "guard_log.txt"), encoding="utf-8-sig").read() if os.path.exists(os.path.join(EV, "guard", "guard_log.txt")) else ""

    # ---- Step 6: POSTCHECK (read-only)
    expected = json.load(open(os.path.join(EV, "phase1", "expected_object.json"), encoding="utf-8-sig"))
    post_ps = r'''
$ErrorActionPreference='Continue'
$g = 'GROUP__'
$n = 'NAME__'
$d = 'DISPLAY__'
$iid = 'IID__'
$all = @(Get-NetFirewallRule -PolicyStore PersistentStore -ErrorAction Stop)
$o = [ordered]@{
  total_rules = $all.Count
  group_count = @($all | Where-Object { [string]$_.Group -eq $g }).Count
  same_name_count = @($all | Where-Object { [string]$_.Name -eq $n }).Count
  same_display_count = @($all | Where-Object { [string]$_.DisplayName -eq $d }).Count
  same_instanceid_count = @($all | Where-Object { [string]$_.InstanceID -eq $iid }).Count
  task_exists = [bool](Get-ScheduledTask -TaskName 'TASK__' -ErrorAction SilentlyContinue)
  benchpilot_task_count = @(Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object { $_.TaskName -like 'BenchPilot*' }).Count
  profiles = (Get-NetFirewallProfile | Select-Object Name,Enabled,DefaultInboundAction,DefaultOutboundAction | Sort-Object Name)
}
'''
    post_ps = (post_ps.replace("GROUP__", GROUP).replace("NAME__", expected["name"]).replace("DISPLAY__", expected["display_name"])
               .replace("IID__", expected["instance_id"]).replace("TASK__", TASK_NAME))
    probes = ps_json(post_ps, os.path.join(EV, "post", "_probes.json"), timeout=180)
    for _t in ("_probes.json", "_probes.json.ps1"):
        try:
            os.remove(os.path.join(EV, "post", _t))
        except OSError:
            pass

    # canonical full hash (fresh PersistentStore snapshot)
    sys.path.insert(0, PHASEA_SCRIPTS)
    import phasea_lib as L
    post_canon = {"ok": False}
    try:
        snap, dt = L.collect_snapshot("d1-postcheck", "PersistentStore", "d1-postcheck", "d1-postcheck", "d1-postcheck", os.path.join(EV, "post", "post_snapshot.json"), use_bulk=True, workers=4)
        c = L.canonicalize(snap)
        post_canon = {"ok": (c["count"] == 677 and c["canonical_status"] == "OK" and c["full_hash"] == BASELINE_FULL and c["base_hash"] == BASELINE_BASE and c["filter_hash"] == BASELINE_FILTER),
                      "count": c["count"], "canonical_status": c["canonical_status"], "base_hash": c["base_hash"], "filter_hash": c["filter_hash"], "full_hash": c["full_hash"],
                      "base_match": c["base_hash"] == BASELINE_BASE, "filter_match": c["filter_hash"] == BASELINE_FILTER, "full_match": c["full_hash"] == BASELINE_FULL, "collect_seconds": round(dt, 1)}
    except Exception as e:
        post_canon = {"ok": False, "error": "%s: %s" % (type(e).__name__, str(e)[:300])}

    pre_profiles = open(os.path.join(EV, "pre", "profiles.json"), encoding="utf-8-sig").read()
    try:
        profiles_equal = (json.loads(pre_profiles) == probes.get("profiles"))
    except Exception:
        profiles_equal = False

    post = {"postcheck_at": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"), "probes": {k: probes.get(k) for k in ["total_rules", "group_count", "same_name_count", "same_display_count", "same_instanceid_count", "task_exists", "benchpilot_task_count"]},
            "canonical": post_canon, "profiles_equal": profiles_equal,
            "group_zero": probes.get("group_count") == 0, "no_same_name": probes.get("same_name_count") == 0, "no_same_display": probes.get("same_display_count") == 0,
            "no_same_instanceid": probes.get("same_instanceid_count") == 0, "task_gone": probes.get("task_exists") is False, "benchpilot_zero": probes.get("benchpilot_task_count") == 0}
    post["all_ok"] = bool(post["group_zero"] and post["no_same_name"] and post["no_same_display"] and post["no_same_instanceid"] and post["task_gone"] and post["benchpilot_zero"] and post_canon.get("ok") and profiles_equal)
    json.dump(post, open(os.path.join(EV, "post", "postcheck_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ---- Step 7: final result
    gr_steps = {}
    if isinstance(guard_result, dict):
        for s in guard_result.get("steps", []):
            gr_steps[s.get("step")] = s
    guard_identity_ok = bool(gr_steps.get("identity", {}).get("ok") and gr_steps.get("load_expected_object", {}).get("ok") and gr_steps.get("pre_delete_precheck", {}).get("ok") and gr_steps.get("toctou_reread", {}).get("ok"))
    guard_delete_ok = bool(gr_steps.get("delete", {}).get("ok"))
    guard_post_ok = bool(gr_steps.get("post_delete_checks", {}).get("ok"))
    guard_result_pass = isinstance(guard_result, dict) and guard_result.get("result") == "PASS"
    self_unreg = isinstance(guard_result, dict) and guard_result.get("self_unregister") == "SUCCESS"
    self_unreg_log = ("self_unregister=SUCCESS" in guard_log)
    task_gone = bool(probes.get("task_exists") is False)
    required_files = [
        os.path.join(EV, "pre", "precheck_result.json"), os.path.join(EV, "phase1", "phase1_result.json"),
        os.path.join(EV, "phase1", "expected_object.json"), os.path.join(EV, "phase1", "expected_object_plan.json"),
        os.path.join(EV, "task", "task_result.json"), os.path.join(EV, "task", "task.xml"), os.path.join(EV, "task", "task_sddl.json"), os.path.join(EV, "task", "acl_collection.json"),
        os.path.join(EV, "guard", "guard_result.json"), os.path.join(EV, "guard", "guard_log.txt"), os.path.join(EV, "post", "postcheck_result.json"),
    ]
    evidence_complete = all(os.path.exists(p) for p in required_files)

    cond = {
        "1_target_identity_check": bool(guard_identity_ok),
        "2_deletion_action": bool(guard_delete_ok and post["group_zero"]),
        "3_post_object_set": bool(guard_post_ok and post["no_same_name"] and post["no_same_display"] and post["no_same_instanceid"] and post["group_zero"]),
        "4_integrity_check": bool(post_canon.get("ok") and profiles_equal),
        "5_task_cleanup": bool(self_unreg and task_gone and post["benchpilot_zero"]),
        "6_final_result_write": True,  # set below after write
        "7_readback_hash": False,
        "8_evidence_complete": bool(evidence_complete),
    }
    final = {"run_id": RUN_ID, "task_name": TASK_NAME, "finished_at": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
             "guard_result_pass": bool(guard_result_pass), "guard_self_unregister": (guard_result or {}).get("self_unregister") if isinstance(guard_result, dict) else None,
             "self_unregister_log": self_unreg_log, "wait": wait,
             "conditions": cond, "postcheck": {k: post.get(k) for k in ["all_ok", "group_zero", "no_same_name", "no_same_display", "no_same_instanceid", "task_gone", "benchpilot_zero", "profiles_equal"]},
             "canonical": post_canon, "evidence_complete_files": evidence_complete,
             "run_acceptance": "OPEN"}
    fp = os.path.join(EV, "final", "final_result.json")
    json.dump(final, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cond["6_final_result_write"] = os.path.exists(fp) and os.path.getsize(fp) > 0
    # readback
    rb = json.load(open(fp, encoding="utf-8"))
    fsha = sha256_file(fp)
    open(os.path.join(EV, "final", "final_result.sha256"), "w", encoding="utf-8").write(fsha + "  final_result.json\n")
    rb2 = open(os.path.join(EV, "final", "final_result.sha256"), encoding="utf-8").read().split()[0].strip()
    cond["7_readback_hash"] = bool(rb == final and rb2 == fsha)
    all_pass = all(cond.values())
    final["conditions"] = cond
    final["run_acceptance"] = "PASS" if all_pass else "FAIL"
    final["final_result_sha256"] = fsha
    json.dump(final, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fsha = sha256_file(fp)
    open(os.path.join(EV, "final", "final_result.sha256"), "w", encoding="utf-8").write(fsha + "  final_result.json\n")
    final["final_result_sha256"] = fsha

    # ---- report
    rep = ["# D1 修复复验报告 · run-id " + RUN_ID + " · 2026-12-29", "",
           "- 运行验收：**" + final["run_acceptance"] + "**（8 项严格条件见 final_result.json）",
           "- guard_result：" + str(final.get("guard_result_pass")) + "；self_unregister：" + str(final.get("guard_self_unregister")) + "；task_gone：" + str(task_gone),
           "- POSTCHECK：group_zero=" + str(post["group_zero"]) + "；no_same_name=" + str(post["no_same_name"]) + "；no_same_display=" + str(post["no_same_display"]) + "；no_same_instanceid=" + str(post["no_same_instanceid"]) + "；profiles_equal=" + str(profiles_equal),
           "- canonical：count=" + str(post_canon.get("count")) + " status=" + str(post_canon.get("canonical_status")) + " full_match=" + str(post_canon.get("full_match")),
           "- conditions：" + json.dumps(cond, ensure_ascii=False), "", "（详见证据目录 pre/ phase1/ task/ guard/ post/ final/）", ""]
    open(os.path.join(EV, "reports", "D1报告-20261229.md"), "w", encoding="utf-8").write("\n".join(rep))

    # ---- Step 8: MANIFEST (double exclusion) + companion + zip + delivery_record
    def rel(p):
        return os.path.relpath(p, EV).replace("\\", "/")
    files = []
    for base, dirs, fs in os.walk(EV):
        for f in fs:
            p = os.path.join(base, f)
            if rel(p) in ("MANIFEST.sha256", "MANIFEST.sha256.sha256"):
                continue
            files.append(p)
    files.sort(key=rel)
    man_lines = ["# MANIFEST · D1 证据目录 · run-id " + RUN_ID, "",
                 "除本清单与伴随文件 MANIFEST.sha256.sha256 外共 %d 个文件；每行 = 相对路径、SHA-256、字节数。" % len(files), "",
                 "| 文件 | SHA-256 | 字节数 |", "|---|---|---|"]
    for p in files:
        man_lines.append("| `%s` | `%s` | %d |" % (rel(p), sha256_file(p), os.path.getsize(p)))
    man_bytes = ("\n".join(man_lines) + "\n").encode("utf-8")
    open(os.path.join(EV, "MANIFEST.sha256"), "wb").write(man_bytes)
    man_sha = hashlib.sha256(man_bytes).hexdigest()
    comp = ("%s  MANIFEST.sha256\n" % man_sha).encode("utf-8")
    open(os.path.join(EV, "MANIFEST.sha256.sha256"), "wb").write(comp)
    comp_sha = hashlib.sha256(comp).hexdigest()

    if os.path.exists(ZIP_PATH):
        os.remove(ZIP_PATH)
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as z:
        for base, dirs, fs in os.walk(EV):
            for f in sorted(fs):
                p = os.path.join(base, f)
                z.write(p, rel(p))
    zip_sha = sha256_file(ZIP_PATH)

    dr = {"run_id": RUN_ID, "archive_file": os.path.basename(ZIP_PATH), "archive_bytes": os.path.getsize(ZIP_PATH), "archive_sha256": zip_sha,
          "created_at": datetime.datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%S%z"), "creator": os.environ.get("USERNAME", "Lenovo"),
          "manifest_sha256": man_sha, "manifest_companion_sha256": comp_sha, "readback_verified": False,
          "note": "delivery_record 位于归档外部（sibling of evidence dir）；不进入归档。"}
    json.dump(dr, open(DELIVERY_RECORD, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rb_dr = json.load(open(DELIVERY_RECORD, encoding="utf-8-sig"))
    dr["readback_verified"] = bool(rb_dr.get("archive_sha256") == zip_sha and rb_dr.get("manifest_sha256") == man_sha)
    json.dump(dr, open(DELIVERY_RECORD, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    seal = {"sealed_at": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"), "manifest_files": len(files), "manifest_sha256": man_sha, "companion_sha256": comp_sha,
            "zip_path": ZIP_PATH, "zip_bytes": os.path.getsize(ZIP_PATH), "zip_sha256": zip_sha, "delivery_record": DELIVERY_RECORD, "delivery_record_readback_verified": dr["readback_verified"],
            "evidence_sealing": "PASS" if dr["readback_verified"] else "FAIL", "run_acceptance": final["run_acceptance"]}
    json.dump(seal, open(SEAL_RESULT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"run_acceptance": final["run_acceptance"], "conditions": cond, "manifest_files": len(files), "manifest_sha256": man_sha, "zip_sha256": zip_sha, "seal": seal["evidence_sealing"]}, ensure_ascii=False))
    return 0 if final["run_acceptance"] == "PASS" else 2

if __name__ == "__main__":
    sys.exit(main())
