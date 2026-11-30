# Install Lean 4 via elan on a Kaggle machine and check one simple proof (core Lean, no Mathlib).
import subprocess, json, time, os, pathlib
t = time.time(); r = {}
def sh(c, timeout=900):
    p = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr)[-1500:]
rc, out = sh("curl -sSfL https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -o /tmp/elan-init.sh && sh /tmp/elan-init.sh -y --default-toolchain stable")
r["elan_rc"] = rc; print(out[-600:])
lean = os.path.expanduser("~/.elan/bin/lean")
rc, out = sh(f"{lean} --version"); r["lean_version"] = next((l for l in out.splitlines() if "Lean (version" in l), out.strip()[-120:])
pathlib.Path("/tmp/t.lean").write_text("""
theorem two_plus_two : 2 + 2 = 4 := rfl
theorem add_comm' (a b : Nat) : a + b = b + a := Nat.add_comm a b
theorem zero_add' (n : Nat) : 0 + n = n := by
  induction n with
  | zero => rfl
  | succ k ih => rw [Nat.add_succ, ih]
#print axioms zero_add'
""")
rc, out = sh(f"{lean} /tmp/t.lean"); r["check_rc"] = rc; r["check_out"] = out.strip()[-400:]
# negative control: a false statement must be rejected
pathlib.Path("/tmp/f.lean").write_text("theorem bad : 2 + 2 = 5 := rfl\n")
rc2, out2 = sh(f"{lean} /tmp/f.lean"); r["false_rejected"] = rc2 != 0
r["proof_ok"] = r["check_rc"] == 0 and "error" not in r["check_out"].lower()
r["seconds"] = round(time.time() - t, 1)
print("SUMMARY_JSON: " + json.dumps(r))
